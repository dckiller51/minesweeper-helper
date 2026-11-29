"""Build mines_helper/glyphs.npz from the labelled captures in tests/data."""
import glob, os, sys
import cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
from labels import EXPECTED, board                      # noqa: E402
from mines_helper.vision import find_lattice, read_cells  # noqa: E402


def samples(files):
    X, y, src = [], [], []
    for f in files:
        name = os.path.basename(f).rsplit("-", 1)[0]
        if name not in EXPECTED:
            continue
        img = cv2.imread(f)
        lat = find_lattice(img)
        b = board(name)
        assert lat and lat.rows == len(b) and lat.cols == len(b[0]), (f, lat)
        cells, _ = read_cells(img, lat)
        for (r, c), (base, spread, feat) in cells.items():
            ch = b[r][c]
            if ch in "12345678F" and feat is not None:
                X.append(feat); y.append(ch); src.append(os.path.basename(f))
            elif ch in "12345678F":
                print("no glyph found:", f, r, c, ch)
    return np.array(X, np.float32), np.array(y), np.array(src)


if __name__ == "__main__":
    X, y, _ = samples(sorted(glob.glob(os.path.join(ROOT, "tests", "data", "*.jpg"))))
    np.savez_compressed(os.path.join(ROOT, "mines_helper", "glyphs.npz"), X=X, y=y)
    print(len(y), "samples:", {k: int((y == k).sum()) for k in sorted(set(y))})
