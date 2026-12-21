"""Законы вида: читаемый контраст, ничего не обрезано и не наложено - обе темы, оба языка, узкое окно."""
import itertools
import re
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QAbstractButton, QApplication, QLabel, QLineEdit, QTableWidget

from sorter import icons, theme, ui_qt, win_frame

ROOT = Path(__file__).resolve().parent.parent

# (текст, фон, наименьший контраст): обычный текст - 4,5, рамки полей и фокус - 3 (WCAG AA).
PAIRS = [(t, b, 4.5) for t in ("text", "dim") for b in ("bg", "side", "card", "raised", "select")]
PAIRS += [("on_accent", "accent", 4.5), ("on_accent", "accent_hover", 4.5), ("text", "press", 4.5),
          ("danger", "bg", 4.5), ("danger", "card", 4.5), ("edge", "bg", 3), ("edge", "card", 3),
          ("link", "bg", 3), ("link", "card", 3), ("link", "side", 3), ("accent", "bg", 3), ("ok", "card", 3)]


@pytest.mark.parametrize("name", theme.PALETTES)
def test_every_pair_is_readable(name):
    p = theme.PALETTES[name]
    weak = [(t, b, round(theme.contrast(p[t], p[b]), 2)) for t, b, least in PAIRS
            if theme.contrast(p[t], p[b]) < least]
    assert not weak, weak


def test_contrast_is_the_known_formula():
    assert theme.contrast("#000000", "#ffffff") == pytest.approx(21)
    assert theme.contrast("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)


def test_the_sheet_has_no_unfilled_names_and_both_ticks_exist():
    assert theme.DARK.keys() == theme.LIGHT.keys()
    for name in theme.PALETTES:
        assert "@" not in theme.sheet(name, "x.svg")
        assert ui_qt._asset(f"sorter/check_{name}.svg").is_file()
    # Всё, что окно берёт с диска, обязано быть и в сборке.
    spec = next(ROOT.glob("*.spec")).read_text(encoding="utf-8")
    for name in ("'icon.ico', '.'", "'sorter/check_dark.svg', 'sorter'", "'sorter/check_light.svg', 'sorter'"):
        assert name in spec
    assert not ui_qt.program_icon().isNull()


def test_every_icon_draws_something(app):
    for name in icons._SHAPES:
        image = icons.pixmap(name, "#ff0000", 18).toImage()
        inked = sum(image.pixelColor(x, y).alpha() > 100 for x in range(36) for y in range(36))
        assert inked > 30, name
    assert set(icons.KINDS.values()) <= set(icons._SHAPES)


def test_the_title_bar_colour_is_in_windows_order():
    assert win_frame._colorref("#102030") == 0x302010
    win_frame.paint(0, True, "#102030", "#ffffff")      # чужое окно - молча ничего


# --- страницы целиком ---

LONG = "очень длинное имя файла, который скачали и так и не переименовали, финальная версия 2 (1).pdf"


def fill(win, place):
    (place / "загрузки" / LONG).write_text("x", encoding="utf-8")
    win.add_exclusion("*.iso")
    win.add_exclusion("клип.mp4")
    win.find()


def visible(root, kind):
    return [w for w in root.findChildren(kind) if w.isVisible() and w.width() > 0]


def rect(w, root) -> QRect:
    return QRect(w.mapTo(root, QPoint(0, 0)), w.size())


def faults(win) -> list[str]:
    page = win.stack.currentWidget()
    found = []
    for w in visible(win, QLabel):
        if w.pixmap() and not w.pixmap().isNull():
            continue
        if w.wordWrap():
            if w.heightForWidth(w.width()) > w.height() + 1:
                found.append(f"обрезана по высоте: {w.text()[:50]!r}")
        elif w.sizeHint().width() > w.width() + 1:
            found.append(f"обрезана по ширине: {w.text()[:50]!r}")
    for w in visible(win, QAbstractButton):
        if w.text() and w.sizeHint().width() > w.width() + 1:
            found.append(f"кнопка тесна: {w.text()!r} {w.sizeHint().width()} > {w.width()}")
        if w.sizeHint().height() > w.height() + 2:
            found.append(f"кнопка низка: {w.text()!r}")
    for table in visible(page, QTableWidget):
        if table.height() < 100:
            found.append(f"таблица «{table.accessibleName()}» сжата до {table.height()}")
        head = table.horizontalHeader()
        for c in range(table.columnCount()):
            if head.sectionSizeHint(c) > head.sectionSize(c) + 1:
                found.append(f"заголовок тесен: {table.horizontalHeaderItem(c).text()}")
    # Соседи на странице не наезжают друг на друга и не вылезают за окно.
    parts = [w for w in visible(win, QLabel) + visible(win, QAbstractButton) + visible(win, QLineEdit)
             + visible(page, QTableWidget) if not isinstance(w.parent(), QLineEdit)]
    for a, b in itertools.combinations(parts, 2):
        if a.isAncestorOf(b) or b.isAncestorOf(a) or a.window() is not b.window():
            continue
        if a.parentWidget() is b.parentWidget() and a.geometry().intersects(b.geometry()):
            found.append(f"наложение: {a.objectName() or a} и {b.objectName() or b}")
    for w in parts:
        r = rect(w, win)
        if r.left() < 0 or r.right() > win.width():
            found.append(f"за краем окна: {getattr(w, 'text', lambda: w)()!r}")
    return found


@pytest.mark.parametrize("size", [(680, 560), (1040, 700), (1600, 900)])
@pytest.mark.parametrize("lang", ["en", "ru"])
@pytest.mark.parametrize("look", ["dark", "light"])
def test_nothing_is_cut_or_overlapped(app, win, place, look, lang, size):
    win.config.theme = look
    win.set_language(lang)
    fill(win, place)
    win.resize(*size)
    win.show()
    bad = {}
    for key, *_ in ui_qt.PAGES:
        win.open_page(key)
        for step in ("", "сообщение"):
            if step:
                win.banner.say("warn", LONG, "Строка.\n" * 12, "Начать с новых настроек", lambda: None)
            for _ in range(3):
                app.processEvents()
            assert (win.width(), win.height()) == size, f"{key}: страница раздвинула окно до {win.size()}"
            if faults(win):
                bad[key + step] = faults(win)
        win.banner.dismiss()
    assert not bad, bad


@pytest.mark.parametrize("look", ["dark", "light"])
def test_the_window_is_painted_in_its_own_colours(app, win, look):
    """Системная тема не просвечивает: фон страницы и меню - из палитры, а флажок виден и с галочкой."""
    win.set_theme(look)
    win.show()
    app.processEvents()
    image = win.grab().toImage()
    p = theme.PALETTES[look]
    assert image.pixelColor(win.width() - 6, win.height() - 6).name() == p["bg"]
    assert image.pixelColor(100, win.height() // 2).name() == p["side"]

    def colours():
        box = win.resort.grab().toImage()
        return [box.pixelColor(x, y).name() for x in range(20) for y in range(box.height())]
    assert p["accent"] not in colours()
    win.resort.setChecked(True)
    app.processEvents()
    assert colours().count(p["accent"]) > 100, "отмеченный флажок не закрашен"
    assert colours().count(p["on_accent"]) >= 6, "галочки не видно"


def test_texts_have_no_long_dash():
    from sorter.strings_ru import RU
    assert not [k for k, v in RU.items() if re.search("[—–]", k + v)]
