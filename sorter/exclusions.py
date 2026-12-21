"""Свои исключения: чего программа не трогает никогда.

Список живёт в настройках (`config.json`, ключ `exclusions`), которые установщик не поставляет и не
трогает. До 5.0 исключение можно было только вписать руками в `rules.json`, а его каждое обновление
кладёт заново - исключение пропадало, и файл снова уезжал.

Запись - обычная строка, её можно написать и руками:

    ClaudeMem*.zip          файлы с таким именем, `*` - сколько угодно знаков, `?` - один
    отчёт.pdf               файл или папка с таким именем где угодно внутри загрузок
    Проекты\\                папка с таким именем и всё, что внутри
    D:\\Загрузки\\Проекты\\    эта папка и всё, что внутри
    Study\\Documents\\*.pdf   путь от папки загрузок

Сравнение нарочно щедрое: регистр, вид косой черты, разные записи одной буквы (`й` одним знаком и
двумя) не мешают. Лишний раз оставить файл на месте - пустяк, увезти исключённый - поломка.
"""
from __future__ import annotations

import fnmatch
import os
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .i18n import tr

# Что программа пропускает сама. Всё остальное в `ignore` вписал человек, и это его исключения
# (`by_hand`). Новый шаблон в rules.json добавлять и сюда: за этим следит тест.
SHIPPED_IGNORE = ("*.crdownload", "*.part", "*.tmp", "desktop.ini", "*.lnk", "*.lock", "thumbs.db")

_SEPARATORS = re.compile(r"[\\/]+")
_WILD = re.compile(r"[*?]")
_BAD = re.compile(r'[<>"|\x00-\x1f]')


def _lower(text: str) -> str:
    """Нижний регистр знак в знак, как у файловой системы. `casefold` делает из `ß` два знака, и маска
    `?` такой файл уже не накрывала бы."""
    return "".join(low if len(low := c.lower()) == 1 else c for c in text)


def _key(name: str) -> str:
    """Имя для сравнения: одна запись буквы, без регистра, без пробелов и точек, которые срежет ФС."""
    text = unicodedata.normalize("NFC", _lower(unicodedata.normalize("NFC", name)))
    cut = text.strip().rstrip(" .")
    return text if not cut or cut[-1] in "*?" else cut


def clean(text: str) -> str:
    """Запись в одном виде: без кавычек и пробелов по краям, косые одинаковые, `\\` на конце - папка."""
    text = text.strip().strip('"').strip()
    if text.startswith("\\\\?\\"):   # длинный путь: `?` тут не знак маски
        text = "\\\\" + text[8:] if text[4:8].upper() == "UNC\\" else text[4:]
    if not _SEPARATORS.search(text):
        return text
    folder = text[-1] in "\\/"
    body = os.path.normpath(text.replace("/", os.sep).replace("\\", os.sep))
    return body if not folder or body.endswith(os.sep) else body + os.sep


def same(a: str, b: str) -> bool:
    return _key(clean(a)) == _key(clean(b))


def contains(entries, text: str) -> bool:
    return any(same(entry, text) for entry in entries)


def problem(text: str) -> str:
    """Почему запись ничего не исключит. Пустая строка - годится."""
    text = clean(text)
    parts = [p for p in _SEPARATORS.split(text) if p]
    if not parts:
        return tr("Type a name, a mask or a folder.")
    bad = _BAD.search(text)
    if bad:
        return tr('File names cannot contain the character "{0}".', repr(bad.group())[1:-1])
    if ".." in parts or parts == ["."]:
        return tr("This path leads nowhere. Write the full path to the folder.")
    if any(":" in p for p in parts[1:]) or (":" in parts[0] and not re.fullmatch(r"\w:", parts[0])):
        return tr('File names cannot contain the character "{0}".', ":")
    return ""


def by_hand(patterns) -> list[str]:
    """Шаблоны из `ignore`, которых программа не поставляла никогда."""
    shipped = {p.lower() for p in SHIPPED_IGNORE}
    found: list[str] = []
    for pattern in patterns:
        if pattern.strip() and pattern.lower() not in shipped and not contains(found, pattern):
            found.append(pattern)
    return found


def _component(text: str, *, name_mask: bool = False):
    """Проверка одного имени: `*` и `?` - знаки маски, всё остальное буквально.

    Квадратные скобки в именах загрузок - обычное дело («файл [1].zip»), и маской их считать нельзя.
    Но в `rules.json` они маской были, поэтому перенесённая оттуда запись подходит и так, и так.
    """
    key = _key(text)
    if not _WILD.search(key) and not (name_mask and "[" in key):
        return lambda name: name == key
    glob = re.compile("".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in key),
                      re.DOTALL)
    if not (name_mask and "[" in key):
        return lambda name: glob.fullmatch(name) is not None
    old = re.compile(fnmatch.translate(key))
    return lambda name: glob.fullmatch(name) is not None or old.fullmatch(name) is not None


@lru_cache(maxsize=65536)
def _split(path: str) -> tuple[str, ...]:
    if path.startswith("\\\\?\\"):
        path = "\\\\" + path[8:] if path[4:8].upper() == "UNC\\" else path[4:]
    return tuple(_key(p) for p in _SEPARATORS.split(os.path.normpath(path)) if p)


def _real(path: str) -> str:
    try:
        return os.path.realpath(path)
    except OSError:
        return path


