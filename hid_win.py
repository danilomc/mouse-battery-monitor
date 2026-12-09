"""
Shared Windows HID enumeration and overlapped I/O helpers (pure ctypes, 64-bit safe).
"""

import ctypes
from ctypes import wintypes

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
OPEN_EXISTING = 3
FILE_FLAG_OVERLAPPED = 0x40000000
WAIT_OBJECT_0 = 0
WAIT_TIMEOUT = 0x00000102
ERROR_IO_PENDING = 997
DIGCF_PRESENT = 0x02
DIGCF_DEVICEINTERFACE = 0x10
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

setupapi = ctypes.windll.setupapi
setupapi.SetupDiGetClassDevsW.restype = wintypes.HANDLE
setupapi.SetupDiGetClassDevsW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, wintypes.HWND, wintypes.DWORD]
setupapi.SetupDiEnumDeviceInterfaces.restype = wintypes.BOOL
setupapi.SetupDiEnumDeviceInterfaces.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
setupapi.SetupDiGetDeviceInterfaceDetailW.restype = wintypes.BOOL
setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p]
setupapi.SetupDiDestroyDeviceInfoList.restype = wintypes.BOOL
setupapi.SetupDiDestroyDeviceInfoList.argtypes = [wintypes.HANDLE]

hid = ctypes.windll.hid
hid.HidD_GetHidGuid.argtypes = [ctypes.c_void_p]
hid.HidD_GetHidGuid.restype = None
hid.HidD_GetAttributes.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
hid.HidD_GetAttributes.restype = wintypes.BOOL
hid.HidD_GetProductString.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_GetProductString.restype = wintypes.BOOL
hid.HidD_GetManufacturerString.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_GetManufacturerString.restype = wintypes.BOOL
hid.HidD_GetPreparsedData.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
hid.HidD_GetPreparsedData.restype = wintypes.BOOL
hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
hid.HidD_FreePreparsedData.restype = wintypes.BOOL
hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
hid.HidP_GetCaps.restype = wintypes.LONG
hid.HidD_SetFeature.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_SetFeature.restype = wintypes.BOOL
hid.HidD_GetFeature.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_GetFeature.restype = wintypes.BOOL

kernel32 = ctypes.windll.kernel32
kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
kernel32.CreateFileW.restype = wintypes.HANDLE
kernel32.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.ResetEvent.argtypes = [wintypes.HANDLE]
kernel32.ResetEvent.restype = wintypes.BOOL
kernel32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
kernel32.WriteFile.restype = wintypes.BOOL
kernel32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
kernel32.ReadFile.restype = wintypes.BOOL
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.WaitForSingleObject.restype = wintypes.DWORD
kernel32.GetOverlappedResult.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), wintypes.BOOL]
kernel32.GetOverlappedResult.restype = wintypes.BOOL
kernel32.CancelIoEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
kernel32.CancelIoEx.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.GetLastError.restype = wintypes.DWORD


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", wintypes.BYTE * 8),
    ]


class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("InterfaceClassGuid", GUID),
        ("Flags", wintypes.DWORD),
        ("Reserved", ctypes.c_size_t),
    ]


class HIDD_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Size", wintypes.ULONG),
        ("VendorID", wintypes.USHORT),
        ("ProductID", wintypes.USHORT),
        ("VersionNumber", wintypes.USHORT),
    ]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [
        ("Usage", wintypes.USHORT),
        ("UsagePage", wintypes.USHORT),
        ("InputReportByteLength", wintypes.USHORT),
        ("OutputReportByteLength", wintypes.USHORT),
        ("FeatureReportByteLength", wintypes.USHORT),
        ("Reserved", wintypes.USHORT * 17),
        ("NumberLinkCollectionNodes", wintypes.USHORT),
        ("NumberInputButtonCaps", wintypes.USHORT),
        ("NumberInputValueCaps", wintypes.USHORT),
        ("NumberInputDataIndices", wintypes.USHORT),
        ("NumberOutputButtonCaps", wintypes.USHORT),
        ("NumberOutputValueCaps", wintypes.USHORT),
        ("NumberOutputDataIndices", wintypes.USHORT),
        ("NumberFeatureButtonCaps", wintypes.USHORT),
        ("NumberFeatureValueCaps", wintypes.USHORT),
        ("NumberFeatureDataIndices", wintypes.USHORT),
    ]


class OVERLAPPED(ctypes.Structure):
    _fields_ = [
        ("Internal", ctypes.c_size_t),
        ("InternalHigh", ctypes.c_size_t),
        ("Offset", wintypes.DWORD),
        ("OffsetHigh", wintypes.DWORD),
        ("hEvent", wintypes.HANDLE),
    ]


