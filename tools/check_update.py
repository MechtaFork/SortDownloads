"""Настоящее обновление: установщик прежней версии, запись руками, новый установщик поверх.

    python tools/check_update.py --old <папка со старой версией: exe, rules.json, icon.ico> [--work D:/x]

Старая версия собирается её же installer.iss из git (--old-commit), новая - нынешним, обе с другим AppId, без
записи в реестр и без ярлыков: программу, которая установлена на компьютере, проверка не задевает. Всё
ставится в новую временную папку. Нужны dist/Сортировщик.exe (tools/build.ps1) и Inno Setup 6.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXE = "Сортировщик.exe"
MASK = "ClaudeMem*.zip"
QUIET = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/NOICONS", "/CURRENTUSER"]


def iscc() -> str:
    for base in (Path(os.environ["LOCALAPPDATA"]) / "Programs", Path(os.environ["ProgramFiles(x86)"])):
        if (base / "Inno Setup 6" / "ISCC.exe").exists():
            return str(base / "Inno Setup 6" / "ISCC.exe")
    raise SystemExit("нет Inno Setup 6")


def run(*command, cwd=None) -> None:
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    subprocess.run([str(c) for c in command], cwd=cwd, env=env, check=True, timeout=600,
                   creationflags=0x08000000 if os.name == "nt" else 0)


def old_setup(work: Path, old: Path, commit: str) -> Path:
    """Установщик прежней версии из её же описания, но чужой для реестра."""
    box = work / "old"
    (box / "dist").mkdir(parents=True)
    shutil.copy(old / EXE, box / "dist" / EXE)
    for name in ("rules.json", "installer.iss", "icon.ico"):
        (box / name).write_bytes(subprocess.run(["git", "show", f"{commit}:{name}"], cwd=ROOT, check=True,
                                                capture_output=True).stdout)
    text = (box / "installer.iss").read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    text = text.replace("[Setup]\n", "[Setup]\nAppId=SortDownloads-update-test\nUninstallable=no\n"
                                     "CreateUninstallRegKey=no\n")
    text = re.sub(r"(?m)^OutputBaseFilename=.*$", "OutputBaseFilename=old-setup", text)
    text = re.sub(r"(?s)\[Icons\].*?(?=\[Run\])", "", text)
    (box / "installer.iss").write_text(text, encoding="utf-8-sig")
    run(iscc(), "/Q", "installer.iss", cwd=box)
    return box / "release" / "old-setup.exe"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", required=True, type=Path)
    parser.add_argument("--old-commit", default="v4.3.0")
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    if args.work:
        args.work.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="sort-update-", dir=args.work))
    print("папка проверки:", work)
    failed = []

    def check(ok: bool, what: str) -> None:
        print("  да " if ok else "  НЕТ", what, flush=True)
        if not ok:
            failed.append(what)

    before = old_setup(work, args.old, args.old_commit)
    version = re.search(r'#define Version "([\d.]+)"', (ROOT / "installer.iss").read_text(encoding="utf-8-sig"))[1]
    run(iscc(), "/Q", "/DTestBuild", f"/O{work}", "installer.iss", cwd=ROOT)
    after = work / f"test-{version}-setup.exe"

    app, downloads = work / "app", work / "Загрузки"
    downloads.mkdir()
    names = ["ClaudeMem.zip", "ClaudeMemPc.zip", "отчёт 1.pdf"]

    def refill() -> None:
        for name in names:
            (downloads / name).write_text(name, encoding="utf-8")

    def read(name: str) -> dict:
        return json.loads((app / name).read_text(encoding="utf-8"))

    def write_mask() -> None:
        rules = read("rules.json")
        rules["ignore"].append(MASK)
        (app / "rules.json").write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf-8")

    def sort() -> None:
        refill()
        run(app / EXE, "--cli", "--apply", "--deep")

    def stay() -> bool:
        return all((downloads / n).exists() for n in names[:2])

    print("прежняя версия")
    run(before, *QUIET, f"/DIR={app}")
    (app / "config.json").write_text(json.dumps({"downloads_path": str(downloads), "protected_folders": [],
                                                 "folder_bucket": "_Папки"}), encoding="utf-8")
    write_mask()
    sort()
    check(stay(), "запись в rules.json прежней версии действует")
    run(before, *QUIET, f"/DIR={app}")
    check(MASK not in read("rules.json")["ignore"], "беда воспроизводится: прежний установщик запись стёр")
    write_mask()

    print("новая версия поверх")
    for lang in ("ru", "en", "ru"):
        run(after, *QUIET, f"/LANG={lang}", f"/DIR={app}")
        check((app / "rules.update.json").exists(), "новые правила лежат рядом, прежние не затёрты")
        sort()
        check(stay(), "ClaudeMem*.zip на месте после обновления и разбора")
        check(not (downloads / names[2]).exists(), "остальное разобрано")
        config = read("config.json")
        check(config.get("exclusions") == [MASK], "исключение в config.json")
        check(config.get("folder_bucket") == "_Папки", "чужие ключи config.json целы")
        check(not (app / "rules.update.json").exists()
              and read("rules.json") == json.loads((ROOT / "rules.json").read_text(encoding="utf-8")),
              "новые правила встали на место")
        check(config.get("language") == "ru", "обновлённая программа осталась русской")

    print("окно собранной программы")
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    proc = subprocess.Popen([str(app / EXE)], env=env)
    try:
        proc.wait(12)
        check(False, f"окно закрылось само, код {proc.returncode}")
    except subprocess.TimeoutExpired:
        check(True, "окно работает")
        # onefile - это два процесса, распаковщик и сама программа: гасим своё дерево по номеру.
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    print("всё сошлось" if not failed else f"НЕ СОШЛОСЬ: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
