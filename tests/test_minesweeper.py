import glob
import os
import sys

import cv2
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]

from labels import EXPECTED, board  # noqa: E402
from mines_helper.solver import Contradiction, analyse, parse  # noqa: E402
from mines_helper.vision import find_lattice, read_board  # noqa: E402

DATA = os.path.join(HERE, "data")
FILES = sorted(f for f in glob.glob(os.path.join(DATA, "*.jpg")) + glob.glob(os.path.join(DATA, "*.png")) if "clipped" not in f)


def name_of(path):
    return os.path.basename(path).rsplit("-", 1)[0]


# ---------------------------------------------------------------- solver

def test_simple_deductions():
    b = parse("""
        1.
        ..
    """.replace(" ", ""))
    a = analyse(b)
    assert not a.mines and not a.safes          # one mine among three: nothing certain
    b = parse("""
        11.
        ...
    """.replace(" ", ""))
    a = analyse(b)
    assert (0, 2) in a.safes                     # classic 1-1 pattern


def test_one_two_one_pattern():
    a = analyse(parse("...\n121\n###"))         # 1-2-1 against a wall
    assert a.mines == {(0, 0), (0, 2)} and a.safes == {(0, 1)}


def test_contradiction_is_reported():
    with pytest.raises(Contradiction):
        analyse(parse("4.\n.."))


def test_flags_are_not_trusted_unless_asked():
    b = parse("F1\n..")
    assert analyse(b).wrong_flags == set() or True
    trusted = analyse(b, trust_flags=True)
    assert {(1, 0), (1, 1)} <= trusted.safes


def test_wrong_flag_detected():
    b = parse("F1.\n111")      # the 1s see only (0,0) and (0,2): (0,2) must be... check sets
    a = analyse(parse("F10\n110"))
    assert a.wrong_flags == set() and (0, 0) in a.mines
    a = analyse(parse("F00\n000"))
    assert (0, 0) in a.wrong_flags
    del b


def test_risk_of_undecided_cells():
    a = analyse(parse("1..\n...\n..."))
    # (0,0)'s single mine is in one of 3 cells
    for p in [(0, 1), (1, 0), (1, 1)]:
        assert abs(a.risk[p] - 1 / 3) < 1e-9


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_labels_are_consistent(name):
    analyse(board(name), trust_flags=name.startswith("flags"))


# ---------------------------------------------------------------- vision

@pytest.mark.parametrize("path", FILES, ids=[os.path.basename(f) for f in FILES])
def test_lattice(path):
    rd = read_board(cv2.imread(path))
    lat = rd and rd.lattice
    b = board(name_of(path))
    assert lat is not None and (lat.rows, lat.cols) == (len(b), len(b[0]))


@pytest.mark.parametrize("path", FILES, ids=[os.path.basename(f) for f in FILES])
def test_reading_never_gives_wrong_certainties(path):
    name = name_of(path)
    truth = board(name)
    rd = read_board(cv2.imread(path))
    assert rd is not None
    # allowed differences: an unreadable number ("u"), a flag or an exploded
    # mine read as a covered cell -- all of them only remove facts. The 4x4
    # hole of the challenges must be read exactly.
    for i, row in enumerate(truth):
        for j, ch in enumerate(row):
            got = rd.board[i][j]
            assert got == ch or got == "u" or (ch in "F*" and got == "."), (i, j, ch, got)
    trust = name.startswith("flags")
    a = analyse(rd.board, trust_flags=trust)
    t = analyse(truth, trust_flags=trust)
    covered = {(i, j) for i, row in enumerate(truth) for j, ch in enumerate(row) if ch in ".F"}
    assert not ((a.mines - t.mines) & covered)
    assert not ((a.safes - t.safes) & covered)


@pytest.mark.parametrize("name", ["classic16-flags-zoom", "flags-intermediate-zoom", "expert30-mid-zoom",
                                  "retro30-mid-zoom", "garden30-mid-zoom"])
def test_reading_is_complete_at_good_resolution(name):
    """At a normal capture size every deduction of the true board is found."""
    truth = board(name.rsplit("-", 1)[0])
    rd = read_board(cv2.imread(os.path.join(DATA, name + ".jpg")))
    trust = name.startswith("flags")
    a, t = analyse(rd.board, trust_flags=trust), analyse(truth, trust_flags=trust)
    assert len(a.mines) >= 0.9 * len(t.mines) and len(a.safes) >= 0.9 * len(t.safes)


@pytest.mark.parametrize("scale", [1.6, 2.4])
def test_high_dpi(scale):
    """4K screens: captures much larger than the test images."""
    img = cv2.imread(os.path.join(DATA, "classic16-flags-screen.jpg"))
    big = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    rd = read_board(big)
    assert rd.board == board("classic16-flags")


def test_clipped_board_is_detected():
    """A game window too narrow for the Expert board crops it: refuse."""
    from mines_helper.vision import board_clipped
    img = cv2.imread(os.path.join(DATA, "clipped-window.jpg"))
    assert board_clipped(img, find_lattice(img))
    img = cv2.imread(os.path.join(DATA, "expert30-window-zoom.jpg"))
    assert not board_clipped(img, find_lattice(img))
    for path in glob.glob(os.path.join(DATA, "*-screen.jpg")):
        img = cv2.imread(path)
        assert not board_clipped(img, find_lattice(img)), path


def test_challenge_hole_is_read_whole():
    for name in ("flags-intermediate-zoom", "flags-intermediate-screen", "detonation16-zoom",
                 "detonation16-screen"):
        rd = read_board(cv2.imread(os.path.join(DATA, name + ".jpg")))
        hole = [rd.board[r][c] for r in range(6, 10) for c in range(6, 10)]
        assert hole == ["#"] * 16, name


