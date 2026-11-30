"""Reading a Microsoft Minesweeper board from a screenshot.

1. The cells form a regular lattice: the tile edges repeat with a fixed pitch
   along both axes. Autocorrelation of the edge profiles gives the pitch, then
   the longest evenly spaced run of edges gives the board's extent.
2. Each cell has a base colour (its tile) and maybe a symbol in its centre.
   Symbols (1-8, flag) are recognised by a nearest-neighbour classifier
   trained on real captures (shape + colour), see glyphs.npz.
3. The cells holding digits tell what a revealed tile looks like in this
   theme; a cell without symbol on such a tile is an empty revealed cell, any
   other tile is covered. Cells looking like the background are holes ("#").

Everything works in any resolution and any of the game's themes.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

Cell = Tuple[int, int]
GLYPH = 14                      # glyph feature size
HERE = os.path.dirname(os.path.abspath(__file__))


# ----------------------------------------------------------------- lattice

@dataclass
class Lattice:
    x0: float
    y0: float
    px: float
    py: float
    cols: int
    rows: int

    def rect(self, r: int, c: int) -> Tuple[int, int, int, int]:
        """(x, y, w, h) of a cell, in image pixels."""
        x, y = self.x0 + c * self.px, self.y0 + r * self.py
        return int(round(x)), int(round(y)), int(round(self.px)), int(round(self.py))

    def centre(self, r: int, c: int) -> Tuple[float, float]:
        return self.x0 + (c + 0.5) * self.px, self.y0 + (r + 0.5) * self.py


def _edge_profile(gray, axis, sigma):
    s = cv2.GaussianBlur(gray, (0, 0), sigma)
    if axis == 0:
        return np.abs(np.diff(s, axis=1)).mean(axis=0)
    return np.abs(np.diff(s, axis=0)).mean(axis=1)


def _autocorr(p):
    base = cv2.GaussianBlur(p.reshape(1, -1).astype(np.float32), (0, 0), sigmaX=25).ravel()
    q = p - base
    ac = np.correlate(q, q, mode="full")[len(q) - 1:]
    return ac / (ac[0] + 1e-9)


def _fundamental(ac, lo=9, hi=220):
    hi = min(hi, len(ac) - 2)
    peaks = [k for k in range(lo, hi) if ac[k] > ac[k - 1] and ac[k] >= ac[k + 1] and ac[k] > 0.1]
    if not peaks:
        return None
    top = max(ac[k] for k in peaks)
    k = next(k for k in peaks if ac[k] >= 0.6 * top)       # the period, not a multiple
    for m in (6, 5, 4, 3, 2):                                # a weaker true period below?
        kk = k / m
        near = [q for q in peaks if abs(q - kk) <= max(1.5, 0.06 * kk)]
        if kk >= lo and near and max(ac[q] for q in near) >= 0.3 * top:
            k = max(near, key=lambda q: ac[q])
            break
    a, b, c = ac[k - 1], ac[k], ac[k + 1]
    return float(k + 0.5 * (a - c) / (a - 2 * b + c + 1e-9))


def _chain(p, pitch):
    """Longest run of evenly spaced edges: (start, pitch, number of cells)."""
    sm = cv2.GaussianBlur(p.reshape(1, -1).astype(np.float32), (0, 0),
                          sigmaX=max(1.0, pitch / 10)).ravel()
    pk = [i for i in range(1, len(sm) - 1) if sm[i] >= sm[i - 1] and sm[i] > sm[i + 1]]
    thr = np.percentile(sm, 50)
    pk = [i for i in pk if sm[i] > thr]
    pk_arr = np.array(pk)
    best: List[int] = []
    for s in pk:
        ch = [s]
        while True:
            exp = ch[-1] + pitch
            near = pk_arr[np.abs(pk_arr - exp) <= pitch * 0.2] if len(pk_arr) else []
            if len(near) == 0:
                break
            ch.append(int(near[np.argmin(np.abs(near - exp))]))
        if len(ch) > len(best) or (len(ch) == len(best) and sm[ch].sum() > sm[best].sum()):
            best = ch
    if len(best) < 3:
        return None
    st = sm[best]
    med = np.median(st)
    while len(best) > 3 and st[0] < 0.35 * med:      # faint background grid around
        best, st = best[1:], st[1:]
    while len(best) > 3 and st[-1] < 0.35 * med:
        best, st = best[:-1], st[:-1]
    xs = np.array(best, float)
    slope, icpt = np.polyfit(np.arange(len(xs)), xs, 1)
    return float(icpt), float(slope), len(xs) - 1


def _lattice_for(g, pitch) -> Optional[Lattice]:
    s = max(1.0, pitch / 25)
    px, py = _edge_profile(g, 0, s), _edge_profile(g, 1, s)
    cx, cy = _chain(px, pitch), _chain(py, pitch)
    if not cx or not cy:
        return None
    for _ in range(3):           # profiles restricted to the board's span on the other axis
        x0, x1 = int(max(0, cx[0] - pitch)), int(cx[0] + cx[1] * cx[2] + pitch)
        y0, y1 = int(max(0, cy[0] - pitch)), int(cy[0] + cy[1] * cy[2] + pitch)
        ny = _chain(_edge_profile(g[:, x0:x1], 1, s), pitch)
        nx = _chain(_edge_profile(g[y0:y1, :], 0, s), pitch)
        if not nx or not ny or (nx, ny) == (cx, cy):
            cx, cy = nx or cx, ny or cy
            break
        cx, cy = nx, ny
    if cx[2] < 4 or cy[2] < 4:
        return None
    if not (0.92 < cx[1] / pitch < 1.08 and 0.92 < cy[1] / pitch < 1.08):
        return None
    return Lattice(cx[0], cy[0], cx[1], cy[1], cx[2], cy[2])


def find_lattice(img: np.ndarray) -> Optional[Lattice]:
    """The board's lattice. Large captures (4K screens) are searched on a
    reduced copy: fine textures then stop competing with the cells."""
    h, w = img.shape[:2]
    k = 1700.0 / max(h, w)
    if k < 0.9:
        small = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        lat = _find_lattice(small)
        if lat is None:
            return None
        return Lattice((lat.x0 + 0.5) / k - 0.5, (lat.y0 + 0.5) / k - 0.5, lat.px / k, lat.py / k,
                       lat.cols, lat.rows)
    return _find_lattice(img)


def _find_lattice(img: np.ndarray) -> Optional[Lattice]:
    """Several candidate pitches are tried (each axis's period, their common
    period, divisors and multiples); see below for the choice."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    px, py = _edge_profile(g, 0, 1.0), _edge_profile(g, 1, 1.0)
    ax, ay = _autocorr(px), _autocorr(py)
    n = min(len(ax), len(ay))
    cands = []
    for f in (_fundamental(ax[:n] + ay[:n]), _fundamental(ax), _fundamental(ay)):
        if f:
            for m in (1, 2, 3, 4):
                if f / m >= 9:
                    cands.append(f / m)
            for m in (2, 3):             # the period found may be half a cell (bricks)
                if f * m <= min(g.shape) / 3:
                    cands.append(f * m)
    found, tried = [], []
    for p in sorted(cands):
        if any(abs(p - q) < 0.03 * q for q in tried):
            continue
        tried.append(p)
        lat = _lattice_for(g, p)
        if lat:
            found.append(lat)
    # the board's lattice is the one whose lines stand out most from the
    # lines halfway between them: real cell edges vs. the inside of the
    # cells. A multiple of the pitch has strong halfway lines (contrast ~0),
    # a fraction of it (e.g. two wall bricks per Adventure cell) has
    # alternately weak lines. Measured on 31 captures: the real lattice
    # always wins; ties go to the finest lattice.
    if not found:
        return None
    scored = [(_contrast(g, lt), lt) for lt in found]
    top = max(sc for sc, _ in scored)
    near = [lt for sc, lt in scored if sc >= top - 0.05]
    return min(near, key=lambda lt: lt.px)


