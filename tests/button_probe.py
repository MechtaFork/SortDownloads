"""Кнопки по пикселям: влезает ли надпись в каждом состоянии. Запускает test_buttons.py своим процессом на каждый
масштаб экрана (масштаб Qt берёт только при старте): python -m tests.button_probe <папка>.

Ширину по sizeHint сверять нельзя: Qt считает её по обычному начертанию, а стиль может сделать надпись выбранной
кнопки полужирной. Здесь кнопка рисуется дважды - в своём размере и с запасом - и сравнивается то, что видно.
"""
import json
import sys
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap, QTransform
from PySide6.QtWidgets import (
    QAbstractButton, QApplication, QCheckBox, QInputDialog, QPushButton, QStyle, QStyleOptionButton,
)

S = QStyle.StateFlag
BASE = S.State_Active | S.State_Enabled
STATES = {
    "обычная": BASE, "наведена": BASE | S.State_MouseOver, "нажата": BASE | S.State_Sunken | S.State_MouseOver,
    "в фокусе": BASE | S.State_HasFocus | S.State_KeyboardFocusChange, "недоступна": S.State_Active,
}
AIR = 5         # не меньше стольких точек от надписи до края кнопки
SPARE = 160


def draw(button, state, width: int, text: str, icon) -> list[bytes]:
    """Столбцы картинки кнопки: каждый - байты своих точек."""
    option = QStyleOptionButton()
    button.initStyleOption(option)
    option.state = state
    option.rect = QRect(0, 0, width, button.height())
    option.text = text
    option.icon = icon
    ratio = button.devicePixelRatioF()
    shot = QPixmap(round(width * ratio), round(button.height() * ratio))
    shot.setDevicePixelRatio(ratio)
    shot.fill(Qt.GlobalColor.black)
    painter = QPainter(shot)
    kind = QStyle.ControlElement.CE_CheckBox if isinstance(button, QCheckBox) else QStyle.ControlElement.CE_PushButton
    button.style().drawControl(kind, option, painter, button)
    painter.end()
    turned = shot.toImage().convertToFormat(QImage.Format.Format_RGB32).transformed(QTransform().rotate(90))
    return [bytes(turned.constScanLine(y)) for y in range(turned.height())]


def span(one: list[bytes], two: list[bytes]):
    """От какого до какого столбца картинки различаются."""
    columns = [x for x, (a, b) in enumerate(zip(one, two)) if a != b]
    return (columns[0], columns[-1]) if columns else None


def ink(button, state, width: int):
    """Где видно надпись и где значок. Прозрачный значок держит место настоящего: надпись не сдвигается."""
    real = button.icon()
    ghost = QIcon()
    if not real.isNull():
        clear = QPixmap(64, 64)
        clear.fill(Qt.GlobalColor.transparent)
        ghost = QIcon(clear)
    words = draw(button, state, width, button.text(), ghost)
    return (span(words, draw(button, state, width, "", ghost)) if button.text() else None,
            span(words, draw(button, state, width, button.text(), real)) if not real.isNull() else None, len(words))


def faults(button) -> list[str]:
    found = []
    ratio = button.devicePixelRatioF()
    for name, state in STATES.items():
        for on in ((False, True) if button.isCheckable() else (False,)):
            look = state | (S.State_On if on else S.State_Off)
            text, icon, full = ink(button, look, button.width())
            free, _, _ = ink(button, look, button.width() + SPARE)
            where = f"{button.text() or button.accessibleName()!r} {name}{', выбрана' if on else ''}"
            if (button.text() and text is None) or (not button.icon().isNull() and icon is None):
                found.append(f"{where}: не видно надписи или значка")
                continue
            if text and (free[1] - free[0]) - (text[1] - text[0]) > 1:
                found.append(f"{where}: срезано {((free[1] - free[0]) - (text[1] - text[0])) / ratio:.1f}")
            if text and icon and icon[1] >= text[0]:
                found.append(f"{where}: надпись заехала на значок")
            parts = [p for p in (text, icon) if p]
            air = min(min(p[0] for p in parts), full - 1 - max(p[1] for p in parts)) / ratio
            if air < AIR and not isinstance(button, QCheckBox):
                found.append(f"{where}: до края {air:.1f}")
    return found


def buttons(root):
    return [b for b in root.findChildren(QAbstractButton)
            if isinstance(b, (QPushButton, QCheckBox)) and b.isVisible() and (b.text() or not b.icon().isNull())]


def survey(home: Path) -> dict:
    from sorter import theme, ui_qt
    from sorter.i18n import tr
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    (home / "Downloads").mkdir(parents=True, exist_ok=True)
    (home / "Downloads" / "клип.mp4").write_text("x", encoding="utf-8")
    win = ui_qt.MainWindow(home / "config.json")
    win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    win.path_edit.setText(str(home / "Downloads"))
    found, seen = {}, set()

    def check(root, look, lang, where):
        for _ in range(3):
            app.processEvents()
        for b in buttons(root):
            same = (look, lang, b.text() or b.accessibleName(), b.objectName(), b.width(), b.height())
            if same in seen:
                continue
            seen.add(same)
            bad = faults(b)
            if bad:
                found.setdefault(f"{look} {lang} {where}", []).extend(bad)

    for look in theme.PALETTES:
        win.set_theme(look)
        for lang in ("en", "ru"):
            win.set_language(lang)
            win.find()
            ask = QInputDialog(win)
            ask.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
            ask.setLabelText(tr("Category name:"))
            ask.show()
            check(ask, look, lang, "ввод имени")
            ask.close()
            for size in ((680, 560), (1040, 700)):
                win.resize(*size)
                win.show()
                for key, *_ in ui_qt.PAGES:
                    win.open_page(key)
                    for action in ("Start with new settings", "How to use", "Open the list", "Put it back", "Return the files"):
                        win.banner.say("warn", "Title", "Text", tr(action), lambda: None)
                        check(win, look, lang, f"{size[0]} {key}")
    return {"ratio": win.devicePixelRatioF(), "seen": len(seen), "texts": sorted({s[2] for s in seen}), "found": found}


if __name__ == "__main__":
    print(json.dumps(survey(Path(sys.argv[1])), ensure_ascii=False))
