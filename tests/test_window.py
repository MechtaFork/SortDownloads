"""Законы главного окна (5.0): что делает каждая кнопка, галочка, клавиша - и чего она не делает.

Главный закон с 30.10: ищет, что перенести, только «Найти файлы»; всё остальное пересобирает план, лишь
если он уже показан и то, из чего он построен, изменилось. Файлы двигает только «Переместить».
Окно вне экрана, на временной папке; выбор папки и открытие проводника подменены.
"""
import ast
import gc
import json
import os
import random
import tracemalloc
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton

from .conftest import names, saved
from sorter import ui_help, ui_qt, util
from sorter import user_rules as ur

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def env(place, make, monkeypatch):
    other = place / "другая"
    other.mkdir()
    (other / "клип-2.mp4").write_text("x", encoding="utf-8")
    seen = {"scans": 0, "opened": [], "urls": [], "dir": str(other)}
    real = ui_qt.build_plan

    def counting(*a, **k):
        seen["scans"] += 1
        return real(*a, **k)

    monkeypatch.setattr(ui_qt, "build_plan", counting)
    monkeypatch.setattr(ui_qt.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: seen["dir"]))
    monkeypatch.setattr(ui_qt.os, "startfile", seen["opened"].append, raising=False)
    monkeypatch.setattr(ui_qt.QDesktopServices, "openUrl", staticmethod(lambda u: seen["urls"].append(u.toString())))
    return make(), seen, place / "загрузки", other


def caption(b) -> str:
    return b.text() or b.accessibleName()


def press(win, text, index=0):
    found = [b for b in win.findChildren(QPushButton) if caption(b) == text]
    assert found, f"в окне нет кнопки «{text}»"
    found[index].click()


def tick(win, text):
    box = next(c for c in win.findChildren(QCheckBox) if c.text() == text)
    box.setChecked(not box.isChecked())


# --- только «Найти файлы» ищет -----------------------------------------------------------

BUTTONS = {"Разбор", "Исключения", "Правила", "История", "Настройки", "Справка", "Выбрать…", "Открыть папку",
           "Найти файлы", "Переместить", "Закрыть сообщение", "Как в Windows", "Светлый", "Тёмный",
           "English", "Русский", "Страница на GitHub", "Открыть список исключений"}
CHECKBOXES = {"Переразложить старое", "Держать 3D-модели в отдельной папке"}


def test_every_button_and_box_has_a_law(env):
    win, *_ = env
    shown = {caption(b) for b in win.findChildren(QPushButton) if caption(b)}
    assert shown == BUTTONS, f"без закона: {shown - BUTTONS}; пропали: {BUTTONS - shown}"
    assert {c.text() for c in win.findChildren(QCheckBox)} == CHECKBOXES


@pytest.mark.parametrize("text", sorted(BUTTONS - {"Найти файлы"}))
def test_no_button_but_find_scans_a_fresh_window(env, text):
    win, seen, downloads, _ = env
    before = names(downloads)
    for index in range(len([b for b in win.findChildren(QPushButton) if caption(b) == text])):
        press(win, text, index)
        assert seen["scans"] == 0, f"«{text}» запустила поиск"
        assert names(downloads) == before, f"«{text}» тронула файлы"


def test_nothing_else_scans_a_fresh_window(env):
    win, seen, *_ = env
    for text in CHECKBOXES:
        tick(win, text)
    win.path_edit.editingFinished.emit()
    win.path_3d_edit.editingFinished.emit()
    win.set_file_rule("клип.mp4", "Документы")
    win.add_exclusion("*.iso")
    win.remove_exclusion("*.iso")
    win.set_theme("light")
    win.set_language("en")
    assert seen["scans"] == 0


def test_find_builds_the_plan_once_and_moves_nothing(env):
    win, seen, downloads, _ = env
    win.open_page("help")
    press(win, "Найти файлы")
    assert seen["scans"] == 1 and win.current == "sort"
    assert win.table.rowCount() == 2
    assert win.apply_btn.text() == "Переместить 2 файла"
    assert names(downloads) == {"клип.mp4", "отчёт.pdf"}, "поиск двигал файлы"
    (downloads / "отчёт.pdf").unlink()
    press(win, "Найти файлы")
    assert win.table.rowCount() == 1 and win.apply_btn.text() == "Переместить 1 файл"


