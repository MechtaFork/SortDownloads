"""Законы страниц окна: «Исключения», «История», «Правила», «Справка»."""
import json
import os

import pytest
from PySide6.QtCore import QEvent, QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QShortcut, QTextLayout
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from .conftest import names, saved
from sorter import ui_exclusions, ui_help, ui_qt, ui_rules
from sorter import user_rules as ur
from sorter.config import Config
from sorter.mover import apply
from sorter.planner import build_plan
from sorter.strings_ru import RU
from sorter.ui_history import HistoryPage
from sorter.ui_rules import RulesPage


# --- исключения --------------------------------------------------------------------------------

@pytest.fixture
def page(win, place):
    for name in ("ClaudeMem.zip", "ClaudeMem (1).zip", "Чужая/a.txt"):
        path = place / "загрузки" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(name, encoding="utf-8")
    win.open_page("exclusions")
    return win.pages["exclusions"]


def shown(page) -> set:
    return {page.shown.item(r, 0).text() for r in range(page.shown.rowCount())}


def test_the_files_under_an_entry_are_seen_while_typing(page, place):
    assert not page.add_btn.isEnabled()
    page.edit.setText("ClaudeMem*.zip")
    assert shown(page) == {"ClaudeMem.zip", "ClaudeMem (1).zip"}
    assert page.hint.text() == "Сейчас накрывает 2 файла" and page.add_btn.isEnabled()
    assert "exclusions" not in saved(place) or saved(place)["exclusions"] == [], "записано до «Добавить»"
    page.edit.setText("*.iso")
    assert shown(page) == set() and "появятся потом" in page.hint.text()
    page.edit.setText("a|b")
    assert shown(page) == set() and "|" in page.hint.text()


def test_adding_saves_at_once_and_the_file_never_moves(page, win, place, make):
    page.edit.setText("ClaudeMem*.zip")
    QTest.keyClick(page.edit, Qt.Key.Key_Return)
    assert page.edit.text() == "" and page.entries() == ["ClaudeMem*.zip"]
    assert saved(place)["exclusions"] == ["ClaudeMem*.zip"]
    assert page.selected() == "ClaudeMem*.zip" and shown(page) == {"ClaudeMem.zip", "ClaudeMem (1).zip"}
    assert page.table.item(0, 1).text() == "2"
    again = make()
    again.resort.setChecked(True)
    again.find()
    again.do_apply()
    assert {"ClaudeMem.zip", "ClaudeMem (1).zip", "Чужая/a.txt"} <= names(place / "загрузки")


def test_what_the_page_promises_is_what_the_sort_leaves(page, win, place):
    for entry in ("ClaudeMem*.zip", "*.pdf", "клип.mp4"):
        page.edit.setText(entry)
        promised = shown(page)
        page.add_typed()
        win.find()
        assert not promised & {mv.src.name for mv in win.moves}, entry
        assert promised, entry


def test_a_refused_entry_stays_in_the_field_with_the_reason(page, place):
    page.edit.setText("*.pdf")
    page.add_typed()
    page.edit.setText("*.PDF")
    page.add_typed()
    assert page.edit.text() == "*.PDF" and page.hint.text() and page.entries() == ["*.pdf"]
    page.edit.setText("   ")
    page.add_typed()
    assert page.entries() == ["*.pdf"]


def test_choosing_files_and_a_folder(page, place, monkeypatch):
    root = place / "загрузки"
    monkeypatch.setattr(ui_exclusions.QFileDialog, "getOpenFileNames",
                        staticmethod(lambda *a, **k: ([str(root / "клип.mp4"), str(root / "отчёт.pdf")], "")))
    page.files_btn.click()
    monkeypatch.setattr(ui_exclusions.QFileDialog, "getExistingDirectory",
                        staticmethod(lambda *a, **k: str(root / "Чужая")))
    page.folder_btn.click()
    entries = page.entries()
    assert entries[:2] == ["клип.mp4", "отчёт.pdf"] and entries[2].endswith("Чужая\\")
    assert shown(page) == {"a.txt"}
    monkeypatch.setattr(ui_exclusions.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: ""))
    page.folder_btn.click()
    monkeypatch.setattr(ui_exclusions.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: str(root)))
    page.folder_btn.click()
    assert page.entries() == entries and page.hint.text(), "всю папку загрузок исключать нельзя"


