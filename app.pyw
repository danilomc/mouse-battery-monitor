"""
Mouse Battery Monitor - Generic Windows System Tray Battery Indicator
Supports modular HID protocol drivers across brands (Delux, Redragon, Compx/Nordic, etc.).
"""

import ctypes
from ctypes import wintypes
from datetime import datetime
import json
import os
import sys
import threading
import time
import traceback
import winreg

import psutil
from PIL import Image, ImageDraw, ImageFont
import pystray

from manager import DeviceManager

IS_FROZEN = getattr(sys, "frozen", False)
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if IS_FROZEN else __file__))
CONFIG_FILE = os.path.join(APP_DIR, "config.json")
LOG_FILE = os.path.join(APP_DIR, "mouse_battery.log")
REG_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_APP_NAME = "Mouse Battery Monitor" if IS_FROZEN else "MouseBatteryMonitor"
LOCAL_AUTOSTART_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "MouseBatteryMonitor",
)
LOCAL_AUTOSTART_VBS = os.path.join(LOCAL_AUTOSTART_DIR, "autostart.vbs")

DEFAULT_CONFIG = {
    "notify_low_battery": True,
    "notify_full_charge": True,
}


def log(msg):
    try:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")
    except Exception:
        pass


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
                return {**DEFAULT_CONFIG, **cfg}
        except Exception as e:
            log(f"Erro ao carregar config: {e}")
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        log(f"Erro ao salvar config: {e}")


def is_autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, REG_APP_NAME)
            return bool(val)
    except FileNotFoundError:
        return False
    except Exception as e:
        log(f"Erro ao checar autostart: {e}")
        return False


def set_autostart(enable=True):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                if IS_FROZEN:
                    cmd = f'"{os.path.abspath(sys.executable)}"'
                    winreg.SetValueEx(key, REG_APP_NAME, 0, winreg.REG_SZ, cmd)
                    log(f"Autostart registrado: {cmd}")
                else:
                    pythonw_exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                    if not os.path.exists(pythonw_exe):
                        pythonw_exe = sys.executable
                    script_path = os.path.abspath(__file__)
                    work_dir = os.path.dirname(script_path)

                    os.makedirs(LOCAL_AUTOSTART_DIR, exist_ok=True)
                    vbs_content = (
                        'Set fso = CreateObject("Scripting.FileSystemObject")\r\n'
                        'Set WshShell = CreateObject("WScript.Shell")\r\n'
                        f'scriptPath = "{script_path}"\r\n'
                        f'pythonwExe = "{pythonw_exe}"\r\n'
                        f'workDir = "{work_dir}"\r\n'
                        'Dim i\r\n'
                        'For i = 1 To 45\r\n'
                        '    If fso.FileExists(scriptPath) Then Exit For\r\n'
                        '    WScript.Sleep 2000\r\n'
                        'Next\r\n'
                        'If fso.FileExists(scriptPath) Then\r\n'
                        '    WshShell.CurrentDirectory = workDir\r\n'
                        '    WshShell.Run Chr(34) & pythonwExe & Chr(34) & " " & Chr(34) & scriptPath & Chr(34), 0, False\r\n'
                        'End If\r\n'
                    )
                    with open(LOCAL_AUTOSTART_VBS, "w", encoding="utf-16") as f:
                        f.write(vbs_content)

                    cmd = f'wscript.exe "{LOCAL_AUTOSTART_VBS}"'
                    winreg.SetValueEx(key, REG_APP_NAME, 0, winreg.REG_SZ, cmd)
                    log(f"Autostart registrado: {cmd}")
            else:
                try:
                    winreg.DeleteValue(key, REG_APP_NAME)
                    log("Autostart removido")
                except FileNotFoundError:
                    pass
                if os.path.exists(LOCAL_AUTOSTART_VBS):
                    try:
                        os.remove(LOCAL_AUTOSTART_VBS)
                    except OSError:
                        pass
        return True
    except Exception as e:
        log(f"Erro ao configurar inicialização: {e}")
        return False