def test_there_is_no_clear_button(env):
    """Алексей 30.10: «Очистить» убрать."""
    win, *_ = env
    assert not [b.text() for b in win.findChildren(QPushButton) if "чист" in b.text().lower()]


@pytest.mark.parametrize("text", sorted(CHECKBOXES))
def test_an_option_refreshes_a_shown_plan_once(env, text):
    win, seen, *_ = env
    press(win, "Найти файлы")
    seen["scans"] = 0
    tick(win, text)
    assert seen["scans"] == 1


def test_fields_refresh_a_shown_plan_only_when_changed(env):
    win, seen, _, other = env
    press(win, "Найти файлы")
    seen["scans"] = 0
    win.path_edit.editingFinished.emit()
    win.path_3d_edit.editingFinished.emit()
    assert seen["scans"] == 0, "Enter без правки пересобрал план"
    win.path_edit.setText(str(other))
    win.path_edit.editingFinished.emit()
    assert seen["scans"] == 1
    assert [mv.src.name for mv in win.moves] == ["клип-2.mp4"]


def test_choosing_folders(env):
    win, seen, downloads, other = env
    win.browse_folder()
    seen["dir"] = str(other.parent / "3D")
    os.mkdir(seen["dir"])
    win.browse_3d_folder()
    assert win.path_edit.text() == str(other) and win.path_3d_edit.text() == seen["dir"]
    assert seen["scans"] == 0
    press(win, "Найти файлы")
    seen["scans"], seen["dir"] = 0, str(downloads)
    win.browse_folder()
    assert seen["scans"] == 1 and win.table.rowCount() == 2
    seen["dir"] = str(other)
    win.browse_3d_folder()
    assert seen["scans"] == 2
    seen["dir"] = ""
    win.browse_folder()
    win.browse_3d_folder()
    assert win.path_edit.text() == str(downloads) and seen["scans"] == 2, "отказ от выбора что-то сменил"


def test_opening_folders_and_the_site(env, place):
    win, seen, downloads, _ = env
    win.open_downloads()
    win.open_settings_folder()
    win.open_site()
    assert seen["opened"] == [str(downloads), str(place)]
    assert seen["urls"] == ["https://github.com/MechtaFork/SortDownloads"]
    win.path_edit.setText(str(place / "нет"))
    win.open_downloads()
    assert len(seen["opened"]) == 2 and win.banner.kind == "warn" and "не найдена" in win.banner.title


def test_a_folder_that_does_not_open_is_reported(env, monkeypatch):
    win, *_ = env
    monkeypatch.setattr(ui_qt.os, "startfile", lambda p: (_ for _ in ()).throw(OSError("нет доступа")), raising=False)
    win.open_downloads()
    assert win.banner.kind == "error" and "нет доступа" in win.banner.text


# --- перенос --------------------------------------------------------------------------------

def test_move_is_off_until_there_is_something_to_move_and_says_why(env, place):
    win, seen, downloads, _ = env
    tips = {}

    def off(name):
        assert not win.apply_btn.isEnabled() and win.find_btn.objectName() == "primary"
        assert not win.table.empty_title.isHidden() and win.table.empty_title.text() in win.apply_btn.toolTip()
        tips[name] = win.apply_btn.toolTip()
        win.apply_btn.click()
    off("не строили")
    win.path_edit.setText(str(place / "нет"))
    win.preview()
    off("нет папки")
    empty = place / "пустая"
    empty.mkdir()
    win.path_edit.setText(str(empty))
    win.preview()
    off("пусто")
    assert len(set(tips.values())) == 3, tips
    assert "Найти" in tips["не строили"] and "не найдена" in tips["нет папки"] and "Двигать нечего" in tips["пусто"]
    win.path_edit.setText(str(downloads))
    win.preview()
    assert win.apply_btn.isEnabled() and win.apply_btn.toolTip() == ""
    assert win.apply_btn.objectName() == "primary" and win.find_btn.objectName() == ""
    assert win.table.empty_title.isHidden() and win.table.empty_hint.isHidden(), "подсказка поверх строк"


