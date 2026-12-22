"""Светлый и тёмный вид окна: цвета MechtaFork и таблица стилей Qt.

Цвета непрозрачные нарочно: раньше окно было стеклянным, и текст читался или нет смотря по тому, что
лежало под ним. Контраст каждой пары текст/фон держит закон в tests/test_window_look.py.
"""
from __future__ import annotations

DARK = {
    "bg": "#0f1a1c", "side": "#0b1415", "card": "#15252a", "raised": "#1c3036", "press": "#24403f",
    "line": "#2b4147", "edge": "#6b8581", "text": "#e9efe8", "dim": "#9db0ac", "accent": "#f2a93b",
    "accent_hover": "#ffbd59", "on_accent": "#1d1406", "link": "#5fd3c6", "ok": "#4fd69b",
    "danger": "#ff938a", "select": "#23423f",
}
LIGHT = {
    "bg": "#edf0ea", "side": "#e1e7df", "card": "#fafbf8", "raised": "#e6ebe3", "press": "#d3dcd3",
    "line": "#cbd5cb", "edge": "#6f817c", "text": "#12201e", "dim": "#4b5f5b", "accent": "#a85808",
    "accent_hover": "#8f4a05", "on_accent": "#fffaf2", "link": "#16695f", "ok": "#14663f",
    "danger": "#a82a19", "select": "#c5dccf",
}
PALETTES = {"dark": DARK, "light": LIGHT}


def luminance(color: str) -> float:
    def channel(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(int(color[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


# Начертание у кнопки в состоянии (:checked, :hover...) не менять: ширину Qt считает по обычному, и полужирную
# надпись срезает. У меню слева место с запасом. Следит tests/test_buttons.py.
_SHEET = """
* { font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif; font-size: 14px; color: @text; }
QWidget#root, QStackedWidget, QWidget#page, QScrollArea, QWidget#scrolled { background: @bg; }
QWidget#side { background: @side; border-right: 1px solid @line; }
QLabel { background: transparent; }
QLabel#brand { font-size: 15px; font-weight: 600; }
QLabel#h1 { font-family: "Segoe UI Variable Display", "Segoe UI"; font-size: 24px; font-weight: 600; }
QLabel#h2 { font-size: 15px; font-weight: 600; }
QLabel#dim, QLabel#lead, QCheckBox#dim { color: @dim; }
QLabel#error { color: @danger; }
QLabel#emptyTitle { font-size: 18px; font-weight: 600; }

QFrame#card { background: @card; border: 1px solid @line; border-radius: 10px; }
QFrame#banner { background: @card; border: 1px solid @line; border-left: 4px solid @link; border-radius: 8px; }
QFrame#banner[kind="ok"] { border-left-color: @ok; }
QFrame#banner[kind="warn"] { border-left-color: @accent; }
QFrame#banner[kind="error"] { border-left-color: @danger; }
QFrame#banner QScrollArea, QFrame#banner QWidget#scrolled { background: transparent; border: none; }

QPushButton { background: @raised; border: 1px solid @line; border-radius: 8px; padding: 8px 14px; min-height: 18px; }
QPushButton:hover { background: @press; border-color: @edge; }
QPushButton:pressed { background: @select; }
QPushButton:focus { border: 2px solid @link; padding: 7px 13px; }
QPushButton:disabled { background: transparent; border: 1px dashed @line; color: @dim; }
QPushButton#primary { background: @accent; border-color: @accent; color: @on_accent; font-weight: 600; }
QPushButton#primary:hover { background: @accent_hover; border-color: @accent_hover; }
QPushButton#primary:focus { border: 2px solid @text; }
QPushButton#primary:disabled { background: transparent; border: 1px dashed @line; color: @dim; }
QPushButton#flat { background: transparent; border-color: transparent; padding: 8px; }
QPushButton#flat:hover { background: @raised; }
QPushButton#flat:focus { border: 2px solid @link; padding: 7px; }
QPushButton#nav { background: transparent; border: 1px solid transparent; text-align: left; padding: 10px 12px; color: @dim; }
QPushButton#nav:hover { background: @raised; color: @text; }
QPushButton#nav:checked { background: @select; color: @text; font-weight: 600; }
QPushButton#nav:focus { border: 2px solid @link; padding: 9px 11px; }
QPushButton#choice { padding: 8px 16px; }
QPushButton#choice:checked { background: @select; border: 2px solid @accent; padding: 7px 15px; }
QPushButton#choice:focus { border: 2px solid @link; padding: 7px 15px; }

QLineEdit { placeholder-text-color: @dim; background: @card; border: 1px solid @edge; border-radius: 8px; padding: 8px 10px; min-height: 18px;
    selection-background-color: @accent; selection-color: @on_accent; }
QLineEdit:focus { border: 2px solid @link; padding: 7px 9px; }
QCheckBox { spacing: 9px; background: transparent; padding: 3px 0; outline: none; }
QCheckBox::indicator { width: 18px; height: 18px; border: 1px solid @edge; border-radius: 5px; background: @card; }
QCheckBox::indicator:hover { border-color: @link; }
QCheckBox::indicator:focus { border: 2px solid @link; width: 16px; height: 16px; }
QCheckBox::indicator:checked { background: @accent; border-color: @accent; image: url(@check); }

QTableWidget, QListWidget { background: @card; border: 1px solid @line; border-radius: 10px; outline: none;
    selection-background-color: @select; selection-color: @text; alternate-background-color: @card; }
QTableWidget:focus, QListWidget:focus { border-color: @link; }
QTableWidget::item { padding: 6px 10px; border: none; border-bottom: 1px solid @line; }
QListWidget::item { padding: 8px 10px; border: none; border-bottom: 1px solid @line; }
QTableWidget::item:selected, QListWidget::item:selected { background: @select; color: @text; }
QTableWidget::item:hover, QListWidget::item:hover { background: @raised; }
QHeaderView { background: transparent; }
QHeaderView::section { background: @card; color: @dim; border: none; border-bottom: 1px solid @edge;
    padding: 9px 13px; font-size: 13px; }
QHeaderView::section:first { border-top-left-radius: 10px; }
QHeaderView::section:last { border-top-right-radius: 10px; }
QTableCornerButton::section { background: @card; border: none; }

QScrollBar:vertical { background: transparent; width: 12px; margin: 3px; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 3px; }
QScrollBar::handle { background: @edge; border-radius: 3px; min-height: 28px; min-width: 28px; }
QScrollBar::handle:hover { background: @dim; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QMenu { background: @card; border: 1px solid @edge; padding: 6px; }
QMenu::item { padding: 8px 26px 8px 12px; border-radius: 6px; }
QMenu::item:selected { background: @select; }
QMenu::separator { height: 1px; background: @line; margin: 5px 8px; }
QToolTip { background: @card; color: @text; border: 1px solid @edge; padding: 6px 8px; }
QDialog { background: @bg; }
"""


def sheet(name: str, check: str) -> str:
    """Таблица стилей вида. `check` - путь к картинке галочки, прямыми косыми."""
    text = _SHEET.replace("@check", check)
    for key, value in sorted(PALETTES[name].items(), key=lambda kv: -len(kv[0])):
        text = text.replace("@" + key, value)
    return text
