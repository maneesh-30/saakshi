"""Reprints every result in the README and the write-up from Patram's saved answers. No GPU needed:  python run_all.py

Nothing here is typed in by hand: each number is worked out again from results/ and benchmark/.
"""
import contextlib, io, json, math, pathlib, sys
from evaluate import score
from hard import HARD_DEV, HARD_TEST
from papers import DEV, TEST
HERE = pathlib.Path(__file__).parent
def load(f): return json.loads((HERE / f).read_text(encoding="utf-8")) if (HERE / f).exists() else None
def span(k, n, z=1.96):
    """95% range for k right out of n (Wilson)."""
    if not n: return "none"
    p = k / n; m = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return f"{k} of {n} ({p:.0%}, range {max(0, m - h):.0%} to {min(1, m + h):.0%})"
def sign_test(b, c):
    """Exact McNemar: could the difference between two methods on the same papers be luck?"""
    n = b + c
    return 1.0 if not n else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
def verdicts(r):
    yes = lambda m: {False: "MISMATCH", True: "NO MISMATCH"}.get(m, "CANNOT TELL")
    return {"Saakshi": r["got"]["verdict"], "Plain Patram, one question": yes(r["plain"]), "Careful Patram, told what to look for": yes(r["careful"])}
def papers(title, cases, file):
    reads = load(file)
    if not reads: print(f"\n{title}\n  not run"); return
    rows = score(cases, reads)[1]; lies = [r for r in rows if r["truth"]["expect"] == "MISMATCH"]; true = [r for r in rows if r["truth"]["expect"] != "MISMATCH"]
    print(f"\n{title}: {len(rows)} papers, {len(lies)} with a lie")
    names = [n for n in verdicts(rows[0]) if "Careful" not in n or any(r["careful"] is not None for r in rows)]
    for n in names:
        v = lambda a, w: sum(verdicts(r)[n] == w for r in a)
        print(f"  {n}\n    lies caught        {span(v(lies, 'MISMATCH'), len(lies))}\n    lies missed        {v(lies, 'NO MISMATCH')}, not sure {v(lies, 'CANNOT TELL')}\n    false alarms       {span(v(true, 'MISMATCH'), len(true))}, not sure {v(true, 'CANNOT TELL')}")
    right = {n: [verdicts(r)[n] == r["truth"]["expect"] for r in rows] for n in names}
    for n in names[1:]:
        b = sum(x and not y for x, y in zip(right["Saakshi"], right[n])); c = sum(y and not x for x, y in zip(right["Saakshi"], right[n]))
        print(f"  Saakshi right where {n.split(',')[0]} is wrong: {b}, the other way round: {c}, chance of a gap this big by luck: {sign_test(b, c):.3f}")
    norm = lambda s: s.lower().strip(" :"); blanks = [(r, e) for r in rows for e in r["truth"]["empty"]]; money = [r for r in rows if r["truth"]["amount"] is not None]
    print("  Accuracy by field")
    print(f"    kind of paper      {span(sum(r['got']['kind'] == r['truth']['kind'] for r in rows), len(rows))}")
    print(f"    amount of money    {span(sum(r['got']['amount'] == r['truth']['amount'] for r in money), len(money))}")
    print(f"    no amount printed  {span(sum(r['got']['amount'] is None for r in rows if r['truth']['amount'] is None), len(rows) - len(money))}")
    if blanks: print(f"    blank spaces       {span(sum(norm(e) in map(norm, r['got']['empty']) for r, e in blanks), len(blanks))}")
    for how, name in ((False, "clean page"), (True, "photo look")):
        a = [r for r in rows if bool(r["truth"]["photo"]) == how]
        if a: print(f"    verdict, {name}  {span(sum(r['got']['verdict'] == r['truth']['expect'] for r in a), len(a))}")
    if any("group" in r["truth"] for r in rows):
        print("  By kind of trick (right verdicts)")
        for g in dict.fromkeys(r["truth"]["group"] for r in rows):
            a = [r for r in rows if r["truth"]["group"] == g]; print(f"    {g:22}" + "  ".join(f"{n.split(',')[0]} {sum(verdicts(r)[n] == r['truth']['expect'] for r in a)}/{len(a)}" for n in names))
    wrong = [r for r in rows if r["got"]["verdict"] != r["truth"]["expect"]]
    print("  Every paper Saakshi got wrong: " + ("none" if not wrong else ""))
    for r in wrong: print(f"    {r['id']}: said {r['got']['verdict']}, should be {r['truth']['expect']}. {r['got']['why']}")
def contracts():
    import importlib.util; s = importlib.util.spec_from_file_location("benchmark_run", HERE / "benchmark" / "run.py"); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    want = dict(Entailment="yes", Contradiction="no", NotMentioned="unsaid")
    for name in ("practice", "final"):
        got = load(f"benchmark/{name}_answers.json")
        if not got: print(f"\nREAL CONTRACTS, {name}: not run"); continue
        cases = [c for c in b.CASES[name] if len(got.get(c["id"], {})) >= 3]; print(f"\nREAL CONTRACTS (ContractNLI), {name}: {len(cases)} pages, each asked if one statement is true")
        for n, way in (("Plain Patram, one question", b.WAYS["one question"]), ("Saakshi, three questions must agree", b.saakshi)):
            v = [(way(got[c["id"]]), want[c["label"]]) for c in cases]; said = [x for x in v if x[0] in ("yes", "no", "unsaid")]; bad = [x for x in said if x[0] != x[1]]
            flips = sum({x[0], x[1]} == {"yes", "no"} for x in bad)
            print(f"  {n}\n    gave an answer     {span(len(said), len(v))}\n    wrong when it did  {span(len(bad), len(said))}\n    said the exact opposite of the contract  {flips}\n    right, of all pages {span(sum(a == w for a, w in v), len(v))}")
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    papers("EASY TEST, final", TEST, "results/final_answers.json")
    papers("HARDER TEST, practice", HARD_DEV, "results/hard_practice_answers.json")
    papers("HARDER TEST, final", HARD_TEST, "results/hard_final_answers.json")
    contracts()
    print("\nOTHER KINDS OF PAPERS"); import runpy; runpy.run_path(str(HERE / "score_other.py"), run_name="__main__")