def test_move_moves_says_and_offers_the_return(env):
    win, seen, downloads, _ = env
    win.find()
    seen["scans"] = 0
    win.do_apply()
    assert seen["scans"] == 1, "после переноса план пересобирается ровно раз"
    assert names(downloads) == {"Медиа/Videos/клип.mp4", "Документы/Documents/отчёт.pdf"}
    assert (win.banner.kind, win.banner.title, win.banner.text) == ("ok", "Перемещено 2 файла", "")
    assert not win.banner.isHidden() and win.banner.action.text() == "Вернуть файлы"
    win.banner.action.click()
    assert names(downloads) == {"клип.mp4", "отчёт.pdf"}
    assert win.current == "sort" and win.table.rowCount() == 2, "показанный план не пересобран"
    assert "снова на своих местах" in win.banner.title
    win.undo_last()     # второй раз возвращать нечего
    assert names(downloads) == {"клип.mp4", "отчёт.pdf"}


def test_undo_last_when_the_log_is_gone(env):
    win, _, downloads, _ = env
    win.find()
    win.do_apply()
    for log in (downloads / ".sorter").glob("undo_*.json"):
        log.unlink()
    win.undo_last()
    assert win.banner.title == "Возвращать нечего" and (downloads / "Медиа/Videos/клип.mp4").exists()


def test_move_names_the_file_that_did_not_move(env):
    """Между «Найти» и «Переместить» файл успевают открыть, переименовать, удалить."""
    win, _, downloads, _ = env
    win.find()
    (downloads / "клип.mp4").unlink()
    win.do_apply()
    assert win.banner.kind == "warn" and "клип.mp4" in win.banner.text
    assert win.banner.action.text() == "Вернуть файлы", "переехавший файл нечем вернуть"


def test_move_without_a_plan_explains(env):
    win, seen, downloads, _ = env
    win.do_apply()
    assert win.banner.kind == "info" and "Найти файлы" in win.banner.text
    assert seen["scans"] == 0 and names(downloads) == {"клип.mp4", "отчёт.pdf"}


def test_move_obeys_the_folder_in_the_field(env):
    """В поле уже другая папка, а план построен по прежней: двигать прежнюю нельзя."""
    win, _, downloads, other = env
    win.find()
    win.path_edit.setText(str(other))
    win.do_apply()
    assert names(downloads) == {"клип.mp4", "отчёт.pdf"}
    assert names(other) == {"Медиа/Videos/клип-2.mp4"}
    assert (other / ".sorter").is_dir(), "журнал должен лечь туда, где сортировали"


def test_an_unread_folder_is_named_before_and_after_the_move(env, monkeypatch):
    from sorter import scanner
    win, _, downloads, _ = env
    (downloads / "Медиа").mkdir()

    def unreadable(folder, config, visited, problems=None, *_a, **_k):
        scanner._unreadable(folder, OSError(5, "Отказано в доступе"), problems)
        return []
    monkeypatch.setattr(scanner, "_walk_managed", unreadable)
    win.resort.setChecked(True)
    win.find()
    assert "Не прочиталась 1 папка" in win.status.text() and "Медиа" in win.status.toolTip()
    win.do_apply()
    assert "Не прочита" in win.status.text(), "после переноса жалоба пропала"


def test_an_unreadable_downloads_folder_is_not_an_empty_one(env, monkeypatch):
    win, _, downloads, _ = env
    real = Path.iterdir
    monkeypatch.setattr(Path, "iterdir", lambda self: (_ for _ in ()).throw(PermissionError(13, "нет"))
                        if self == downloads else real(self))
    win.find()
    assert win.moves == [] and "Не прочиталась" in win.status.text()
    monkeypatch.undo()
    win.preview()
    assert "прочита" not in win.status.text() and win.status.toolTip() == ""


# --- 3D ----------------------------------------------------------------------------------------

def test_the_3d_folder(env, place):
    """Разбор папки 3D идёт и со снятой галочкой, поэтому поле пути всегда живое."""
    win, _, downloads, _ = env
    outer = place / "All_3d"
    outer.mkdir()
    (outer / "модель.stl").write_text("x")
    (downloads / "деталь.stl").write_text("x")
    assert not win.to_3d.isChecked() and win.path_3d_edit.isEnabled() and win.browse_3d_btn.isEnabled()
    win.path_3d_edit.setText(str(outer))
    win.find()
    into = {mv.src.name: mv.dst.parent for mv in win.moves}
    assert into["модель.stl"] == outer / "stl" and into["деталь.stl"].is_relative_to(downloads)
    win.to_3d.setChecked(True)
    assert {mv.src.name: mv.dst.parent for mv in win.moves}["деталь.stl"] == outer / "stl"
    win.path_3d_edit.setText("")
    win.path_3d_edit.editingFinished.emit()
    assert not any(mv.dst.is_relative_to(outer) for mv in win.moves)