@dataclass(frozen=True)
class _Rule:
    text: str
    path: bool      # путь, а не имя
    folder: bool    # только папка: косая черта на конце
    wild: bool      # в последнем имени маска - значит, речь о файлах
    parts: tuple    # проверки имён по порядку

    def hits(self, names: tuple[str, ...], *, is_folder: bool) -> bool:
        """`names` - имена от корня до файла (или папки). Для имени корень неважен."""
        if not self.path:
            folders = names if is_folder else names[:-1]
            if not self.folder and not is_folder and self.parts[0](names[-1]):
                return True
            return (self.folder or not self.wild) and any(self.parts[0](n) for n in folders)
        size = len(self.parts)
        if len(names) < size or not all(ok(n) for ok, n in zip(self.parts, names)):
            return False
        if self.folder:
            return is_folder or len(names) > size
        return not self.wild or (len(names) == size and not is_folder)


class Matcher:
    """Исключения, готовые к проверке. `roots` - папки, внутри которых работает программа."""

    def __init__(self, entries, roots):
        self.roots = [_split(str(r)) for r in roots if str(r).strip()]
        self.rules: list[_Rule] = []
        for text in entries:
            if not isinstance(text, str) or problem(text):
                continue
            self._add(text, clean(text), roots)
        self.paths = any(rule.path for rule in self.rules)

    def _add(self, text: str, body: str, roots) -> None:
        folder = body.endswith(os.sep)
        body = body.rstrip(os.sep)
        wild = bool(_WILD.search(_SEPARATORS.split(body)[-1]))
        if not _SEPARATORS.search(body) and not re.fullmatch(r"\w:", body):
            self.rules.append(_Rule(text, False, folder, wild or "[" in body,
                                    (_component(body, name_mask=True),)))
            if "[" in body and not wild:
                # «файл [1].zip» - прежде всего имя, а не маска: папка с таким именем тоже годится.
                key = _key(body)
                self.rules.append(_Rule(text, False, folder, False, (lambda n, k=key: n == k,)))
            return
        if not os.path.isabs(body) and roots and not re.fullmatch(r"\w:", body):
            body = os.path.join(str(roots[0]), body)
        spellings = [body] if _WILD.search(body) else list(dict.fromkeys([body, _real(body)]))
        for spelling in spellings:
            names = [p for p in _SEPARATORS.split(spelling) if p]
            self.rules.append(_Rule(text, True, folder, wild, tuple(_component(n) for n in names)))

    def _find(self, path, *, is_folder: bool) -> str | None:
        if not self.rules:
            return None
        full = _split(str(path))
        if not full:
            return None
        inside = [full[len(root):] for root in self.roots
                  if len(full) > len(root) and full[:len(root)] == root]
        names = max(inside, key=len) if inside else full[-1:]
        spelled = [full]
        if self.paths:
            path = str(path)
            real = _split(os.path.join(_real(os.path.dirname(path)), os.path.basename(path)))
            if real != full:
                spelled.append(real)
        for rule in self.rules:
            for variant in (spelled if rule.path else [names]):
                if rule.hits(variant, is_folder=is_folder):
                    return rule.text
        return None

    def file(self, path) -> str | None:
        """Исключение, под которым лежит файл. None - файл можно разбирать."""
        return self._find(path, is_folder=False)

    def folder(self, path) -> str | None:
        """Исключение, под которым вся папка целиком."""
        return self._find(path, is_folder=True)

    def guard(self, path) -> str | None:
        """Можно ли двигать этот файл или папку. У папки проверяем и содержимое: вместе с ней уехал
        бы и исключённый файл внутри (папки целиком двигали старые версии, их журналы ещё живы)."""
        if not self.rules:
            return None
        if not os.path.isdir(path):
            return self.file(path)
        found = self.folder(path)
        for current, dirs, names in os.walk(path):
            if found is not None:
                break
            found = next((hit for n in names if (hit := self.file(os.path.join(current, n)))), None)
            found = found or next((hit for d in dirs if (hit := self.folder(os.path.join(current, d)))), None)
        return found


@lru_cache(maxsize=32)
def _matcher(entries: tuple, roots: tuple) -> Matcher:
    return Matcher(entries, roots)


def matcher(config) -> Matcher:
    outer = config.external_3d.get("path", "") if isinstance(config.external_3d, dict) else ""
    roots = [str(config.downloads_path)] + ([outer] if isinstance(outer, str) and outer else [])
    return _matcher(tuple(e for e in config.exclusions if isinstance(e, str)), tuple(roots))


def add(entries: list[str], text: str) -> list[str]:
    """Список с новой записью. Негодная или повторная - ValueError с причиной словами."""
    trouble = problem(text)
    if trouble:
        raise ValueError(trouble)
    if contains(entries, text):
        raise ValueError(tr('"{0}" is already in the list.', clean(text)))
    return [*entries, clean(text)]


def remove(entries: list[str], text: str) -> list[str]:
    return [e for e in entries if not same(e, text)]


def for_file(path) -> str:
    """Запись для выбранного файла: имя, а не путь - исключение не отвалится, если папка сменится."""
    return clean(Path(path).name)


def for_folder(path, config) -> str:
    """Запись для выбранной папки. Сама папка загрузок - ValueError: тогда не разбиралось бы ничего."""
    path = str(path)
    if _split(_real(path)) == _split(_real(str(config.downloads_path))):
        raise ValueError(tr("This is the folder being sorted. With it in the list nothing would ever be moved."))
    return clean(path + os.sep)


def merge(base: list[str], mine: list[str], disk: list[str]) -> list[str]:
    """Список из окна и список из файла, если файл тем временем правили руками.

    Из файла берётся всё, что дописали; из окна - всё, что в нём добавили и убрали. Без этого окно,
    закрываясь, затёрло бы исключение, вписанное в config.json, пока оно было открыто.
    """
    added = [e for e in mine if not contains(base, e)]
    removed = [e for e in base if not contains(mine, e)]
    result = [e for e in disk if not contains(removed, e)]
    return result + [e for e in added if not contains(result, e)]
