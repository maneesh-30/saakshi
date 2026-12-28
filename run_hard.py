"""Runs the harder test through the Patram connected to the website. Same rule as before: the 40 final papers are read only if every practice paper is right."""
import hashlib, json, pathlib, re, sys, time
from evaluate import read_all, score
from hard import HARD_DEV, HARD_TEST
import remote
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); out = pathlib.Path(__file__).parent / "results"
    version = re.search(r'VERSION = "(\w+)"', (pathlib.Path(__file__).parent / "kaggle" / "paste_hard.py").read_text(encoding="utf-8")).group(1)
    while not remote.ready(): time.sleep(2)
    for name, cases in (("hard_practice", HARD_DEV), ("hard_final", HARD_TEST)):
        report, rows = score(cases, read_all(cases, [remote.ask] * 3, out / f"{name}_answers.json"))
        report = f"Kaggle, 2 x T4, Patram 1.5 7B in 4-bit, 28 Dec 2026\nversion {version}\n{report}"; (out / f"{name}_report.txt").write_text(report, encoding="utf-8"); print(report, flush=True)
        if not all(r["got"]["verdict"] == r["truth"]["expect"] for r in rows): print(f"{name}: not all right" + (", so the 40 final papers were not read" if name == "hard_practice" else "")); break