# --- меню строки --------------------------------------------------------------------------------

def entry(menu, text):
    return next((a for a in menu.actions() if a.text() == text), None)


def row_of(win, name):
    return next(i for i, mv in enumerate(win.moves) if mv.src.name == name)


def test_the_row_menu_sets_and_removes_a_rule(env, place):
    win, seen, *_ = env
    win.find()
    menu = win.rule_menu(row_of(win, "клип.mp4"))
    assert entry(menu, "Убрать моё правило") is None
    into = entry(menu, "Всегда класть в").menu()
    assert [a.text() for a in into.actions()] == ["Медиа", "Документы"]
    seen["scans"] = 0
    entry(into, "Документы").trigger()
    assert seen["scans"] == 1
    assert win.moves[row_of(win, "клип.mp4")].dst.parent.parent.name == "Документы"
    assert ur.read(ur.path_for(place / "config.json"), [])[0]["files"] == {"клип.mp4": "Документы"}
    entry(win.rule_menu(row_of(win, "клип.mp4")), "Убрать моё правило").trigger()
    assert win.moves[row_of(win, "клип.mp4")].dst.parent.parent.name == "Медиа"


def test_the_row_menu_puts_the_file_under_an_exclusion(env, place):
    win, seen, downloads, _ = env
    win.find()
    seen["scans"] = 0
    entry(win.rule_menu(row_of(win, "клип.mp4")), "Не трогать этот файл").trigger()
    assert seen["scans"] == 1
    assert [mv.src.name for mv in win.moves] == ["отчёт.pdf"]
    assert saved(place)["exclusions"] == ["клип.mp4"], "исключение не записано сразу"
    assert win.kept_btn.text() == "Из разбора исключён 1 файл" and not win.kept_btn.isHidden()
    win.do_apply()
    assert (downloads / "клип.mp4").exists()
    win.exclude_file("клип.mp4")
    assert win.banner.kind == "info" and saved(place)["exclusions"] == ["клип.mp4"]


def test_the_row_menu_opens_the_folder_of_the_file(env):
    win, seen, downloads, _ = env
    win.find()
    entry(win.rule_menu(0), "Открыть его папку").trigger()
    assert seen["opened"] == [str(downloads)]


def test_no_menu_outside_the_rows(env):
    win, *_ = env
    assert win.rule_menu(0) is None
    win.find()
    assert win.rule_menu(-1) is None and win.rule_menu(2) is None
    win._table_menu(win.table.rect().bottomLeft())   # мимо строк - ничего не открывается


def test_an_unreadable_rules_file_is_not_overwritten(env, place):
    win, *_ = env
    path = ur.path_for(place / "config.json")
    path.write_text("{", encoding="utf-8")
    win.config = type(win.config).load(place / "config.json")
    win.set_file_rule("отчёт.pdf", "Медиа")
    assert path.read_text(encoding="utf-8") == "{" and win.banner.kind == "error"


def test_a_rule_that_cannot_be_set_or_written_is_reported(env, monkeypatch):
    win, *_ = env
    win.set_file_rule("отчёт.pdf", "нет такой")
    assert win.banner.title == "Правило не поставлено" and win.banner.text
    monkeypatch.setattr(ui_qt.user_rules, "write", lambda *a: (_ for _ in ()).throw(OSError("нет места")))
    win.set_file_rule("отчёт.pdf", "Медиа")
    assert win.banner.title == "Правила не записались" and win.banner.text == "нет места"


# --- настройки ----------------------------------------------------------------------------------

def test_an_empty_path_does_not_erase_the_saved_folder(env, place):
    win, _, downloads, _ = env
    win.path_edit.setText("")
    win.close()
    assert saved(place)["downloads_path"] == str(downloads)


def test_a_folder_that_is_gone_is_still_saved(env, place):
    win, *_ = env
    win.path_edit.setText("Z:/нет такой папки")
    win.close()
    assert saved(place)["downloads_path"] == "Z:/нет такой папки"


