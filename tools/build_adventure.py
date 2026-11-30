"""Build mines_helper/adventure.npz (orange number shapes) from
tests/data/adventure (labels in tests/adventure_labels.py)."""
import os, sys
import cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
from adventure_labels import EXPECTED          # noqa: E402
from mines_helper.adventure import classify_cells, full_grid   # noqa: E402
from mines_helper.vision import find_lattice   # noqa: E402


def samples(names):
    X, y, src = [], [], []
    for name in names:
        img = cv2.imread(os.path.join(ROOT, "tests", "data", "adventure", name))
        grid = full_grid(img, find_lattice(img))
        lab = EXPECTED[name]
        assert (grid.rows, grid.cols) == (len(lab), len(lab[0])), (name, grid)
        cells = classify_cells(img, grid)
        for r in range(grid.rows):
            for c in range(grid.cols):
                code, f = cells[r * grid.cols + c]
                if lab[r][c] in "12345678" and code == "n" and f is not None:
                    X.append(f); y.append(lab[r][c]); src.append(name)
    return np.array(X, np.float32), np.array(y), np.array(src)


def radius(X, y):
    d = []
    for i in range(len(X)):
        same = (y == y[i])
        same[i] = False
        if same.any():
            d.append(np.linalg.norm(X[same] - X[i], axis=1).min())
    return float(np.percentile(d, 95)) if d else 1.0


if __name__ == "__main__":
    X, y, _ = samples(sorted(EXPECTED))
    # acceptance distance: real digits of a capture never seen in training
    # were all within 1.25 of a training sample (leave-one-capture-out); the
    # explorer's torch was at 4.4
    np.savez_compressed(os.path.join(ROOT, "mines_helper", "adventure.npz"), X=X, y=y,
                        radius=radius(X, y), accept=1.4)
    print(len(y), "numbers", {k: int((y == k).sum()) for k in sorted(set(y))}, "radius", round(radius(X, y), 3))
