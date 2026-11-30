# Minesweeper Helper — the answer for Microsoft Minesweeper

[![Release](https://img.shields.io/github/v/release/dckiller51/minesweeper-helper?label=version)](https://github.com/dckiller51/minesweeper-helper/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/dckiller51/minesweeper-helper/total?label=downloads&color=brightgreen)](https://github.com/dckiller51/minesweeper-helper/releases)
[![Build](https://github.com/dckiller51/minesweeper-helper/actions/workflows/build.yml/badge.svg)](https://github.com/dckiller51/minesweeper-helper/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/github/license/dckiller51/minesweeper-helper)](LICENSE)
![Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)
![Languages](https://img.shields.io/badge/languages-EN%20%7C%20FR%20%7C%20ES%20%7C%20DE-blueviolet)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/dckiller)

[Français](README.fr.md)

Minesweeper Helper reads the board of **Microsoft Minesweeper** (Windows) and
shows, **right on the game**, which cells are certainly mines (red ✕) and which
are certainly safe (green ○). When nothing is certain, it points to the least
risky cell with its probability. It also reads any picture or screenshot of a
board.

**It never clicks in the game**: you play, it only shows the answer.

![Minesweeper Helper](docs/screenshot.png)

| | |
|---|---|
| Classic 8×8, 9×9, 16×16, Expert 30×16, Custom | ✅ |
| Daily challenges: *Flags*, *Detonation* (blow up the mines)… | ✅ including boards with holes |
| Default, Garden and Retro themes | ✅ |
| Any screen size, 100 % to 250 % scaling | ✅ |
| Wrong flags | ✅ flagged |
| Adventure (dungeons) | 🧪 new: marks on the dirt blocks of the visible part of the map |

The app is available in **English, French, Spanish and German**.

## Usage

1. Download **MinesweeperHelper.exe** from the *Releases* page and run it
   (nothing to install).
2. Open **Microsoft Minesweeper** and start a game.
3. Click **🔍 Analyse the game**: the marks appear over the game.
4. Tick **Follow the game** and the answer updates by itself after each of
   your moves.

> The whole board must be visible: in Expert (30×16), a narrow game window
> crops the board — enlarge or maximise the Minesweeper window.

Options:

- **The flags on the board are certain**: tick it for the *Flags* daily
  challenge, whose flags are given by the game. Your own flags are never
  trusted otherwise (a wrong flag would spoil every deduction around it) — and
  a flag that cannot be a mine is shown.
- **Detonation challenge**: when no mine is certain, the most likely mine is
  suggested (instead of the least risky cell).
- **Adventure**: detected automatically, or choose *Mode: Adventure* (or
  *Classic*) if the detection gets it wrong. Only the visible part of the map
  is used; the map goes on outside the window, so numbers at the edge of the
  screen are handled with care. Items, the explorer and visible traps are
  never marked. The numbers keep counting monsters and traps already met, so
  a bare floor tile is read as "a real 0, or a monster/trap already met".
  Numbers 1 to 4 are known; higher ones are ignored until captures of them
  are added.
- **Mode**: *Automatic*, *Classic*, *Challenge (4x4)* (daily challenges:
  the central 4×4 block is always a hole) or *Adventure*. Use Challenge only
  for challenge boards: on a normal board it would hide 16 real cells.
- **Choose the game area…**: if the board is not found (full screen, unusual
  window), draw a rectangle around it on the game; only that part is read
  (Esc or a simple click: back to automatic).
- **Open an image… / Paste an image**: analyses a screenshot
  (Windows + Shift + S, then "Paste an image").

> Windows SmartScreen may warn on the first launch of an unsigned .exe:
> "More info" → "Run anyway". The source code is public and the exe is built by
> GitHub Actions from it.

## How it works

- **Finding the board**: the cells repeat with a fixed spacing; the edges of
  the window's image are measured along both axes and their period gives the
  cell size, then the longest regular run gives the board.
- **Reading the cells**: each cell has a tile colour and maybe a symbol. The
  symbols (1-8, flag) are recognised by shape and colour, from real captures of
  the game in every theme. Tiles with digits tell which colour means
  "revealed" in this theme.
- **Safety first**: a number read with doubt is ignored, an "empty" cell next
  to a covered one is treated as unreadable (the game always opens around an
  empty cell), and a reading that contradicts itself is refused. Ignoring a
  number can only hide a deduction — never invent a wrong one.
- **Logic**: every number is an "exactly *n* mines among these cells"
  constraint. A cell is certain when the opposite value makes the numbers
  impossible (search with propagation). The risk of the other cells is the
  share of all valid layouts where they hold a mine.

## Support the project

Minesweeper Helper is free. If it helps you, you can buy me a coffee — any
amount you like — on Ko-fi: **https://ko-fi.com/dckiller** ☕

## Building the exe

- **On Windows**: install Python 3.10+, then double-click `build.bat` →
  `dist\MinesweeperHelper.exe`.
- **On GitHub**: `.github/workflows/build.yml` tests and builds the exe on every
  push and attaches it to a *Release* for every `v*` tag
  (`git tag v1.0.0 && git push --tags`).
- **Without the exe**: `Lancer sans exe.bat` (Python required).

## Development

```
pip install -r requirements.txt pytest
python -m pytest tests          # ~15 s
python -m mines_helper          # starts the app
```

The tests use real captures of Microsoft Minesweeper (`tests/data/`, labels in
`tests/labels.py`). `python tools/build_glyphs.py` rebuilds the symbol samples
(`mines_helper/glyphs.npz`) after adding captures; `python tools/evaluate.py`
checks every capture with a reader trained on the others.

**Translations**: every message is in `mines_helper/i18n.py`. Copy the `"en"`
block, translate the values (keep the `{placeholders}`) and add it to
`LANGUAGES`.

## Disclaimer

Independent project, **not affiliated with, endorsed or sponsored by
Microsoft**. "Microsoft Minesweeper" is a trademark of Microsoft Corporation,
used here only to say which game the app is compatible with.

MIT License — see [LICENSE](LICENSE).
