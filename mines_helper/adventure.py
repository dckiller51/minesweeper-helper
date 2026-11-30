"""Adventure mode of Microsoft Minesweeper (dungeons).

The view shows part of a bigger map: dirt blocks (covered cells), the floor
(revealed cells, with orange numbers), walls, rocks, items, the explorer and
visible traps. Each cell is classified by nearest neighbours over small
thumbnails of labelled real captures (adventure.npz).

The map goes on outside the window: a ring of covered cells is added around
the view, so that a number at the edge of the screen never yields a wrong
deduction (its hidden neighbours may hold the trap).
"""

from __future__ import annotations

import os
from typing import Optional, Tuple

import cv2
import numpy as np

from .vision import BoardReading, Lattice, _autocorr, _edge_profile, _fundamental, find_lattice

HERE = os.path.dirname(os.path.abspath(__file__))
GLYPH = 14


def full_grid(img: np.ndarray, lat: Lattice) -> Lattice:
    """The lattice extended to every complete cell of the capture."""
    H, W = img.shape[:2]
    x0, y0 = lat.x0 % lat.px, lat.y0 % lat.py
    # a lattice line a hair above the edge (y0 = -0.1) still starts a cell
    if x0 > lat.px - 3:
        x0 -= lat.px
    if y0 > lat.py - 3:
        y0 -= lat.py
    x0, y0 = max(x0, 0.0), max(y0, 0.0)
    cols = int((W - x0) // lat.px)
    rows = int((H - y0) // lat.py)
    return Lattice(x0, y0, lat.px, lat.py, cols, rows)


def _cell_stats(lab, hsv, lat, r, c):
    x, y, w, h = lat.rect(r, c)
    m = int(0.08 * min(w, h))
    L = lab[y + m:y + h - m, x + m:x + w - m]
    H = hsv[y + m:y + h - m, x + m:x + w - m]
    flat = L.reshape(-1, 3).astype(np.float32)
    med = np.median(flat, axis=0)
    hh = H.reshape(-1, 3)
    orange = ((hh[:, 0] >= 5) & (hh[:, 0] <= 24) & (hh[:, 1] > 120) & (hh[:, 2] > 170))
    dark = flat[:, 0] < 70
    return med, orange.reshape(H.shape[:2]), dark.mean()


def _glyph(mask: np.ndarray) -> Optional[np.ndarray]:
    """Shape of the orange number: bounding box, squared, GLYPH x GLYPH."""
    ys, xs = np.nonzero(mask)
    if len(ys) < 0.01 * mask.size:
        return None
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
    side = max(crop.shape)
    sq = np.zeros((side, side), np.float32)
    oy, ox = (side - crop.shape[0]) // 2, (side - crop.shape[1]) // 2
    sq[oy:oy + crop.shape[0], ox:ox + crop.shape[1]] = crop
    shape = cv2.resize(sq, (GLYPH, GLYPH), interpolation=cv2.INTER_AREA).ravel()
    aspect = crop.shape[1] / crop.shape[0]
    return np.concatenate([shape, [aspect, mask.mean() * 8]]).astype(np.float32)


def bar_top(img: np.ndarray) -> int:
    """Top of the bottom bar (hearts, keys, coins): it sits under a strip of
    grey stone that spans the whole width. Returns the image height if not
    found."""
    H = img.shape[0]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.int16)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    stone = (L > 80) & (np.abs(a - 128) < 6) & (b > 110) & (b < 128)
    frac = stone.mean(axis=1)
    for y in range(int(H * 0.65), H):
        if frac[y] > 0.6:
            return y
    return H


def classify_cells(img: np.ndarray, grid: Lattice):
    """[(code, glyph features or None)] per cell, row by row. Codes:
    "." dirt block, "x" anything else not recognised (item, explorer,
    trap, rock on the floor: unknown to the logic, may be a trap), "0" bare floor, "n" orange
    number (value read later), "#" wall, rock, frame."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    bottom = bar_top(img)
    out = []
    for r in range(grid.rows):
        for c in range(grid.cols):
            x, y, w, h = grid.rect(r, c)
            if y + 0.5 * h > bottom:
                out.append(("#", None))                       # the bottom bar
                continue
            med, orange, dark = _cell_stats(lab, hsv, grid, r, c)
            L, a, b = med
            if dark > 0.55:                                   # the floor
                if orange.mean() > 0.02:
                    out.append(("n", _glyph(orange)))
                elif dark > 0.97:
                    out.append(("0", None))
                else:
                    out.append(("x", None))                   # item, explorer, trap...
            elif b >= 145 and L > 60 and a >= 132:
                out.append((".", None))                       # dirt block
            elif b < 140 and abs(a - 128) < 10 and L > 55:
                out.append(("#", None))                       # stone: wall, rock, frame
            else:
                out.append(("x", None))                       # unknown: may hide a trap
    return out


class DigitReader:
    def __init__(self, path=os.path.join(HERE, "adventure.npz")):
        self.X = np.zeros((0, GLYPH * GLYPH + 2), np.float32)
        self.y = np.array([], dtype="<U1")
        self.accept = 1.4
        if os.path.exists(path):
            d = np.load(path)
            self.X, self.y = d["X"], d["y"]
            self.accept = float(d["accept"]) if "accept" in d else 1.4

    def predict(self, f) -> Tuple[str, bool]:
        """(digit, sure)."""
        if f is None or not len(self.y):
            return "u", False
        d = np.linalg.norm(self.X - f, axis=1)
        idx = np.argsort(d)[:3]
        labels = list(self.y[idx])
        best = max(set(labels), key=labels.count)
        sure = labels.count(best) == len(labels) and d[idx[0]] <= self.accept
        return best, sure


_READER: Optional[DigitReader] = None


def reader() -> DigitReader:
    global _READER
    if _READER is None:
        _READER = DigitReader()
    return _READER


def _orange(hsv: np.ndarray) -> np.ndarray:
    return ((hsv[..., 0] >= 5) & (hsv[..., 0] <= 24) & (hsv[..., 1] > 120) & (hsv[..., 2] > 170))


def _axis_fit(prof: np.ndarray, p: float) -> Tuple[float, float]:
    """(offset, pitch) of the lines of one axis: the phase where the edges
    line up best, then a fit on the strongest lines found near it."""
    sm = cv2.GaussianBlur(prof.reshape(1, -1).astype(np.float32), (0, 0),
                          sigmaX=max(1.0, p / 12)).ravel()
    n = int(len(sm) // p) + 1
    o = float(np.argmax([sum(sm[int(o + k * p)] for k in range(n) if int(o + k * p) < len(sm))
                         for o in range(int(p))]))
    for _ in range(3):
        ks, xs, ws = [], [], []
        for k in range(-1, int((len(sm) - o) // p) + 2):
            c = o + k * p
            i0, i1 = int(c - 0.15 * p), int(c + 0.15 * p) + 1
            if i0 < 0 or i1 > len(sm):
                continue
            i = i0 + int(np.argmax(sm[i0:i1]))
            if i in (i0, i1 - 1):
                continue
            ks.append(k); xs.append(i); ws.append(sm[i])
        if len(ks) < 3:
            break
        keep = np.array(ws) >= np.median(ws)
        if keep.sum() < 3:
            break
        pp, oo = np.polyfit(np.array(ks)[keep], np.array(xs)[keep], 1)
        if not 0.9 < pp / p < 1.1:
            break
        p, o = float(pp), float(oo % pp)
    return o, p


def adventure_lattice(img: np.ndarray) -> Optional[Lattice]:
    """Lattice of an Adventure view. The usual finder is the most precise,
    but a view of mostly bare floor has almost no cell edges and many "1"s
    whose strokes look like edges: there the pitch comes from the view with
    the numbers masked out, the cells being square."""
    h, w = img.shape[:2]
    k = min(1.0, 1700.0 / max(h, w))
    small = img if k == 1.0 else cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    mask = cv2.dilate(_orange(hsv).astype(np.uint8), np.ones((7, 7), np.uint8))
    g = cv2.inpaint(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), mask, 3, cv2.INPAINT_TELEA).astype(np.float32)
    px, py = _edge_profile(g, 0, 1.0), _edge_profile(g, 1, 1.0)
    ax, ay = _autocorr(px), _autocorr(py)
    n = min(len(ax), len(ay))
    f = _fundamental(ax[:n] + ay[:n], hi=400)
    lat = find_lattice(img)
    # a view shows about 8 to 30 cells across
    if f is None or not max(h, w) * k / 30 <= f <= max(h, w) * k / 6:
        return lat
    # Adventure cells are square: a lattice that is not is a misfit
    if (lat is not None and abs(lat.px * k - f) < 0.04 * f and abs(lat.py * k - f) < 0.04 * f
            and abs(lat.px - lat.py) < 0.015 * f / k):
        return lat
    s = f / 25
    ox, ppx = _axis_fit(_edge_profile(g, 0, s), f)
    oy, ppy = _axis_fit(_edge_profile(g, 1, s), f)
    return Lattice((ox + 0.5) / k - 0.5, (oy + 0.5) / k - 0.5, ppx / k, ppy / k,
                   int((small.shape[1] - ox) // ppx), int((small.shape[0] - oy) // ppy))


def looks_like_adventure(img: np.ndarray, lat: Optional[Lattice] = None) -> bool:
    """Dirt blocks and dark floor make most of the view, with the stone
    frame and the bottom bar (late in a level, little dirt is left)."""
    lat = lat or adventure_lattice(img)
    if lat is None:
        return False
    grid = full_grid(img, lat)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    dirt = floor = 0
    for r in range(grid.rows):
        for c in range(grid.cols):
            med, _, dark = _cell_stats(lab, hsv, grid, r, c)
            if dark > 0.55:
                floor += 1
            elif med[2] >= 145 and med[0] > 60 and med[1] >= 132:
                dirt += 1
    n = grid.rows * grid.cols
    if dirt + floor < 0.5 * n:
        return False
    return dirt >= 0.15 * n or (floor >= 0.4 * n and bar_top(img) < img.shape[0])


def open_frame(rows):
    """Full rows of "#" (and buttons) touching the top or bottom of the view become "."
    (hidden by the frame; a real wall row is only less informative)."""
    rows = [list(r) for r in rows]
    for order in (range(len(rows)), range(len(rows) - 1, -1, -1)):
        for r in order:
            # (the Menu / Back buttons sit on the top frame: "x")
            if all(ch in "#x" for ch in rows[r]) and "#" in rows[r]:
                rows[r] = ["."] * len(rows[r])
            else:
                break
    return rows


def read_adventure(img: np.ndarray) -> Optional[BoardReading]:
    lat = adventure_lattice(img)
    if lat is None:
        return None
    grid = full_grid(img, lat)
    cells = classify_cells(img, grid)
    rd = reader()
    rows, unsure = [], []
    for r in range(grid.rows):
        row = []
        for c in range(grid.cols):
            code, f = cells[r * grid.cols + c]
            if code == "n":
                d, sure = rd.predict(f)
                # an orange shape we cannot read may be a trap (spikes, a
                # torch...): it stays unknown, which never misleads
                code = d if sure else "x"
            row.append(code)
        rows.append(row)
    # (no "empty cell next to a covered one" check here: in Adventure the
    # bare floor often touches dirt blocks the explorer has not dug)
    dirt = {(r + 1, c + 1) for r in range(grid.rows) for c in range(grid.cols) if rows[r][c] == "."}
    # rows of stone at the top and bottom are the window frame and the bar:
    # the map goes on under them, so they are unknown, not walls
    rows = open_frame(rows)
    # things on the floor are unknown to the logic: they may be traps
    rows = [["." if ch == "x" else ch for ch in row] for row in rows]
    # a bare floor tile is a real 0, or the place of a monster or trap the
    # explorer already met: the numbers keep counting it (Donjon 14)
    def pad(rr):
        return ["." * (grid.cols + 2)] + ["." + "".join(row) + "." for row in rr] + ["." * (grid.cols + 2)]
    # if the numbers contradict that, the reading falls back to the bare
    # floor being simply unknown
    cautious = pad([["." if ch == "0" else ch for ch in row] for row in rows])
    rows = [["o" if ch == "0" else ch for ch in row] for row in rows]
    # the map continues outside the view: ring of covered cells
    plat = Lattice(grid.x0 - grid.px, grid.y0 - grid.py, grid.px, grid.py, grid.cols + 2, grid.rows + 2)
    return BoardReading(pad(rows), plat, unsure, margin=1, adventure=True, markable=dirt,
                        cautious=cautious)
