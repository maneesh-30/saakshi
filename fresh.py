"""40 more hard papers, to check the fixes made after the harder test. Read once.

Their wording (new_wordings.json) was written by a separate AI helper that was told only what each paper is for and was not shown our rules or questions.
Every hidden promise here sits next to an honest note, because such notes are what fooled the first version.

python fresh.py read     needs Patram connected to the website
python fresh.py          recomputes the results from the saved answers, no GPU needed
"""
import json, pathlib, sys
import hard
from evaluate import draw, read_all, score
HERE = pathlib.Path(__file__).parent; W = json.loads((HERE / "new_wordings.json").read_text(encoding="utf-8")); FILE = HERE / "results" / "fresh_answers.json"
for i, name in enumerate("CD"):
    for ours, theirs in ((hard.MONEY_W, W["money"]), (hard.FORM_W, W["forms"])):
        for kind, v in theirs.items(): ours[kind][name] = (v[i]["title"], v[i]["paras"], [tuple(x) for x in v[i]["fields"]])
    hard.HIDDEN[name] = {k: v[i] for k, v in W["hidden"].items()}; hard.HARMLESS[name] = W["harmless"][i::2]
FRESH = hard.build("n", [(g, 10) for g in hard.G])
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "draw" in sys.argv:
        (HERE / "samples" / "fresh").mkdir(exist_ok=True); answers = {}
        for c in FRESH: im, answers[c[0]] = draw(c); im.save(HERE / "samples" / "fresh" / f"{c[0]}.jpg", quality=88)
        (HERE / "samples" / "fresh_answers.json").write_text(json.dumps(answers, indent=1), encoding="utf-8"); print(len(answers), "papers drawn")
    if "read" in sys.argv:
        import remote, time
        while not remote.ready(): time.sleep(2)
        read_all(FRESH, [remote.ask] * 3, FILE)
    if FILE.exists(): print(score(FRESH, json.loads(FILE.read_text(encoding="utf-8")))[0])
