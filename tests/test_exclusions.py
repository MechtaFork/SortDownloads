"""Законы исключений (П-782): что под исключением, то не двигается никогда и никаким путём.

Алексей 20.12: «сортировщик загрузок сново перемещает claude mem zip, я же просил вписать в
исключения». Исключение дважды вписывали в rules.json, и дважды его стирало обновление.
"""
import json
import os
import shutil
import string
import unicodedata
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings as hyp, strategies as st

import main
from sorter import exclusions as ex, history, settings
from sorter.config import Config
from sorter.mover import apply, undo
from sorter.planner import Move, build_plan
from sorter.scanner import covered, kept_by_exclusions, reachable, scan

ROOT = Path(__file__).resolve().parent.parent
RULES = {
    "categories": {"Медиа": ["клип", "claudemem"], "Учёба": ["отчёт"]},
    "type_map": {"Videos": ["mp4"], "Archives": ["zip"], "Documents": ["pdf", "txt"]},
    "managed_folders": ["Медиа", "Учёба", "Videos", "Archives", "Documents", "Others", "Misc"],
    "ignore": list(ex.SHIPPED_IGNORE),
    "fallback_category": "Others",
    "fallback_type": "Misc",
}


def write(path: Path, data) -> Path:
    path.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False),
                    encoding="utf-8")
    return path


@pytest.fixture
def home(tmp_path):
    """Папка программы и загрузки рядом."""
    downloads = tmp_path / "загрузки"
    downloads.mkdir()
    write(tmp_path / "rules.json", RULES)
    write(tmp_path / "config.json", {"downloads_path": str(downloads)})
    return tmp_path


def put(root: Path, *names: str) -> None:
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")


def tree(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_text(encoding="utf-8")
            for p in root.rglob("*") if p.is_file() and ".sorter" not in p.parts}


def load(home: Path, **changes) -> Config:
    config = Config.load(home / "config.json")
    for key, value in changes.items():
        setattr(config, key, value)
    return config


def saved(home: Path) -> dict:
    return json.loads((home / "config.json").read_text(encoding="utf-8"))


# --- что подходит под запись ---------------------------------------------------

@pytest.mark.parametrize("entry,inside,outside", [
    ("ClaudeMem*.zip", ["ClaudeMem.zip", "claudemem-2.ZIP", "Медиа/Archives/ClaudeMem (1).zip"],
     ["ClaudeMem.txt", "мой ClaudeMem.zip", "ClaudeMem.zip.txt"]),
    ("отчёт.pdf", ["отчёт.pdf", "Учёба/Documents/ОТЧЁТ.pdf"], ["отчёт (1).pdf", "новый отчёт.pdf"]),
    ("Учёба\\", ["Учёба/Documents/a.pdf", "учёба/b.txt"], ["Учёба.pdf", "Учёба"]),
    ("Учёба", ["Учёба/Documents/a.pdf", "Учёба"], ["Учёба.pdf"]),
    ("Учё*", ["Учёба.pdf"], ["Учёба/Documents/a.pdf"]),
    ("Учё*\\", ["Учёба/Documents/a.pdf"], ["Учёба.pdf"]),
    ("файл [1].zip", ["файл [1].zip"], ["файл 2.zip"]),
    ("[ab]*.zip", ["a1.zip", "[ab]x.zip"], ["c1.zip"]),
    ("файл?.txt", ["файл1.txt", "файлß.txt"], ["файл.txt", "файл12.txt"]),
    ("STRAẞE.pdf", ["straße.pdf"], ["strasse.pdf"]),
    ("İ?.zip", ["İ1.zip"], ["i1.zip"]),
    ("Учёба/Documents/*.pdf", ["Учёба/Documents/a.pdf"], ["a.pdf", "Учёба/a.pdf", "Учёба/Documents/x/a.pdf",
                                                       "Учёба/Documents/папка.pdf/a.txt"]),
    ("Учёба\\Documents", ["Учёба/Documents/a.pdf"], ["Учёба/a.pdf", "Медиа/Documents/a.pdf"]),
    ('"отчёт.pdf" ', ["отчёт.pdf"], ["отчёт.txt"]),
])
def test_what_an_entry_covers(home, entry, inside, outside):
    downloads = home / "загрузки"
    guard = ex.matcher(load(home, exclusions=[entry]))
    assert [n for n in inside if guard.file(downloads / n) != entry] == []
    assert [n for n in outside if guard.file(downloads / n) is not None] == []


