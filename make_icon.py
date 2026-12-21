"""Значок программы: icon.png и icon.ico из icon.svg (стиль значков MechtaFork 2026)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from io import BytesIO  # noqa: E402

from PIL import Image  # noqa: E402
from PySide6.QtCore import QBuffer, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def render(size: int) -> Image.Image:
    """Рисуем вчетверо крупнее и уменьшаем: на 16 точках так чище, чем рисовать сразу мелко."""
    image = QImage(size * 4, size * 4, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer("icon.svg").render(painter)
    painter.end()
    buffer = QBuffer()
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return Image.open(BytesIO(bytes(buffer.data()))).resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    app = QGuiApplication([])
    frames = [render(size) for size in SIZES]
    frames[-1].save("icon.png")
    frames[-1].save("icon.ico", sizes=[(s, s) for s in SIZES], append_images=frames[:-1])
    print("icon.png, icon.ico:", ", ".join(map(str, SIZES)))
