"""Версия одна и та же везде, где её называют."""
import re
from pathlib import Path

from sorter.version import VERSION

ROOT = Path(__file__).resolve().parent.parent


def test_one_version_everywhere():
    iss = (ROOT / "installer.iss").read_text(encoding="utf-8-sig")
    assert re.search(r'^#define Version "([\d.]+)"', iss, re.M)[1] == VERSION
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## ([\d.]+)", changelog, re.M)[1] == VERSION


def test_the_build_script_finds_the_version():
    build = (ROOT / "tools" / "build.ps1").read_text(encoding="utf-8-sig")
    pattern = re.search(r"-notmatch '(.+?)'\)", build)[1]
    assert re.search(pattern, (ROOT / "installer.iss").read_text(encoding="utf-8-sig"))[1] == VERSION


def test_the_installer_keeps_the_old_identity():
    """AppId прежних версий равнялся их имени: другой - и обновление встало бы второй программой."""
    iss = (ROOT / "installer.iss").read_text(encoding="utf-8-sig")
    assert '#define Id "Сортировщик загрузок"' in iss and "AppId={#Id}" in iss
    assert re.search(r'^Name: "ru";', iss, re.M), "язык прежней установки назывался ru"
