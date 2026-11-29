"""Read a zoom capture, print the screen coordinates of certain safe cells
(and mines) for driving the real game during data collection."""
import sys, os, json
import cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mines_helper.vision import read_board
from mines_helper.solver import analyse
img_path, region = sys.argv[1], json.loads(sys.argv[2])
img = cv2.imread(img_path)
rd = read_board(img)
sx = (region[2] - region[0]) / img.shape[1]
sy = (region[3] - region[1]) / img.shape[0]
print("\n".join(rd.board))
a = analyse(rd.board)
def scr(p):
    x, y = rd.lattice.centre(*p)
    return [round(region[0] + x * sx), round(region[1] + y * sy)]
print("unsure", rd.unsure)
print("SAFE", json.dumps([scr(p) for p in sorted(a.safes)]))
print("MINES", len(a.mines), "SAFES", len(a.safes), "guess", a.best_guess(), a.risk.get(a.best_guess()))
