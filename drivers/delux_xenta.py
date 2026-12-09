"""
Delux / Xenta Passive HID Battery Driver (VID 1D57).
Supports Delux M900 Pro 8K (PID FA65), M900 Pro 1K / M800 Ultra (PID FA60),
and M800 Ultra wired/other VID 1D57 receivers using 5-byte passive reports.
"""

import time
from drivers.base import BaseMouseDriver
from hid_win import (
    INVALID_HANDLE_VALUE,
    close_handle,
    create_event,
    enumerate_hid_devices,
    open_hid_overlapped,
    read_report_overlapped,
)

DELUX_VID = 0x1D57
TARGET_USAGE_PAGE = 0x000A
TARGET_REPORT_LEN = 5

KNOWN_PIDS = {
    0xFA65: "Delux M900 Pro 8K",
    0xFA60: "Delux M800 Ultra / M900 Pro",
    0xFA2A: "Delux M800 Ultra (Wired)",
}


def _resolve_model(pid, product_str):
    if pid in KNOWN_PIDS:
        return KNOWN_PIDS[pid]
    if "8k" in product_str.lower():
        return "Delux M900 Pro 8K"
    return product_str or f"Delux / Xenta ({pid:04X})"


class DeluxXentaDriver(BaseMouseDriver):
    DRIVER_NAME = "DeluxXenta"

    def __init__(self, device_info, on_update=None, on_log=None, stale_timeout_sec=35.0):
        super().__init__(device_info, on_update=on_update, on_log=on_log)
        self._stale_timeout = stale_timeout_sec
        self._last_header_hex = None
        self._model_name = _resolve_model(device_info["pid"], device_info.get("product", ""))
        self._status["model_name"] = self._model_name

    @classmethod
    def detect(cls, devices):
        matches = [
            d for d in devices
            if d["vid"] == DELUX_VID
            and d["usage_page"] == TARGET_USAGE_PAGE
            and d["in_len"] == TARGET_REPORT_LEN
        ]
        if not matches:
            return None
        matches.sort(key=lambda d: (0 if d["pid"] in KNOWN_PIDS else 1))
        return matches[0]

    def get_status(self):
        st = super().get_status()
        if st["connected"] and st["last_seen"] > 0:
            if (time.monotonic() - st["last_seen"]) > self._stale_timeout:
                st["connected"] = False
                st["connection_mode"] = "Repouso / Sem sinal"
        return st

    def _parse_report(self, data):
        if len(data) < 5 or data[0] != 0x03:
            return False
        battery = data[4]
        if battery > 100:
            return False

        status_byte = data[3]
        charging = bool(status_byte & 0x02) or status_byte in (0x02, 0x03)
        raw_hex = data[:5].hex(" ")
        header_hex = data[:4].hex(" ")

        if header_hex != self._last_header_hex:
            self._last_header_hex = header_hex
            self._log(f"Pacote HID alterado: {raw_hex}")

        self._update_status(
            connected=True,
            model_name=self._model_name,
            battery=battery,
            charging=charging,
            connection_mode="Carregando" if charging else "Sem fio",
            raw_hex=raw_hex,
            last_seen=time.monotonic(),
        )
        return True

    def _run_loop(self):
        while not self._stop_event.is_set():
            self._reconnect_event.clear()
            found = self.detect(enumerate_hid_devices())
            if not found:
                self._set_disconnected("Receptor não encontrado")
                self._reconnect_event.wait(timeout=3.0)
                continue

            self.device_info = found
            self._model_name = _resolve_model(found["pid"], found.get("product", ""))
            self._log(f"Conectado a {self._model_name} (PID={found['pid']:04X})")

            h = open_hid_overlapped(found["path"], write=False)
            if h == INVALID_HANDLE_VALUE:
                self._set_disconnected("Erro ao abrir HID")
                self._reconnect_event.wait(timeout=2.0)
                continue

            ev = create_event()
            if not ev:
                close_handle(h)
                self._reconnect_event.wait(timeout=2.0)
                continue

            try:
                while not self._stop_event.is_set() and not self._reconnect_event.is_set():
                    state, payload = read_report_overlapped(h, ev, TARGET_REPORT_LEN, timeout_ms=2000)
                    if state == "ok":
                        self._parse_report(payload)
                    elif state == "timeout":
                        st = self.get_status()
                        if not st["connected"] and self._status["connected"]:
                            self._emit_update()
                    else:
                        self._log(f"Erro ReadFile HID: {payload}")
                        self._set_disconnected("Desconectado")
                        break
            finally:
                close_handle(ev)
                close_handle(h)

            if not self._stop_event.is_set():
                self._reconnect_event.wait(timeout=1.5)
