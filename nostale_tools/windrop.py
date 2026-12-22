"""Files dropped on the window (Windows only, no extra package): the window takes part in the drag and drop of the Explorer
through shell32.  Written from scratch for this project.
"""
from __future__ import annotations

import sys

WM_DROPFILES, GWLP_WNDPROC = 0x0233, -4


class DropTarget:
    """Calls fn(paths) in the window's own thread. Does nothing on other systems; `ok` says whether it works."""

    def __init__(self, tk_window, fn) -> None:
        self.ok = False
        if sys.platform != "win32":
            return
        import ctypes
        from ctypes import wintypes
        user, shell = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("shell32")
        result = ctypes.c_ssize_t
        proc_type = ctypes.WINFUNCTYPE(result, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        user.GetAncestor.argtypes, user.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
        user.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user.CallWindowProcW.restype = result
        set_proc = getattr(user, "SetWindowLongPtrW", user.SetWindowLongW)
        set_proc.argtypes, set_proc.restype = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p], ctypes.c_void_p
        shell.DragQueryFileW.argtypes = [ctypes.c_void_p, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
        shell.DragFinish.argtypes = [ctypes.c_void_p]
        shell.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
        tk_window.update_idletasks()
        self.hwnd = user.GetAncestor(tk_window.winfo_id(), 2) or tk_window.winfo_id()

        def proc(hwnd, msg, wparam, lparam):
            if msg == WM_DROPFILES:
                try:
                    paths = []
                    for i in range(shell.DragQueryFileW(wparam, 0xFFFFFFFF, None, 0)):
                        n = shell.DragQueryFileW(wparam, i, None, 0)
                        buf = ctypes.create_unicode_buffer(n + 1)
                        shell.DragQueryFileW(wparam, i, buf, n + 1)
                        paths.append(buf.value)
                    shell.DragFinish(wparam)
                    self.waiting.append(paths)
                except Exception:  # noqa: BLE001  - an error must never leave a window procedure
                    pass
                return 0
            return user.CallWindowProcW(self.old, hwnd, msg, wparam, lparam)

        self.waiting: list[list[str]] = []
        self.proc = proc_type(proc)                       # kept alive with this object, the window calls it
        self.old = set_proc(self.hwnd, GWLP_WNDPROC, ctypes.cast(self.proc, ctypes.c_void_p))
        shell.DragAcceptFiles(self.hwnd, True)
        self.ok, self.window, self.fn, self._set = bool(self.old), tk_window, fn, set_proc
        self._look()

    def _look(self) -> None:
        """tkinter is not called from inside the window procedure: what was dropped is picked up a moment later."""
        while self.waiting:
            self.fn(self.waiting.pop(0))
        self.timer = self.window.after(200, self._look)

    def stop(self) -> None:
        if self.ok:
            self.ok = False
            self.window.after_cancel(self.timer)
            self._set(self.hwnd, GWLP_WNDPROC, self.old)


def pretend(target: DropTarget, paths: list[str]) -> None:
    """What the Explorer sends when files are dropped (for the tests)."""
    import ctypes
    from ctypes import wintypes
    kernel, user = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")
    kernel.GlobalAlloc.argtypes, kernel.GlobalAlloc.restype = [wintypes.UINT, ctypes.c_size_t], ctypes.c_void_p
    kernel.GlobalLock.argtypes, kernel.GlobalLock.restype = [ctypes.c_void_p], ctypes.c_void_p
    kernel.GlobalUnlock.argtypes = [ctypes.c_void_p]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    body = b"\x14\0\0\0" + b"\0" * 12 + b"\1\0\0\0" + ("\0".join(paths) + "\0\0").encode("utf-16-le")
    h = kernel.GlobalAlloc(0x42, len(body))
    ctypes.memmove(kernel.GlobalLock(h), body, len(body))
    kernel.GlobalUnlock(h)
    user.PostMessageW(target.hwnd, WM_DROPFILES, h, 0)