def _contrast(g, lat: Lattice) -> float:
    sc = []
    for axis, (x0, step, n, lo, hi) in (
            (0, (lat.x0, lat.px, lat.cols, lat.y0, lat.y0 + lat.rows * lat.py)),
            (1, (lat.y0, lat.py, lat.rows, lat.x0, lat.x0 + lat.cols * lat.px))):
        main = _line_strength(g, x0, step, n, axis, lo, hi)
        half = _line_strength(g, x0 + step / 2, step, n - 1, axis, lo, hi)
        sc.append(1 - half / main if main > 0 else 0.0)
    return min(sc)


def _line_strength(g, start, step, n, axis, lo, hi):
    """Mean edge strength of the lines start + k*step (k = 0..n) of an axis,
    measured across [lo, hi) of the other axis."""
    sl = g[int(max(0, lo)):int(hi), :] if axis == 0 else g[:, int(max(0, lo)):int(hi)]
    prof = _edge_profile(sl, axis, max(1.0, step / 25))
    sm = cv2.GaussianBlur(prof.reshape(1, -1).astype(np.float32), (0, 0),
                          sigmaX=max(1.0, step / 12)).ravel()
    vals = []
    for k in range(n + 1):
        x = start + k * step
        i0, i1 = int(x - step * 0.12), int(x + step * 0.12) + 1
        if 0 <= i0 and i1 <= len(sm):
            vals.append(sm[i0:i1].max())
    return float(np.median(vals)) if vals else 0.0


