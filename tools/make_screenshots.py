"""Кадры для README: собираются программой, а не снимком экрана.

    python tools\\make_screenshots.py [папка]

Окно рисуется вне экрана на выдуманной папке загрузок во временном каталоге, с настоящими правилами
программы и без личных файлов автора. Кадр берётся с самого окна (`QWidget.grab()`): чужое в него не попадёт.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtGui import QFontDatabase  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from sorter import user_rules as ur  # noqa: E402
from sorter.config import Config  # noqa: E402
from sorter.ui_qt import MainWindow  # noqa: E402

# По файлу на разные пути решения: слово, шаблон, своё правило, неопознанный, исключения.
DEMO = {
    "en": ["physics homework 9.pdf", "rental contract.docx", "0001-0250.mp4", "Screenshot 2026-09-23 101500.png",
           "blender-4.5.0-windows-x64.msi", "arduino-ide_2.3.6_Windows_64bit.exe", "borscht recipe.pdf",
           "pie recipe.docx", "phone stand.stl", "lecture notes.pdf", "untitled.bin", "Backup 2026-12-01.zip",
           "Backup 2026-12-15.zip", "Projects/garden/plan.txt", "Projects/garden/beds.png"],
    "ru": ["задачи по физике 9 класс.pdf", "договор аренды.docx", "0001-0250.mp4",
           "Снимок экрана 2026-09-23 101500.png", "blender-4.5.0-windows-x64.msi",
           "arduino-ide_2.3.6_Windows_64bit.exe", "рецепт борща.pdf", "рецепт пирога.docx",
           "подставка для телефона.stl", "конспект лекции.pdf", "без названия.bin", "Backup 2026-12-01.zip",
           "Backup 2026-12-15.zip", "Проекты/огород/план.txt", "Проекты/огород/грядки.png"],
}
WORDS = {"en": ("Recipes", "recipe", "untitled.bin", "Projects", "Downloads", "notes"),
         "ru": ("Рецепты", "рецепт", "без названия.bin", "Проекты", "Загрузки", "конспект")}
FONTS = ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "SegUIVar.ttf")


def scene(home: Path, lang: str, look: str) -> MainWindow:
    category, word, unknown, folder, downloads_name, _ = WORDS[lang]
    downloads = home / downloads_name
    for name in DEMO[lang]:
        path = downloads / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
    shutil.copy(ROOT / "rules.json", home / "rules.json")
    config = home / "config.json"
    config.write_text(json.dumps({
        "downloads_path": str(downloads), "language": lang, "theme": look,
        "exclusions": ["Backup*.zip", folder + "\\"]}, ensure_ascii=False), encoding="utf-8")
    base = Config.load(config).base
    edits = ur.add_word(ur.add_category(ur.empty(), base, category), base, category, word)
    ur.write(ur.path_for(config), ur.set_file(edits, base, unknown, "Apps"))
    win = MainWindow(config)
    win.path_edit.setText(str(downloads))
    return win


def shots(app, out: Path, lang: str, look: str, size: tuple[int, int], tail: str) -> None:
    home = Path(tempfile.mkdtemp(prefix="sorter-shots-"))
    try:
        win = scene(home, lang, look)
        win.resize(*size)
        win.show()
        # В кадре - понятный путь, а не временная папка с именем пользователя.
        shown = "C:\\Users\\you\\" + WORDS[lang][4]

        def shoot(name: str) -> None:
            for _ in range(3):
                app.processEvents()
            win.grab().save(str(out / f"{name}{tail}.png"))
        win.find()
        real = win.path_edit.text()
        win.path_edit.setText(shown)
        shoot("sorting")
        win.path_edit.setText(real)
        win.open_page("exclusions")
        win.pages["exclusions"].edit.setText("*.pdf")
        shoot("exclusions")
        win.open_page("rules")
        page = win.pages["rules"]
        page.select("Docs")
        page.word_edit.setText(WORDS[lang][5])
        shoot("rules")
        page.word_edit.clear()
        win.open_page("sort")
        win.do_apply()
        win.path_edit.setText(shown)
        shoot("moved")
        win.path_edit.setText(real)
        win.open_page("history")
        shoot("history")
        win.settings.config_path.setText("C:\\Users\\you\\AppData\\Local\\Programs\\Downloads Sorter")
        win.open_page("settings")
        shoot("settings")
        win.open_page("help")
        shoot("help")
        win.close()
    finally:
        shutil.rmtree(home, ignore_errors=True)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    app.setStyle("Fusion")
    for name in FONTS:
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + name)
    if len(sys.argv) > 1:
        # Полный набор для просмотра: оба вида, оба языка, обычное и узкое окно.
        for lang in ("en", "ru"):
            for look in ("dark", "light"):
                for size in ((1040, 700), (680, 560)):
                    shots(app, out, lang, look, size, f"-{lang}-{look}-{size[0]}")
    else:
        shots(app, out, "en", "dark", (1040, 700), "")
        shots(app, out, "ru", "light", (1040, 700), "-ru")
        for name in ("moved", "history", "settings", "help"):
            for tail in ("", "-ru"):
                (out / f"{name}{tail}.png").unlink()
    print("Готово:", out)


if __name__ == "__main__":
    main()
