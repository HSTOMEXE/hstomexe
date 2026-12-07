"""The tray icon (Windows): click it to open Game Hub, right-click for a menu.
Also registers Ctrl+Alt+G to open Game Hub from anywhere.

Plain Win32 through ctypes, so nothing extra needs installing. Everything runs on
one thread with its own message loop; other threads talk to it with PostMessage.
"""
from __future__ import annotations

import threading
import time

from .common import IS_WIN, log

WM_NULL, WM_DESTROY, WM_CLOSE, WM_CONTEXTMENU, WM_HOTKEY = 0x0000, 0x0002, 0x0010, 0x007B, 0x0312
WM_LBUTTONUP, WM_RBUTTONUP = 0x0202, 0x0205
WM_APP = 0x8000
WM_TRAY, WM_SET_HOTKEY, WM_BALLOON = WM_APP + 1, WM_APP + 2, WM_APP + 3
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
NIIF_INFO = 0x1
MF_STRING, MF_GRAYED, MF_CHECKED, MF_SEPARATOR = 0x0, 0x1, 0x8, 0x800
TPM_RIGHTBUTTON, TPM_NONOTIFY, TPM_RETURNCMD = 0x2, 0x80, 0x100
MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x1, 0x2, 0x4000
IMAGE_ICON, LR_LOADFROMFILE = 1, 0x10
SM_CXSMICON, SM_CYSMICON = 49, 50
ERROR_CLASS_ALREADY_EXISTS = 1410
HOTKEY_ID = 1
HOTKEY_TEXT = "Ctrl+Alt+G"
CMD_OPEN, CMD_AUTOSTART, CMD_QUIT, CMD_GAME = 1, 2, 3, 100
CLASS_NAME = "GameHubTrayWindow"

_API = None