# ------------------------------------------------------------------- cells

def _inner(lab, lat: Lattice, r, c, inset=0.18):
    x, y, w, h = lat.rect(r, c)
    m = int(round(inset * min(w, h)))
    return lab[max(0, y + m):y + h - m, max(0, x + m):x + w - m]


def _base(inner):
    """Colour of the tile (largest colour cluster of the cell centre) and its
    texture spread. A digit can cover most of a small cell's border, so the
    border median alone is not reliable."""
    px = inner.reshape(-1, 3).astype(np.float32)
    ih, iw = inner.shape[:2]
    k = max(1, min(ih, iw) // 5)
    ring = np.concatenate([inner[:k].reshape(-1, 3), inner[-k:].reshape(-1, 3),
                           inner[:, :k].reshape(-1, 3), inner[:, -k:].reshape(-1, 3)])
    base = np.median(ring, axis=0)
    if len(px) >= 12:
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, lbl, ctr = cv2.kmeans(px, 3, None, crit, 2, cv2.KMEANS_PP_CENTERS)
        counts = np.bincount(lbl.ravel(), minlength=3)
        # the tile: biggest cluster, unless the ring clearly says otherwise
        order = np.argsort(-counts)
        cand = ctr[order[0]]
        ring_share = (np.linalg.norm(ring - cand, axis=1) < 25).mean()
        if ring_share >= 0.35:
            sel = px[lbl.ravel() == order[0]]
            base = np.median(sel, axis=0)
    d = np.linalg.norm(px - base, axis=1)
    spread = float(np.median(d[d < np.percentile(d, 60) + 1e-6])) if len(d) else 0.0
    return base, spread


def glyph_features(inner, base, spread) -> Optional[np.ndarray]:
    """Shape (GLYPH x GLYPH) + size + colour of the symbol in a cell, or None."""
    d = np.linalg.norm(inner - base, axis=2)
    thr = max(34.0, 3.0 * spread + 18.0)
    mask = (d > thr).astype(np.uint8)
    h, w = mask.shape
    n, lab_img, stats, cents = cv2.connectedComponentsWithStats(mask, 8)
    keep = np.zeros_like(mask)
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA]
        cx, cy = cents[i]
        if area >= 0.012 * h * w and abs(cx - w / 2) < 0.38 * w and abs(cy - h / 2) < 0.38 * h:
            keep[lab_img == i] = 1
    frac = keep.mean()
    if frac < 0.035:
        return None
    ys, xs = np.nonzero(keep)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop = keep[y0:y1, x0:x1].astype(np.float32)
    side = max(crop.shape)
    sq = np.zeros((side, side), np.float32)
    oy, ox = (side - crop.shape[0]) // 2, (side - crop.shape[1]) // 2
    sq[oy:oy + crop.shape[0], ox:ox + crop.shape[1]] = crop
    shape = cv2.resize(sq, (GLYPH, GLYPH), interpolation=cv2.INTER_AREA).ravel()
    col = np.median(inner[keep > 0], axis=0)
    hh = (y1 - y0) / h
    aspect = (x1 - x0) / max(1, (y1 - y0))
    colour = np.array([(col[0] - 128) / 128, (col[1] - 128) / 64, (col[2] - 128) / 64])
    return np.concatenate([shape, [aspect, hh * 2, frac * 4], colour * 1.5]).astype(np.float32)


