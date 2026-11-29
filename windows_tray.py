"""Windows notification icon, driven by Tk's existing message loop."""
import ctypes as c
from ctypes import wintypes as w
from collections import deque

from localization import tr


class IconData(c.Structure):
    # NOTIFYICONDATAW version 1, sufficient for messages, an icon and tooltip.
    _fields_ = [("size", w.DWORD), ("window", w.HWND), ("id", w.UINT),
                ("flags", w.UINT), ("message", w.UINT), ("icon", w.HICON),
                ("tip", w.WCHAR * 64)]


class WindowsTray:
    message = 0x8001

    def __init__(self, root, title, restore, quit_app):
        self.root = root
        self.restore = restore
        self.quit_app = quit_app
        self.user = c.WinDLL("user32", use_last_error=True)
        self.shell = c.WinDLL("shell32", use_last_error=True)
        self.callback_type = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        user = self.user
        def bind(lib, name, result, *args):
            fn = getattr(lib, name)
            fn.restype, fn.argtypes = result, args
            return fn

        setter = "SetWindowLongPtrW" if c.sizeof(c.c_void_p) == 8 else "SetWindowLongW"
        self.set_proc = bind(user, setter, c.c_void_p, w.HWND, c.c_int, c.c_void_p)
        bind(user, "CallWindowProcW", c.c_ssize_t, c.c_void_p, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        bind(user, "CreatePopupMenu", w.HMENU)
        bind(user, "AppendMenuW", w.BOOL, w.HMENU, w.UINT, c.c_size_t, w.LPCWSTR)
        bind(user, "DestroyMenu", w.BOOL, w.HMENU)
        bind(user, "TrackPopupMenu", w.UINT, w.HMENU, w.UINT, c.c_int, c.c_int, c.c_int, w.HWND, c.c_void_p)
        bind(user, "GetCursorPos", w.BOOL, c.POINTER(w.POINT))
        bind(user, "SetForegroundWindow", w.BOOL, w.HWND)
        bind(user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        bind(user, "LoadIconW", w.HICON, w.HINSTANCE, c.c_void_p)
        bind(user, "RegisterWindowMessageW", w.UINT, w.LPCWSTR)
        self.notify = bind(self.shell, "Shell_NotifyIconW", w.BOOL, w.DWORD, c.POINTER(IconData))
        # A separate hidden top-level keeps its HWND when the main window is hidden.
        create = bind(user, "CreateWindowExW", w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR,
                      w.DWORD, c.c_int, c.c_int, c.c_int, c.c_int, w.HWND, w.HMENU,
                      w.HINSTANCE, c.c_void_p)
        bind(user, "DestroyWindow", w.BOOL, w.HWND)
        self.hwnd = create(0x80, "STATIC", title, 0x80000000, 0, 0, 0, 0, None, None, None, None)
        if not self.hwnd:
            raise c.WinError(c.get_last_error())
        self.actions = deque()
        self.timer = None
        self.taskbar_created = user.RegisterWindowMessageW("TaskbarCreated")
        self.callback = self.callback_type(self._dispatch)
        self.previous = self.set_proc(self.hwnd, -4, self.callback)
        if not self.previous:
            user.DestroyWindow(self.hwnd)
            raise c.WinError(c.get_last_error())
        self.data = IconData(IconData.tip.offset + 128, self.hwnd, 1, 7,
                             self.message, user.LoadIconW(None, 32512), title[:63])
        if not self.notify(0, c.byref(self.data)):
            self.close()
            raise OSError(tr("Windows не удалось добавить значок в область уведомлений."))
        self.timer = root.after(150, self._poll)

    def _poll(self):
        self.timer = self.root.after(150, self._poll)
        if self.actions:
            self.actions.popleft()()

    def _dispatch(self, hwnd, msg, wp, lp):
        if msg == self.message:
            if lp == 0x0202:  # WM_LBUTTONUP
                self.actions.append(self.restore)
            elif lp == 0x0205:  # WM_RBUTTONUP
                self._menu()
            return 0
        if msg == self.taskbar_created and hasattr(self, "data"):
            if not self.notify(0, c.byref(self.data)):
                self.actions.append(self.restore)
        return self.user.CallWindowProcW(self.previous, hwnd, msg, wp, lp)

    def _menu(self):
        user = self.user
        menu = user.CreatePopupMenu()
        try:
            user.AppendMenuW(menu, 0, 1, tr("Открыть Flint Proxy Manager"))
            user.AppendMenuW(menu, 0, 2, tr("Выход"))
            point = w.POINT()
            user.GetCursorPos(c.byref(point))
            user.SetForegroundWindow(self.hwnd)
            choice = user.TrackPopupMenu(menu, 0x102, point.x, point.y, 0, self.hwnd, None)
            user.PostMessageW(self.hwnd, 0, 0, 0)
            if choice in (1, 2):
                self.actions.append(self.restore if choice == 1 else self.quit_app)
        finally:
            user.DestroyMenu(menu)

    def close(self):
        if self.timer:
            self.root.after_cancel(self.timer)
        self.notify(2, c.byref(self.data))
        self.set_proc(self.hwnd, -4, self.previous)
        self.user.DestroyWindow(self.hwnd)
