"""Файл настроек: язык, исключения, запасная копия, новые правила от установщика.

Рядом с программой лежат:

    config.json           настройки человека, установщик их не поставляет и не трогает
    config.backup.json    копия последней удачной записи: если config.json испортится, исключения
                          и папки берутся отсюда, а не теряются молча
    rules.json            правила программы
    rules.update.json     новые правила, их кладёт установщик и portable-архив. Старый rules.json они
                          не затирают: программа при запуске сначала забирает из него исключения,
                          вписанные руками, и только потом ставит новый
    rules.previous.json   правила до последнего обновления, на случай если их правили руками
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import exclusions as ex
from . import i18n
from .i18n import tr
from .util import quoted, read_text

BACKUP_FILENAME = "config.backup.json"
UPDATE_FILENAME = "rules.update.json"
PREVIOUS_FILENAME = "rules.previous.json"
THEMES = ("system", "light", "dark")

# Папки, которые программа до 1.x сама вписывала в `protected_folders`. Это не решение человека.
_OLD_PROTECTED = {"telegram desktop", "downloads", "загрузки", "temp", "tmp"}


def read_quiet(path) -> dict | None:
    """Объект из файла, а если его нет или он испорчен - None, без жалоб."""
    try:
        data = json.loads(read_text(Path(path)))
    except (OSError, ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def write_atomic(path, data: dict) -> None:
    """Через временный файл рядом: выключат питание посреди записи - останется прежний файл."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def language_for(config_path) -> str:
    """Язык по настройкам, ещё до их разбора: жалобы разбора тоже надо сказать на нём.

    Настройки есть, а языка в них нет - их писала версия до 5.0, она была только на русском, и
    после обновления программа не должна вдруг заговорить с человеком по-английски.
    """
    path = Path(config_path)
    for source in (path, path.with_name(BACKUP_FILENAME)):
        code = (read_quiet(source) or {}).get("language")
        if isinstance(code, str) and code in i18n.LANGUAGES:
            return code
    return "ru" if path.exists() else i18n.system_language()


@dataclass
class Taken:
    """Исключения, собранные из всех мест, где их мог оставить человек."""
    entries: list[str] = field(default_factory=list)
    adopted: list[str] = field(default_factory=list)   # вписанные в правила руками и уже взятые
    ignore: list[str] = field(default_factory=list)    # `ignore` правил без убранного в окне
    fresh: list[str] = field(default_factory=list)     # взятые в этот раз
    unknown: bool = False                              # список был, но прочитать его не вышло


def _strings(raw) -> list[str]:
    return [v for v in raw if isinstance(v, str)] if isinstance(raw, list) else []


def _own(data: dict, name: str, problems: list[str]) -> list[str] | None:
    """Список `exclusions` из файла. None - списка нет или он не разбирается."""
    raw = data.get("exclusions")
    if isinstance(raw, str):
        raw = [raw]
    if raw is None:
        return None
    if not isinstance(raw, list):
        problems.append(tr("{0}: {1} is not a list. The section was skipped.", name, "exclusions"))
        return None
    entries: list[str] = []
    for value in raw:
        reason = ex.problem(value) if isinstance(value, str) else tr("this is not text")
        if reason:
            problems.append(tr('{0}: the exclusion "{1}" does not work. {2}', name, value, reason))
        if isinstance(value, str) and value.strip() and not ex.contains(entries, value):
            entries.append(value if reason else ex.clean(value))
    return entries


def own_exclusions(data: dict) -> list[str]:
    """Список из файла без жалоб: для слияния при записи."""
    return _own(data, "", []) or []


def take_exclusions(path: Path, data: dict, broken: bool, ignores: list[str], hand_from: list[str],
                    problems: list[str], notices: list[str]) -> Taken:
    """Собирает исключения при загрузке. Файлов не пишет.

    `ignores` - действующий `ignore` правил, `hand_from` - все места, где человек мог вписать своё:
    он же, `ignore` прежних правил (если установщик принёс новые) и `ignore` в самом config.json.
    """
    taken = Taken()
    backup = read_quiet(path.with_name(BACKUP_FILENAME)) or {}
    known = isinstance(backup.get("exclusions"), list)
    own = None if broken else _own(data, path.name, problems)
    lost = broken or (own is None and "exclusions" in data)
    if own is None and known:
        own = _own(backup, BACKUP_FILENAME, [])
        if own and not broken:
            notices.append(tr("There were no exclusions in {0}, so they were taken from its copy, {1}.",
                              path.name, BACKUP_FILENAME))
    elif own is None and lost:
        taken.unknown = True
        problems.append(tr("{0}: your exclusions could not be read and there is no copy of them. Moving "
                           "files is off until the file is repaired or deleted, so that nothing you "
                           "excluded is moved.", path.name))
    source = backup if broken else data
    taken.entries = own or []
    for name in _strings(source.get("protected_folders")):
        if name.strip() and name.strip().lower() not in _OLD_PROTECTED:
            entry = ex.clean(name.strip().rstrip("\\/") + os.sep)
            if not ex.problem(entry) and not ex.contains(taken.entries, entry):
                taken.entries.append(entry)
                taken.fresh.append(entry)

    # Вписанное руками в правила берём один раз: убранное потом в окне не должно вернуться само.
    seen = _strings(source.get("exclusions_adopted"))
    hand = ex.by_hand(hand_from)
    taken.adopted = hand
    for entry in hand:
        if not ex.contains(seen, entry) and not ex.contains(taken.entries, entry):
            taken.entries.append(ex.clean(entry))
            taken.fresh.append(ex.clean(entry))
    gone = [e for e in hand if not ex.contains(taken.entries, e)]
    taken.ignore = [p for p in ignores if not ex.contains(gone, p)]
    if taken.fresh:
        notices.append(tr("Your own exclusions were found in the rules and moved to the settings: {0}. "
                          "Updates no longer erase them.", ", ".join(quoted(e) for e in taken.fresh)))
    return taken


def install_rules(config_path) -> bool:
    """Ставит принесённые установщиком правила на место старых. Звать после записи настроек.

    Старые остаются в rules.previous.json. Не вышло (папка только для чтения) - не беда: загрузка и
    так читает новые правила, а подмена повторится при следующем запуске.
    """
    path = Path(config_path)
    update, rules = path.with_name(UPDATE_FILENAME), path.with_name("rules.json")
    if read_quiet(update) is None:
        return False
    try:
        if rules.exists():
            os.replace(rules, path.with_name(PREVIOUS_FILENAME))
        os.replace(update, rules)
    except OSError:
        return False
    return True


def set_aside(path) -> Path | None:
    """Убирает нечитаемый файл с дороги, не удаляя: config.broken.json, config.broken-2.json…"""
    path = Path(path)
    if not path.exists():
        return None
    serial = 1
    while True:
        tail = "" if serial == 1 else f"-{serial}"
        aside = path.with_name(f"{path.stem}.broken{tail}{path.suffix}")
        if not aside.exists():
            os.replace(path, aside)
            return aside
        serial += 1