def test_full_path_to_a_folder_covers_only_that_folder(home):
    downloads = home / "загрузки"
    entry = ex.for_folder(downloads / "Учёба", load(home))
    guard = ex.matcher(load(home, exclusions=[entry]))
    assert guard.file(downloads / "Учёба" / "x" / "a.pdf") == entry
    assert guard.folder(downloads / "Учёба") == entry
    assert guard.file(downloads / "Медиа" / "Учёба" / "a.pdf") is None
    assert guard.folder(downloads) is None
    # Тот же путь другими косыми, в другом регистре и с приставкой длинного пути.
    for spelling in (entry.replace("\\", "/"), entry.upper(), "\\\\?\\" + str(downloads / "Учёба")):
        assert ex.matcher(load(home, exclusions=[spelling])).file(downloads / "Учёба" / "a.pdf"), spelling


def test_a_folder_reached_by_another_road_is_still_excluded(home):
    """Папка загрузок указана через ссылку, а исключение выбрано по настоящему пути - и наоборот."""
    downloads = home / "загрузки"
    (downloads / "Учёба").mkdir()
    link = home / "ссылка"
    try:
        import _winapi
        _winapi.CreateJunction(str(downloads), str(link))
    except (ImportError, OSError):
        pytest.skip("ссылку на папку здесь не создать")
    put(downloads, "Учёба/a.pdf")
    real, linked = str(downloads / "Учёба") + os.sep, str(link / "Учёба") + os.sep
    assert ex.matcher(load(home, exclusions=[real], downloads_path=str(link))).file(link / "Учёба" / "a.pdf")
    assert ex.matcher(load(home, exclusions=[linked])).file(downloads / "Учёба" / "a.pdf")


def test_two_ways_to_write_one_letter_are_one_name(home):
    for form in ("NFC", "NFD"):
        for other in ("NFC", "NFD"):
            entry, name = unicodedata.normalize(form, "Мой йод.pdf"), unicodedata.normalize(other, "мой Йод.pdf")
            assert ex.matcher(load(home, exclusions=[entry])).file(home / "загрузки" / name)


@pytest.mark.parametrize("bad", ["", "  ", '""', "\\", "a|b", "a<b", "a:b", "..\\x", ".", "C:\\a:b\\"])
def test_useless_entries_are_refused_with_a_reason(bad):
    assert ex.problem(bad)
    with pytest.raises(ValueError):
        ex.add([], bad)


def test_the_same_entry_is_not_added_twice():
    entries = ex.add([], "ClaudeMem*.zip")
    with pytest.raises(ValueError):
        ex.add(entries, ' "claudemem*.ZIP"')
    assert ex.remove(entries, "CLAUDEMEM*.zip") == []


def test_the_sorted_folder_itself_cannot_be_excluded(home):
    with pytest.raises(ValueError):
        ex.for_folder(str(home / "загрузки") + "\\", load(home))


NAME = st.text(alphabet=string.ascii_letters + string.digits + " .-_()[]{}!#%&'+,;=@^`~йёЙЁßİ", min_size=1,
               max_size=24).filter(lambda s: s.strip(" .") and not s.endswith((" ", ".")))