def render_tray_icon(percentage, is_charging=False, is_connected=True, size=64):
    """Draws a crisp high-DPI system tray icon with battery percentage and slim bar."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if not is_connected:
        try:
            font_q = ImageFont.truetype("arialbd.ttf", 40)
        except Exception:
            font_q = ImageFont.load_default()
        draw.ellipse([6, 6, size - 6, size - 6], outline=(140, 140, 140, 200), width=3)
        draw.text((size // 2, size // 2), "?", font=font_q, fill=(160, 160, 160, 255), anchor="mm")
        return img

    if is_charging:
        color = (0, 215, 255, 255)    # Cyan
    elif percentage >= 50:
        color = (40, 220, 90, 255)    # Green
    elif percentage >= 21:
        color = (255, 190, 0, 255)    # Yellow / Amber
    else:
        color = (255, 60, 60, 255)    # Red

    try:
        font_main = ImageFont.truetype("arialbd.ttf", 46 if percentage < 100 else 35)
    except Exception:
        font_main = ImageFont.load_default()

    text = f"{percentage}"
    if is_charging and percentage >= 100:
        text = "⚡"
        try:
            font_main = ImageFont.truetype("seguiemj.ttf", 40)
        except Exception:
            pass

    cx = size // 2
    cy = (size - 11) // 2

    for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)]:
        draw.text((cx + ox, cy + oy), text, font=font_main, fill=(0, 0, 0, 255), anchor="mm")
    draw.text((cx, cy), text, font=font_main, fill=color, anchor="mm")

    bx0, by0, bx1, by1 = 4, size - 10, size - 10, size - 2
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=3, outline=(0, 0, 0, 255), width=3)
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=3, outline=(220, 220, 220, 220), width=1)
    draw.rectangle([bx1, by0 + 2, bx1 + 3, by1 - 2], fill=(220, 220, 220, 220))

    inner_w = bx1 - bx0 - 3
    fill_w = int(inner_w * (max(0, min(100, percentage)) / 100.0))
    if fill_w > 0:
        draw.rounded_rectangle([bx0 + 2, by0 + 2, bx0 + 2 + fill_w, by1 - 2], radius=1, fill=color)

    if is_charging and percentage < 100:
        try:
            bolt_f = ImageFont.truetype("seguiemj.ttf", 16)
            draw.text((size - 10, 10), "⚡", font=bolt_f, fill=(255, 255, 0, 255), anchor="mm")
        except Exception:
            pass

    return img


class MouseBatteryApp:
    def __init__(self):
        self.config = load_config()
        self.running = True
        self.icon = None
        self.last_rendered_state = None
        self.wake_event = threading.Event()
        self._usb_changed = False
        self._watcher_hwnd = None
        self._wndproc_ref = None
        self.manager = DeviceManager(on_update=self._on_manager_update, on_log=log)
        self.current_status = self.manager.get_status()
        self.warned_20 = False
        self.warned_10 = False
        self.warned_full = False

    def _on_manager_update(self):
        self.wake_event.set()

    def update_status(self):
        try:
            status = self.manager.get_status()
            self.current_status = status

            state_key = (
                status["connected"],
                status["model_name"],
                status["battery"],
                status["charging"],
                status["connection_mode"],
            )

            if state_key != self.last_rendered_state:
                self.last_rendered_state = state_key
                log(
                    f"Estado [{status.get('driver_name')}]: {status['model_name']} | "
                    f"Bat: {status['battery']}% | Chg: {status['charging']} | "
                    f"Modo: {status['connection_mode']} | Raw: {status.get('raw_hex', '')}"
                )
                self.refresh_icon()
                self.update_menu()

                if status["connected"]:
                    bat = status["battery"]
                    chg = status["charging"]

                    if self.config.get("notify_low_battery", True):
                        if not chg:
                            if bat <= 10 and not self.warned_10:
                                self.notify(
                                    "Bateria Crítica!",
                                    f"{status['model_name']}: {bat}% restante. Conecte o cabo para carregar!",
                                )
                                self.warned_10 = True
                            elif bat <= 20 and not self.warned_20:
                                self.notify(
                                    "Bateria Baixa!",
                                    f"{status['model_name']}: {bat}% restante.",
                                )
                                self.warned_20 = True
                            if bat > 25:
                                self.warned_20 = False
                                self.warned_10 = False
                        else:
                            self.warned_20 = False
                            self.warned_10 = False

                    if self.config.get("notify_full_charge", True):
                        if chg and bat >= 100 and not self.warned_full:
                            self.notify(
                                "Carga Completa!",
                                f"{status['model_name']}: Bateria totalmente carregada (100%).",
                            )
                            self.warned_full = True
                        elif not chg or bat < 95:
                            self.warned_full = False
            else:
                self.update_tooltip()
        except Exception as e:
            log(f"Erro em update_status: {e}\n{traceback.format_exc()}")

    def update_tooltip(self):
        if not self.icon:
            return
        st = self.current_status
        if st["connected"]:
            mode = "Carregando" if st["charging"] else "Sem fio"
            self.icon.title = f"{st['model_name']} - {st['battery']}% ({mode})"
        else:
            self.icon.title = f"{st['model_name']} - {st['connection_mode']}"

    def refresh_icon(self):
        if not self.icon:
            return
        try:
            st = self.current_status
            img = render_tray_icon(
                st["battery"],
                is_charging=st["charging"],
                is_connected=st["connected"],
            )
            self.icon.icon = img
            self.update_tooltip()
        except Exception as e:
            log(f"Erro em refresh_icon: {e}")

    def notify(self, title, message):
        try:
            if self.icon:
                self.icon.notify(message, title)
        except Exception as e:
            log(f"Erro em notify: {e}")

    def _start_usb_watcher(self):
        t = threading.Thread(target=self._usb_watcher_loop, daemon=True)
        t.start()

    def _usb_watcher_loop(self):
        """Listen passively to Windows WM_DEVICECHANGE for instant USB hotplug detection."""
        WM_DESTROY = 0x0002
        WM_CLOSE = 0x0010
        WM_DEVICECHANGE = 0x0219
        DBT_DEVNODES_CHANGED = 0x0007

        user32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        WNDPROC = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t
        )

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [
                ("style", wintypes.UINT),
                ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HINSTANCE),
                ("hIcon", wintypes.HANDLE),
                ("hCursor", wintypes.HANDLE),
                ("hbrBackground", wintypes.HANDLE),
                ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR),
            ]

        user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
        user32.DefWindowProcW.restype = ctypes.c_ssize_t
        user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
        user32.RegisterClassW.restype = wintypes.ATOM
        user32.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p,
        ]
        user32.CreateWindowExW.restype = wintypes.HWND
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        user32.GetMessageW.restype = wintypes.BOOL
        user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
        user32.TranslateMessage.restype = wintypes.BOOL
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
        user32.DispatchMessageW.restype = ctypes.c_ssize_t
        user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
        user32.PostMessageW.restype = wintypes.BOOL
        user32.DestroyWindow.argtypes = [wintypes.HWND]
        user32.DestroyWindow.restype = wintypes.BOOL
        user32.PostQuitMessage.argtypes = [ctypes.c_int]
        user32.PostQuitMessage.restype = None
        k32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        k32.GetModuleHandleW.restype = wintypes.HMODULE

        def wndproc(hwnd, msg, wparam, lparam):
            if msg == WM_DEVICECHANGE and wparam == DBT_DEVNODES_CHANGED:
                self._usb_changed = True
                self.wake_event.set()
            elif msg == WM_CLOSE:
                user32.DestroyWindow(hwnd)
                return 0
            elif msg == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        try:
            self._wndproc_ref = WNDPROC(wndproc)
            h_inst = k32.GetModuleHandleW(None)
            class_name = f"MouseUsbWatcher_{os.getpid()}"
            wc = WNDCLASSW()
            wc.lpfnWndProc = self._wndproc_ref
            wc.hInstance = h_inst
            wc.lpszClassName = class_name
            user32.RegisterClassW(ctypes.byref(wc))

            hwnd = user32.CreateWindowExW(
                0, class_name, "MouseUsbWatcher", 0,
                0, 0, 0, 0, None, None, h_inst, None,
            )
            if not hwnd:
                log("Aviso: não foi possível criar janela watcher USB.")
                return
            self._watcher_hwnd = hwnd
            log("Watcher de eventos USB iniciado.")

            msg = wintypes.MSG()
            while self.running:
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:
                    break
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        except Exception as e:
            log(f"Erro no watcher USB: {e}")

    def background_loop(self):
        log("Gerenciador de dispositivos iniciado.")
        self.manager.start()
        while self.running:
            self.update_status()
            woken = self.wake_event.wait(timeout=5.0)
            if not self.running:
                break
            if woken and self._usb_changed:
                self.wake_event.clear()
                self._usb_changed = False
                time.sleep(0.8)
                self.manager.force_rescan()
            else:
                self.wake_event.clear()
                if self.current_status.get("driver_name") == "None":
                    self.manager.force_rescan()
        self.manager.stop()
        log("Gerenciador de dispositivos encerrado.")

    def on_refresh(self, icon=None, item=None):
        self.last_rendered_state = None
        self.manager.force_rescan()
        time.sleep(0.3)
        self.update_status()
        st = self.current_status
        if st["connected"]:
            chg = " (Carregando ⚡)" if st["charging"] else ""
            self.notify(f"{st['model_name']}", f"Bateria: {st['battery']}%{chg}\nModo: {st['connection_mode']}")
        else:
            self.notify(f"{st['model_name']}", st["connection_mode"])

    def on_toggle_autostart(self, icon=None, item=None):
        set_autostart(not is_autostart_enabled())
        self.update_menu()

    def on_toggle_low_notify(self, icon=None, item=None):
        cur = self.config.get("notify_low_battery", True)
        self.config["notify_low_battery"] = not cur
        save_config(self.config)
        self.update_menu()

    def on_toggle_full_notify(self, icon=None, item=None):
        cur = self.config.get("notify_full_charge", True)
        self.config["notify_full_charge"] = not cur
        save_config(self.config)
        self.update_menu()

    def on_exit(self, icon=None, item=None):
        log("Saindo do Mouse Battery Monitor...")
        self.running = False
        self.wake_event.set()
        if self._watcher_hwnd:
            try:
                ctypes.windll.user32.PostMessageW(self._watcher_hwnd, 0x0010, 0, 0)
            except Exception:
                pass
        if self.icon:
            self.icon.stop()

    def update_menu(self):
        try:
            if self.icon:
                self.icon.menu = self.build_menu()
        except Exception as e:
            log(f"Erro em update_menu: {e}")

    def build_menu(self):
        st = self.current_status
        if st["connected"]:
            chg = " ⚡" if st["charging"] else ""
            status_line = f"{st['model_name']}: {st['battery']}%{chg} ({st['connection_mode']})"
        else:
            status_line = f"{st['model_name']}: {st['connection_mode']}"

        autostart_mark = "✔ " if is_autostart_enabled() else "   "
        low_mark = "✔ " if self.config.get("notify_low_battery", True) else "   "
        full_mark = "✔ " if self.config.get("notify_full_charge", True) else "   "

        return pystray.Menu(
            pystray.MenuItem(status_line, None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Atualizar Agora", self.on_refresh, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(f"{low_mark}Notificar Bateria Baixa (<=20%)", self.on_toggle_low_notify),
            pystray.MenuItem(f"{full_mark}Notificar Carga Completa (100%)", self.on_toggle_full_notify),
            pystray.MenuItem(f"{autostart_mark}Iniciar com o Windows", self.on_toggle_autostart),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Sair", self.on_exit),
        )

    def run(self):
        my_pid = os.getpid()
        app_path_norm = os.path.normcase(os.path.abspath(__file__))
        for p in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                if p.info["pid"] == my_pid:
                    continue
                pname = (p.info.get("name") or "").lower()
                cmd = " ".join(p.info.get("cmdline") or [])
                if "mousebatterymonitor.exe" in pname or (
                    "python" in pname and app_path_norm in os.path.normcase(cmd)
                ):
                    log(f"Finalizando instância anterior (PID {p.info['pid']})")
                    p.terminate()
            except Exception:
                pass

        log("Inicializando ícone de bandeja...")
        initial_img = render_tray_icon(0, is_charging=False, is_connected=False)
        self.icon = pystray.Icon(
            "MouseBatteryMonitor",
            initial_img,
            "Mouse Battery Monitor - Conectando...",
            menu=self.build_menu(),
        )

        def on_tray_ready(icon):
            icon.visible = True
            log("Ícone visível na bandeja do sistema.")
            self._start_usb_watcher()
            t = threading.Thread(target=self.background_loop, daemon=True)
            t.start()

        try:
            self.icon.run(setup=on_tray_ready)
        except Exception as e:
            log(f"Erro fatal na execução do pystray: {e}\n{traceback.format_exc()}")
        finally:
            log("Aplicação finalizada.")


if __name__ == "__main__":
    log("=== Iniciando Mouse Battery Monitor ===")
    app = MouseBatteryApp()
    app.run()
