"""A picture of one window of this program (Windows only, plain GDI). Written from scratch for this project."""
from __future__ import annotations

import sys


def window(hwnd: int) -> tuple[int, int, bytes] | None:
    """(width, height, RGBA) of the window that holds hwnd. Only that window - nothing that lies over it or beside it."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes as w
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    for f, res, args in ((u.GetAncestor, w.HWND, (w.HWND, w.UINT)), (u.GetWindowRect, w.BOOL, (w.HWND, ctypes.POINTER(w.RECT))),
                         (u.GetDC, w.HDC, (w.HWND,)), (u.ReleaseDC, ctypes.c_int, (w.HWND, w.HDC)),
                         (u.PrintWindow, w.BOOL, (w.HWND, w.HDC, w.UINT)), (g.CreateCompatibleDC, w.HDC, (w.HDC,)),
                         (g.CreateCompatibleBitmap, w.HBITMAP, (w.HDC, ctypes.c_int, ctypes.c_int)),
                         (g.SelectObject, w.HGDIOBJ, (w.HDC, w.HGDIOBJ)), (g.DeleteObject, w.BOOL, (w.HGDIOBJ,)),
                         (g.DeleteDC, w.BOOL, (w.HDC,)),
                         (g.GetDIBits, ctypes.c_int, (w.HDC, w.HBITMAP, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT))):
        f.restype, f.argtypes = res, args
    top = u.GetAncestor(hwnd, 2) or hwnd                         # 2: the window with the title bar
    r = w.RECT()
    if not u.GetWindowRect(top, ctypes.byref(r)):
        return None
    wide, high = r.right - r.left, r.bottom - r.top
    if not (0 < wide <= 16384 and 0 < high <= 16384):
        return None
    screen = u.GetDC(None)
    dc = g.CreateCompatibleDC(screen)
    pic = g.CreateCompatibleBitmap(screen, wide, high)
    old = g.SelectObject(dc, pic)
    try:
        ok = u.PrintWindow(top, dc, 2)                           # 2: also what the graphics card draws
        g.SelectObject(dc, old)
        head = (ctypes.c_uint32 * 10)(40, wide, 2 ** 32 - high, 1 | 32 << 16, 0, 0, 0, 0, 0, 0)
        raw = ctypes.create_string_buffer(wide * high * 4)
        if not ok or g.GetDIBits(dc, pic, 0, high, raw, head, 0) != high:
            return None
    finally:
        g.DeleteObject(pic)
        g.DeleteDC(dc)
        u.ReleaseDC(None, screen)
    px = bytearray(raw.raw)
    px[0::4], px[2::4] = px[2::4], px[0::4]
    px[3::4] = b"\xff" * (wide * high)
    return wide, high, bytes(px)
