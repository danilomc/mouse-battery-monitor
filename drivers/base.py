"""
Base interface for all mouse battery protocol drivers.
"""

import threading
import time


class BaseMouseDriver:
    """Base class for modular mouse battery drivers."""

    DRIVER_NAME = "BaseDriver"

    def __init__(self, device_info, on_update=None, on_log=None):
        self.device_info = device_info
        self._on_update = on_update
        self._on_log = on_log
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._reconnect_event = threading.Event()
        self._thread = None
        self._status = {
            "connected": False,
            "model_name": device_info.get("product") or "Mouse Sem Fio",
            "battery": 0,
            "charging": False,
            "connection_mode": "Conectando...",
            "driver_name": self.DRIVER_NAME,
            "raw_hex": "",
            "last_seen": 0.0,
        }

    @classmethod
    def detect(cls, devices):
        """
        Inspects enumerated HID devices and returns a matching device_info dict
        if this driver supports one of them, or None otherwise.
        """
        raise NotImplementedError

    def _log(self, msg):
        if self._on_log:
            try:
                self._on_log(f"[{self.DRIVER_NAME}] {msg}")
            except Exception:
                pass

    def _emit_update(self):
        if self._on_update:
            try:
                self._on_update()
            except Exception:
                pass

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self._reconnect_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

    def force_reconnect(self):
        self._reconnect_event.set()

    def get_status(self):
        with self._lock:
            return dict(self._status)

    def _update_status(self, **kwargs):
        with self._lock:
            self._status.update(kwargs)
            self._status["driver_name"] = self.DRIVER_NAME
        self._emit_update()

    def _set_disconnected(self, reason="Desconectado"):
        changed = False
        with self._lock:
            if self._status["connected"] or self._status["connection_mode"] != reason:
                self._status["connected"] = False
                self._status["connection_mode"] = reason
                changed = True
        if changed:
            self._emit_update()

    def _run_loop(self):
        raise NotImplementedError
