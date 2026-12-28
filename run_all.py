"""Reprints every result in the README and the write-up from Patram's saved answers. No GPU needed:  python run_all.py

Nothing here is typed in by hand: each number is worked out again from results/ and benchmark/.
"""
import contextlib, io, json, math, pathlib, sys
from evaluate import score
from hard import HARD_DEV, HARD_TEST
from papers import DEV, TEST
import rules, rules_first, rules_second, rules_third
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
def papers(title, cases, file, check=rules.check):
    reads = load(file)
    if not reads: print(f"\n{title}\n  not run"); return
    rows = score(cases, reads, check)[1]; lies = [r for r in rows if r["truth"]["expect"] == "MISMATCH"]; true = [r for r in rows if r["truth"]["expect"] != "MISMATCH"]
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
T4_DOLLARS = 0.35   # one hour of one T4, Google Cloud list price, seen 28 Dec 2026: cloud.google.com/products/compute/gpus-pricing
def timing():
    """Seconds per question on one T4, from the easy test. That run was inside the notebook, so no internet time is counted."""
    q = {}
    for r in load("results/final_answers.json").values():
        for k, v in r.items(): q.setdefault(k, []).append(v["seconds"])
    papers_ = [sum(v["seconds"] for k, v in r.items() if k not in ("plain", "careful")) for r in load("results/final_answers.json").values()]
    one = sum(papers_) / len(papers_); full = one + sum(q["plain"]) / len(q["plain"])   # the careful question is as short as the plain one
    return {k: sum(v) / len(v) for k, v in q.items()}, one, full
def sentence_seconds():
    """Seconds of one T4 to ask about every sentence of one simple form, from test 4. Four questions were waiting at a time for two T4s. Internet time is included."""
    s = [r["sentences"]["seconds"] for r in (load("results/fresh_2_answers.json") or {}).values() if "sentences" in r]; return sum(s) / len(s) / 2 if s else None
def speed():
    q, one, full = timing(); print("\n7. SPEED AND COST, Patram 1.5 in 4-bit on one T4")
    print("   seconds per question: " + ", ".join(f"{k} {v:.1f}" for k, v in q.items()))
    print(f"   three questions {one:.1f} s per paper; with the careful question too, about {full:.1f} s\n   {60 / full:.1f} pages a minute, ${full / 3600 * T4_DOLLARS * 1000:.2f} of GPU time per 1,000 pages at ${T4_DOLLARS} an hour")
    if sentence_seconds(): print(f"   asking about each sentence of a simple form adds about {sentence_seconds():.0f} s, internet time included")
    s = load("results/speed_answers.json")
    if s:
        for k, v in s.items(): print(f"   {k}: {sum(sum(a['seconds'] for a in r.values()) for r in v['reads'].values()) / len(v['reads']):.1f} s per paper, {v['gigabytes']} GB of GPU memory")
    else: print("   4-bit against full precision: not measured yet (kaggle/paste_speed.py)")
PARTS = (("all questions", ()), ("without asking about each sentence", ("sentences",)), ("without the hidden promise question", ("extra",)), ("without the whole-paper question", ("careful",)), ("without either", ("extra", "careful")), ("only kind and amount, checked against the copied text", ("extra", "careful", "money", "empty", "sentences")))
def parts_rows(cases, reads, check):
    """-> [(name, lies caught, lies, false alarms, true papers, not sure)] with some of Patram's answers taken away"""
    out = []
    for name, gone in PARTS:
        if gone == ("sentences",) and "each_text" not in check.__code__.co_varnames[:check.__code__.co_argcount]: continue   # these rules did not ask it
        rows = score(cases, {k: {q: v for q, v in r.items() if q not in gone} for k, r in reads.items()}, check)[1]; n = lambda want, v: sum(r["got"]["verdict"] == v for r in rows if (r["truth"]["expect"] == "MISMATCH") == want)
        lies = sum(r["truth"]["expect"] == "MISMATCH" for r in rows); out.append((name, n(True, "MISMATCH"), lies, n(False, "MISMATCH"), len(rows) - lies, n(True, "CANNOT TELL") + n(False, "CANNOT TELL")))
    return out
def parts(title, cases, file, check):
    reads = load(file)
    if not reads: return
    print("\n" + title)
    for n, c, l, f, t, u in parts_rows(cases, reads, check): print(f"   {n:55} lies caught {c} of {l}, false alarms {f} of {t}, not sure {u}")
def later_counts():
    """Test 4's saved answers with the rules as they are now. Not a fair test: the rules were changed after seeing them."""
    from fresh import FINAL
    r = score(FINAL, load("results/fresh_2_answers.json"), rules.check)[1]; n = lambda lie, v: sum(x["got"]["verdict"] == v for x in r if (x["truth"]["expect"] == "MISMATCH") == lie); lies = sum(x["truth"]["expect"] == "MISMATCH" for x in r)
    return n(True, "MISMATCH"), lies, n(False, "MISMATCH"), len(r) - lies, n(True, "CANNOT TELL") + n(False, "CANNOT TELL")
