"""Minesweeper logic: which covered cells are certainly mines or certainly safe,
and the risk of the others.

A board is a list of rows of one-character codes:
    "."  covered cell            "F"  covered cell with a flag
    "0".."8"  revealed number    "#"  no cell (holes in challenge boards)
    "?"  covered cell with a question mark (same as ".")
    "*"  revealed mine (lost game)
    "u"  revealed cell whose number could not be read (no constraint)
    "o"  Adventure bare floor: either a real 0, or the place of a monster or
         trap already met, which the numbers still count. Never shown as a
         move; its neighbours are safe if it is a 0.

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
UNKNOWN = COVERED | {"o"}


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
                elif v in UNKNOWN:
                    unknown.add(p)
            need = int(ch) - known
            if need < 0 or need > len(unknown):
                raise Contradiction(f"number {ch} at row {r + 1}, column {c + 1}")
            if unknown:
                out.append((frozenset(unknown), need))
    return out


def implications(board: Sequence[str]):
    """[(y, x)]: y can be a mine only if x is ("o" cells: a bare floor that
    is not a met monster is a 0, so its neighbours hold nothing)."""
    out = []
    for r, row in enumerate(board):
        for c, ch in enumerate(row):
            if ch == "o":
                for p in neighbours(board, r, c):
                    if board[p[0]][p[1]] in UNKNOWN:
                        out.append((p, (r, c)))
    return out


class _Search:
    """DPLL over "exactly k of these cells" constraints and "y implies x"
    pairs. Constraint i is queued as i, the pairs of cell p as ("c", p)."""

    def __init__(self, cons, budget, deadline=None, imps=()):
        self.deadline = deadline
        self.cons = cons
        self.imps = list(imps)
        self.by_cell: Dict[Cell, list] = {}
        for i, (u, _) in enumerate(cons):
            for p in u:
                self.by_cell.setdefault(p, []).append(i)
        self.imp_of: Dict[Cell, list] = {}
        for y, x in self.imps:
            self.imp_of.setdefault(y, []).append((y, x))
            self.imp_of.setdefault(x, []).append((y, x))
        for p in self.imp_of:
            self.by_cell.setdefault(p, []).append(("c", p))
        self.cells = list(self.by_cell)
        self.budget = budget
        self.exhausted = False

    def _propagate(self, a: Dict[Cell, int], queue: list) -> bool:
        while queue:
            i = queue.pop()
            if isinstance(i, tuple):                 # implications of a cell
                for y, x in self.imp_of[i[1]]:
                    vy, vx = a.get(y), a.get(x)
                    if vy == 1 and vx == 0:
                        return False
                    if vy == 1 and vx is None:
                        a[x] = 1
                        queue.extend(self.by_cell[x])
                    elif vx == 0 and vy is None:
                        a[y] = 0
                        queue.extend(self.by_cell[y])
                continue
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
            # cells only tied by implications: "o" cells met, others empty
            # (always consistent: a free y is 0, a free x is 1)
            for p in self.cells:
                if p not in a:
                    a[p] = 1 if any(x == p for _, x in self.imp_of.get(p, ())) else 0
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


def _components(cons, imps=()):
    """[(constraints, implications)] of each group of linked cells."""
    cells = {p for u, _ in cons for p in u} | {p for pair in imps for p in pair}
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
    for y, x in imps:
        parent[find(y)] = find(x)
    groups: Dict[Cell, list] = {}
    igroups: Dict[Cell, list] = {}
    for i, (u, _) in enumerate(cons):
        groups.setdefault(find(next(iter(u))), []).append(i)
    for pair in imps:
        igroups.setdefault(find(pair[0]), []).append(pair)
    # groups without any number tell nothing: skipped
    return [([cons[i] for i in idx], igroups.get(k, [])) for k, idx in groups.items()]


def _count_solutions(cons, limit=100000, deadline=None, imps=()):
    """Exact per-cell mine counts over all solutions (small components)."""
    cells = sorted({p for u, _ in cons for p in u} | {p for pair in imps for p in pair},
                   key=lambda p: -sum(p in u for u, _ in cons))
    by_cell = {p: [i for i, (u, _) in enumerate(cons) if p in u] for p in cells}
    imp_of = {p: [pr for pr in imps if p in pr] for p in cells}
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
            if ok:
                for y, x in imp_of[p]:
                    vy = v if y == p else assign.get(y)
                    vx = v if x == p else assign.get(x)
                    if vy == 1 and vx == 0:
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
    for comp, imps in _components(cons, implications(board)):
        s = _Search(comp, budget, deadline, imps)
        first = s.solve({}, list(range(len(comp))) + [("c", p) for p in s.imp_of])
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
                if len(s.cells) > 60:
                    raise TimeoutError
                total, counts = _count_solutions(comp, deadline=deadline, imps=imps)
                for p in undecided:
                    res.risk[p] = counts[p] / total
            except TimeoutError:
                for p in undecided:       # local estimate: worst constraint around it
                    res.risk[p] = max([n / len(u) for u, n in comp if p in u] or [0.5])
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


def consistent(board: Sequence[str]) -> bool:
    """Do the numbers have at least one solution? (unknown if too long: yes)"""
    try:
        cons = constraints(board)
    except Contradiction:
        return False
    for comp, imps in _components(cons, implications(board)):
        s = _Search(comp, 20000, time.monotonic() + 1.0, imps)
        if s.solve({}, list(range(len(comp))) + [("c", p) for p in s.imp_of]) is None and not s.exhausted:
            return False
    return True


def drop_conflicts(board: Sequence[str]) -> Tuple[List[str], List[Cell]]:
    """Board with the numbers of each contradiction turned into "u" (no
    constraint), and those numbers. A minimal set of numbers that cannot all
    be right is found, all of them are set aside, until the rest agrees.
    The other numbers keep their full value: what is deduced from them is
    as certain as they are."""
    board = [list(r) for r in board]
    dropped: List[Cell] = []

    def text(b, keep):
        return ["".join(ch if not ch.isdigit() or (r, c) in keep else "u"
                        for c, ch in enumerate(row)) for r, row in enumerate(b)]

    for _ in range(20):
        nums = {(r, c) for r, row in enumerate(board) for c, ch in enumerate(row) if ch.isdigit()}
        if consistent(text(board, nums)):
            break
        core = set(nums)
        for p in sorted(nums):
            if not consistent(text(board, core - {p})):
                core.discard(p)
        if not core:
            break
        for r, c in core:
            board[r][c] = "u"
        dropped += sorted(core)
    return ["".join(r) for r in board], dropped


def analyse_reading(rd, trust_flags=False, **kw):
    """analyse() of a BoardReading. A contradictory board falls back to the
    reading's cautious version, then to setting aside the numbers that
    contradict each other (added to rd.conflicts); rd.board is replaced."""
    try:
        return analyse(rd.board, trust_flags=trust_flags, **kw)
    except Contradiction:
        if not getattr(rd, "cautious", None):
            raise
    rd.board, rd.cautious = rd.cautious, None
    try:
        return analyse(rd.board, trust_flags=trust_flags, **kw)
    except Contradiction:
        pass
    rd.board, dropped = drop_conflicts(rd.board)
    rd.conflicts = dropped
    return analyse(rd.board, trust_flags=trust_flags, **kw)
