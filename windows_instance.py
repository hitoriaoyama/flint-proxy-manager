"""Let a Windows launcher request the existing app window instead of creating one."""

import ctypes
from ctypes import wintypes
import hashlib
import os
from pathlib import Path


class WindowsInstance:
    def __init__(self):
        kernel = self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        for name, result, arguments in (
            ("CreateEventW", wintypes.HANDLE, (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)),
            ("SetEvent", wintypes.BOOL, (wintypes.HANDLE,)),
            ("WaitForSingleObject", wintypes.DWORD, (wintypes.HANDLE, wintypes.DWORD)),
            ("CloseHandle", wintypes.BOOL, (wintypes.HANDLE,)),
        ):
            function = getattr(kernel, name)
            function.argtypes, function.restype = arguments, result
        profile = os.path.normcase(str(Path.home().resolve()))
        user_key = hashlib.sha256(profile.encode("utf-8")).hexdigest()[:20]
        ctypes.set_last_error(0)
        self.handle = kernel.CreateEventW(None, False, False, "Local\\FlintProxyManager.Restore." + user_key)
        error = ctypes.get_last_error()
        if not self.handle:
            raise ctypes.WinError(error)
        self.primary = error != 183

    def request_restore(self):
        if not self.kernel.SetEvent(self.handle):
            raise ctypes.WinError(ctypes.get_last_error())

    def restore_requested(self):
        return self.kernel.WaitForSingleObject(self.handle, 0) == 0

    def close(self):
        self.kernel.CloseHandle(self.handle)
