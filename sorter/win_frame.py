"""Заголовок окна Windows в цветах программы. На других системах и старой Windows - ничего."""
from __future__ import annotations

import ctypes

_DARK_MODE, _CAPTION, _TEXT = 20, 35, 36


def _colorref(color: str) -> int:
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return r | g << 8 | b << 16


def paint(hwnd: int, dark: bool, background: str, text: str) -> None:
    try:
        dwm = ctypes.windll.dwmapi
        for attribute, value in ((_DARK_MODE, int(dark)), (_CAPTION, _colorref(background)),
                                 (_TEXT, _colorref(text))):
            data = ctypes.c_int(value)
            dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), attribute, ctypes.byref(data), 4)
    except (AttributeError, OSError):
        pass
