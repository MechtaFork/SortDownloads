"""Закон кнопок: надпись и значок целы в каждом состоянии, на обоих языках, в обоих видах, при любом масштабе экрана.

Прежний закон сверял ширину кнопки с её же sizeHint и шёл в режиме offscreen, где шрифты другие. Выбранная кнопка
языка «Русский» была срезана с двух сторон, а закон молчал (Алексей, 22.12.2026). Теперь на Windows кнопки рисует
настоящая Windows (окна на экране нет: WA_DontShowOnScreen), а сравниваются точки, см. button_probe.py.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCALES = ("1", "1.25", "1.5", "1.75")


@pytest.fixture(scope="module")
def surveys(tmp_path_factory):
    running = {}
    for scale in SCALES:
        env = {**os.environ, "QT_SCALE_FACTOR": scale, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1",
               "QT_QPA_PLATFORM": "windows" if sys.platform == "win32" else "offscreen"}
        running[scale] = subprocess.Popen(
            [sys.executable, "-B", "-m", "tests.button_probe", str(tmp_path_factory.mktemp("probe"))],
            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    done = {}
    for scale, process in running.items():
        out, err = process.communicate(timeout=300)
        assert process.returncode == 0, err[-2000:]
        done[scale] = json.loads(out.strip().splitlines()[-1])
    return done


@pytest.mark.parametrize("scale", SCALES)
def test_every_button_shows_its_whole_text_in_every_state(surveys, scale):
    got = surveys[scale]
    assert got["ratio"] >= float(scale), "масштаб не применился"
    # проверено то, что надо: выбор языка и вида, меню, главная кнопка, флажок, кнопка сообщения, окно ввода
    for text in ("Русский", "English", "Как в Windows", "Dark", "Настройки", "Найти файлы", "Re-sort old files",
                 "Start with new settings", "OK"):
        assert text in got["texts"], got["texts"]
    assert not got["found"], json.dumps(got["found"], ensure_ascii=False, indent=1)[:3000]
