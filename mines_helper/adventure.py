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

from .vision import BoardReading, Lattice, find_lattice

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


def looks_like_adventure(img: np.ndarray, lat: Optional[Lattice] = None) -> bool:
    """Dirt blocks and dark floor make most of the view."""
    lat = lat or find_lattice(img)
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
    return dirt >= 0.15 * n and dirt + floor >= 0.5 * n


def read_adventure(img: np.ndarray) -> Optional[BoardReading]:
    lat = find_lattice(img)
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
    dirt = {(r + 1, c + 1) for r in range(grid.rows) for c in range(grid.cols) if rows[r][c] in ".0"}
    # things on the floor are unknown to the logic: they may be traps
    rows = [["." if ch == "x" else ch for ch in row] for row in rows]
    # a dark floor tile without a number is not a zero: the explorer has not
    # lit it yet and a monster can hide there (Donjon 14), so it is unknown
    rows = [["." if ch == "0" else ch for ch in row] for row in rows]
    # the map continues outside the view: ring of covered cells
    padded = ["." * (grid.cols + 2)] + ["." + "".join(row) + "." for row in rows] + ["." * (grid.cols + 2)]
    plat = Lattice(grid.x0 - grid.px, grid.y0 - grid.py, grid.px, grid.py, grid.cols + 2, grid.rows + 2)
    return BoardReading(padded, plat, unsure, margin=1, adventure=True, markable=dirt)
