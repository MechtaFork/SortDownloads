# Changelog

What changed for the user in each release. The full text of each release, in English and
Russian, is on the [releases page](https://github.com/MechtaFork/SortDownloads/releases).

## 5.0.1 - unreleased - Button text is never cut

- The chosen button in Settings (language and theme) cut the ends of its text: "Русский" lost its first and last letters. Fixed for every button, in every state, in both languages, at 100, 125, 150 and 175 % display scale.
- The faint system frame around a focused check box is gone; the box itself shows the focus.

## 5.0.0 - unreleased - Exclusions that survive updates, and a new window

- **Exclusions.** A page where you name files, masks and folders that must stay in place. While you type, it lists the files the entry covers right now. An excluded file is not moved by a sort, a re-sort, a repeated run, the command line or undo, and nothing is put into an excluded folder.
- Exclusions are kept in `config.json`, which updates never touch. Entries written by hand into `rules.json` by users of earlier versions are moved there on the first start. The installer no longer overwrites `rules.json`: it puts the new rules next to it, and the program swaps them in after your entries are saved.
- `protected_folders` in `config.json`, which nothing used to read, now works: its folders become exclusions.
- `config.json` is written atomically, with a copy next to it. If it is damaged, settings and exclusions come from the copy; if there is no copy, nothing is moved until you decide.
- **New window** with pages: Sorting, Exclusions, Rules, History, Settings, Help. An ordinary resizable Windows frame instead of the fixed glass one, light and dark looks, keyboard shortcuts.
- **English and Russian.** An updated copy stays Russian; a new one follows Windows.
- Messages appear as a bar inside the window with "Return the files" right there, instead of dialogs to close. The "move files" box and the confirmation are gone: the list is the preview, and every move can be undone.
- Rules are saved as you change them, with step-by-step undo.

## 4.3.0 - 2026-12-13 - One window toolkit, clearer empty states

- The window runs on PySide6 only; the old Tkinter window and its `--tk` switch are gone.
- **Применить** (Apply) stays off while there is nothing to move, and a hint says why (each of the three empty plans has its own reason). The same reason shows inside the empty table.
- Paths from the settings and from **Обзор…** (Browse) use one kind of slash.
- The checkbox shows a visible tick.
- Laws for the window (20 windows opened and closed without memory growth), 11 of 11 mutants killed.

## 4.2.1 - 2026-11-30 - Only «🔍 Найти» searches

In 4.2.0 two buttons searched the Downloads folder for what to move when they should not have: «🧹 Очистить» (Clear) was wired to building the plan, as it had been since the first version, and «🕘 История» (History) rebuilt the plan every time its window closed, even when nothing had been undone.

- New button **🔍 Найти** (Find) builds the plan. It is the only control that starts a search.
- **🧹 Очистить** is gone. It was the plan button under the wrong name; «🔍 Найти» replaces it, and the next Find replaces the shown plan.
- **🕘 История** opens the history and nothing else. The shown plan is rebuilt only after an undo actually put files back, and only if a plan is on screen.
- «Обзор…», the path fields (Enter or leaving the field), «Переразложить старое», «3D-модели → отдельная папка» and saved rules refresh a plan only when one is shown and what it was built from has changed. With no plan on screen they search nothing.
- The old Tkinter window (`--tk`) got the same «🔍 Найти» and lost «🧹 Очистить» too.
- `tests/test_buttons.py`: a law for every button, checkbox and menu item of the window, the history and rules dialogs and the Tkinter buttons - what it does and that it does not search (a counting fake scanner). Laws check that no window has a Clear button. `tools/mutate_buttons.py`: 17 mutants, all caught.
- The Tkinter window's place and size (`tk_window_state.py`) got laws on a fake window - fixed-size and maximized windows, writing without a key, a failed write, no monitor list: coverage 79 % -> 99 %, `tools/mutate_window_state.py` 12 mutants, all caught.

736 tests green.

## 4.2.0 - 2026-09-25 - The window opens where it was closed, at the same size

Both windows write their place to `window.json` next to `config.json`: the PyQt window under `qt`, the old Tkinter one (`--tk`) under `tk`, and neither wipes the other's key. If that monitor is gone or the title bar would land off every screen, the window opens at its default size instead; a broken file does the same. Tkinter has no `restoreGeometry`, so its rule is a port of the `window-state.js` used by the calculators and Paint Pro, and a test checks the Python answers against `window-state.js` itself on a thousand random inputs.

The files now have Latin names with the version: GitHub dropped the Cyrillic from the names, so 4.1.0 shipped as `-Setup.exe` and `-portable.zip`.

674 tests green.

## 4.1.0 - 2026-09-23

First public release. The interface is in Russian; the README explains what the window shows.

### New in 4.1: rules from the window

- **⚙ Правила** (Rules): add, rename and remove categories, add and remove keywords, without touching JSON.
- While you type a keyword, the dialog counts how many files of the current plan it would take and from which categories.
- Right click a file in the plan to always put it into a category.
- Edits live in `my_rules.json` on top of the shipped `rules.json`, so updates still deliver new categories and your edits survive them.

### Also fixed

- The installer no longer ships the author's own `config.json` and `overrides.json`. A first start without settings is normal now: your Downloads folder, 3D export off, and the window writes `config.json` itself.

### Checked before release

656 tests including hypothesis properties for the rules editor, and a manual run of the built exe: a category and a keyword added from the dialog, the plan rebuilt, a right-click rule, and the edits still in place after a restart. That run found one bug (Enter in the keyword field also pressed "add category"), fixed before this build.
