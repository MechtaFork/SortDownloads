"""Значки окна: один набор, линия 1,8 на поле 24x24, цвет - из темы."""
from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_SHAPES = {
    "sort": '<path d="M4 5h16l-6 7.5V18l-4 2.5v-8z"/>',
    "history": '<path d="M4.5 12a7.5 7.5 0 1 0 2.4-5.5L4.5 8.5M4.5 4.5v4h4M12 8v4.3l3 1.8"/>',
    "rules": '<path d="M12.5 4H20v7.5l-8.6 8.6a1.4 1.4 0 0 1-2 0l-5.5-5.5a1.4 1.4 0 0 1 0-2z"/><circle cx="16.2" cy="7.8" r="1.1"/>',
    "shield": '<path d="M12 3.5l7 2.6v5.4c0 4.300-2.900 7.400-7 9-4.100-1.600-7-4.700-7-9V6.100z"/><path d="M9 12l2.200 2.200L15.200 10"/>',
    "settings": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "help": '<circle cx="12" cy="12" r="8.500"/><path d="M9.600 9.600a2.500 2.500 0 1 1 3.500 2.300c-.700.300-1.100.800-1.100 1.600v.200M12 16.600v.100"/>',
    "folder": '<path d="M3.500 6.500a1.500 1.500 0 0 1 1.500-1.500h4l2 2.500h8a1.500 1.500 0 0 1 1.500 1.500v8.500a1.500 1.500 0 0 1-1.500 1.500H5a1.500 1.500 0 0 1-1.500-1.500z"/>',
    "open": '<path d="M13.500 4.500h6v6M19.500 4.500L11 13M17.500 14v4a1.500 1.500 0 0 1-1.500 1.500H6A1.500 1.500 0 0 1 4.500 18V8A1.500 1.500 0 0 1 6 6.500h4"/>',
    "search": '<circle cx="10.800" cy="10.800" r="6.300"/><path d="M15.500 15.500l4.500 4.500"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "undo": '<path d="M8.500 5L4.500 9l4 4M4.500 9h9a5.500 5.500 0 0 1 0 11H9"/>',
    "check": '<path d="M5 12.500l4.500 4.500L19 7.500"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "trash": '<path d="M4.500 7h15M9.500 7V4.500h5V7M6.500 7l1 12.500h9l1-12.500M10.500 10.500v5.500M13.500 10.500v5.500"/>',
    "sun": '<circle cx="12" cy="12" r="3.800"/><path d="M12 3.500v2M12 18.500v2M3.500 12h2M18.500 12h2M6 6l1.400 1.400M16.600 16.600L18 18M18 6l-1.400 1.400M7.400 16.600L6 18"/>',
    "moon": '<path d="M19.500 14.200A8 8 0 0 1 9.800 4.500a8 8 0 1 0 9.700 9.700z"/>',
    "monitor": '<rect x="3.500" y="4.500" width="17" height="11.500" rx="1.500"/><path d="M12 16v3.500M8.500 19.500h7"/>',
    "pencil": '<path d="M4.500 19.500l1-4.500L16 4.500l3.500 3.500L9 18.500zM13.500 7l3.500 3.500"/>',
    "file": '<path d="M6.500 3.500h7l4.500 4.500v12.500h-11.500zM13.500 3.500V8H18"/>',
    "document": '<path d="M6.500 3.500h7l4.500 4.500v12.500h-11.500zM13.500 3.500V8H18M9.500 12h5.500M9.500 15.500h5.500"/>',
    "image": '<rect x="4" y="4.500" width="16" height="15" rx="1.500"/><circle cx="9" cy="9.500" r="1.500"/><path d="M4.500 17l5-4.500 3.500 3 2.500-2 4 3.500"/>',
    "video": '<rect x="3.500" y="5.500" width="17" height="13" rx="1.500"/><path d="M10 9.300v5.400l4.700-2.700z"/>',
    "audio": '<path d="M9 17.500V6l10-2v11.500"/><circle cx="6.700" cy="17.500" r="2.300"/><circle cx="16.700" cy="15.500" r="2.300"/>',
    "archive": '<rect x="4" y="4.500" width="16" height="4.500" rx="1"/><path d="M5.500 9v9.500a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1V9M10 12.500h4"/>',
    "app": '<rect x="4" y="5" width="16" height="14" rx="1.500"/><path d="M4 9h16M7 7h.100M9.500 7h.100"/>',
    "cube": '<path d="M12 3.500l7.500 4.200v8.600L12 20.500l-7.500-4.200V7.700zM4.500 7.700l7.500 4.300 7.500-4.300M12 12v8.500"/>',
    "code": '<path d="M8.500 7.500L4 12l4.500 4.500M15.500 7.500L20 12l-4.500 4.500"/>',
}
KINDS = {"Documents": "document", "Images": "image", "Videos": "video", "Audio": "audio", "Archives": "archive",
         "Installers": "app", "3D": "cube", "Code": "code"}


@lru_cache(maxsize=256)
def pixmap(name: str, color: str, size: int, ratio: int = 2) -> QPixmap:
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{_SHAPES[name]}</svg>')
    image = QPixmap(size * ratio, size * ratio)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, size * ratio, size * ratio))
    painter.end()
    image.setDevicePixelRatio(ratio)
    return image


def icon(name: str, color: str, size: int = 18, off: str = "") -> QIcon:
    """Значок цвета `color`, у выключенной кнопки - `off`."""
    result = QIcon(pixmap(name, color, size))
    # Без своей картинки Qt подкрашивает значок выбранной строки синим.
    result.addPixmap(pixmap(name, color, size), QIcon.Mode.Selected)
    if off:
        result.addPixmap(pixmap(name, off, size), QIcon.Mode.Disabled)
    return result
