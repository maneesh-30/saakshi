"""Two sets of 40 hard papers, each read once, to check changes on papers nobody had tuned for.

test 3 (n01 to n40)   read after fixing the false alarms of the harder test. It went badly: Saakshi was often "not sure"
test 4 (q01 to q40)   read after the redesign that test 3 led to: Patram is also asked about each sentence of a simple form on its own (each.py)

The wording (new_wordings.json, new_wordings_2.json) was written by separate AI helpers that were told only what each paper is for. They were not shown our rules, our questions or the other wordings.
Every hidden promise sits next to an honest note, because such notes are what fooled the first version.

python fresh.py read 4   needs Patram connected to the website
python fresh.py          works the results out again from the saved answers, no GPU needed
"""
import json, pathlib, sys
import hard
from evaluate import draw, read_all, score
HERE = pathlib.Path(__file__).parent
def learn(file, names):
    W = json.loads((HERE / file).read_text(encoding="utf-8"))
    for i, name in enumerate(names):
        for ours, theirs in ((hard.MONEY_W, W["money"]), (hard.FORM_W, W["forms"])):
            for kind, v in theirs.items(): ours[kind][name] = (v[i]["title"], v[i]["paras"], [tuple(x) for x in v[i]["fields"]])
        hard.HIDDEN[name] = {k: v[i] for k, v in W["hidden"].items()}; hard.HARMLESS[name] = W["harmless"][i::2]
learn("new_wordings.json", "CD"); learn("new_wordings_2.json", "EF")
FRESH = hard.build("n", [(g, 10) for g in hard.G]); FINAL = hard.build("q", [(g, 10) for g in hard.G])
SETS = {"3": (FRESH, "fresh"), "4": (FINAL, "fresh_2")}
if __name__ == "__main__":
    import rules_second, rules_third
    sys.stdout.reconfigure(encoding="utf-8")
    for n, (cases, name) in SETS.items():
        file = HERE / "results" / f"{name}_answers.json"
        if "draw" in sys.argv and n in sys.argv:
            (HERE / "samples" / name).mkdir(exist_ok=True); answers = {}
            for c in cases: im, answers[c[0]] = draw(c); im.save(HERE / "samples" / name / f"{c[0]}.jpg", quality=88)
            (HERE / "samples" / f"{name}_answers.json").write_text(json.dumps(answers, indent=1), encoding="utf-8"); print(len(answers), "papers drawn")
        if "read" in sys.argv and n in sys.argv:
            import remote, time
            while not remote.ready(): time.sleep(2)
            read_all(cases, [remote.ask] * 4, file, each=n == "4")
        if file.exists(): print(f"TEST {n}"); print(score(cases, json.loads(file.read_text(encoding="utf-8")), rules_second.check if n == "3" else rules_third.check)[0])
