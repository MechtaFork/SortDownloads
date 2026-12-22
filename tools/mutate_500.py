"""Мутанты на законы 5.0: исключения, настройки, окно, язык. Каждый обязан быть пойман тестами.

Работает на копии репозитория во временной папке: ни исходники, ни настоящие загрузки не трогаются.

    python tools/mutate_500.py            все
    python tools/mutate_500.py 10 20      с десятого по девятнадцатый (длинный прогон - кусками)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ["tests/test_exclusions.py"]
WINDOW = ["tests/test_window.py", "tests/test_pages.py"]
LOOK = ["tests/test_window_look.py", "tests/test_i18n.py"]
BUTTONS = ["tests/test_buttons.py"]

# (что сломано, файл, было, стало, чем ловить)
MUTANTS = [
    # --- исключённое не двигается никаким путём
    ("обход берёт исключённые файлы", "sorter/scanner.py", "            and matcher(config).file(entry) is None)", "            )", CORE),
    ("обход заходит в исключённую папку", "sorter/scanner.py", "              and matcher(config).folder(entry) is None):", "              ):", CORE),
    ("план кладёт в исключённую папку", "sorter/planner.py", "        if guard.folder(dst.parent) is not None:", "        if False:", CORE),
    ("план 3D кладёт в исключённую папку", "sorter/planner.py", "        if matcher(config).folder(dst.parent) is not None:", "        if False:", CORE),
    ("перенос не проверяет исключения", "sorter/mover.py", "        under = guard.guard(mv.src) or guard.folder(mv.dst.parent)", "        under = None", CORE),
    ("перенос не проверяет папку назначения", "sorter/mover.py", "        under = guard.guard(mv.src) or guard.folder(mv.dst.parent)", "        under = guard.guard(mv.src)", CORE),
    ("отмена двигает исключённое", "sorter/mover.py", "        under = guard.guard(dst) if guard is not None and dst.exists() else None", "        under = None", CORE),
    ("отмена папки не смотрит внутрь", "sorter/exclusions.py", "        if not os.path.isdir(path):\n            return self.file(path)", "        if True:\n            return self.file(path)", CORE),
    ("пустая исключённая папка удаляется", "sorter/mover.py", "        if guard.folder(folder) is not None:\n            continue", "        if False:\n            continue", CORE),
    ("неизвестные исключения не мешают переносу", "sorter/mover.py", "    if config.exclusions_unknown:\n        result.blocked", "    if False:\n        result.blocked", CORE),
    ("неизвестные исключения не мешают плану", "sorter/planner.py", "    if config.exclusions_unknown:\n        return []", "    if False:\n        return []", CORE),
    ("неизвестные исключения не мешают отмене", "sorter/mover.py", "    if config is not None and config.exclusions_unknown:", "    if False:", CORE),
    ("исключённый файл не назван", "sorter/mover.py", "            result.kept.append((str(mv.src), under))\n", "", CORE),
    # --- что подходит под запись
    ("регистр важен", "sorter/exclusions.py", '_lower(unicodedata.normalize("NFC", name)))', 'unicodedata.normalize("NFC", name))', CORE),
    ("ß считается за два знака", "sorter/exclusions.py", '    return "".join(low if len(low := c.lower()) == 1 else c for c in text)', "    return text.casefold()", CORE),
    ("й из двух знаков - другая буква", "sorter/exclusions.py", 'text = unicodedata.normalize("NFC", _lower(unicodedata.normalize("NFC", name)))', "text = _lower(name)", CORE),
    ("маска накрывает папки", "sorter/exclusions.py", "            return (self.folder or not self.wild) and any", "            return any", CORE),
    ("имя папки не накрывает содержимое", "sorter/exclusions.py", "            return (self.folder or not self.wild) and any", "            return self.folder and any", CORE),
    ("папка с косой чертой накрывает файл", "sorter/exclusions.py", "            if not self.folder and not is_folder and self.parts[0](names[-1]):", "            if not is_folder and self.parts[0](names[-1]):", CORE),
    ("скобки - только маска", "sorter/exclusions.py", "    return lambda name: glob.fullmatch(name) is not None or old.fullmatch(name) is not None", "    return lambda name: old.fullmatch(name) is not None", CORE),
    ("скобки - только буквально", "sorter/exclusions.py", "    return lambda name: glob.fullmatch(name) is not None or old.fullmatch(name) is not None", "    return lambda name: glob.fullmatch(name) is not None", CORE),
    ("путь-маска заходит в подпапки", "sorter/exclusions.py", "        return not self.wild or (len(names) == size and not is_folder)", "        return True", CORE),
    ("ссылка на папку обходит исключение", "sorter/exclusions.py", "            if real != full:", "            if False:", CORE),
    ("исключение по ссылке не разворачивается", "sorter/exclusions.py", "list(dict.fromkeys([body, _real(body)]))", "[body]", CORE),
    ("длинный путь не понят", "sorter/exclusions.py", '    if text.startswith("\\\\\\\\?\\\\"):   # длинный', '    if False:   # длинный', CORE),
    ("негодная запись принимается", "sorter/exclusions.py", "    if trouble:\n        raise ValueError(trouble)", "    if False:\n        raise ValueError(trouble)", CORE),
    ("повтор принимается", "sorter/exclusions.py", "    if contains(entries, text):\n        raise", "    if False:\n        raise", CORE),
    ("можно исключить всю папку загрузок", "sorter/exclusions.py", "    if _split(_real(path)) == _split(_real(str(config.downloads_path))):", "    if False:", CORE),
    # --- настройки и обновление
    ("вписанное в правила не переезжает", "sorter/settings.py", "    hand = ex.by_hand(hand_from)", "    hand = []", CORE),
    ("прежние правила не читаются", "sorter/config.py", "for source in (rules, old_rules, data)", "for source in (rules, data)", CORE),
    ("убранное возвращается из правил", "sorter/settings.py", "        if not ex.contains(seen, entry) and not ex.contains(taken.entries, entry):", "        if not ex.contains(taken.entries, entry):", CORE),
    ("убранное держит ignore правил", "sorter/settings.py", "    taken.ignore = [p for p in ignores if not ex.contains(gone, p)]", "    taken.ignore = list(ignores)", CORE),
    ("protected_folders не читается (П-455)", "sorter/settings.py", '    for name in _strings(source.get("protected_folders")):', "    for name in []:", CORE),
    ("правила ставятся раньше настроек", "sorter/config.py", "            self.save(path)\n        except OSError:\n            return\n        if not", "            settings.install_rules(path)\n            self.save(path)\n        except OSError:\n            return\n        if not", CORE),
    ("новые правила не ставятся", "sorter/config.py", "            settings.install_rules(path)\n", "            pass\n", CORE),
    ("новые правила не читаются", "sorter/config.py", "        rules = rules if update is None else update", "        rules = rules", CORE),
    ("прежние правила стираются", "sorter/settings.py", "            os.replace(rules, path.with_name(PREVIOUS_FILENAME))", "            os.unlink(rules)", CORE),
    ("копии настроек нет", "sorter/config.py", "        settings.write_atomic(path, data)\n        settings.write_atomic(backup, data)\n", "        settings.write_atomic(path, data)\n", CORE),
    ("копия не читается", "sorter/settings.py", '    backup = read_quiet(path.with_name(BACKUP_FILENAME)) or {}\n    known', "    backup = {}\n    known", CORE),
    ("потеря списка замолчана", "sorter/settings.py", "        taken.unknown = True\n", "", CORE),
    ("копия возвращает опустошённый список", "sorter/settings.py", "    if own is None and known:", "    if not own and known:", CORE),
    ("вписанное при открытом окне стирается", "sorter/config.py", '        if disk is not None and "exclusions" in disk:\n            self.exclusions = exclusions.merge(', '        if False:\n            self.exclusions = exclusions.merge(', CORE),
    ("испорченное при открытом окне затирается", "sorter/config.py", "        if disk is None and path.exists():", "        if False:", CORE),
    ("нечитаемое затирается", "sorter/config.py", "        if self.locked:\n            return", "        if False:\n            return", CORE),
    ("второй испорченный файл затирает первый", "sorter/settings.py", "        if not aside.exists():", "        if True:", CORE),
    ("убранное в окне возвращается из файла", "sorter/exclusions.py", "    result = [e for e in disk if not contains(removed, e)]", "    result = list(disk)", CORE),
    ("добавленное в окне теряется", "sorter/exclusions.py", "    return result + [e for e in added if not contains(result, e)]", "    return result", CORE),
    ("установщик затирает rules.json", "installer.iss", 'DestName: "rules.update.json"; ', "", CORE),
    ("слова ищут и в пустом тексте", "sorter/classifier.py", "        if not source.strip():\n            continue ", "        if False:\n            continue ", CORE),
    # --- окно
    ("исключение ждёт закрытия окна", "sorter/ui_qt.py", "        trouble = self._save_settings()\n        if trouble:\n            self.config.exclusions = before", "        trouble = \"\"\n        if trouble:\n            self.config.exclusions = before", WINDOW),
    ("незаписанное исключение показано", "sorter/ui_qt.py", "            self.config.exclusions = before\n", "", WINDOW),
    ("план не следует за списком", "sorter/ui_qt.py", "            self.pages[\"exclusions\"].reload(self.config, select)\n        self.refresh_plan(force=True)", "            self.pages[\"exclusions\"].reload(self.config, select)", WINDOW),
    ("файл падает в поле ввода", "sorter/ui_exclusions.py", "        self.edit.setAcceptDrops(False)", "        self.edit.setAcceptDrops(True)", WINDOW),
    ("предпросмотра нет", "sorter/ui_exclusions.py", "        files = covered(text, self.files, self.config)\n", "        files = []\n", WINDOW),
    ("Delete не убирает", "sorter/ui_exclusions.py", "        delete.activated.connect(self.remove_selected)\n", "", WINDOW),
    ("брошенная папка - как файл", "sorter/ui_exclusions.py", "if Path(path).is_dir() else ex.for_file(path)", "if False else ex.for_file(path)", WINDOW),
    ("непрочитанная папка замолчана", "sorter/ui_exclusions.py", "        self.unread.setVisible(bool(unread))", "        self.unread.setVisible(False)", WINDOW),
    ("«Переместить» живая без плана", "sorter/ui_qt.py", "        self.apply_btn.setEnabled(ready)", "        self.apply_btn.setEnabled(True)", WINDOW),
    ("переносится план прежней папки", "sorter/ui_qt.py", "        if self.moves and self._planned_for != self._plan_key():", "        if False:", WINDOW),
    ("галочка сама ищет", "sorter/ui_qt.py", "        if self.plan_shown() and (force or", "        if (force or", WINDOW),
    ("пустое поле стирает папку", "sorter/ui_qt.py", "        if not typed:\n            self.config", "        if False:\n            self.config", WINDOW),
    ("возврат не пересобирает план", "sorter/ui_history.py", "        self.reload()\n        self.undone()", "        self.reload()", WINDOW),
    ("ошибка уходит со страницей", "sorter/ui_qt.py", 'self.banner.kind in ("ok", "info")', "True", WINDOW),
    ("правка правил не записана", "sorter/ui_rules.py", "        if self._save is not None and not self._save(edits):\n            return False\n", "", WINDOW),
    ("прежнее окно живёт после смены вида", "sorter/ui_qt.py", "        old.deleteLater()\n", "", WINDOW),
    ("место окна не пишется", "sorter/ui_qt.py", "        self._save_window()\n", "", WINDOW),
    ("правка из меню не доходит до страницы правил", "sorter/ui_qt.py", '            gone = self.pages.pop("rules")', '            gone = self.pages["rules"]', WINDOW),
    # --- вид и язык
    ("приглушённый текст бледный", "sorter/theme.py", '"dim": "#4b5f5b"', '"dim": "#8b9f9b"', LOOK),
    ("галочки нет", "sorter/theme.py", " image: url(@check);", "", LOOK),
    ("длинное сообщение съедает страницу", "sorter/ui_kit.py", "self._scroll.setFixedHeight(min(need, max(44, self.window().height() // 7)))", "self._scroll.setFixedHeight(need)", LOOK),
    ("сноска давит списки", "sorter/ui_exclusions.py", "        self.footer.setVisible(event.size().height() >= 440)", "        self.footer.setVisible(True)", LOOK),
    ("обновлённая программа заговорила по-английски", "sorter/settings.py", '    return "ru" if path.exists() else i18n.system_language()', "    return i18n.system_language()", LOOK),
    ("одна форма числа", "sorter/i18n.py", "        form = forms[_ru_form(abs(n))]", "        form = forms[2]", LOOK),
    # --- 5.0.1: надпись цела в каждом состоянии кнопки
    ('выбранная кнопка полужирная', "sorter/theme.py", 'QPushButton#choice:checked { background: @select; border: 2px solid @accent; padding: 7px 15px; }', 'QPushButton#choice:checked { background: @select; border: 2px solid @accent; padding: 7px 15px; font-weight: 600; }', BUTTONS),
    ('выбранная кнопка с широкой рамкой', "sorter/theme.py", 'QPushButton#choice:checked { background: @select; border: 2px solid @accent; padding: 7px 15px; }', 'QPushButton#choice:checked { background: @select; border: 2px solid @accent; padding: 7px 24px; }', BUTTONS),
    ('нажатая кнопка крупнее шрифтом', "sorter/theme.py", 'QPushButton:pressed { background: @select; }', 'QPushButton:pressed { background: @select; font-size: 16px; }', BUTTONS),
    ('кнопка в фокусе с широкими полями', "sorter/theme.py", 'QPushButton:focus { border: 2px solid @link; padding: 7px 13px; }', 'QPushButton:focus { border: 2px solid @link; padding: 7px 22px; }', BUTTONS),
    ('системная рамка вокруг флажка', "sorter/theme.py", 'padding: 3px 0; outline: none; }', 'padding: 3px 0; }', BUTTONS),
]


def run(where: Path, tests: list[str]) -> bool:
    """True - тесты прошли, то есть мутант выжил."""
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests],
                          cwd=where, env=env, capture_output=True, timeout=600)
    return done.returncode == 0


def main() -> int:
    asked = [int(a) for a in sys.argv[1:3]]
    first = asked[0] if asked else 0
    last = min(asked[1] if len(asked) > 1 else len(MUTANTS), len(MUTANTS))
    copy = Path(tempfile.mkdtemp(prefix="sort-mut-")) / "repo"
    skip = shutil.ignore_patterns(".git", "dist", "release", "build", "__pycache__", "docs")
    shutil.copytree(ROOT, copy, ignore=skip)
    alive = []
    for n, (title, name, was, now, tests) in enumerate(MUTANTS):
        if not first <= n < last:
            continue
        path = copy / name
        original = path.read_bytes()
        text = original.decode("utf-8-sig").replace("\r\n", "\n")
        if text.count(was) != 1:
            print(f"{n:3} НЕ НАШЁЛ МЕСТА ({text.count(was)}): {title}", flush=True)
            alive.append(title)
            continue
        path.write_text(text.replace(was, now), encoding="utf-8", newline="\n")
        survived = run(copy, tests)
        path.write_bytes(original)
        print(f"{n:3} {'ВЫЖИЛ ' if survived else 'пойман'} {title}", flush=True)
        if survived:
            alive.append(title)
    print(f"мутантов {last - first}, выжило {len(alive)}" + (": " + "; ".join(alive) if alive else ""))
    return 1 if alive else 0


if __name__ == "__main__":
    sys.exit(main())
