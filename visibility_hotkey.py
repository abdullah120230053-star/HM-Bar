import ctypes
from ctypes import wintypes
from PyQt6.QtCore import QAbstractNativeEventFilter


class VisibilityHotkey(QAbstractNativeEventFilter):
    """Window-bound global Ctrl+H hotkey plus instant Windows power-broadcast listener."""

    ID = 0x4921
    WM_HOTKEY = 0x0312
    WM_POWERBROADCAST = 0x0218
    PBT_APMPOWERSTATUSCHANGE = 0x000A
    MOD_CONTROL = 0x0002
    MOD_NOREPEAT = 0x4000

    def __init__(self, app, window_handle, callback, power_callback=None):
        super().__init__()
        self.app = app
        self.callback = callback
        self.power_callback = power_callback
        self.window_handle = window_handle
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.user32.RegisterHotKey.argtypes = [
            wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT
        ]
        self.user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        self.registered = bool(self.user32.RegisterHotKey(
            self.window_handle, self.ID, self.MOD_CONTROL | self.MOD_NOREPEAT, ord("H")
        ))
        self.app.installNativeEventFilter(self)

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == self.WM_HOTKEY and msg.wParam == self.ID:
                self.callback()
                return True, 0
            if msg.message == self.WM_POWERBROADCAST and msg.wParam == self.PBT_APMPOWERSTATUSCHANGE:
                if self.power_callback:
                    self.power_callback()
        return False, 0

    def close(self):
        self.app.removeNativeEventFilter(self)
        if self.registered:
            self.user32.UnregisterHotKey(self.window_handle, self.ID)
            self.registered = False