class GlyphReader:
    """k-NN over glyph samples from real captures."""

    def __init__(self, path=os.path.join(HERE, "glyphs.npz")):
        self.X = np.zeros((0, GLYPH * GLYPH + 6), np.float32)
        self.y = np.array([], dtype="<U1")
        if os.path.exists(path):
            data = np.load(path)
            self.X, self.y = data["X"], data["y"]

    def predict(self, f: np.ndarray, k: int = 5) -> Tuple[str, float]:
        if not len(self.y):
            return "?", 0.0
        d = np.linalg.norm(self.X - f, axis=1)
        idx = np.argsort(d)[:k]
        votes: Dict[str, float] = {}
        for i in idx:
            votes[self.y[i]] = votes.get(self.y[i], 0) + 1.0 / (d[i] + 0.05)
        best = max(votes, key=votes.get)
        conf = votes[best] / sum(votes.values())
        if d[idx[0]] > 4.0:                       # nothing similar has ever been seen
            conf = min(conf, 0.3)
        return best, conf


_READER: Optional[GlyphReader] = None


def reader() -> GlyphReader:
    global _READER
    if _READER is None:
        _READER = GlyphReader()
    return _READER


# ----------------------------------------------------------------- reading

@dataclass
class BoardReading:
    board: List[str]                      # rows of codes, see solver.py
    lattice: Lattice
    unsure: List[Cell] = field(default_factory=list)   # digits read with low confidence
    theme_bases: Dict[str, list] = field(default_factory=dict)
    margin: int = 0        # rings of off-screen cells added around the view (Adventure)
    adventure: bool = False
    markable: Optional[set] = None   # cells worth a mark (Adventure: dirt blocks only)
    cautious: Optional[List[str]] = None   # board to use if this one is contradictory
    conflicts: List[Cell] = field(default_factory=list)  # numbers set aside (contradictory)

    def visible(self, p: Cell) -> bool:
        m = self.margin
        inside = m <= p[0] < len(self.board) - m and m <= p[1] < len(self.board[0]) - m
        return inside and (self.markable is None or p in self.markable)


def _background(lab, lat: Lattice):
    """Median colour of a strip around the board."""
    H, W = lab.shape[:2]
    x0, y0 = int(lat.x0), int(lat.y0)
    x1, y1 = int(lat.x0 + lat.cols * lat.px), int(lat.y0 + lat.rows * lat.py)
    m = max(2, int(lat.px * 0.25))
    parts = []
    if y0 - m >= 0:
        parts.append(lab[max(0, y0 - 2 * m):y0 - m, x0:x1].reshape(-1, 3))
    if y1 + m < H:
        parts.append(lab[y1 + m:min(H, y1 + 2 * m), x0:x1].reshape(-1, 3))
    if x0 - m >= 0:
        parts.append(lab[y0:y1, max(0, x0 - 2 * m):x0 - m].reshape(-1, 3))
    if x1 + m < W:
        parts.append(lab[y0:y1, x1 + m:min(W, x1 + 2 * m)].reshape(-1, 3))
    parts = [p for p in parts if len(p)]
    if not parts:
        return None
    return np.median(np.concatenate(parts), axis=0)