def test_look_and_language_change_at_once_and_are_remembered(env, place, make):
    win, _, downloads, _ = env
    win.resort.setChecked(True)
    win.find()
    win.open_page("settings")
    win.settings.theme.buttons["light"].click()
    assert win.look.name == "light" and win.current == "settings" and win.table.rowCount() == 2
    assert win.settings.theme.buttons["light"].isChecked()
    win.settings.language.buttons["en"].click()
    assert win.windowTitle() == "Downloads Sorter" and win.apply_btn.text() == "Move 2 files"
    assert win.resort.isChecked() and win.path_edit.text() == str(downloads)
    assert saved(place)["theme"] == "light" and saved(place)["language"] == "en"
    again = make()
    assert again.look.name == "light" and again.find_btn.text() == "Find files"
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert len(win.findChildren(type(win.banner))) == 1, "прежнее содержимое окна осталось жить"


def test_the_system_theme_is_followed_only_when_asked(env, monkeypatch):
    win, *_ = env
    wanted = {"name": "light"}
    win.config.theme = "system"
    monkeypatch.setattr(win, "theme_name", lambda: wanted["name"])
    win._system_theme_changed()
    assert win.look.name == "light"
    win.config.theme = "light"
    wanted["name"] = "dark"
    win._system_theme_changed()
    assert win.look.name == "light"


def test_settings_that_cannot_be_written_are_reported(env, monkeypatch):
    win, *_ = env
    monkeypatch.setattr(type(win.config), "save", lambda *a: (_ for _ in ()).throw(OSError("нет места")))
    win.set_theme("light")
    assert win.banner.kind == "error" and win.banner.text == "нет места"


def test_the_start_message_is_calm_for_a_notice_and_loud_for_a_breakage(place, make):
    (place / "overrides.json").write_text('{"0001-0250.mp4": "Others"}', encoding="utf-8")
    win = make()
    assert win.banner.kind == "info" and "0001-0250.mp4" in win.banner.text
    (place / "overrides.json").write_text('{"0001-0250.mp4": "Others", "клип.mp4": "Медиа "}', encoding="utf-8")
    win = make()
    assert win.banner.kind == "warn" and "Медиа " in win.banner.text


def test_the_first_start_explains_that_nothing_moves_by_itself(place, make):
    (place / "config.json").unlink()
    win = make()
    assert win.banner.kind == "info" and "Без тебя" in win.banner.title
    win.banner.action.click()
    assert win.current == "help"
    win.close()
    assert make().banner.isHidden(), "приветствие показано второй раз"


def test_a_damaged_config_without_a_copy_waits_for_the_person(place, make):
    (place / "config.json").write_text("{испорчен", encoding="utf-8")
    win = make()
    win.path_edit.setText(str(place / "загрузки"))
    win.find()
    assert win.moves == [], "план построен, хотя исключения неизвестны"
    win.close()
    assert (place / "config.json").read_text(encoding="utf-8") == "{испорчен"
    win = make()
    assert win.banner.kind == "error" and win.banner.action.text() == "Начать с новых настроек"
    win.path_edit.setText(str(place / "загрузки"))
    win.banner.action.click()
    assert (place / "config.broken.json").read_text(encoding="utf-8") == "{испорчен"
    assert win.banner.kind == "ok" and saved(place)["exclusions"] == []
    win.find()
    assert len(win.moves) == 2


# --- клавиши, окно --------------------------------------------------------------------------------

def test_every_shortcut_is_in_the_help_and_works(env, monkeypatch):
    win, _, downloads, _ = env
    keys = {s.key().toString(): s for s in win.findChildren(QShortcut) if s.parent() is win}
    assert set(keys) == {k for k, _w, method in ui_help.SHORTCUTS if method}
    keys["F5"].activated.emit()
    assert win.table.rowCount() == 2
    keys["Ctrl+Return"].activated.emit()
    assert (downloads / "Медиа/Videos/клип.mp4").exists()
    keys["Ctrl+Z"].activated.emit()
    assert (downloads / "клип.mp4").exists()
    for n, page in enumerate(("sort", "exclusions", "rules", "history", "settings"), 1):
        keys[f"Ctrl+{n}"].activated.emit()
        assert win.current == page and win.stack.currentWidget() is win.pages[page] and win.nav[page].isChecked()
    keys["F1"].activated.emit()
    assert win.current == "help"
    keys["Ctrl+O"].activated.emit()
    assert win.path_edit.text().endswith("другая")


def test_a_message_about_the_past_leaves_with_the_page(env):
    win, *_ = env
    win.find()
    win.do_apply()
    win.open_page("rules")
    assert win.banner.isHidden()
    win.banner.say("error", "беда")
    win.open_page("sort")
    assert not win.banner.isHidden(), "ошибку спрятали"
    win.banner.close_btn.click()
    assert win.banner.isHidden()