def test_dropping_files_onto_the_page(page, place):
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(place / "загрузки" / n)) for n in ("клип.mp4", "Чужая")]
                 + [QUrl("https://example.com/x.zip")])
    enter = QDragEnterEvent(page.rect().center(), Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton,
                            Qt.KeyboardModifier.NoModifier)
    page.dragEnterEvent(enter)
    assert enter.isAccepted()
    page.dropEvent(QDropEvent(QPointF(page.rect().center()), Qt.DropAction.CopyAction, data,
                              Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    assert len(page.entries()) == 2 and page.entries()[0] == "клип.mp4"
    assert not page.edit.acceptDrops(), "файл впишется в поле как file:///"
    text = QMimeData()
    text.setText("клип")
    enter = QDragEnterEvent(page.rect().center(), Qt.DropAction.CopyAction, text, Qt.MouseButton.LeftButton,
                            Qt.KeyboardModifier.NoModifier)
    enter.ignore()
    page.dragEnterEvent(enter)
    assert not enter.isAccepted()


def test_removing_and_putting_back(page, win, place):
    for entry in ("*.pdf", "*.iso"):
        page.edit.setText(entry)
        page.add_typed()
    page.table.selectRow(0)
    delete = page.table.findChildren(QShortcut)[0]
    delete.activated.emit()
    assert page.entries() == ["*.iso"] == saved(place)["exclusions"]
    assert win.banner.action.text() == "Вернуть в список"
    win.banner.action.click()
    assert sorted(page.entries()) == ["*.iso", "*.pdf"] == sorted(saved(place)["exclusions"])
    assert win.banner.isHidden()
    win._put_back("*.pdf")      # уже в списке - ничего не ломается
    for _ in range(2):
        page.remove_btn.click()
    assert page.entries() == [] and not page.remove_btn.isEnabled()
    assert not page.table.empty_title.isHidden()
    page.remove_selected()


def test_the_shown_plan_follows_the_list(win, place):
    win.find()
    win.add_exclusion("*.mp4")
    assert [mv.src.name for mv in win.moves] == ["отчёт.pdf"]
    win.remove_exclusion("*.mp4")
    assert len(win.moves) == 2


def test_what_was_typed_into_the_file_meanwhile_is_kept(page, place):
    data = saved(place)
    data["exclusions"] = ["руками.zip"]
    (place / "config.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    page.edit.setText("*.pdf")
    page.add_typed()
    assert set(saved(place)["exclusions"]) == {"руками.zip", "*.pdf"} == set(page.entries())


def test_a_list_that_cannot_be_written_is_not_pretended(page, win, monkeypatch):
    monkeypatch.setattr(Config, "save", lambda *a: (_ for _ in ()).throw(OSError("нет места")))
    page.edit.setText("*.pdf")
    page.add_typed()
    assert page.entries() == [] == win.config.exclusions
    assert win.banner.kind == "error" and win.banner.text == "нет места"
    win.exclude_file("клип.mp4")
    assert win.banner.kind == "error", "сказано «останется на месте», хотя список не записан"
    win.config.exclusions = ["*.iso"]
    win.remove_exclusion("*.iso")
    assert win.config.exclusions == ["*.iso"] and win.banner.kind == "error"


def test_adding_with_damaged_settings_starts_new_ones(place, make):
    (place / "config.json").write_text("{испорчен", encoding="utf-8")
    win = make()
    win.open_page("exclusions")
    page = win.pages["exclusions"]
    page.edit.setText("*.pdf")
    page.add_typed()
    assert saved(place)["exclusions"] == ["*.pdf"] == page.entries()
    assert (place / "config.broken.json").read_text(encoding="utf-8") == "{испорчен"
    assert not win.config.locked


def test_the_page_names_a_folder_it_could_not_read(page, monkeypatch):
    assert page.unread.isHidden()
    monkeypatch.setattr(ui_exclusions, "reachable", lambda c, problems: problems.append("Медиа: нет доступа") or [])
    page.reload()
    assert not page.unread.isHidden() and "1 папка" in page.unread.text() and "Медиа" in page.unread.toolTip()


def test_a_huge_count_is_honest(page, monkeypatch):
    monkeypatch.setattr(ui_exclusions, "FOLDER_LIMIT", 1)
    page.edit.setText("Чужая\\")
    page.add_typed()
    assert page.table.item(0, 1).text() == "1+"


def test_the_list_is_fresh_after_coming_back_from_explorer(page, win, place, monkeypatch):
    page.edit.setText("*.pdf")
    page.add_typed()
    (place / "загрузки" / "новый.pdf").write_text("x")
    monkeypatch.setattr(win, "isActiveWindow", lambda: True)
    win.changeEvent(QEvent(QEvent.Type.ActivationChange))
    assert shown(page) == {"отчёт.pdf", "новый.pdf"}


# --- история ---------------------------------------------------------------------------------------

@pytest.fixture
def said():
    return []


@pytest.fixture
def history_page(app, place, said):
    made = []

    def build(undone=lambda: None):
        made.append(HistoryPage(Config.load(place / "config.json"),
                                say=lambda *a: said.append(a), undone=undone))
        return made[-1]
    yield build
    for p in made:
        p.deleteLater()


def sort_once(place):
    config = Config.load(place / "config.json")
    return apply(build_plan(config, deep=True), config, dry_run=False)


def test_empty_history_says_so_and_locks_the_button(history_page, place, said):
    p = history_page()
    assert p.ops == [] and p.table.rowCount() == 0 and not p.undo_btn.isEnabled()
    assert p.table.empty_title.text() == "Пока пусто"
    p._undo_selected()
    assert said == []
    p.config.downloads_path = str(place / "нет")
    p.reload()
    assert p.table.empty_title.text() == "Папка не найдена"


def test_history_shows_the_sort_and_returns_it(history_page, place, said):
    before = names(place / "загрузки")
    sort_once(place)
    undone = []
    p = history_page(lambda: undone.append(1))
    assert p.table.item(0, 1).text() == "2" and p.details.rowCount() == 2
    assert p.details.item(0, 0).text() == "клип.mp4" and p.details.item(0, 1).text().endswith("клип.mp4")
    p.undo_btn.click()
    assert names(place / "загрузки") == before and p.ops == [] and not p.undo_btn.isEnabled()
    assert said[-1][0] == "ok" and "2 файла" in said[-1][1] and undone == [1]


def test_undoing_the_older_sort_first_keeps_the_newer_one(history_page, place):
    root = place / "загрузки"
    sort_once(place)
    (root / "отчёт новый.pdf").write_text("два", encoding="utf-8")
    sort_once(place)
    p = history_page()
    assert len(p.ops) == 2 and p.ops[0].when >= p.ops[1].when
    p.table.selectRow(1)
    p._undo_selected()
    assert any(e["dst"].endswith("отчёт новый.pdf") for op in p.ops for e in op.entries)


def test_an_unreadable_log_is_named(history_page, place):
    sort_once(place)
    log = next((place / "загрузки" / ".sorter").glob("undo_*.json"))
    log.write_text("{оборвалось", encoding="utf-8")
    p = history_page()
    assert p.ops == [] and "Не читается журналов: 1" in p.hint.text() and log.name in p.hint.toolTip()


def test_undo_speaks_up_when_there_is_nothing_to_return(history_page, place, said):
    sort_once(place)
    (place / "загрузки/Медиа/Videos/клип.mp4").unlink()
    p = history_page()
    p._undo_selected()
    assert said[-1][0] == "warn" and "клип.mp4" in said[-1][2]


def test_undo_that_failed_whole_is_an_error(history_page, place, said, monkeypatch):
    sort_once(place)
    p = history_page()
    monkeypatch.setattr("sorter.history.undo_operation", lambda *a: (_ for _ in ()).throw(OSError("занят")))
    p._undo_selected()
    assert said[-1][0] == "error" and said[-1][2] == "занят"


def test_details_survive_a_row_that_is_gone(history_page, place):
    sort_once(place)
    p = history_page()
    for row in (-1, 99):
        p._show_details(row)
        assert p.details.rowCount() == 0


def test_history_in_the_window_follows_the_folder_and_the_plan(win, place, make):
    win.find()
    win.do_apply()
    fresh = make()
    fresh.open_page("history")
    assert len(fresh.pages["history"].ops) == 1
    fresh.pages["history"].undo_btn.click()
    assert names(place / "загрузки") == {"клип.mp4", "отчёт.pdf"}
    assert fresh.table.rowCount() == 0, "возврат из истории запустил поиск"
    (place / "вторая").mkdir()
    fresh.path_edit.setText(str(place / "вторая"))
    fresh.open_page("history")
    assert fresh.pages["history"].ops == []


# --- правила -----------------------------------------------------------------------------------------

@pytest.fixture
def rules(app, place):
    made = RulesPage(Config.load(place / "config.json"), ["клип.mp4", "видео-урок.mp4", "рецепт борща.pdf"])
    yield made
    made.deleteLater()


def typed(monkeypatch, text, ok=True):
    monkeypatch.setattr(ui_rules.QInputDialog, "getText", staticmethod(lambda *a, **k: (text, ok)))


def test_rules_list_program_categories(rules):
    assert rules.category_names() == ["Медиа", "Документы"]
    assert rules.selected() == "Медиа" and rules.word_names() == ["клип"]
    assert rules.words_title.text() == "Слова категории «Медиа»"


def test_a_category_is_added_marked_and_undone(rules, monkeypatch):
    typed(monkeypatch, "Рецепты", ok=False)
    rules.add_category()
    assert rules.edits == ur.empty() and not rules.undo_btn.isEnabled()
    typed(monkeypatch, "Рецепты")
    rules.add_category()
    assert rules.category_names()[-1] == rules.selected() == "Рецепты"
    marks = [not rules.cats.item(r).icon().isNull() for r in range(3)]
    assert marks == [False, False, True]
    rules.undo_btn.click()
    assert rules.edits == ur.empty() and "Рецепты" not in rules.category_names()
    assert not rules.undo_btn.isEnabled()
    rules.undo_change()


def test_a_refused_name_is_explained(rules, monkeypatch):
    typed(monkeypatch, "медиа" if os.name == "nt" else "Медиа")
    rules.add_category()
    assert "уже есть" in rules.hint.text() and rules.edits == ur.empty()


def test_word_preview_counts_files_it_would_take(rules, monkeypatch):
    rules.word_edit.setText("видео")
    assert rules.hint.text() == "Заберёт из плана: 1 (Others: 1)."
    rules.word_edit.setText("zzz")
    assert rules.hint.text() == "В текущем плане таких файлов нет."
    rules.word_edit.setText("отчёт")
    assert "уже есть в категории «Документы»" in rules.hint.text()
    typed(monkeypatch, "Рецепты")
    rules.add_category()
    rules.word_edit.setText("рецепт")
    rules.add_word()
    rules.word_edit.setText("борщ")
    assert rules.hint.text() == "В плане 1 файл с этим словом, но едет он туда же"


def test_add_and_remove_a_word(rules):
    assert not rules.remove_word_btn.isEnabled()
    rules.word_edit.setText("видео")
    QTest.keyClick(rules.word_edit, Qt.Key.Key_Return)
    assert "видео" in rules.word_names() and rules.word_edit.text() == ""
    assert rules.is_mine("видео") and not rules.is_mine("клип")
    rules.select_word("видео")
    rules.remove_word_btn.click()
    assert rules.edits == ur.empty()


def test_rename_and_remove_a_category(rules, monkeypatch):
    typed(monkeypatch, "Видео")
    rules.rename_category()
    assert rules.category_names() == ["Видео", "Документы"] and rules.selected() == "Видео"
    rules.remove_category()
    rules.remove_category()
    assert "последняя" in rules.hint.text() and rules.category_names() == ["Документы"]


def test_rules_in_the_window_are_saved_at_once_and_rebuild_the_plan(win, place, monkeypatch):
    path = ur.path_for(place / "config.json")
    win.open_page("rules")
    page = win.pages["rules"]
    assert not path.exists()
    typed(monkeypatch, "Рецепты")
    page.add_category()
    assert "Рецепты" in ur.read(path, [])[0]["categories"] and win.table.rowCount() == 0, "правка запустила поиск"
    win.find()
    page.word_edit.setText("отчёт")
    page.select("Документы")
    page.select_word("отчёт")
    page.remove_word()
    page.select("Рецепты")
    page.word_edit.setText("отчёт")
    page.add_word()
    assert {mv.src.name: mv.dst.parent.parent.name for mv in win.moves}["отчёт.pdf"] == "Рецепты"
    win.open_page("rules")
    assert page.names == ["клип.mp4", "отчёт.pdf"]
    win.set_file_rule("клип.mp4", "Документы")      # правило из меню строки: страница строится заново
    win.open_page("rules")
    assert win.pages["rules"] is not page and win.pages["rules"].edits["files"] == {"клип.mp4": "Документы"}


def test_rules_that_were_not_written_stay_as_in_the_file(win, monkeypatch):
    win.open_page("rules")
    page = win.pages["rules"]
    monkeypatch.setattr(ui_qt.user_rules, "write", lambda *a: (_ for _ in ()).throw(OSError("нет места")))
    page.word_edit.setText("видео")
    page.add_word()
    assert "видео" not in page.word_names() and win.banner.kind == "error"


# --- справка -------------------------------------------------------------------------------------------

def test_a_path_in_the_help_is_never_cut_at_the_drive(app):
    """«D:» в конце строки и «\\Проекты» в начале следующей: при любой ширине такого разрыва нет."""
    font = QLabel().font()
    seen = 0
    for text in (source for _, _, paragraphs in ui_help.SECTIONS for source in paragraphs):
        for line in (text, RU.get(text, text)):
            whole = ui_help.whole_paths(line)
            assert whole.replace("\u2060", "") == line
            for width in range(60, 900, 4):
                layout = QTextLayout(whole, font)
                layout.beginLayout()
                while (row := layout.createLine()).isValid():
                    row.setLineWidth(width)
                    cut = row.textStart() + row.textLength()
                    if 0 < cut < len(whole) and whole[:cut].rstrip("\u2060").endswith(":"):
                        assert not whole[cut:].lstrip("\u2060").startswith("\\"), (width, line)
                    seen += "\u2060" in whole
                layout.endLayout()
    assert seen > 50


def test_help_covers_every_page_and_key(win):
    sections = {key for key, *_ in ui_help.SECTIONS}
    assert {key for key, *_ in ui_qt.PAGES} - {"help"} <= sections
    win.show()
    for key, *_ in ui_qt.PAGES[:-1]:
        win.open_page(key)
        win.show_help()
        QTest.qWait(30)
        page = win.pages["help"]
        bar = page.area.verticalScrollBar()
        assert bar.value() == min(max(0, page.cards[key].y() - 4), bar.maximum()), key
    words = " ".join(l.text() for l in win.pages["help"].findChildren(QLabel))
    for keys, *_ in ui_help.SHORTCUTS:
        assert keys.replace("Return", "Enter") in words
    for name in ("Найти файлы", "Переместить", "Вернуть файлы", "Не трогать этот файл", "Переразложить старое"):
        assert name in words, f"в справке нет «{name}»"
