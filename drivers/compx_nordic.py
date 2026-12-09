"""
Compx / Nordic / Telink HID Battery Query Driver.
Supports:
  1) Output/Input 17+ byte HID query (08 04 ... 49 -> byte[6]=battery%, byte[7]=charging)
  2) Feature/Input 17 byte HID query (SetFeature 08 04 ... 49 on UP=FF02, ReadFile/GetFeature
     for 09 04 / 08 04 on UP=FF01, used by Redragon Compx 25A7:FA7C and similar mice)
"""

import time

from drivers.base import BaseMouseDriver
from hid_win import (
    INVALID_HANDLE_VALUE,
    close_handle,
    create_event,
    enumerate_hid_devices,
    get_feature_report,
    open_hid_overlapped,
    read_report_overlapped,
    set_feature_report,
    write_report_overlapped,
)

# Common VIDs for Compx / Nordic / Telink / OEM PAW3395 wireless mice
COMPX_VIDS = (0x3554, 0x248A, 0x25A7, 0x373B, 0x24AE)

# Optional friendly name overrides by (vid, pid)
KNOWN_MODELS = {
    (0x3554, 0xF511): "Delux M800 Ultra",
    (0x3554, 0xF512): "Delux M800 Ultra (Wired)",
    (0x248A, 0x8266): "Redragon Fyzu Pro",
    (0x25A7, 0xFA7C): "Redragon Wireless (Compx)",
}


def _resolve_model(vid, pid, product_str):
    if (vid, pid) in KNOWN_MODELS:
        return KNOWN_MODELS[(vid, pid)]
    if product_str:
        return product_str
    return f"Wireless Mouse ({vid:04X}:{pid:04X})"


def _parse_compx_reply(resp):
    """Parses 0x08 0x04 or 0x09 0x04 battery response packets."""
    if len(resp) < 8:
        return None
    if resp[0] not in (0x08, 0x09) or resp[1] != 0x04:
        return None

    bat = resp[6]
    if not (0 <= bat <= 100):
        return None

    charging = bool(resp[7] & 0x01)
    return bat, charging, resp[:10].hex(" ")


class CompxNordicDriver(BaseMouseDriver):
    DRIVER_NAME = "CompxNordic"

    def __init__(self, device_info, on_update=None, on_log=None, poll_interval_sec=15.0):
        super().__init__(device_info, on_update=on_update, on_log=on_log)
        self._poll_interval = poll_interval_sec
        self._model_name = _resolve_model(
            device_info["vid"], device_info["pid"], device_info.get("product", "")
        )
        self._status["model_name"] = self._model_name

    @classmethod
    def detect(cls, devices):
        # Mode A: single collection with both out_len >= 17 and in_len >= 17
        out_in_matches = [
            d for d in devices
            if d["vid"] in COMPX_VIDS
            and d["usage_page"] >= 0xFF00
            and d["out_len"] >= 17
            and d["in_len"] >= 17
        ]
        if out_in_matches:
            out_in_matches.sort(key=lambda d: (0 if (d["vid"], d["pid"]) in KNOWN_MODELS else 1))
            chosen = dict(out_in_matches[0])
            chosen["_mode"] = "out_in"
            return chosen

        # Mode B: Feature collection (feat_len >= 17) paired with Input collection (in_len >= 17)
        feat_matches = [
            d for d in devices
            if d["vid"] in COMPX_VIDS
            and d["usage_page"] >= 0xFF00
            and d["feat_len"] >= 17
        ]
        if not feat_matches:
            return None

        feat_matches.sort(key=lambda d: (0 if (d["vid"], d["pid"]) in KNOWN_MODELS else 1))
        feat_dev = dict(feat_matches[0])
        in_dev = next(
            (
                d for d in devices
                if d["vid"] == feat_dev["vid"]
                and d["pid"] == feat_dev["pid"]
                and d["usage_page"] >= 0xFF00
                and d["in_len"] >= 17
            ),
            None,
        )
        feat_dev["_mode"] = "feature"
        feat_dev["_in_dev"] = in_dev
        return feat_dev

    def _query_out_in(self, dev):
        out_len = max(17, dev["out_len"])
        in_len = max(17, dev["in_len"])

        h = open_hid_overlapped(dev["path"], write=True)
        if h == INVALID_HANDLE_VALUE:
            return None

        ev = create_event()
        if not ev:
            close_handle(h)
            return None

        try:
            pkt = [0] * out_len
            pkt[0] = 0x08
            pkt[1] = 0x04
            pkt[16] = 0x49
            if not write_report_overlapped(h, ev, pkt, timeout_ms=400):
                return None

            for _ in range(3):
                state, resp = read_report_overlapped(h, ev, in_len, timeout_ms=400)
                if state != "ok":
                    break
                parsed = _parse_compx_reply(resp)
                if parsed:
                    return parsed
            return None
        finally:
            close_handle(ev)
            close_handle(h)

    def _query_feature(self, dev):
        feat_len = max(17, dev["feat_len"])
        in_dev = dev.get("_in_dev")

        h_feat = open_hid_overlapped(dev["path"], write=True)
        if h_feat == INVALID_HANDLE_VALUE:
            return None

        h_in = INVALID_HANDLE_VALUE
        ev_in = None
        if in_dev:
            h_in = open_hid_overlapped(in_dev["path"], write=False)
            if h_in != INVALID_HANDLE_VALUE:
                ev_in = create_event()

        try:
            pkt = [0] * feat_len
            pkt[0] = 0x08
            pkt[1] = 0x04
            pkt[16] = 0x49
            if not set_feature_report(h_feat, pkt):
                self._log("HidD_SetFeature falhou.")
                return None

            # Try reading reply from paired Input collection first
            if h_in != INVALID_HANDLE_VALUE and ev_in:
                in_len = max(17, in_dev["in_len"])
                for _ in range(3):
                    state, resp = read_report_overlapped(h_in, ev_in, in_len, timeout_ms=450)
                    if state != "ok":
                        break
                    parsed = _parse_compx_reply(resp)
                    if parsed:
                        return parsed
                    self._log(f"Resposta Input inesperada: {resp[:10].hex(' ')}")

            # Fallback: try HidD_GetFeature with report IDs 0x09 and 0x08
            for rid in (0x09, 0x08):
                fresp = get_feature_report(h_feat, feat_len, report_id=rid)
                if fresp:
                    parsed = _parse_compx_reply(fresp)
                    if parsed:
                        return parsed
            return None
        finally:
            if ev_in:
                close_handle(ev_in)
            close_handle(h_in)
            close_handle(h_feat)

    def _run_loop(self):
        while not self._stop_event.is_set():
            self._reconnect_event.clear()
            found = self.detect(enumerate_hid_devices())
            if not found:
                self._set_disconnected("Receptor não encontrado")
                self._reconnect_event.wait(timeout=3.0)
                continue

            self.device_info = found
            self._model_name = _resolve_model(
                found["vid"], found["pid"], found.get("product", "")
            )

            if found.get("_mode") == "feature":
                res = self._query_feature(found)
            else:
                res = self._query_out_in(found)

            if res:
                bat, charging, raw_hex = res
                self._update_status(
                    connected=True,
                    model_name=self._model_name,
                    battery=bat,
                    charging=charging,
                    connection_mode="Carregando" if charging else "Sem fio",
                    raw_hex=raw_hex,
                    last_seen=time.monotonic(),
                )
            else:
                self._set_disconnected("Repouso / Sem resposta")

            self._reconnect_event.wait(timeout=self._poll_interval)
