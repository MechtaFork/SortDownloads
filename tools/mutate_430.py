"""Мутанты на законы 4.3.0 (tests/test_window_430.py и test_buttons.py): «Применить» без плана, подсказка в пустой
таблице, косые в путях, галочка, остатки Tkinter. Устройство - как у mutate_buttons.py (копия файла до мутанта).

Запуск из корня репозитория:  python tools/mutate_430.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mutate_buttons as mb  # noqa: E402

mb.TEST = "tests/test_window_430.py tests/test_buttons.py"
mb.MUTANTS = [
    ("«Применить» живая без плана", "sorter/ui_qt.py",
     "        btn.setEnabled(ready)\n", "        btn.setEnabled(True)\n"),
    ("причина одна на все пустые планы", "sorter/ui_qt.py",
     '        btn.setToolTip("" if ready else " ".join(nothing_to_apply(self._plan_state or PLAN_EMPTY)))\n',
     '        btn.setToolTip("" if ready else " ".join(nothing_to_apply(PLAN_NOT_BUILT)))\n'),
    ("состояние плана не трогает кнопку", "sorter/ui_qt.py",
     "        self._plan_state = value\n        self._sync_apply()\n", "        self._plan_state = value\n"),
    ("подсказки в пустой таблице нет", "sorter/ui_qt.py",
     "        hint.setVisible(empty)", "        hint.setVisible(False)"),
    ("подсказка поверх строк плана", "sorter/ui_qt.py",
     "        hint.setVisible(empty)", "        hint.setVisible(True)"),
    ("косые из настроек как есть", "sorter/ui_qt.py",
     "self.path_edit = QLineEdit(shown_path(self.config.downloads_path))", "self.path_edit = QLineEdit(self.config.downloads_path)"),
    ("косые из «Обзор…» как есть", "sorter/ui_qt.py",
     "            self.path_edit.setText(shown_path(d))\n", "            self.path_edit.setText(d)\n"),
    ("путь не нормализуется", "sorter/util.py",
     "    return os.path.normpath(text) if text else \"\"\n", "    return text\n"),
    ("галочки нет", "sorter/ui_qt.py",
     "QCheckBox::indicator:checked { background: rgba(80, 140, 255, 0.9); image: url(CHECK_SVG); }",
     "QCheckBox::indicator:checked { background: rgba(80, 140, 255, 0.9); }"),
    ("галочка не найдена в сборке", "sorter/ui_qt.py",
     '    p = base / "sorter" / "check.svg"\n', '    p = base / "check.svg"\n'),
    ("вернулся флаг --tk", "main.py",
     '    parser.add_argument("--cli"', '    parser.add_argument("--tk", action="store_true")\n    parser.add_argument("--cli"'),
]

if __name__ == "__main__":
    sys.exit(mb.main())
