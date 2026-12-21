"""Язык программы. Исходные тексты в коде - английские, русский - словарь `strings_ru.RU`.

Ключ словаря - сам английский текст с местами `{0}`, `{1}`. Нет перевода - виден английский, а не
пустое место. Язык - настройка (`language` в config.json), ставит его `Config.load`.
"""
from __future__ import annotations

import ctypes
import os

from .strings_ru import RU

LANGUAGES = {"en": "English", "ru": "Русский"}
_TABLES = {"ru": RU}
_current = "en"


def set_language(code: str) -> str:
    """Незнакомый код - английский. Возвращает то, что встало."""
    global _current
    _current = code if code in LANGUAGES else "en"
    return _current


def language() -> str:
    return _current


def tr(text: str, *args) -> str:
    """Текст на языке программы с подставленными значениями."""
    text = _TABLES.get(_current, {}).get(text, text)
    return text.format(*args) if args else text


def _ru_form(n: int) -> int:
    if n % 10 == 1 and n % 100 != 11:
        return 0
    return 1 if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 2


def trn(text: str, n: int, *args) -> str:
    """Текст с числом: формы через `|`. `{0}` - само число, дальше `args`.

    В английском две формы (1 файл, остальное), в русском три: 1 файл, 2 файла, 5 файлов.
    """
    forms = _TABLES.get(_current, {}).get(text, text).split("|")
    if len(forms) == 3:
        form = forms[_ru_form(abs(n))]
    else:
        form = forms[0] if n == 1 else forms[-1]
    return form.format(n, *args)


def system_language() -> str:
    """Язык первого запуска: русский, если Windows показывает себя по-русски, иначе английский.

    Спрашиваем язык интерфейса, а не формат дат: у человека с русской Windows формат бывает
    американским, и наоборот.
    """
    try:
        return "ru" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x19 else "en"
    except AttributeError:  # не Windows
        return "ru" if os.environ.get("LANG", "").lower().startswith("ru") else "en"
