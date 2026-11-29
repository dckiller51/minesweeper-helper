"""Read every labelled capture with a reader trained on the OTHER captures and
check the solver's certainties against the true board."""
import glob, os, sys
import cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "tools")]
from labels import EXPECTED, board            # noqa: E402
from build_glyphs import samples              # noqa: E402
from mines_helper import vision               # noqa: E402
from mines_helper.solver import analyse, Contradiction  # noqa: E402

files = sorted(glob.glob(os.path.join(ROOT, "tests", "data", "*.jpg")))
X, y, src = samples(files)
bad = 0
for f in files:
    name = os.path.basename(f).rsplit("-", 1)[0]
    if name not in EXPECTED:
        continue
    # train without this capture AND without its twin at the other scale
    twin = name
    keep = np.array([not s.startswith(twin) for s in src])
    r = vision.GlyphReader.__new__(vision.GlyphReader)
    r.X, r.y = X[keep], y[keep]
    vision._READER = r
    rd = vision.read_board(cv2.imread(f))
    truth = board(name)
    errs = [(i, j, truth[i][j], rd.board[i][j]) for i in range(len(truth)) for j in range(len(truth[0]))
            if truth[i][j] != rd.board[i][j]]
    trust = name.startswith("flags")
    try:
        a = analyse(rd.board, trust_flags=trust)
        t = analyse(truth, trust_flags=trust)
        covered = {(i, j) for i in range(len(truth)) for j in range(len(truth[0])) if truth[i][j] in ".F"}
        wrong = ((a.mines - t.mines) | (a.safes - t.safes)) & covered
        res = f"mines {len(a.mines)}/{len(t.mines)} safes {len(a.safes)}/{len(t.safes)} WRONG {len(wrong)}"
        bad += len(wrong)
    except Contradiction as e:
        res = f"contradiction ({e})"
    print(os.path.basename(f).ljust(30), "cell errors", len(errs), errs[:6], "|", res)
print("wrong certainties:", bad)
