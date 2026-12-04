"""Законы 4.3.0: окно на PySide6 без Tkinter и находки проверки 25.10.

- «Применить» выключена, пока двигать нечего; почему - в подсказке мышью, у трёх пустых планов по-разному.
- Пустая таблица сама говорит, что делать (тот же текст).
- Пути в полях - одними косыми (на Windows обратными), откуда бы ни пришли.
- Включённый флажок с видимой галочкой (был синим квадратом).
- В коде нет ни Tkinter, ни PyQt6; окно 20 раз открывается и закрывается без роста памяти и окон.
Окно - offscreen на временной папке, настоящие Загрузки не трогаются.
"""
import ast
import gc
import json
import os
import random
import tracemalloc
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton

from sorter import ui_qt, util

ROOT = Path(__file__).resolve().parent.parent
RULES = {
    "categories": {"Медиа": ["клип"]},
    "type_map": {"Videos": ["mp4"]},
    "managed_folders": ["Медиа", "Videos", "Others", "Misc"],
    "fallback_category": "Others",
    "fallback_type": "Misc",
}


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def make(tmp_path, downloads):
    (tmp_path / "config.json").write_text(json.dumps({"downloads_path": downloads}, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "rules.json").write_text(json.dumps(RULES, ensure_ascii=False), encoding="utf-8")
    return ui_qt.GlassWindow(tmp_path / "config.json")


def apply_btn(win):
    return [b for b in win.findChildren(QPushButton) if b.text() == "Применить"][0]


def test_apply_is_off_until_there_is_something_to_move_and_says_why(app, tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(ui_qt.QMessageBox, "information", lambda *a: shown.append(a[1:]))
    monkeypatch.setattr(ui_qt.QMessageBox, "question", lambda *a, **k: ui_qt.QMessageBox.StandardButton.No)
    root = tmp_path / "загрузки"
    root.mkdir()
    win = make(tmp_path, str(root))
    try:
        btn = apply_btn(win)
        tips = {}
        assert not btn.isEnabled(), "план не строили, а кнопка живая"
        tips["не строили"] = btn.toolTip()
        btn.click()
        assert shown == [], "выключенная кнопка что-то показала"
        win.preview()                                   # папка пустая
        assert not btn.isEnabled()
        tips["пусто"] = btn.toolTip()
        win.path_edit.setText(str(root / "нетути"))
        win.preview()
        assert not btn.isEnabled()
        tips["нет папки"] = btn.toolTip()
        assert len(set(tips.values())) == 3, f"три причины одними словами: {tips}"
        assert "Найти" in tips["не строили"] and "не найдена" in tips["нет папки"].lower() and "Двигать нечего" in tips["пусто"]
        (root / "клип.mp4").write_text("x", encoding="utf-8")
        win.path_edit.setText(str(root))
        win.preview()
        assert btn.isEnabled() and btn.toolTip() == "", "план с файлами, а кнопка выключена"
    finally:
        win.deleteLater()


def test_an_empty_table_tells_what_to_do_inside_it(app, tmp_path):
    root = tmp_path / "загрузки"
    root.mkdir()
    win = make(tmp_path, str(root))
    try:
        hint = win.empty_hint
        assert hint.parent() is win.table.viewport()
        assert not hint.isHidden() and util.FIND_BUTTON in hint.text()
        win.preview()
        assert not hint.isHidden() and "Двигать нечего" in hint.text()
        (root / "клип.mp4").write_text("x", encoding="utf-8")
        win.preview()
        assert win.table.rowCount() == 1 and hint.isHidden(), "подсказка поверх строк плана"
        win.path_edit.setText(str(root / "нет"))
        win.preview()
        assert not hint.isHidden() and "не найдена" in hint.text().lower()
    finally:
        win.deleteLater()


def test_paths_in_the_fields_use_one_kind_of_slash(app, tmp_path, monkeypatch):
    rnd = random.Random(430)
    parts = ["Загрузки", "a b", "x.y", "Игры", "1"]
    for _ in range(200):
        segs = [rnd.choice(parts) for _ in range(rnd.randint(1, 4))]
        raw = "C:" + "".join(rnd.choice("/\\") + s for s in segs) + rnd.choice(["", "/", "\\"])
        shown = util.shown_path(raw)
        assert shown == os.path.normpath(raw)
        if os.name == "nt":
            assert "/" not in shown, shown
        assert util.shown_path(shown) == shown, "второй раз путь не меняется"
    assert util.shown_path("") == "" and util.shown_path(None) == "" and util.shown_path("   ") == ""
    root = tmp_path / "загрузки"
    (root / "под").mkdir(parents=True)
    win = make(tmp_path, root.as_posix())                     # в настройках - прямые косые
    try:
        assert win.path_edit.text() == os.path.normpath(str(root))
        monkeypatch.setattr(ui_qt.QFileDialog, "getExistingDirectory", lambda *a: (root / "под").as_posix())
        win.browse_folder()
        assert win.path_edit.text() == os.path.normpath(str(root / "под")), "из «Обзор…» пришли прямые косые"
        win.browse_3d_folder()
        assert win.path_3d_edit.text() == os.path.normpath(str(root / "под"))
    finally:
        win.deleteLater()


def test_a_checked_box_shows_a_tick(app, tmp_path):
    assert "CHECK_SVG" not in ui_qt.STYLE and "image: url(" in ui_qt.STYLE
    svg = ui_qt._check_svg()
    assert svg and Path(svg).is_file(), "нет картинки галочки"
    win = make(tmp_path, str(tmp_path))
    try:
        win.resize(860, 600)
        win.show()
        app.processEvents()
        box = [c for c in win.findChildren(QCheckBox) if c.text() == "Перемещать файлы"][0]

        def white_in_indicator():
            img = box.grab().toImage()
            n = 0
            for x in range(0, min(26, img.width())):
                for y in range(img.height()):
                    c = img.pixelColor(x, y)
                    if c.red() > 230 and c.green() > 230 and c.blue() > 230 and c.alpha() > 200:
                        n += 1
            return n
        box.setChecked(False)
        off = white_in_indicator()
        box.setChecked(True)
        app.processEvents()
        on = white_in_indicator()
        assert on >= off + 12, f"галочки не видно: белых точек {off} -> {on}"
    finally:
        win.close()
        win.deleteLater()


def test_no_tkinter_and_no_pyqt_left_in_the_program():
    bad = []
    for p in [ROOT / "main.py", *(ROOT / "sorter").glob("*.py"), *(ROOT / "tools").glob("*.py")]:
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            for n in names:
                if n.split(".")[0] in ("tkinter", "PyQt6", "PyQt5"):
                    bad.append(f"{p.name}: {n}")
    assert not bad, bad
    assert not (ROOT / "sorter" / "ui.py").exists() and not (ROOT / "sorter" / "tk_window_state.py").exists()
    assert "--tk" not in (ROOT / "main.py").read_text(encoding="utf-8")
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "PySide6" in req and "PyQt6" not in req
    spec = (ROOT / "Сортировщик.spec").read_text(encoding="utf-8")
    assert "sorter.ui'" not in spec and "check.svg" in spec


def test_twenty_windows_open_and_close_without_growth(app, tmp_path):
    (tmp_path / "загрузки").mkdir()

    def cycle():
        win = make(tmp_path, str(tmp_path / "загрузки"))
        win.show()
        app.processEvents()
        win.close()
        win.deleteLater()
        # отложенное удаление (deleteLater) идёт только из цикла событий - прокачать его явно
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()

    for _ in range(3):
        cycle()
    gc.collect()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    tops0 = len(QApplication.topLevelWidgets())
    tracemalloc.start()
    before = tracemalloc.take_snapshot()
    for _ in range(20):
        cycle()
    gc.collect()
    app.processEvents()
    after = tracemalloc.take_snapshot()
    tracemalloc.stop()
    grown = sum(s.size_diff for s in after.compare_to(before, "filename"))
    assert len(QApplication.topLevelWidgets()) <= tops0, "окна копятся"
    assert grown < 1_500_000, f"20 окон оставили {grown / 1e6:.1f} МБ"
    data = json.loads((tmp_path / "window.json").read_text(encoding="utf-8"))
    assert isinstance(data.get("qt"), str), "место окна не записано"