def enumerate_hid_devices():
    """
    Enumerates all present Windows HID interfaces.
    Returns a list of dicts with path, vid, pid, usage_page, usage,
    in_len, out_len, feat_len, manufacturer, product.
    """
    hid_guid = GUID()
    hid.HidD_GetHidGuid(ctypes.byref(hid_guid))
    hdev = setupapi.SetupDiGetClassDevsW(
        ctypes.byref(hid_guid), None, None, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE
    )
    if hdev == INVALID_HANDLE_VALUE:
        return []

    devices = []
    detail_header_size = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
    try:
        idx = 0
        while True:
            did = SP_DEVICE_INTERFACE_DATA()
            did.cbSize = ctypes.sizeof(did)
            if not setupapi.SetupDiEnumDeviceInterfaces(
                hdev, None, ctypes.byref(hid_guid), idx, ctypes.byref(did)
            ):
                break
            idx += 1

            req = wintypes.DWORD(0)
            setupapi.SetupDiGetDeviceInterfaceDetailW(
                hdev, ctypes.byref(did), None, 0, ctypes.byref(req), None
            )
            if req.value == 0:
                continue

            buf = ctypes.create_string_buffer(req.value)
            ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD))[0] = detail_header_size
            if not setupapi.SetupDiGetDeviceInterfaceDetailW(
                hdev, ctypes.byref(did), buf, req.value, None, None
            ):
                continue

            path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
            h = kernel32.CreateFileW(
                path, 0, FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING, 0, None
            )
            if h == INVALID_HANDLE_VALUE:
                continue

            try:
                attr = HIDD_ATTRIBUTES()
                attr.Size = ctypes.sizeof(attr)
                if not hid.HidD_GetAttributes(h, ctypes.byref(attr)):
                    continue

                pp = ctypes.c_void_p()
                caps = HIDP_CAPS()
                if not hid.HidD_GetPreparsedData(h, ctypes.byref(pp)):
                    continue
                try:
                    hid.HidP_GetCaps(pp, ctypes.byref(caps))
                finally:
                    hid.HidD_FreePreparsedData(pp)

                prod_buf = ctypes.create_unicode_buffer(128)
                mfg_buf = ctypes.create_unicode_buffer(128)
                hid.HidD_GetProductString(h, prod_buf, 256)
                hid.HidD_GetManufacturerString(h, mfg_buf, 256)

                devices.append({
                    "path": path,
                    "vid": attr.VendorID,
                    "pid": attr.ProductID,
                    "usage_page": caps.UsagePage,
                    "usage": caps.Usage,
                    "in_len": caps.InputReportByteLength,
                    "out_len": caps.OutputReportByteLength,
                    "feat_len": caps.FeatureReportByteLength,
                    "manufacturer": mfg_buf.value.strip(),
                    "product": prod_buf.value.strip(),
                })
            finally:
                kernel32.CloseHandle(h)
    finally:
        setupapi.SetupDiDestroyDeviceInfoList(hdev)

    return devices


def open_hid_overlapped(path, write=False):
    """Opens a shared overlapped HID handle."""
    access = GENERIC_READ | (GENERIC_WRITE if write else 0)
    return kernel32.CreateFileW(
        path,
        access,
        FILE_SHARE_READ | FILE_SHARE_WRITE,
        None,
        OPEN_EXISTING,
        FILE_FLAG_OVERLAPPED,
        None,
    )


def create_event():
    return kernel32.CreateEventW(None, True, False, None)


def close_handle(handle):
    if handle and handle != INVALID_HANDLE_VALUE:
        kernel32.CloseHandle(handle)


def read_report_overlapped(handle, ev, size, timeout_ms=2000):
    """
    Reads one HID input report with timeout.
    Returns (status, data) where status is:
      'ok'      -> data is bytes
      'timeout' -> data is b''
      'error'   -> data is int (Win32 error code)
    """
    kernel32.ResetEvent(ev)
    rbuf = (ctypes.c_ubyte * size)()
    ov = OVERLAPPED()
    ov.hEvent = ev
    bytes_read = wintypes.DWORD(0)

    ok = kernel32.ReadFile(handle, rbuf, size, ctypes.byref(bytes_read), ctypes.byref(ov))
    if not ok:
        err = kernel32.GetLastError()
        if err != ERROR_IO_PENDING:
            return "error", err

        wait_res = kernel32.WaitForSingleObject(ev, timeout_ms)
        if wait_res == WAIT_TIMEOUT:
            kernel32.CancelIoEx(handle, ctypes.byref(ov))
            kernel32.WaitForSingleObject(ev, 100)
            return "timeout", b""
        if wait_res != WAIT_OBJECT_0:
            kernel32.CancelIoEx(handle, ctypes.byref(ov))
            return "error", kernel32.GetLastError()
        if not kernel32.GetOverlappedResult(handle, ctypes.byref(ov), ctypes.byref(bytes_read), False):
            return "error", kernel32.GetLastError()

    return "ok", bytes(rbuf[:bytes_read.value])


def write_report_overlapped(handle, ev, data, timeout_ms=500):
    """
    Writes one HID output report with timeout.
    Returns True on success, False otherwise.
    """
    kernel32.ResetEvent(ev)
    buf = (ctypes.c_ubyte * len(data))(*data)
    ov = OVERLAPPED()
    ov.hEvent = ev
    written = wintypes.DWORD(0)

    ok = kernel32.WriteFile(handle, buf, len(data), ctypes.byref(written), ctypes.byref(ov))
    if not ok:
        err = kernel32.GetLastError()
        if err != ERROR_IO_PENDING:
            return False
        wait_res = kernel32.WaitForSingleObject(ev, timeout_ms)
        if wait_res != WAIT_OBJECT_0:
            kernel32.CancelIoEx(handle, ctypes.byref(ov))
            kernel32.WaitForSingleObject(ev, 100)
            return False
        if not kernel32.GetOverlappedResult(handle, ctypes.byref(ov), ctypes.byref(written), False):
            return False
    return written.value > 0


def set_feature_report(handle, data):
    """Sends a HID Feature report via HidD_SetFeature."""
    buf = (ctypes.c_ubyte * len(data))(*data)
    return bool(hid.HidD_SetFeature(handle, buf, len(data)))


def get_feature_report(handle, size, report_id=0):
    """Reads a HID Feature report via HidD_GetFeature."""
    buf = (ctypes.c_ubyte * size)()
    buf[0] = report_id
    if hid.HidD_GetFeature(handle, buf, size):
        return bytes(buf)
    return b""
