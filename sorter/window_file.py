"""Файл window.json: где закрыли окно (4.3.0 - вынесено из старого tk_window_state.py вместе с окном Tkinter).

Само место и размер пишет и ставит Qt (window_geometry.py: saveGeometry/restoreGeometry с проверкой,
что заголовок на экране); здесь - только чтение и запись файла: мусор и обрезанный файл читаются
как «ничего», запись идёт через временный файл.
"""
from __future__ import annotations

import json
import os
from pathlib import Path


def load(path: Path):
    """Прочитать файл; нет файла или в нём мусор - None."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError):
        return None


def save(path: Path, state: dict) -> bool:
    """Записать через временный файл: убитый посреди записи процесс оставит прежний файл."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        os.replace(tmp, path)
        return True
    except OSError:
        return False