def contract_rows(name):
    """Scores on the public benchmark, for each way of asking."""
    import importlib.util; s = importlib.util.spec_from_file_location("benchmark_run", HERE / "benchmark" / "run.py"); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    want = dict(Entailment="yes", Contradiction="no", NotMentioned="unsaid"); got = load(f"benchmark/{name}_answers.json") or {}; out = []
    cases = [c for c in b.CASES[name] if all(q in got.get(c["id"], {}) for q in ("one", "opposite", "quote"))]
    for n, way in (("Plain Patram, one question", b.WAYS["one question"]), ("Three questions must agree", b.saakshi)):
        v = [(way(got[c["id"]]), want[c["label"]]) for c in cases]; said = [x for x in v if x[0] in ("yes", "no", "unsaid")]; false = [a for a, w in v if w == "no"]
        out.append(dict(name=n, pages=len(v), said=len(said), wrong=sum(a != w for a, w in said), right=sum(a == w for a, w in said), false=len(false), found=false.count("no"), fooled=false.count("yes"), wrongno=sum(a == "no" and w == "yes" for a, w in v)))
    return out if len(cases) == len(b.CASES[name]) else []
def contracts():
    for name in ("practice", "final"):
        rows = contract_rows(name); print(f"\nREAL CONTRACTS (ContractNLI), {name}: " + (f"{rows[0]['pages']} pages, each asked if one statement is true" if rows else "not finished"))
        for r in rows: print(f"  {r['name']}\n    gave an answer       {span(r['said'], r['pages'])}\n    wrong when it did    {span(r['wrong'], r['said'])}\n    false statements found       {r['found']} of {r['false']}\n    false statements called true {r['fooled']} of {r['false']}\n    true statements called false {r['wrongno']}\n    right, of all pages  {span(r['right'], r['pages'])}")
def contracts_table(table):
    return table(("", "Gave an answer", "Wrong when it did", "False statements found", "Called a false one true", "Right, of all pages"), [(r["name"], f"{r['said']} of {r['pages']}", f"{r['wrong']} of {r['said']} ({r['wrong'] / r['said']:.0%})", f"{r['found']} of {r['false']}", str(r["fooled"]), f"{r['right']} of {r['pages']}") for r in rows]) if (rows := contract_rows("final")) else ""
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    from fresh import FINAL, FRESH; import bad_photos
    papers("1. EASY TEST, read once", TEST, "results/final_answers.json")
    papers("2. HARDER TEST, read once (rules as they were then)", HARD_TEST, "results/hard_final_answers.json", rules_first.check)
    papers("3. FRESH TEST, read once after fixing what test 2 found (rules as they were then)", FRESH, "results/fresh_answers.json", rules_second.check)
    papers("4. SECOND FRESH TEST, read once after the redesign that test 3 led to (rules as they were then)", FINAL, "results/fresh_2_answers.json", rules_third.check)
    parts("   WHAT EACH QUESTION ADDS, test 2", HARD_TEST, "results/hard_final_answers.json", rules_first.check); parts("   WHAT EACH QUESTION ADDS, test 3", FRESH, "results/fresh_answers.json", rules_second.check); parts("   WHAT EACH QUESTION ADDS, test 4", FINAL, "results/fresh_2_answers.json", rules_third.check)
    n = later_counts(); print(f"\n   After test 4 we stopped using the whole-page question for hidden promises, which was fooled by honest notes. On the same saved answers, which is not a fair test:\n   lies caught {n[0]} of {n[1]}, false alarms {n[2]} of {n[3]}, not sure {n[4]}")
    print("\n5. BAD PHOTOS of 14 papers from test 2"); [print(" ", line) for way in bad_photos.WAYS if (line := bad_photos.line(way))]
    print("   the same answers with the rules of test 3. We had seen these papers, but not these photos, when we changed the rules"); [print(" ", line) for way in bad_photos.WAYS if (line := bad_photos.line(way, rules_second.check))]
    import app; cut, full = [0, 0], [0, 0]
    for cases, name in [(TEST, "final"), (HARD_DEV, "hard_practice"), (HARD_TEST, "hard_final")] + [(bad_photos.CASES, "bad_" + w.replace(" ", "_")) for w in bad_photos.WAYS]:
        a = load(f"results/{name}_answers.json") or {}
        for r in score(cases, a, rules_second.check)[1] if a else ():
            if r["got"]["verdict"] == "NO MISMATCH": k = cut if "cut_off" in name else full; k[1] += 1; k[0] += app.whole(dict(r["got"], text=a[r["id"]]["copy"]["text"]))["verdict"] == "CANNOT TELL"
    print(f"   added after this test: no place to sign means not sure. It changes {cut[0]} of the {cut[1]} cut-off papers that were passed, and {full[0]} of {full[1]} whole ones")
    print("\n6. REAL CONTRACTS"); import real_papers; real_papers.report(); contracts()
    speed()
    papers("PRACTICE for test 2 (used to build the rules, so not proof)", HARD_DEV, "results/hard_practice_answers.json")
    print("\nOTHER KINDS OF PAPERS"); import runpy; runpy.run_path(str(HERE / "score_other.py"), run_name="__main__")
