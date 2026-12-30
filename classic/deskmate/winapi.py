"""Akses Windows: monitor, taskbar, jendela lain, kursor, idle, autostart, mutex."""
import ctypes
import sys
from ctypes import wintypes

from . import APP_NAME
from .paths import FROZEN, LAUNCHER

# instance DLL sendiri, supaya argtypes di sini tidak bentrok dengan pystray
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
try:
    dwmapi = ctypes.WinDLL("dwmapi")
except OSError:                      # pragma: no cover - Windows lama
    dwmapi = None

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


class RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]

    def tup(self):
        return (self.l, self.t, self.r, self.b)


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


user32.GetForegroundWindow.restype = wintypes.HWND
user32.MonitorFromWindow.restype = wintypes.HANDLE
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
MONITORENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC,
                                     ctypes.POINTER(RECT), wintypes.LPARAM)
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def set_dpi_aware():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def _monitor_info(hmon):
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    user32.GetMonitorInfoW(hmon, ctypes.byref(mi))
    return mi.rcMonitor.tup(), mi.rcWork.tup()


def monitors():
    """[(rect monitor, rect area kerja)] dengan area kerja = layar tanpa taskbar (posisi apa pun)."""
    found = []

    def cb(hmon, hdc, rect, data):
        found.append(_monitor_info(hmon))
        return True

    user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(cb), 0)
    if not found:                                     # cadangan: area kerja utama
        r = RECT()
        user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)
        found = [((r.l, r.t, r.r, r.b), r.tup())]
    found.sort(key=lambda m: (m[0][0], m[0][1]))
    return found


def cursor_pos():
    p = wintypes.POINT()
    if user32.GetCursorPos(ctypes.byref(p)):
        return (p.x, p.y)
    return None


def idle_seconds():
    """Detik sejak input keyboard/mouse terakhir."""
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    return ((kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000.0


def _class_name(hwnd):
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    return buf.value


def _pid(hwnd):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def _frame_rect(hwnd):
    """Batas jendela yang terlihat (tanpa bayangan transparan Windows 10/11)."""
    r = RECT()
    if dwmapi is not None:
        if dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 9, ctypes.byref(r), ctypes.sizeof(r)) == 0:
            return r.tup()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.tup()


def _cloaked(hwnd):
    if dwmapi is None:
        return False
    val = wintypes.DWORD()
    if dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 14, ctypes.byref(val), ctypes.sizeof(val)) == 0:
        return val.value != 0
    return False


def covers(rect, mon):
    """True kalau rect menutupi seluruh monitor (fullscreen)."""
    return rect[0] <= mon[0] and rect[1] <= mon[1] and rect[2] >= mon[2] and rect[3] >= mon[3]


def foreground_fullscreen(own_pid):
    hwnd = user32.GetForegroundWindow()
    if not hwnd or _pid(hwnd) == own_pid or _class_name(hwnd) in SHELL_CLASSES:
        return False
    r = RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return False
    mon, _ = _monitor_info(user32.MonitorFromWindow(hwnd, 2))
    return covers(r.tup(), mon)


def top_windows(own_pid):
    """Jendela aplikasi yang terlihat, urut dari yang paling depan: [(hwnd, (l, t, r, b))]."""
    result = []

    def cb(hwnd, data):
        try:
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return True
            if user32.GetWindowLongW(hwnd, -20) & 0x80:              # WS_EX_TOOLWINDOW
                return True
            if user32.GetWindowTextLengthW(hwnd) == 0 or _pid(hwnd) == own_pid:
                return True
            if _class_name(hwnd) in SHELL_CLASSES or _cloaked(hwnd):
                return True
            result.append((hwnd, _frame_rect(hwnd)))
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return result


# ---------- jalan otomatis & satu instance ----------
def startup_command():
    if FROZEN:
        return f'"{sys.executable}"'
    from pathlib import Path
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pythonw}" "{LAUNCHER}"'


def is_autostart(name=APP_NAME):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, name)
            return True
    except OSError:
        return False


def set_autostart(enabled, name=APP_NAME):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(key, name)
            except OSError:
                pass


_mutex = None


def already_running():
    """Cegah aplikasi terbuka dua kali (nama mutex juga dipakai installer)."""
    global _mutex
    import os
    suffix = os.environ.get("DESKMATE_INSTANCE", "")      # khusus developer: jalankan versi uji berdampingan
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    _mutex = kernel32.CreateMutexW(None, False, f"{APP_NAME}_SingleInstance{suffix}")
    return ctypes.get_last_error() == 183                 # ERROR_ALREADY_EXISTS
