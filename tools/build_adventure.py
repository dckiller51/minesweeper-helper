"""Build mines_helper/adventure.npz (orange number shapes) from
tests/data/adventure (labels in tests/adventure_labels.py)."""
import os, sys
import cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
from adventure_labels import EXPECTED          # noqa: E402
from mines_helper.adventure import _cell_stats, _glyph, adventure_lattice, classify_cells, full_grid   # noqa: E402
from mines_helper.vision import Lattice, find_lattice   # noqa: E402

K3 = np.ones((3, 3), np.uint8)


def samples(names, augment=False):
    """Glyph features of every labelled number. With augment, each number
    also gives variants (smaller window, thinner/thicker strokes) so a digit
    seen only once or twice (3, 4...) still has unanimous neighbours."""
    X, y, src = [], [], []
    for name in names:
        img0 = cv2.imread(os.path.join(ROOT, "tests", "data", "adventure", name))
        g0 = full_grid(img0, adventure_lattice(img0))
        lab = EXPECTED[name]
        assert (g0.rows, g0.cols) == (len(lab), len(lab[0])), (name, g0)
        for s in ((1.0, 0.75, 0.55) if augment else (1.0,)):
            img = img0 if s == 1.0 else cv2.resize(img0, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            grid = Lattice(g0.x0 * s, g0.y0 * s, g0.px * s, g0.py * s, g0.cols, g0.rows)
            cells = classify_cells(img, grid)
            labi = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            for r in range(grid.rows):
                for c in range(grid.cols):
                    code, f = cells[r * grid.cols + c]
                    if not (lab[r][c] in "12345678" and code == "n" and f is not None):
                        continue
                    fs = [f]
                    if augment:
                        m = _cell_stats(labi, hsv, grid, r, c)[1].astype(np.uint8)
                        fs += [_glyph(cv2.erode(m, K3) > 0), _glyph(cv2.dilate(m, K3) > 0)]
                    for f in fs:
                        if f is not None:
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
    X, y, _ = samples(sorted(EXPECTED), augment=True)
    # acceptance distance: real digits of a capture never seen in training
    # were all within 1.25 of a training sample (leave-one-capture-out); the
    # explorer's torch was at 4.4
    np.savez_compressed(os.path.join(ROOT, "mines_helper", "adventure.npz"), X=X, y=y,
                        radius=radius(X, y), accept=1.4)
    print(len(y), "numbers", {k: int((y == k).sum()) for k in sorted(set(y))}, "radius", round(radius(X, y), 3))
