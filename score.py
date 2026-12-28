"""Recomputes the results from Patram's saved answers. No GPU needed:  python score.py"""
import json, pathlib, sys
from evaluate import score
from papers import DEV, TEST
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); here = pathlib.Path(__file__).parent / "results"
    for name, cases in (("practice", DEV), ("final", TEST)):
        print(name.upper()); print(score(cases, json.loads((here / f"{name}_answers.json").read_text(encoding="utf-8")))[0], "\n")
