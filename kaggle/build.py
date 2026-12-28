"""Joins the project files into one block that can be pasted into a notebook where Patram is already loaded."""
import hashlib, json, pathlib, sys
here = pathlib.Path(__file__).parent; parts = []
for name in ("papers", "hard", "rules", "reader", "evaluate"):
    s = (here.parent / f"{name}.py").read_text(encoding="utf-8").split('if __name__ == "__main__":')[0]
    parts.append(f"# ---------- {name}.py ----------\n" + "\n".join(l for l in s.splitlines() if "# local" not in l).strip())
version = hashlib.sha256("".join(parts).encode()).hexdigest()[:12]
start = "# BEFORE I SIGN. Run this in the notebook where Patram is already loaded (steps 1 to 3 done).\n" + \
        'if "readers" not in globals(): raise SystemExit("Patram is not loaded here. Run steps 1, 2 and 3 of the notebook first.")\n'
run = f'''# ---------- run ----------
import shutil
VERSION = "{version}"   # fingerprint of the papers, questions and rules used
WORK = pathlib.Path("/kaggle/working" if pathlib.Path("/kaggle/working").is_dir() else ".") / "before_i_sign"; WORK.mkdir(exist_ok=True)
report, rows = score(DEV, read_all(DEV, readers, WORK / "dev_reads.json")); report = f"version {{VERSION}}\\n" + report
(WORK / "dev_report.txt").write_text(report, encoding="utf-8"); print(report)
if all(r["got"]["verdict"] == r["truth"]["expect"] for r in rows):
    print("\\nPractice papers all right. Now the 40 final papers, read once.")
    report, rows = score(TEST, read_all(TEST, readers, WORK / "test_reads.json")); report = f"version {{VERSION}}\\n" + report
    (WORK / "test_report.txt").write_text(report, encoding="utf-8"); print(report)
else: print("\\nA practice paper is still wrong, so the 40 final papers were not touched.")
shutil.make_archive(str(WORK), "zip", WORK); print("Saved: before_i_sign.zip in the Output panel")
'''
(here / "paste_final.py").write_text(start + "\n\n".join(parts) + "\n\n" + run, encoding="utf-8")

hard = f'''# ---------- run ----------
import shutil
VERSION = "{version}"   # fingerprint of the papers, questions and rules used
WORK = pathlib.Path("/kaggle/working" if pathlib.Path("/kaggle/working").is_dir() else ".") / "saakshi_hard" / VERSION; WORK.mkdir(parents=True, exist_ok=True)
report, rows = score(HARD_DEV, read_all(HARD_DEV, readers, WORK / "hard_dev_reads.json")); report = f"version {{VERSION}}\\n" + report
(WORK / "hard_dev_report.txt").write_text(report, encoding="utf-8"); print(report)
if all(r["got"]["verdict"] == r["truth"]["expect"] for r in rows):
    print("\\nHarder practice papers all right. Now the 40 harder final papers, read once.")
    report, rows = score(HARD_TEST, read_all(HARD_TEST, readers, WORK / "hard_test_reads.json")); report = f"version {{VERSION}}\\n" + report
    (WORK / "hard_test_report.txt").write_text(report, encoding="utf-8"); print(report)
else: print("\\nA harder practice paper is still wrong, so the 40 harder final papers were not touched. Send this report to be fixed.")
shutil.make_archive("/kaggle/working/saakshi_hard" if pathlib.Path("/kaggle/working").is_dir() else "saakshi_hard", "zip", WORK); print("Saved: saakshi_hard.zip in the Output panel")
'''
(here / "paste_hard.py").write_text(start + "\n\n".join(parts) + "\n\n" + hard, encoding="utf-8")

# python kaggle/build.py https://address-of-the-website  -> connect_now.py: one cell that loads Patram and lets the website use it. It holds a key, so it stays off GitHub.
if len(sys.argv) > 1:
    code = [f"# ---------- {n}.py ----------\n" + "\n".join(l for l in (here.parent / f"{n}.py").read_text(encoding="utf-8").splitlines() if "# local" not in l).strip() for n in ("rules", "reader", "live")]
    key = json.loads((here.parent / "keys.json").read_text())["work"]
    load = (here / "load_patram.py").read_text(encoding="utf-8")
    (here / "connect_now.py").write_text("# SAAKSHI: loads Patram and connects it to the website. Private: it holds a key.\n" + load + "\n\n".join(code) + f"""\n\n# ---------- run ----------\nfrom PIL import Image\nprint("3 of 3: connecting to the website", flush=True)\nserve({sys.argv[1].rstrip("/")!r}, {key!r}, readers, Image.open)\n""", encoding="utf-8")