@hyp(max_examples=400, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(name=NAME)
def test_a_picked_file_is_always_covered(home, name):
    """«Файл…» и «Не трогать» в плане: каким бы ни было имя, запись накрывает именно этот файл."""
    path = home / "загрузки" / name
    entry = ex.for_file(path)
    assert ex.problem(entry) == ""
    assert ex.matcher(load(home, exclusions=[entry])).file(path) is not None


@hyp(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(name=NAME, pattern=st.text(alphabet="abß[]*?!-.zip", min_size=1, max_size=8))
def test_what_the_old_ignore_covered_stays_covered(home, name, pattern):
    """Перенесённая из rules.json запись защищает не меньше, чем защищала там."""
    from sorter.scanner import _is_ignored
    if "İ" in name:
        return      # прежняя версия считала её за два знака, файловая система - за один
    if ex.problem(pattern) or not _is_ignored(name, [pattern]):
        return
    assert ex.matcher(load(home, exclusions=[pattern])).file(home / "загрузки" / name) is not None


# --- не двигается никаким путём --------------------------------------------------

FILES = ["клип.mp4", "отчёт.pdf", "ClaudeMem.zip", "ClaudeMemPc.zip", "Медиа/Videos/отчёт старый.pdf",
         "Others/Misc/клип.mp4", "Учёба/Documents/ClaudeMem (1).zip", "Чужая/клип.mp4"]
ENTRIES = ["ClaudeMem*.zip", "клип.mp4", "Учёба\\", "*.pdf", "Медиа", "Others\\Misc", "Медиа\\Videos\\*.pdf"]


def protected(config, root) -> dict:
    guard = ex.matcher(config)
    return {n: t for n, t in tree(root).items() if guard.file(root / n) is not None}


@hyp(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(files=st.sets(st.sampled_from(FILES), min_size=1), entries=st.sets(st.sampled_from(ENTRIES)),
       later=st.sampled_from(ENTRIES), deep=st.booleans())
def test_an_excluded_file_never_moves(home, files, entries, later, deep):
    """Обычный запуск, разбор старого, повторный запуск, отмена и исключение, добавленное посреди.

    Проверяем не план, а диск: после каждого шага каждый защищённый файл лежит где лежал.
    """
    root = home / "загрузки"
    shutil.rmtree(root)
    root.mkdir()
    put(root, *files)
    config = load(home, exclusions=sorted(entries))

    before = protected(config, root)
    first = apply(build_plan(config, deep=deep), config, dry_run=False)
    assert protected(config, root).items() >= before.items()
    assert not first.errors, first.errors

    # Повторный запуск с той же глубиной и с другой.
    for again in (deep, not deep):
        apply(build_plan(config, deep=again), config, dry_run=False)
        assert protected(config, root).items() >= before.items()

    # Исключение добавили, когда план уже показан: перенос обязан его уважать.
    put(root, "клип.mp4", "ClaudeMem.zip")
    stale = build_plan(config, deep=True)
    config.exclusions = [*config.exclusions, later]
    before = protected(config, root)
    apply(stale, config, dry_run=False)
    assert protected(config, root).items() >= before.items()

    # Отмена всех сортировок подряд.
    for op in history.list_operations(root):
        history.undo_operation(op, config)
        assert protected(config, root).items() >= before.items()


def test_the_gate_stops_a_move_the_plan_should_not_have_had(home):
    """`apply` проверяет сам: новый путь переноса, который забудет про исключения, не пройдёт."""
    root = home / "загрузки"
    put(root, "ClaudeMem.zip", "клип.mp4")
    config = load(home, exclusions=["ClaudeMem*.zip"])
    moves = [Move(root / n, root / "Медиа" / n) for n in ("ClaudeMem.zip", "клип.mp4")]
    result = apply(moves, config, dry_run=False)
    assert (root / "ClaudeMem.zip").exists() and (root / "Медиа" / "клип.mp4").exists()
    assert result.moved == 1 and result.skipped == 1 and not result.errors
    assert result.kept == [(str(root / "ClaudeMem.zip"), "ClaudeMem*.zip")]


def test_undo_leaves_an_excluded_file_and_can_finish_later(home):
    root = home / "загрузки"
    put(root, "клип.mp4", "отчёт.pdf")
    config = load(home)
    apply(build_plan(config), config, dry_run=False)
    config.exclusions = ["клип.mp4"]
    op = history.list_operations(root)[0]
    notes = history.undo_operation(op, config)
    assert (root / "отчёт.pdf").exists() and (root / "Медиа" / "Videos" / "клип.mp4").exists()
    assert len(notes) == 1 and "клип.mp4" in notes[0][1]
    # Исключение убрали - оставшееся в журнале можно вернуть.
    config.exclusions = []
    assert history.undo_operation(history.list_operations(root)[0], config) == []
    assert (root / "клип.mp4").exists() and history.list_operations(root) == []


def test_undo_does_not_move_a_folder_with_an_excluded_file_inside(home):
    """Журналы старых версий помнят переносы целых папок."""
    root = home / "загрузки"
    put(root, "Медиа/проект/глубже/ClaudeMem.zip")
    log = write(root / "undo.json", [{"src": str(root / "проект"), "dst": str(root / "Медиа" / "проект")}])
    for entry in ("ClaudeMem*.zip", "глубже\\"):
        assert undo(log, load(home, exclusions=[entry]))
        assert (root / "Медиа" / "проект" / "глубже" / "ClaudeMem.zip").exists(), entry
    assert undo(log, load(home)) == []
    assert (root / "проект" / "глубже" / "ClaudeMem.zip").exists()


def test_nothing_is_put_into_an_excluded_folder(home):
    root = home / "загрузки"
    put(root, "клип.mp4", "отчёт.pdf")
    held = []
    config = load(home, exclusions=["Медиа\\"])
    moves = build_plan(config, held=held)
    assert [m.src.name for m in moves] == ["отчёт.pdf"]
    assert held == [root / "клип.mp4"]
    apply([Move(root / "клип.mp4", root / "Медиа" / "Videos" / "клип.mp4")], config, dry_run=False)
    assert (root / "клип.mp4").exists()


def test_an_excluded_empty_folder_is_not_cleaned_up(home):
    root = home / "загрузки"
    put(root, "Others/Misc/клип.mp4")
    config = load(home)
    moves = build_plan(config, deep=True)
    config.exclusions = ["Others"]
    result = apply(moves, config, dry_run=False)
    assert result.moved == 0
    config.exclusions = [str(root / "Others" / "Misc") + "\\"]
    from sorter.mover import _cleanup_emptied
    (root / "Others" / "Misc" / "клип.mp4").unlink()
    _cleanup_emptied([{"src": str(root / "Others" / "Misc" / "клип.mp4"), "dst": ""}], config)
    assert (root / "Others" / "Misc").is_dir()
    config.exclusions = []
    _cleanup_emptied([{"src": str(root / "Others" / "Misc" / "клип.mp4"), "dst": ""}], config)
    assert not (root / "Others").exists()


def test_an_excluded_folder_is_not_even_opened(home, monkeypatch):
    """Внутри может быть сто тысяч файлов или нет прав: обход туда не заходит и не жалуется."""
    root = home / "загрузки"
    put(root, "Медиа/Videos/клип.mp4", "Учёба/Documents/отчёт.pdf")
    config = load(home, exclusions=["Медиа\\", "Documents\\"])
    opened, real = [], Path.iterdir
    monkeypatch.setattr(Path, "iterdir", lambda self: opened.append(self.name) or real(self))
    scan(root, config, deep=True)
    assert "Учёба" in opened and "Медиа" not in opened and "Documents" not in opened


def test_the_3d_folder_obeys_too(home):
    outer = home / "All_3d"
    put(outer, "деталь.stl", "ваза.stl", "stl/старое.obj")
    config = load(home, exclusions=["деталь.stl", "старое.obj"],
                  external_3d={"enabled": True, "path": str(outer), "extensions": ["stl", "obj"]})
    assert [m.src.name for m in build_plan(config, deep=True)] == ["ваза.stl"]
    config.exclusions = [str(outer / "stl") + "\\"]
    held = []
    assert build_plan(config, deep=True, held=held) == [] or "stl" not in {
        m.dst.parent.name for m in build_plan(config, deep=True)}
    assert {p.name for p in held} == {"деталь.stl", "ваза.stl"}


def test_the_console_obeys_and_says_so(home, monkeypatch, capsys):
    root = home / "загрузки"
    put(root, "ClaudeMem.zip", "клип.mp4", "Others/Misc/ClaudeMem2.zip")
    write(home / "config.json", {"downloads_path": str(root), "exclusions": ["ClaudeMem*.zip"]})
    monkeypatch.setattr(main, "CONFIG_PATH", home / "config.json")
    main.run_cli(None, True, None, True)
    out = capsys.readouterr().out
    assert "под исключениями: 2" in out
    assert (root / "ClaudeMem.zip").exists() and (root / "Others/Misc/ClaudeMem2.zip").exists()
    assert (root / "Медиа/Videos/клип.mp4").exists()


# --- обновление программы -------------------------------------------------------

def update_like_the_installer(home: Path, rules=None) -> None:
    """Ровно то, что делает установщик 5.0: кладёт рядом новые правила. Настройки не трогает."""
    write(home / settings.UPDATE_FILENAME, rules or RULES)


def test_handwritten_exclusions_survive_the_update(home):
    """Главный закон: ClaudeMem*.zip, вписанный руками в rules.json 4.3.0, переживает обновление."""
    root = home / "загрузки"
    put(root, "ClaudeMem.zip", "ClaudeMem (1).zip", "клип.mp4")
    write(home / "rules.json", {**RULES, "ignore": [*ex.SHIPPED_IGNORE, "ClaudeMem*.zip"]})
    fresh = {**RULES, "categories": {**RULES["categories"], "Новая": ["новое"]}}
    for _ in range(3):   # обновились трижды подряд, запуская программу каждый раз
        update_like_the_installer(home, fresh)
        config = load(home)
        assert ex.contains(config.exclusions, "ClaudeMem*.zip")
        config.settle(home / "config.json")
        assert saved(home)["exclusions"] == ["ClaudeMem*.zip"]
        assert not (home / settings.UPDATE_FILENAME).exists()
        rules = json.loads((home / "rules.json").read_text(encoding="utf-8"))
        assert rules == fresh, "новые правила не доехали"
        config = load(home)
        assert config.exclusions == ["ClaudeMem*.zip"] and "Новая" in config.categories
        assert [m.src.name for m in build_plan(config)] == ["клип.mp4"]
    assert json.loads((home / settings.PREVIOUS_FILENAME).read_text(encoding="utf-8")) == fresh


def test_two_updates_without_a_start_between_them_lose_nothing(home):
    write(home / "rules.json", {**RULES, "ignore": ["ClaudeMem*.zip"]})
    update_like_the_installer(home)
    update_like_the_installer(home)
    config = load(home)
    config.settle(home / "config.json")
    assert load(home).exclusions == ["ClaudeMem*.zip"]


def test_nothing_is_lost_if_the_settings_cannot_be_written(home, monkeypatch):
    """Не записалось - старые правила остаются на месте, и перенос повторится при следующем запуске."""
    write(home / "rules.json", {**RULES, "ignore": ["ClaudeMem*.zip"]})
    update_like_the_installer(home)
    config = load(home)
    with monkeypatch.context() as m:
        m.setattr(settings, "write_atomic", lambda *a: (_ for _ in ()).throw(OSError("нет места")))
        config.settle(home / "config.json")
    assert (home / settings.UPDATE_FILENAME).exists()
    again = load(home)
    assert again.exclusions == ["ClaudeMem*.zip"]
    again.settle(home / "config.json")
    assert saved(home)["exclusions"] == ["ClaudeMem*.zip"]


def test_an_update_cut_in_the_middle_finishes_on_the_next_start(home):
    write(home / "config.json", {"downloads_path": str(home / "загрузки"), "exclusions": ["x.zip"]})
    os.replace(home / "rules.json", home / settings.PREVIOUS_FILENAME)
    update_like_the_installer(home)
    config = load(home)
    assert config.categories and not config.problems, config.problems
    config.settle(home / "config.json")
    assert (home / "rules.json").exists() and load(home).exclusions == ["x.zip"]


def test_a_broken_update_does_not_replace_working_rules(home):
    write(home / settings.UPDATE_FILENAME, "{оборвалось")
    config = load(home)
    assert config.categories and config.problems
    config.needs_save = True
    config.settle(home / "config.json")
    assert json.loads((home / "rules.json").read_text(encoding="utf-8")) == RULES


def test_an_exclusion_removed_in_the_window_does_not_come_back(home):
    """Запись из rules.json берётся один раз: убрали в окне - значит, убрали."""
    put(home / "загрузки", "ClaudeMem.zip")
    write(home / "rules.json", {**RULES, "ignore": ["*.part", "ClaudeMem*.zip"]})
    config = load(home)
    config.settle(home / "config.json")
    config.exclusions = []
    config.save(home / "config.json")
    config = load(home)
    assert config.exclusions == [] and config.ignore == ["*.part"]
    assert [m.src.name for m in build_plan(config)] == ["ClaudeMem.zip"]
    # А после обновления, где записи в правилах уже нет, вписать её снова можно.
    write(home / "rules.json", RULES)
    config = load(home)
    config.save(home / "config.json")
    write(home / "rules.json", {**RULES, "ignore": ["ClaudeMem*.zip"]})
    assert load(home).exclusions == ["ClaudeMem*.zip"]


def test_ignore_written_into_config_by_hand_works_too(home):
    write(home / "config.json", {"downloads_path": str(home / "загрузки"), "ignore": ["ClaudeMem*.zip"]})
    assert load(home).exclusions == ["ClaudeMem*.zip"]


def test_shipped_rules_carry_no_personal_exclusions_and_are_all_known():
    rules = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
    assert ex.by_hand(rules["ignore"]) == [], "новый шаблон программы допиши в SHIPPED_IGNORE"


def test_installer_and_portable_never_ship_what_belongs_to_the_person():
    """Установщик не кладёт ни rules.json поверх старого, ни файлов человека."""
    iss = (ROOT / "installer.iss").read_text(encoding="utf-8-sig")
    lines = [l for l in iss.splitlines() if l.strip().startswith("Source:")]
    assert any(f'DestName: "{settings.UPDATE_FILENAME}"' in l for l in lines)
    for line in lines:
        assert "config" not in line and "my_rules" not in line and "overrides" not in line, line
        assert "rules.json" not in line or "DestName" in line, line
    build = (ROOT / "tools" / "build.ps1").read_text(encoding="utf-8-sig")
    assert settings.UPDATE_FILENAME in build


# --- файл настроек ---------------------------------------------------------------

def test_protected_folders_are_read_at_last(home):
    """П-455: `protected_folders` в config.json никто не читал - папка под защитой её не имела."""
    root = home / "загрузки"
    put(root, "Учёба/Documents/клип.mp4", "Медиа/Archives/смета.pdf")
    write(home / "config.json", {"downloads_path": str(root),
                                 "protected_folders": ["Учёба", "Downloads", "", 5], "folder_bucket": "_Папки"})
    config = load(home)
    assert config.exclusions == ["Учёба\\"]
    assert [m.src.name for m in build_plan(config, deep=True)] == ["смета.pdf"]
    config.settle(home / "config.json")
    data = saved(home)
    assert data["exclusions"] == ["Учёба\\"] and "protected_folders" not in data
    assert data["folder_bucket"] == "_Папки"


def test_a_broken_config_does_not_lose_exclusions(home):
    """Битый файл: исключения берутся из копии, об этом сказано, испорченный файл цел."""
    root = home / "загрузки"
    put(root, "ClaudeMem.zip", "клип.mp4")
    config = load(home, exclusions=["ClaudeMem*.zip"])
    config.save(home / "config.json")
    write(home / "config.json", '{"downloads_path": "')
    config = load(home)
    assert config.exclusions == ["ClaudeMem*.zip"] and config.downloads_path == str(root)
    assert any(settings.BACKUP_FILENAME in p for p in config.problems)
    config.save(home / "config.json")
    assert (home / "config.json").read_text(encoding="utf-8") == '{"downloads_path": "'
    assert [m.src.name for m in build_plan(config)] == ["клип.mp4"]


@pytest.mark.parametrize("text", ["{", "[1]", "", '{"exclusions": 5}', '{"exclusions": {"a": 1}}'])
def test_unreadable_exclusions_without_a_copy_stop_every_move(home, text):
    root = home / "загрузки"
    put(root, "клип.mp4")
    moves = build_plan(load(home))
    write(home / "config.json", text)
    config = load(home, downloads_path=str(root))
    assert config.exclusions_unknown and config.problems
    assert build_plan(config) == []
    result = apply(moves, config, dry_run=False)
    assert result.blocked and result.moved == 0 and (root / "клип.mp4").exists()
    log = write(home / "undo.json", [{"src": str(root / "x.mp4"), "dst": str(root / "клип.mp4")}])
    assert undo(log, config) and (root / "клип.mp4").exists()
    config.save(home / "config.json")
    assert (home / "config.json").read_text(encoding="utf-8") == text, "чужой текст затёрт"
    # «Начать заново» убирает файл в сторону, а не стирает.
    config.start_over(home / "config.json")
    assert (home / "config.broken.json").read_text(encoding="utf-8") == text
    assert not load(home).exclusions_unknown


def test_starting_over_twice_keeps_both_broken_files(home):
    for n, name in ((1, "config.broken.json"), (2, "config.broken-2.json")):
        write(home / "config.json", "{" * n)
        load(home).start_over(home / "config.json")
        assert (home / name).read_text(encoding="utf-8") == "{" * n
    assert settings.set_aside(home / "нет.json") is None


def test_a_missing_list_is_restored_from_the_copy(home):
    config = load(home, exclusions=["ClaudeMem*.zip"])
    config.save(home / "config.json")
    write(home / "config.json", {"downloads_path": str(home / "загрузки")})
    config = load(home)
    assert config.exclusions == ["ClaudeMem*.zip"] and config.notices
    (home / "config.json").unlink()
    assert load(home).exclusions == ["ClaudeMem*.zip"]
    # А пустой список - решение человека, и копия его не отменяет.
    write(home / "config.json", {"downloads_path": "x", "exclusions": []})
    assert load(home).exclusions == []


def test_bad_entries_are_named_and_kept_out_of_the_way(home):
    write(home / "config.json", {"downloads_path": "x", "exclusions": ["a|b", 7, "ok.zip", "OK.zip", ""]})
    config = load(home)
    assert config.exclusions == ["a|b", "ok.zip"]
    assert sum("a|b" in p or "«7»" in p for p in config.problems) == 2
    assert ex.matcher(config).file(Path("ok.zip")) == "ok.zip"
    write(home / "config.json", {"downloads_path": "x", "exclusions": "ClaudeMem*.zip"})
    assert load(home).exclusions == ["ClaudeMem*.zip"]


def test_an_open_window_does_not_erase_what_was_typed_into_the_file(home):
    """Окно открыто с утра, исключение вписали в config.json днём, окно закрыли вечером."""
    path = home / "config.json"
    config = load(home, exclusions=["a.zip", "b.zip"])
    config.save(path)
    config.exclusions = ["b.zip", "из окна.zip"]
    write(path, {**saved(home), "exclusions": ["a.zip", "b.zip", "руками.zip"], "заметка": 1})
    config.save(path)
    assert saved(home)["exclusions"] == ["b.zip", "руками.zip", "из окна.zip"]
    assert saved(home)["заметка"] == 1
    write(path, {**saved(home), "exclusions": ["ещё.zip"]})
    config.refresh_exclusions(path)
    assert config.exclusions == ["ещё.zip"]


def test_a_file_broken_while_the_window_was_open_is_left_alone(home):
    path = home / "config.json"
    config = load(home, exclusions=["a.zip"])
    write(path, "{правлю")
    config.refresh_exclusions(path)
    assert config.exclusions == ["a.zip"]
    config.save(path)
    assert path.read_text(encoding="utf-8") == "{правлю"
    assert load(home).exclusions == ["a.zip"]


def test_a_failed_write_leaves_the_old_file(home, monkeypatch):
    path = home / "config.json"
    before = path.read_text(encoding="utf-8")
    monkeypatch.setattr(settings.os, "replace", lambda *a: (_ for _ in ()).throw(OSError("занят")))
    with pytest.raises(OSError):
        load(home).save(path)
    assert path.read_text(encoding="utf-8") == before
    assert not list(home.glob("*.tmp"))


# --- что показывает окно ----------------------------------------------------------

def test_covered_shows_the_files_the_entry_protects_now(home):
    root = home / "загрузки"
    put(root, "ClaudeMem.zip", "Others/Misc/ClaudeMem2.zip", "клип.mp4", "Чужая/a.txt", "Чужая/б/c.txt",
        "ClaudeMem.zip.part")
    config = load(home)
    files = reachable(config)
    names = lambda entry: {p.name for p in covered(entry, files, config)}
    assert names("ClaudeMem*.zip") == {"ClaudeMem.zip", "ClaudeMem2.zip"}
    assert names("Чужая\\") == {"a.txt", "c.txt"}
    assert names(str(root / "Others") + "\\") == {"ClaudeMem2.zip"}
    assert names("нет такого") == set()
    outside = home / "другое"
    put(outside, "z.txt")
    assert names(str(outside) + "\\") == {"z.txt"}


def test_a_huge_folder_is_not_listed_whole(home, monkeypatch):
    import sorter.scanner as scanner
    monkeypatch.setattr(scanner, "FOLDER_LIMIT", 5)
    put(home / "загрузки", *[f"Чужая/{n}.txt" for n in range(20)])
    config = load(home)
    assert len(covered("Чужая\\", reachable(config), config)) == 5


def test_covered_agrees_with_what_the_sort_leaves(home):
    root = home / "загрузки"
    put(root, *FILES)
    for entry in ENTRIES:
        config = load(home)
        files = reachable(config)
        shown = set(covered(entry, files, config)) & set(files)
        config.exclusions = [entry]
        assert set(files) - set(scan(root, config, deep=True)) == shown, entry
        assert set(kept_by_exclusions(config, deep=True)) == shown, entry


def test_rules_are_compiled_once_and_empty_files_are_not_searched(home, monkeypatch):
    """Три тысячи файлов разбирались 11 секунд: каждое слово правил собиралось заново на каждый файл."""
    from sorter import classifier
    classifier._word_pattern.cache_clear()
    root = home / "загрузки"
    put(root, *[f"файл {n}.pdf" for n in range(30)], *[f"заметка {n}.txt" for n in range(30)])
    asked = []
    real = classifier._in_text
    monkeypatch.setattr(classifier, "_in_text", lambda w, t: asked.append(t) or real(w, t))
    config = load(home)
    build_plan(config)
    words = sum(len(w) for w in config.categories.values())
    assert len(asked) == 30 * words, "слова искали и в файлах без текста, или по два раза"
    assert classifier._word_pattern.cache_info().misses == words