def _api():
    global _API
    if _API is not None:
        return _API
    import ctypes
    from ctypes import wintypes as w

    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", w.HINSTANCE), ("hIcon", w.HICON),
                    ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH), ("lpszMenuName", w.LPCWSTR),
                    ("lpszClassName", w.LPCWSTR)]

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", w.DWORD), ("Data2", w.WORD), ("Data3", w.WORD), ("Data4", ctypes.c_ubyte * 8)]

    class NOTIFYICONDATAW(ctypes.Structure):
        _fields_ = [("cbSize", w.DWORD), ("hWnd", w.HWND), ("uID", w.UINT), ("uFlags", w.UINT),
                    ("uCallbackMessage", w.UINT), ("hIcon", w.HICON), ("szTip", w.WCHAR * 128),
                    ("dwState", w.DWORD), ("dwStateMask", w.DWORD), ("szInfo", w.WCHAR * 256),
                    ("uVersion", w.UINT), ("szInfoTitle", w.WCHAR * 64), ("dwInfoFlags", w.DWORD),
                    ("guidItem", GUID), ("hBalloonIcon", w.HICON)]

    u = ctypes.WinDLL("user32", use_last_error=True)
    s = ctypes.WinDLL("shell32", use_last_error=True)
    k = ctypes.WinDLL("kernel32", use_last_error=True)

    def sig(fn, restype, *argtypes):
        fn.restype = restype
        fn.argtypes = list(argtypes)

    sig(u.DefWindowProcW, LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    sig(u.RegisterClassW, w.ATOM, ctypes.POINTER(WNDCLASSW))
    sig(u.CreateWindowExW, w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
    sig(u.DestroyWindow, w.BOOL, w.HWND)
    sig(u.GetMessageW, ctypes.c_int, ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT)
    sig(u.TranslateMessage, w.BOOL, ctypes.POINTER(w.MSG))
    sig(u.DispatchMessageW, LRESULT, ctypes.POINTER(w.MSG))
    sig(u.PostMessageW, w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    sig(u.PostQuitMessage, None, ctypes.c_int)
    sig(u.RegisterWindowMessageW, w.UINT, w.LPCWSTR)
    sig(u.RegisterHotKey, w.BOOL, w.HWND, ctypes.c_int, w.UINT, w.UINT)
    sig(u.UnregisterHotKey, w.BOOL, w.HWND, ctypes.c_int)
    sig(u.CreatePopupMenu, w.HMENU)
    sig(u.AppendMenuW, w.BOOL, w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR)
    sig(u.TrackPopupMenu, ctypes.c_int, w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND,
        w.LPVOID)
    sig(u.DestroyMenu, w.BOOL, w.HMENU)
    sig(u.GetCursorPos, w.BOOL, ctypes.POINTER(w.POINT))
    sig(u.SetForegroundWindow, w.BOOL, w.HWND)
    sig(u.LoadImageW, w.HANDLE, w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT)
    sig(u.LoadIconW, w.HICON, w.HINSTANCE, w.LPVOID)
    sig(u.GetSystemMetrics, ctypes.c_int, ctypes.c_int)
    sig(u.DestroyIcon, w.BOOL, w.HICON)
    sig(s.Shell_NotifyIconW, w.BOOL, w.DWORD, ctypes.POINTER(NOTIFYICONDATAW))
    sig(k.GetModuleHandleW, w.HMODULE, w.LPCWSTR)

    class Api:
        pass
    a = Api()
    a.ctypes, a.w, a.u, a.s, a.k = ctypes, w, u, s, k
    a.WNDPROC, a.WNDCLASSW, a.NOTIFYICONDATAW = WNDPROC, WNDCLASSW, NOTIFYICONDATAW
    _API = a
    return a


class Tray:
    def __init__(self, tooltip: str, icon_path, on_open, on_quit, on_play=None, recent=lambda: [],
                 hotkey: bool = True, autostart_get=lambda: False, autostart_set=lambda on: None):
        self.tooltip = tooltip
        self.icon_path = str(icon_path) if icon_path else ""
        self.on_open, self.on_quit, self.on_play = on_open, on_quit, on_play
        self.recent = recent
        self.want_hotkey = hotkey
        self.autostart_get, self.autostart_set = autostart_get, autostart_set
        self.ready = threading.Event()
        self.ok = False             # the icon is in the tray
        self.hotkey_ok = False      # Ctrl+Alt+G is ours (another app may have taken it)
        self.error = ""
        self.hwnd = None
        self.hicon = None
        self._proc = None
        self._balloon = None
        self._own_icon = False
        self._last_open = 0.0
        self._taskbar_created = None

    # ---- public, any thread ----
    def start(self, timeout: float = 5.0) -> bool:
        if not IS_WIN:
            self.error = "The tray icon is only available on Windows."
            return False
        threading.Thread(target=self._run, name="tray", daemon=True).start()
        self.ready.wait(timeout)
        return self.ok

    def stop(self):
        if self.hwnd:
            _api().u.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)

    def set_hotkey(self, on: bool):
        self.want_hotkey = bool(on)
        if self.hwnd:
            _api().u.PostMessageW(self.hwnd, WM_SET_HOTKEY, 1 if on else 0, 0)

    def notify(self, title: str, text: str):
        self._balloon = (title, text)
        if self.hwnd:
            _api().u.PostMessageW(self.hwnd, WM_BALLOON, 0, 0)

    # ---- the tray thread ----
    def _run(self):
        try:
            self._setup()
        except Exception as e:
            log.exception("The tray icon couldn't start")
            self.error = f"{type(e).__name__}: {e}"
            self.ready.set()
            return
        self.ready.set()
        a = _api()
        msg = a.w.MSG()
        while a.u.GetMessageW(a.ctypes.byref(msg), None, 0, 0) > 0:
            a.u.TranslateMessage(a.ctypes.byref(msg))
            a.u.DispatchMessageW(a.ctypes.byref(msg))
        self.hwnd = None

    def _setup(self):
        a = _api()
        hinst = a.k.GetModuleHandleW(None)
        self._proc = a.WNDPROC(self._wndproc)    # must stay referenced while the window exists
        wc = a.WNDCLASSW()
        wc.lpfnWndProc = self._proc
        wc.hInstance = hinst
        wc.lpszClassName = CLASS_NAME
        if not a.u.RegisterClassW(a.ctypes.byref(wc)):
            err = a.ctypes.get_last_error()
            if err != ERROR_CLASS_ALREADY_EXISTS:
                raise OSError(err, "RegisterClassW failed")
        self.hwnd = a.u.CreateWindowExW(0, CLASS_NAME, "Game Hub tray", 0, 0, 0, 0, 0, None, None, hinst, None)
        if not self.hwnd:
            raise OSError(a.ctypes.get_last_error(), "CreateWindowExW failed")
        self._taskbar_created = a.u.RegisterWindowMessageW("TaskbarCreated")
        self.hicon = None
        if self.icon_path:
            self.hicon = a.u.LoadImageW(None, self.icon_path, IMAGE_ICON, a.u.GetSystemMetrics(SM_CXSMICON),
                                        a.u.GetSystemMetrics(SM_CYSMICON), LR_LOADFROMFILE)
        self._own_icon = bool(self.hicon)        # a shared system icon must not be destroyed
        if not self.hicon:
            self.hicon = a.u.LoadIconW(None, a.ctypes.c_void_p(32512))   # IDI_APPLICATION
        self.ok = self._icon(NIM_ADD)
        if not self.ok:
            self.error = "Windows didn't accept the tray icon (is the taskbar running?)"
        if self.want_hotkey:
            self._hotkey(True)

    def _nid(self, flags):
        a = _api()
        nid = a.NOTIFYICONDATAW()
        nid.cbSize = a.ctypes.sizeof(a.NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = flags
        return nid

    def _icon(self, action) -> bool:
        a = _api()
        nid = self._nid(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        nid.uCallbackMessage = WM_TRAY
        nid.hIcon = self.hicon
        nid.szTip = self.tooltip[:127]
        return bool(a.s.Shell_NotifyIconW(action, a.ctypes.byref(nid)))

    def _hotkey(self, on: bool):
        a = _api()
        a.u.UnregisterHotKey(self.hwnd, HOTKEY_ID)
        self.hotkey_ok = False
        if on:
            self.hotkey_ok = bool(a.u.RegisterHotKey(self.hwnd, HOTKEY_ID, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT,
                                                     ord("G")))
            if not self.hotkey_ok:
                log.warning("%s is already used by another program", HOTKEY_TEXT)

    def _show_balloon(self):
        if not self._balloon or not self.ok:
            return
        a = _api()
        title, text = self._balloon
        self._balloon = None
        nid = self._nid(NIF_INFO)
        nid.szInfoTitle = title[:63]
        nid.szInfo = text[:255]
        nid.dwInfoFlags = NIIF_INFO
        a.s.Shell_NotifyIconW(NIM_MODIFY, a.ctypes.byref(nid))

    def _spawn(self, fn, *args):
        if fn:
            threading.Thread(target=fn, args=args, daemon=True).start()

    def _open(self):
        now = time.monotonic()
        if now - self._last_open > 1.5:     # a double-click shouldn't open two windows
            self._last_open = now
            self._spawn(self.on_open)

    def _menu(self):
        a = _api()
        menu = a.u.CreatePopupMenu()
        try:
            label = f"Open Game Hub\t{HOTKEY_TEXT}" if self.hotkey_ok else "Open Game Hub"
            a.u.AppendMenuW(menu, MF_STRING, CMD_OPEN, label)
            try:
                recent = list(self.recent())[:5]
            except Exception:
                log.exception("Couldn't list recent games for the tray menu")
                recent = []
            if recent and self.on_play:
                a.u.AppendMenuW(menu, MF_SEPARATOR, 0, None)
                for i, (_gid, name) in enumerate(recent):
                    a.u.AppendMenuW(menu, MF_STRING, CMD_GAME + i, "Play " + name.replace("&", "&&"))
            a.u.AppendMenuW(menu, MF_SEPARATOR, 0, None)
            try:
                checked = MF_CHECKED if self.autostart_get() else 0
            except Exception:
                checked = 0
            a.u.AppendMenuW(menu, MF_STRING | checked, CMD_AUTOSTART, "Start with Windows")
            a.u.AppendMenuW(menu, MF_STRING, CMD_QUIT, "Quit Game Hub")
            pt = a.w.POINT()
            a.u.GetCursorPos(a.ctypes.byref(pt))
            a.u.SetForegroundWindow(self.hwnd)    # so the menu closes when you click elsewhere
            cmd = a.u.TrackPopupMenu(menu, TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY, pt.x, pt.y, 0,
                                     self.hwnd, None)
            a.u.PostMessageW(self.hwnd, WM_NULL, 0, 0)
        finally:
            a.u.DestroyMenu(menu)
        if cmd == CMD_OPEN:
            self._open()
        elif cmd == CMD_QUIT:
            self._spawn(self.on_quit)
        elif cmd == CMD_AUTOSTART:
            def toggle():
                try:
                    self.autostart_set(not self.autostart_get())
                except Exception:
                    log.exception("Couldn't change start-with-Windows")
            self._spawn(toggle)
        elif cmd >= CMD_GAME and recent and cmd - CMD_GAME < len(recent):
            self._spawn(self.on_play, recent[cmd - CMD_GAME][0])

    def _wndproc(self, hwnd, msg, wparam, lparam):
        a = _api()
        try:
            if msg == WM_TRAY:
                event = lparam & 0xFFFF
                if event == WM_LBUTTONUP:
                    self._open()
                elif event in (WM_RBUTTONUP, WM_CONTEXTMENU):
                    self._menu()
                return 0
            if msg == WM_HOTKEY and wparam == HOTKEY_ID:
                self._open()
                return 0
            if msg == WM_SET_HOTKEY:
                self._hotkey(bool(wparam))
                return 0
            if msg == WM_BALLOON:
                self._show_balloon()
                return 0
            if self._taskbar_created and msg == self._taskbar_created:   # Explorer restarted
                self.ok = self._icon(NIM_ADD)
                return 0
            if msg == WM_CLOSE:
                a.u.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                self._icon(NIM_DELETE)
                a.u.UnregisterHotKey(hwnd, HOTKEY_ID)
                if self.hicon and self._own_icon:
                    a.u.DestroyIcon(self.hicon)
                self.hicon = None
                self.ok = False
                a.u.PostQuitMessage(0)
                return 0
        except Exception:
            log.exception("Tray message %s failed", hex(msg))
        return a.u.DefWindowProcW(hwnd, msg, wparam, lparam)