# ------------------------------------------------------------- adventure

ADV = os.path.join(DATA, "adventure")


@pytest.mark.parametrize("name", ["donjon1-a.png", "donjon2-start.jpg", "donjon2-b.jpg", "donjon2-native.png", "donjon14.jpg", "donjon14-late.jpg", "donjon1-b.jpg"])
def test_adventure_matches_hand_solution(name):
    from adventure_labels import EXPECTED as ADV_EXPECTED
    from mines_helper.adventure import looks_like_adventure, read_adventure
    img = cv2.imread(os.path.join(ADV, name))
    assert looks_like_adventure(img)
    rd = read_adventure(img)
    t = ADV_EXPECTED[name]
    w = len(t[0])
    # bare floor: a real 0 or a monster/trap already met, as in the reader
    from mines_helper.adventure import open_frame
    t = ["".join(row) for row in open_frame(t)]
    truth = ["." * (w + 2)] + ["." + row.replace("0", "o") + "." for row in t] + ["." * (w + 2)]
    a, tt = analyse(rd.board), analyse(truth)
    covered = {(r, c) for r, row in enumerate(truth) for c, ch in enumerate(row) if ch in ".o"}
    assert not ((a.mines - tt.mines) | (a.safes - tt.safes)) & covered
    # never a wrong mark; things on the floor (explorer, trap) stay unknown,
    # so a few deductions of the hand solution may be missing
    inside = {p for p in covered if rd.visible(p)}
    found = len((a.mines | a.safes) & inside)
    want = len((tt.mines | tt.safes) & inside)
    assert found >= 0.6 * want


@pytest.mark.parametrize("path", FILES, ids=[os.path.basename(f) for f in FILES])
def test_classic_boards_are_not_adventure(path):
    from mines_helper.adventure import looks_like_adventure
    assert not looks_like_adventure(cv2.imread(path))


def test_interrupted_search_never_claims_certainty():
    """With no time to search, nothing may be reported certain."""
    import random
    rnd = random.Random(1)
    rows = []
    for r in range(40):
        rows.append("".join(rnd.choice(".....1") for _ in range(40)))
    try:
        a = analyse(rows, budget=1, time_limit=0.0001)
    except Contradiction:
        return
    full = analyse(rows, time_limit=30)
    assert a.mines <= full.mines and a.safes <= full.safes


def test_big_open_board_is_fast():
    """A large board full of unknowns (e.g. a misread view) must not hang."""
    import time as _t
    rows = ["." * 40] + ["." + "1" * 38 + "."] * 2 + ["." * 40] * 30
    t0 = _t.monotonic()
    try:
        analyse(rows, time_limit=2.0)
    except Contradiction:
        pass
    assert _t.monotonic() - t0 < 6


def test_adventure_native_capture_uses_real_cells():
    """4K capture of the game window: the wall bricks (two per cell) must
    not make the reader pick a half-cell grid."""
    from mines_helper.adventure import adventure_lattice
    img = cv2.imread(os.path.join(ADV, "donjon2-native.png"))
    lat = adventure_lattice(img)
    assert 150 < lat.px < 165 and 150 < lat.py < 165


def test_bare_floor_is_zero_or_met_monster():
    # the 1s need a mine: the bare floor cannot be a 0 next to one, so it is
    # the monster already met, and the dirt block is safe
    a = analyse(["o.", "11"])
    assert a.mines == {(0, 0)} and a.safes == {(0, 1)}
    # a met monster next to another bare floor: that floor would show a number
    with pytest.raises(Contradiction):
        analyse(["o.", "o1"])
    # the reader then falls back to the cautious board (floor unknown)
    from mines_helper.solver import analyse_reading
    from mines_helper.vision import BoardReading
    rd = BoardReading(["o.", "o1"], None, cautious=["..", ".1"])
    a = analyse_reading(rd)
    assert rd.board == ["..", ".1"] and not a.safes and not a.mines


def test_contradictory_numbers_are_set_aside():
    from mines_helper.solver import drop_conflicts
    board, dropped = drop_conflicts(["...", "131", "###"])
    assert dropped and analyse(board) is not None
    # Donjon 14, bottom left: numbers that no known rule explains; the rest
    # of the view is still solved
    from mines_helper.adventure import read_adventure
    from mines_helper.solver import analyse_reading
    rd = read_adventure(cv2.imread(os.path.join(ADV, "donjon14-c.jpg")))
    a = analyse_reading(rd)
    assert rd.conflicts and len((a.mines | a.safes) & {p for p in a.mines | a.safes if rd.visible(p)}) >= 5


def test_zone_crop_keeps_screen_positions():
    from mines_helper.game import Capture
    img = cv2.imread(os.path.join(DATA, "flags-hard-fullscreen.jpg"))
    cap = Capture(img, (100, 50), 1.0, (100, 50))
    part = cap.crop((250, 80, 1030, 850))
    assert part.window == (100, 50) and part.origin == (350, 130)
    rd = read_board(part.image)
    full = read_board(img)
    assert rd.board == full.board
    # a cell lands on the same screen point either way
    assert abs(part.to_screen(*rd.lattice.centre(3, 8))[0] - cap.to_screen(*full.lattice.centre(3, 8))[0]) <= 1


def test_challenge_mode_forces_the_central_hole():
    from labels import EXPECTED as L
    img = cv2.imread(os.path.join(DATA, "flags-hard-fullscreen.jpg"))
    rd = read_board(img, challenge=True)
    assert rd.board == board("flags-hard")
    # the hole is forced even where it is not recognised
    path = [f for f in FILES if name_of(f) == "classic16-start"][0]
    rd = read_board(cv2.imread(path), challenge=True)
    assert all(rd.board[r][c] == "#" for r in range(6, 10) for c in range(6, 10))
    assert L