def board_clipped(img: np.ndarray, lat: Lattice) -> bool:
    """True when the game shows only part of the board (window too small: the
    game crops the board at the window edge or shades it under its side
    panel). Meant for captures of the game window, where the board always has
    a margin of background around it."""
    H, W = img.shape[:2]
    x0, y0 = lat.x0, lat.y0
    x1, y1 = lat.x0 + lat.cols * lat.px, lat.y0 + lat.rows * lat.py
    m = 0.75 * lat.px
    if x0 < m or y0 < m or x1 > W - m or y1 > H - m:
        return True
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    a, b = int(0.08 * lat.px), max(int(0.08 * lat.px) + 2, int(0.4 * lat.px))
    ys, xs = slice(int(y0), int(y1)), slice(int(x0), int(x1))
    strips = {
        "left": lab[ys, int(x0) - b:int(x0) - a],
        "right": lab[ys, int(x1) + a:int(x1) + b],
        "top": lab[int(y0) - b:int(y0) - a, xs],
        "bottom": lab[int(y1) + a:int(y1) + b, xs],
    }
    med = {k: np.median(v.reshape(-1, 3), axis=0) for k, v in strips.items() if v.size}
    if len(med) < 4:
        return True
    # each side must look like the background seen on the other axis
    for side, other in (("left", ("top", "bottom")), ("right", ("top", "bottom")),
                        ("top", ("left", "right")), ("bottom", ("left", "right"))):
        if min(np.linalg.norm(med[side] - med[o]) for o in other) > 25 and \
                np.linalg.norm(med[other[0]] - med[other[1]]) < 15:
            return True
    return False


