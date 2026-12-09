"""
Device Manager for Mouse Battery Monitor.
Detects connected mice across all registered protocol drivers and activates the matching one.
"""

import threading
import time

from drivers import REGISTERED_DRIVERS
from hid_win import enumerate_hid_devices


class DeviceManager:
    """Selects and manages the active mouse battery driver."""

    def __init__(self, on_update=None, on_log=None):
        self._on_update = on_update
        self._on_log = on_log
        self._lock = threading.Lock()
        self._active_driver = None
        self._active_key = None
        self._running = False

    def _log(self, msg):
        if self._on_log:
            try:
                self._on_log(msg)
            except Exception:
                pass

    def _emit_update(self):
        if self._on_update:
            try:
                self._on_update()
            except Exception:
                pass

    def start(self):
        self._running = True
        self.force_rescan()

    def stop(self):
        self._running = False
        with self._lock:
            if self._active_driver:
                self._active_driver.stop()
                self._active_driver = None
                self._active_key = None

    def force_rescan(self):
        """Re-enumerates HID devices and switches driver if the connected mouse changed."""
        devices = enumerate_hid_devices()
        matched_cls = None
        matched_dev = None

        for driver_cls in REGISTERED_DRIVERS:
            dev = driver_cls.detect(devices)
            if dev:
                matched_cls = driver_cls
                matched_dev = dev
                break

        with self._lock:
            if not matched_cls:
                if self._active_driver:
                    self._log("Nenhum mouse compatível detectado; parando driver ativo.")
                    self._active_driver.stop()
                    self._active_driver = None
                    self._active_key = None
                    self._emit_update()
                return False

            new_key = (matched_cls.DRIVER_NAME, matched_dev["vid"], matched_dev["pid"])
            if self._active_driver and self._active_key == new_key:
                self._active_driver.force_reconnect()
                return True

            if self._active_driver:
                self._active_driver.stop()

            self._log(
                f"Ativando driver {matched_cls.DRIVER_NAME} para "
                f"VID={matched_dev['vid']:04X} PID={matched_dev['pid']:04X}"
            )
            drv = matched_cls(matched_dev, on_update=self._emit_update, on_log=self._on_log)
            self._active_driver = drv
            self._active_key = new_key
            if self._running:
                drv.start()
            return True

    def get_status(self):
        with self._lock:
            drv = self._active_driver
        if drv:
            return drv.get_status()
        return {
            "connected": False,
            "model_name": "Mouse Sem Fio",
            "battery": 0,
            "charging": False,
            "connection_mode": "Nenhum mouse compatível",
            "driver_name": "None",
            "raw_hex": "",
            "last_seen": 0.0,
        }


if __name__ == "__main__":
    print("Escaneando mouses compatíveis...")
    mgr = DeviceManager(on_log=lambda m: print(f"[LOG] {m}"))
    mgr.start()
    try:
        for _ in range(25):
            st = mgr.get_status()
            if st["connected"]:
                print(
                    f"Driver: {st['driver_name']} | Modelo: {st['model_name']} | "
                    f"Bateria: {st['battery']}% | Modo: {st['connection_mode']} | Raw: {st['raw_hex']}"
                )
                break
            time.sleep(0.2)
        else:
            print("Status:", mgr.get_status())
    finally:
        mgr.stop()
