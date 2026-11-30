"""Minesweeper logic: which covered cells are certainly mines or certainly safe,
and the risk of the others.

A board is a list of rows of one-character codes:
    "."  covered cell            "F"  covered cell with a flag
    "0".."8"  revealed number    "#"  no cell (holes in challenge boards)
    "?"  covered cell with a question mark (same as ".")
    "*"  revealed mine (lost game)
    "u"  revealed cell whose number could not be read (no constraint)

Flags are NOT trusted by default: a player's flag can be wrong, and a wrong
flag would make every deduction around it wrong. Pass trust_flags=True for
boards whose flags are given by the game (the "Flags" daily challenge).

The answer is sound: a cell is reported certain only if the opposite value
contradicts the numbers. Ignoring a number (unreadable digit) can only make
the answer less complete, never wrong.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

Cell = Tuple[int, int]
COVERED = set(".?F")


class Contradiction(Exception):
    """The numbers cannot all be right: the board was misread."""


@dataclass
class Analysis:
    mines: Set[Cell] = field(default_factory=set)       # certain mines
    safes: Set[Cell] = field(default_factory=set)       # certain safe cells
    risk: Dict[Cell, float] = field(default_factory=dict)  # mine probability (frontier)
    wrong_flags: Set[Cell] = field(default_factory=set)  # flags that cannot be mines
    complete: bool = True                               # False if a search budget ran out

    def best_guess(self) -> Optional[Cell]:
        """The frontier cell least likely to be a mine (when nothing is safe)."""
        cand = {p: r for p, r in self.risk.items() if p not in self.mines}
        return min(cand, key=cand.get) if cand else None


def neighbours(board: Sequence[str], r: int, c: int):
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr or dc:
                rr, cc = r + dr, c + dc
                if 0 <= rr < len(board) and 0 <= cc < len(board[rr]) and board[rr][cc] != "#":
                    yield rr, cc


def constraints(board: Sequence[str], trust_flags: bool = False):
    """[(frozenset of unknown cells, mines among them)] from the numbers."""
    out = []
    for r, row in enumerate(board):
        for c, ch in enumerate(row):
            if not ch.isdigit():
                continue
            unknown, known = set(), 0
            for p in neighbours(board, r, c):
                v = board[p[0]][p[1]]
                if v == "*" or (v == "F" and trust_flags):
                    known += 1
                elif v in COVERED:
                    unknown.add(p)
            need = int(ch) - known
            if need < 0 or need > len(unknown):
                raise Contradiction(f"number {ch} at row {r + 1}, column {c + 1}")
            if unknown:
                out.append((frozenset(unknown), need))
    return out


class _Search:
    """DPLL over "exactly k of these cells" constraints."""

    def __init__(self, cons, budget, deadline=None):
        self.deadline = deadline
        self.cons = cons
        self.by_cell: Dict[Cell, List[int]] = {}
        for i, (u, _) in enumerate(cons):
            for p in u:
                self.by_cell.setdefault(p, []).append(i)
        self.budget = budget
        self.exhausted = False

    def _propagate(self, a: Dict[Cell, int], queue: List[int]) -> bool:
        while queue:
            i = queue.pop()
            u, n = self.cons[i]
            m = sum(a.get(p, 0) for p in u)
            free = [p for p in u if p not in a]
            if m > n or m + len(free) < n:
                return False
            if free and (m == n or m + len(free) == n):
                v = 0 if m == n else 1
                for p in free:
                    a[p] = v
                    queue.extend(self.by_cell[p])
        return True

    def solve(self, a: Dict[Cell, int], start: List[int]) -> Optional[Dict[Cell, int]]:
        """One full assignment extending `a`, or None."""
        self.budget -= 1
        if self.budget < 0 or (self.deadline and self.budget % 256 == 0 and time.monotonic() > self.deadline):
            self.exhausted = True
            return None
        a = dict(a)
        if not self._propagate(a, list(start)):
            return None
        # branch on a free cell of the tightest constraint
        best, best_free = None, None
        for i, (u, n) in enumerate(self.cons):
            free = [p for p in u if p not in a]
            if free and (best_free is None or len(free) < len(best_free)):
                best, best_free = i, free
        if best is None:
            return a
        p = best_free[0]
        for v in (1, 0):
            a2 = dict(a)
            a2[p] = v
            res = self.solve(a2, self.by_cell[p])
            if res is not None:
                return res
            if self.exhausted:
                return None
        return None


def _components(cons):
    cells = {p for u, _ in cons for p in u}
    parent = {p: p for p in cells}

    def find(p):
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    for u, _ in cons:
        u = list(u)
        for q in u[1:]:
            parent[find(q)] = find(u[0])
    groups: Dict[Cell, list] = {}
    for i, (u, _) in enumerate(cons):
        groups.setdefault(find(next(iter(u))), []).append(i)
    return [[cons[i] for i in idx] for idx in groups.values()]


def _count_solutions(cons, limit=100000, deadline=None):
    """Exact per-cell mine counts over all solutions (small components)."""
    cells = sorted({p for u, _ in cons for p in u}, key=lambda p: -sum(p in u for u, _ in cons))
    by_cell = {p: [i for i, (u, _) in enumerate(cons) if p in u] for p in cells}
    mines = [0] * len(cons)
    free = [len(u) for u, _ in cons]
    counts = {p: 0 for p in cells}
    total = [0]
    nodes = [0]
    assign: Dict[Cell, int] = {}

    def rec(k):
        nodes[0] += 1
        if nodes[0] > limit or (deadline and nodes[0] % 512 == 0 and time.monotonic() > deadline):
            raise TimeoutError
        if k == len(cells):
            total[0] += 1
            for p, v in assign.items():
                counts[p] += v
            return
        p = cells[k]
        for v in (0, 1):
            ok = True
            for i in by_cell[p]:
                m, f = mines[i] + v, free[i] - 1
                if m > cons[i][1] or m + f < cons[i][1]:
                    ok = False
                    break
            if not ok:
                continue
            for i in by_cell[p]:
                mines[i] += v
                free[i] -= 1
            assign[p] = v
            rec(k + 1)
            del assign[p]
            for i in by_cell[p]:
                mines[i] -= v
                free[i] += 1

    rec(0)
    return total[0], counts


def analyse(board: Sequence[str], trust_flags: bool = False, budget: int = 20000,
            time_limit: float = 4.0) -> Analysis:
    """Certain mines, certain safe cells and frontier risks of a board.
    Past time_limit seconds the search stops: what is reported stays
    certain, only less complete (Analysis.complete is then False)."""
    res = Analysis()
    deadline = time.monotonic() + time_limit if time_limit else None
    cons = constraints(board, trust_flags)
    for comp in _components(cons):
        s = _Search(comp, budget, deadline)
        first = s.solve({}, list(range(len(comp))))
        if first is None:
            if s.exhausted:
                res.complete = False
                continue
            raise Contradiction("the numbers have no solution")
        seen = {p: {v} for p, v in first.items()}
        for p in list(first):
            if len(seen[p]) == 2:
                continue
            other = 1 - first[p]
            sol = s.solve({p: other}, s.by_cell[p])
            if sol is not None:
                for q, v in sol.items():
                    seen.setdefault(q, set()).add(v)
            elif s.exhausted:
                # not proven either way: the cell must NOT be reported certain
                seen[p] = {0, 1}
                res.complete = False
                s.exhausted, s.budget = False, budget
        for p, vals in seen.items():
            if vals == {1}:
                res.mines.add(p)
            elif vals == {0}:
                res.safes.add(p)
        # risk of the undecided cells
        undecided = [p for p, v in seen.items() if len(v) == 2]
        if undecided:
            try:
                if len({p for u, _ in comp for p in u}) > 60:
                    raise TimeoutError
                total, counts = _count_solutions(comp, deadline=deadline)
                for p in undecided:
                    res.risk[p] = counts[p] / total
            except TimeoutError:
                for p in undecided:       # local estimate: worst constraint around it
                    res.risk[p] = max(n / len(u) for u, n in comp if p in u)
    for p in res.mines:
        res.risk[p] = 1.0
    for p in res.safes:
        res.risk[p] = 0.0
    if not trust_flags:
        flags = {(r, c) for r, row in enumerate(board) for c, ch in enumerate(row) if ch == "F"}
        res.wrong_flags = flags & res.safes
    return res


def parse(text: str) -> List[str]:
    rows = [r.strip() for r in text.strip().splitlines() if r.strip()]
    if len({len(r) for r in rows}) != 1:
        raise ValueError("rows of different lengths")
    return rows


def analyse_reading(rd, trust_flags=False, **kw):
    """analyse() of a BoardReading; a contradictory board falls back to the
    reading's cautious version (rd.board is then replaced by it)."""
    try:
        return analyse(rd.board, trust_flags=trust_flags, **kw)
    except Contradiction:
        if not getattr(rd, "cautious", None):
            raise
        rd.board, rd.cautious = rd.cautious, None
        return analyse(rd.board, trust_flags=trust_flags, **kw)