def read_cells(img: np.ndarray, lat: Lattice):
    """Per cell: (base Lab, ring spread, glyph features or None)."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    out = {}
    for r in range(lat.rows):
        for c in range(lat.cols):
            inner = _inner(lab, lat, r, c)
            if inner.size == 0:
                out[(r, c)] = (np.zeros(3), 0.0, None)
                continue
            base, spread = _base(inner)
            out[(r, c)] = (base, spread, glyph_features(inner, base, spread))
    return out, lab


def read_board(img: np.ndarray, min_conf: float = 0.8, lat: Optional[Lattice] = None,
               _trim: int = 4, challenge: bool = False) -> Optional[BoardReading]:
    """challenge=True: a daily challenge board, whose central 4x4 block is
    always a hole (chosen by the player, so not guessed)."""
    lat = lat or find_lattice(img)
    if lat is None:
        return None
    rd = _read_board(img, lat, min_conf, challenge)
    # a first or last row/column with no tile at all is not part of the board:
    # an edge of the window (e.g. the title bar in full screen) taken as a line
    b = rd.board
    if _trim and lat.rows > 4 and lat.cols > 4:
        cut = None
        if set(b[0]) == {"#"}:
            cut = Lattice(lat.x0, lat.y0 + lat.py, lat.px, lat.py, lat.cols, lat.rows - 1)
        elif set(b[-1]) == {"#"}:
            cut = Lattice(lat.x0, lat.y0, lat.px, lat.py, lat.cols, lat.rows - 1)
        elif {row[0] for row in b} == {"#"}:
            cut = Lattice(lat.x0 + lat.px, lat.y0, lat.px, lat.py, lat.cols - 1, lat.rows)
        elif {row[-1] for row in b} == {"#"}:
            cut = Lattice(lat.x0, lat.y0, lat.px, lat.py, lat.cols - 1, lat.rows)
        if cut is not None:
            return read_board(img, min_conf, cut, _trim - 1, challenge)
    return rd


def _read_board(img: np.ndarray, lat: Lattice, min_conf: float, challenge: bool = False) -> BoardReading:
    cells, lab = read_cells(img, lat)
    rd = reader()
    bg = _background(lab, lat)
    labels: Dict[Cell, Tuple[str, float]] = {}
    for p, (base, spread, f) in cells.items():
        labels[p] = rd.predict(f) if f is not None else ("", 1.0)
    digits = {p for p, (l, cf) in labels.items() if l.isdigit() and cf >= min_conf}
    # group the tile colours; a group is "revealed" when digits are a real
    # share of it (one stray false digit on grass must not turn it revealed)
    keys = list(cells)
    bases = np.array([cells[p][0] for p in keys])
    centres: List[np.ndarray] = []
    members: List[List[int]] = []
    for i, b in enumerate(bases):
        if centres:
            dist = [np.linalg.norm(b - c) for c in centres]
            j = int(np.argmin(dist))
            if dist[j] < 11:
                members[j].append(i)
                centres[j] = bases[members[j]].mean(axis=0)
                continue
        centres.append(b.copy())
        members.append([i])
    group_of = {}
    revealed_group = set()
    for j, idx in enumerate(members):
        nd = sum(1 for i in idx if keys[i] in digits)
        if nd and nd >= 0.08 * len(idx):
            revealed_group.add(j)
        for i in idx:
            group_of[keys[i]] = j

    board, unsure = [], []
    for r in range(lat.rows):
        row = []
        for c in range(lat.cols):
            base, spread, f = cells[(r, c)]
            l, cf = labels[(r, c)]
            is_rev = group_of[(r, c)] in revealed_group
            if l == "*" and cf >= min_conf:
                row.append("*")                 # exploded mine (Detonation challenge)
            elif bg is not None and f is None and np.linalg.norm(base - bg) < 14 and not is_rev:
                # a hole has no symbol; anything doubtful stays a covered cell
                # (a covered cell too many never makes a deduction wrong)
                row.append("#")
            elif l == "F" and cf >= min_conf:
                row.append("F")
            elif l.isdigit() and is_rev:
                row.append(l)
                if cf < min_conf:
                    unsure.append((r, c))
            elif is_rev:
                if f is not None:              # a symbol we can't read on a revealed tile
                    unsure.append((r, c))
                    row.append("u")
                else:
                    row.append("0")
            else:
                row.append(".")
        board.append("".join(row))
    # unsure digits must not be used as facts: "u" = revealed, unreadable
    out = [list(row) for row in board]
    # daily challenges always have a 4x4 hole in the centre of the board (with
    # a big icon drawn in it): when part of it looks like background, it is
    # the whole block
    if lat.rows % 2 == 0 and lat.cols % 2 == 0 and lat.rows >= 8 and lat.cols >= 8:
        r0, c0 = lat.rows // 2 - 2, lat.cols // 2 - 2
        block = [(r, c) for r in range(r0, r0 + 4) for c in range(c0, c0 + 4)]
        if challenge or (sum(out[r][c] == "#" for r, c in block) >= 6 and
                         not any(out[r][c].isdigit() or out[r][c] in "u*" for r, c in block)):
            for r, c in block:
                out[r][c] = "#"
            unsure[:] = [p for p in unsure if p not in set(block)]
    # the game's holes are big shapes: a small patch of "hole" is more likely
    # a tile we could not read (e.g. an exploded mine) -> keep it covered
    seen = set()
    for r in range(lat.rows):
        for c in range(lat.cols):
            if out[r][c] != "#" or (r, c) in seen:
                continue
            comp, stack = [], [(r, c)]
            seen.add((r, c))
            while stack:
                y, x = stack.pop()
                comp.append((y, x))
                for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= yy < lat.rows and 0 <= xx < lat.cols and out[yy][xx] == "#" \
                            and (yy, xx) not in seen:
                        seen.add((yy, xx))
                        stack.append((yy, xx))
            if len(comp) < 4:
                for (y, x) in comp:
                    out[y][x] = "."
    for (r, c) in unsure:
        out[r][c] = "u"
    # the game opens every neighbour of an empty cell: an "empty" cell next to
    # a covered one is a digit we failed to see
    for r in range(lat.rows):
        for c in range(lat.cols):
            if out[r][c] == "0" and any(out[rr][cc] in ".F"
                                        for rr in range(max(0, r - 1), min(lat.rows, r + 2))
                                        for cc in range(max(0, c - 1), min(lat.cols, c + 2))):
                out[r][c] = "u"
                unsure.append((r, c))
    return BoardReading(["".join(r) for r in out], lat, unsure)