def test_the_menu_shrinks_in_a_narrow_window(env):
    win, *_ = env
    win.resize(1000, 700)
    win._fit_side()
    assert win.nav["sort"].text() == "Разбор" and win.nav["sort"].toolTip() == ""
    win.resize(700, 570)
    win._fit_side()
    assert win.nav["sort"].text() == "" and win.nav["sort"].toolTip() == "Разбор"
    assert win.nav["sort"].accessibleName() == "Разбор"


def test_the_window_comes_back_where_and_how_large_it_was(place, make):
    (place / "window.json").write_text(json.dumps({"tk": {"width": 700}}), encoding="utf-8")
    win = make()
    area = win.screen().availableGeometry()
    x, y = area.x() + 40, area.y() + 60
    win.setGeometry(x, y, 700, 580)
    win.close()
    data = json.loads((place / "window.json").read_text(encoding="utf-8"))
    assert isinstance(data["qt"], str) and data["tk"]["width"] == 700
    again = make()
    assert (again.x(), again.y(), again.width(), again.height()) == (x, y, 700, 580)


@pytest.mark.parametrize("text", ["", "{", "[]", "null", '{"qt": 42}', '{"qt": "@@@"}', '{"qt": "AAAA"}'])
def test_a_broken_window_file_gives_the_default_size(place, make, text):
    (place / "window.json").write_text(text, encoding="utf-8")
    win = make()
    assert (win.width(), win.height()) == (1040, 700)


def test_paths_are_shown_with_one_kind_of_slash(env, monkeypatch):
    rnd = random.Random(430)
    parts = ["Загрузки", "a b", "x.y", "Игры", "1"]
    for _ in range(200):
        raw = "C:" + "".join(rnd.choice("/\\") + rnd.choice(parts) for _ in range(rnd.randint(1, 4))) \
            + rnd.choice(["", "/", "\\"])
        shown = util.shown_path(raw)
        assert shown == os.path.normpath(raw) == util.shown_path(shown)
    assert util.shown_path("") == util.shown_path(None) == util.shown_path("   ") == ""
    win, seen, downloads, _ = env
    seen["dir"] = downloads.as_posix()
    win.browse_folder()
    assert win.path_edit.text() == os.path.normpath(str(downloads))


def test_no_modal_messages_and_no_old_toolkits():
    """Окна, которые надо закрывать, заменила полоса сообщения; Tkinter и PyQt убраны в 4.3.0."""
    bad = []
    for path in [ROOT / "main.py", *(ROOT / "sorter").glob("*.py"), *(ROOT / "tools").glob("*.py")]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mods = [getattr(node, "module", None) or ""] + [a.name for a in node.names]
                bad += [f"{path.name}: {m}" for m in mods
                        if m.split(".")[0] in ("tkinter", "PyQt6", "PyQt5", "QMessageBox", "pygame")]
    assert not bad, bad


def test_twenty_windows_open_and_close_without_growth(app, place):
    def cycle():
        win = ui_qt.MainWindow(place / "config.json")
        win.show()
        for key, *_ in ui_qt.PAGES:
            win.open_page(key)
        win.find()
        win._rebuild()
        app.processEvents()
        win.close()
        win.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()
    for _ in range(3):
        cycle()
    gc.collect()
    tops, objects = len(QApplication.topLevelWidgets()), len(gc.get_objects())
    tracemalloc.start()
    before = tracemalloc.take_snapshot()
    for _ in range(20):
        cycle()
    gc.collect()
    grown = sum(s.size_diff for s in tracemalloc.take_snapshot().compare_to(before, "filename"))
    tracemalloc.stop()
    assert len(QApplication.topLevelWidgets()) <= tops, "окна копятся"
    assert grown < 1_500_000, f"20 окон оставили {grown / 1e6:.1f} МБ"
    assert len(gc.get_objects()) - objects < 5000, "объекты копятся"


def test_launch_opens_the_window_and_ends_with_it(app, place, monkeypatch):
    opened = []
    monkeypatch.setattr(QApplication, "exec", lambda *a: opened.extend(
        w for w in QApplication.topLevelWidgets() if isinstance(w, ui_qt.MainWindow) and w.isVisible()))
    ui_qt.launch(place / "config.json")
    assert len(opened) == 1 and not QApplication.windowIcon().isNull()
    opened[0].close()
    opened[0].deleteLater()
