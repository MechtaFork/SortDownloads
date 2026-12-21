<div align="center">

<img src="icon.png" width="96" alt="">

# Downloads Sorter

**Puts the Downloads folder in order: every file goes to a category and a type. It shows the list first, moves second, and any move can be undone.**

[Download for Windows](https://github.com/MechtaFork/SortDownloads/releases/latest) &nbsp;·&nbsp; [На русском](README.ru.md)

[![Status](https://img.shields.io/badge/status-stable-brightgreen)](#) [![Release](https://img.shields.io/github/v/release/MechtaFork/SortDownloads)](https://github.com/MechtaFork/SortDownloads/releases/latest) [![CI](https://github.com/MechtaFork/SortDownloads/actions/workflows/ci.yml/badge.svg)](https://github.com/MechtaFork/SortDownloads/actions/workflows/ci.yml) [![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![PySide6](https://img.shields.io/badge/PySide6-41CD52?logo=qt&logoColor=white)](https://doc.qt.io/qtforpython-6/) [![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-D97757?logo=claude&logoColor=white)](https://claude.com/claude-code)

Code, tests and docs are written by Claude (Anthropic) in Claude Code. Ideas, testing and decisions - Alexey.

<img src="docs/screenshots/sorting.png" width="860" alt="The list: each file, where it goes, and why">

</div>

## How it works

1. **Find files.** You see what would move, where to, and why. Nothing has moved yet.
2. **Move.** The files go to `Category \ Type`, for example `Study \ Documents`.
3. Changed your mind? **Return the files** puts them back, right away or later from History.

The window speaks English and Russian, has a light and a dark look (or follows Windows), and has help inside (F1).

**It moves only what is its own.** An unpacked archive, a game, a project folder: without their neighbours those files are useless, so such folders are never taken apart. The program looks at the top of Downloads and at the category folders it created itself. It never overwrites: if a name is taken, the file is saved as `name (1)`.

## Exclusions: files that must stay

<img src="docs/screenshots/exclusions.png" width="860" alt="Exclusions: while you type, the files the entry covers are listed">

Write a name (`report.pdf`), a mask (`Backup*.zip`), or a folder (`Projects\`, `D:\Projects\`), choose files, or drop them onto the page. **While you type, the page lists the files the entry covers right now.** You can also right-click a file in the list and choose "Never touch this file".

An excluded file stays put on every road: an ordinary sort, a re-sort of old files, a repeated run, the command line, and undo. Nothing is put into an excluded folder either.

The list lives in your settings (`config.json`), and **updates never touch it**. Before 5.0 an exclusion could only be written into `rules.json` by hand, and every update erased it. The first start of 5.0 finds such entries and moves them to the settings by itself. If `config.json` is damaged, the program takes the exclusions from the copy next to it (`config.backup.json`) and says so. If there is no copy, it moves nothing until you decide what to do.

## Rules

<img src="docs/screenshots/rules.png" width="860" alt="Rules: before the keyword is added, the page counts the files it would take">

A category is a folder and a list of keywords. Add, rename and remove categories and keywords in the window; while you type a keyword, the page counts how many files of the current list it would take and from where. Changes are saved at once and can be undone step by step.

The category of a file is chosen in this order, and the list says which step decided:

0. your rule for this exact file (right-click, "Always put into");
1. rules for exact names written by hand (`overrides.json`);
2. name patterns: a Blender render is called by its frame range, a screenshot by its date;
3. keywords, in the name and inside `.txt`, `.md`, `.csv` files;
4. the fallback category, `Others`.

Your changes are kept in `my_rules.json`, separately from the shipped rules, so updates bring new keywords and keep yours.

## Files next to the program

| File | What it is | Update |
|---|---|---|
| `config.json` | folders, exclusions, look, language | not touched |
| `config.backup.json` | copy of the last saved settings | not touched |
| `my_rules.json` | your categories and keywords | not touched |
| `overrides.json` | rules for exact names, if you wrote any | not touched |
| `rules.json` | rules shipped with the program | replaced; the old one stays as `rules.previous.json` |

## Command line

```bash
Сортировщик.exe --cli                      # show the list, move nothing
Сортировщик.exe --cli --apply              # move the files
Сортировщик.exe --cli --deep               # also check the files sorted earlier
Сортировщик.exe --cli --path "D:\Folder"   # another folder
```

From source: `pip install -r requirements.txt`, then `python main.py` with the same options.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

@TESTS@ tests, about a minute and a half: the core, both languages, every page and button of the window, both looks at three window sizes. The promises above are laws in the tests. For exclusions, hypothesis builds random folders and random lists and checks the disk after an ordinary sort, a re-sort, a repeated run, an exclusion added halfway, and undo. `python tools/mutate_500.py` breaks the program in @MUT@ ways on a copy and checks that the tests notice every one. `python tools/check_update.py` installs the real previous version into a temporary folder, writes an exclusion into its `rules.json`, installs the new version over it, and checks that the exclusion is alive.

## Building

`pwsh -File tools\build.ps1` makes the exe (PyInstaller), the installer (Inno Setup) and the portable zip. Screenshots for this file are made by `python tools\make_screenshots.py` from an invented Downloads folder.

## Licence

MIT, see [LICENSE](LICENSE). The window is built on PySide6 (Qt for Python, LGPL v3): the Windows build ships Qt as separate libraries inside the exe bundle, unchanged.
