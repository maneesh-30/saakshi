"""The saved right answers must equal the ones made when each paper is drawn:  python tests/test_truth.py [set letters]"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from evaluate import SAVED, draw, saved
from fresh import FINAL, FRESH
from hard import HARD_DEV, HARD_TEST, PRINT
from papers import DEV, TEST
SETS = dict(d=DEV, t=TEST, h=HARD_DEV, k=HARD_TEST, p=PRINT, n=FRESH, q=FINAL)
for s in (sys.argv[1] if len(sys.argv) > 1 else "dthkpnq"):
    old = saved(SAVED[s]); assert set(old) == {c[0] for c in SETS[s]}, s
    for c in SETS[s]: assert old[c[0]] == json.loads(json.dumps(draw(c)[1])), c[0]
    print(SAVED[s], len(old), "saved answers match")
