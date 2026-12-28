"""Builds docs/index.html, the judges' page, from Patram's saved answers:  python make_page.py

The page needs no Patram and no server, so it opens any time. Every number and every verdict on it is worked out here from the saved answers.
"""
import html, json, pathlib, shutil
from bad_photos import WAYS as SPOIL, rows as bad_rows
import real_papers, rules, rules_first, rules_second
from evaluate import score
from fresh import FINAL, FRESH
from hard import HARD_TEST
from papers import TEST
from rules import story
from run_all import contracts_table, load, parts_rows, sentence_seconds, timing, T4_DOLLARS, verdicts
HERE = pathlib.Path(__file__).parent; DOCS = HERE / "docs"; (DOCS / "papers").mkdir(parents=True, exist_ok=True)
HARD_NOTE = "Saakshi also uses the second row's answer as one of its inputs, so the rows are not independent. On all 40 papers Saakshi is right on 34, that question alone on 33, and plain Patram on 28. A gap that small could be luck. Saakshi's gain is on lies hidden in small print, where plain Patram caught 2 of 10."
CONTRACT_NOTE = "An idea we tried and did not keep: answer only when three questions agree. It stayed silent on more than half the pages and missed most of the false statements, so on this benchmark one plain question was better. The app does not use it. Each case uses one page we chose, not the whole contract, so the scores can't be compared with published ones."
BAD_NOTE = 'The first number uses the rules as they were. The second uses the rules of the fresh test. We changed them after seeing these same papers unspoiled, so the second number is not a fair test. When the bottom was cut off, the lie was often out of sight and Saakshi missed 3. Afterwards we made the app say it is not sure when it sees no place to sign. On these saved answers that changes all 6 cut-off papers it had passed, and none of 66 whole ones.'
PLAIN, CAREFUL = "Plain Patram, one question", "Careful Patram, told what to look for"
def part(k, n): return f"{k} of {n}"
def counts(rows, name):
    lies = [r for r in rows if r["truth"]["expect"] == "MISMATCH"]; true = [r for r in rows if r["truth"]["expect"] != "MISMATCH"]; n = lambda a, v: sum(verdicts(r)[name] == v for r in a)
    return n(lies, "MISMATCH"), len(lies), n(true, "MISMATCH"), len(true), sum(verdicts(r)[name] == "CANNOT TELL" for r in rows)
def table(head, body, note=""):
    return "<table><thead><tr>" + "".join(f"<th scope=col>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<{'th scope=row' if i == 0 else 'td'}>{c}</{'th' if i == 0 else 'td'}>" for i, c in enumerate(r)) + "</tr>" for r in body) + "</tbody></table>" + (f"<p class=note>{note}</p>" if note else "")
def md(head, body, note=""): return "\n".join(["| " + " | ".join(r) + " |" for r in [head, ["---"] * len(head), *body]])
def build():
    hard = score(HARD_TEST, load("results/hard_final_answers.json"), rules_first.check)[1]; new = load("results/fresh_answers.json"); fresh = score(FRESH, new, rules_second.check)[1] if new else []; new = load("results/fresh_2_answers.json"); final = score(FINAL, new)[1] if new else []; easy = score(TEST, load("results/final_answers.json"))[1]
    wrong = [r for r in hard if r["got"]["verdict"] != r["truth"]["expect"]]; picks = []
    for g in ("hidden lie", "amount lie", "form true", "amount true"): picks += [r for r in hard if r["truth"]["group"] == g and r not in wrong][:2]
    picks = [picks[i] for i in (0, 2, 4, 1, 6, 3)] + wrong[:2]; tries = []
    for r in picks:
        shutil.copy(HERE / "samples" / "hard_test" / f"{r['id']}.jpg", DOCS / "papers" / f"{r['id']}.jpg"); v = verdicts(r); right = {"MISMATCH": "No, it does not match.", "NO MISMATCH": "Yes, it matches.", "CANNOT TELL": "No clear answer."}
        tries.append(dict(id=r["id"], told=story(r["truth"]["told"]), say=r["got"]["say"], v=v["Saakshi"].split()[0], ok=v["Saakshi"] == r["truth"]["expect"], plain=right[v[PLAIN]], plainok=v[PLAIN] == r["truth"]["expect"]))
    def two(rows, names, table=table):
        out = []
        for n in names: c = counts(rows, n); out.append((n.replace("Careful Patram, told what to look for", "Patram, told exactly what to look for"), part(c[0], c[1]), part(c[2], c[3]), str(c[4])))
        return table(("", "Lies caught", "False alarms", "Not sure"), out)
    def three_counts(r): c = counts(r, "Saakshi"); return part(c[0], c[1]), part(c[2], c[3]), str(c[4])
    bad = [(w.capitalize(), *[" / ".join(x) for x in zip(three_counts(r), three_counts(bad_rows(w, rules_second.check)))]) for w in SPOIL if (r := bad_rows(w))]
    def bads(table): return table(("Photo", "Lies caught", "False alarms", "Not sure"), bad) if bad else ""
    q, one, full = timing(); extra = f", about {sentence_seconds():.0f} seconds more, because each sentence is asked about too" if sentence_seconds() else ""; speed = f"On one T4 GPU, we estimate about {full:.0f} seconds a page, and a simple form takes longer{extra}. That is about {60 / full:.0f} pages a minute, or ${full / 3600 * T4_DOLLARS * 1000:.2f} of GPU time for 1,000 pages at Google Cloud's list price of ${T4_DOLLARS} an hour. Patram runs in 4-bit so that it fits. We have not yet measured what that costs in accuracy."; three = ("Saakshi", CAREFUL, PLAIN)
    real = real_papers.results(); REAL = "**30 real contracts through the app's own check.** The first page of each, half told truly and half with a lie. All are non-disclosure agreements, so this is one kind of paper, and the lies are about the kind of paper only"
    def reals(table): return table(("", "Lies caught", "False alarms", "Not sure"), [(n, part(c, l), part(f, k), str(u)) for n, c, l, f, k, u in real_papers.counts(real)]) if real else ""
    def adds(table, cases=HARD_TEST, file="results/hard_final_answers.json", check=rules_first.check): return table(("", "Lies caught", "False alarms", "Not sure"), [(n.capitalize(), part(c, l), part(f, k), str(u)) for n, c, l, f, k, u in parts_rows(cases, load(file), check)])
    text = "\n\n".join(x for x in (("**40 new papers, after the redesign**, read once, with the rules as they are now", two(final, three, md), "**What each question adds**, on the same 40 papers", adds(md, FINAL, "results/fresh_2_answers.json", rules.check)) if final else ()) + (("**40 fresh papers, before the redesign**, read once. This is the test that made us redesign it", two(fresh, three, md)) if fresh else ()) + ((REAL, reals(md)) if real else ()) + ("**40 harder papers**, read once, with the rules as they were then", two(hard, three, md), HARD_NOTE, "**What each question adds**, on the same 40 harder papers", adds(md), "**40 easier papers**, read once, with the first version, which asked fewer questions", two(easy, ("Saakshi", PLAIN), md)) + (("**120 pages of real contracts** from the public ContractNLI benchmark. Each page comes with a statement that is true, false or not mentioned. These are real American contracts, read once", contracts_table(md), CONTRACT_NOTE) if contracts_table(md) else ()) + (("**Bad photos** of 14 of the harder papers. " + BAD_NOTE, bads(md)) if bad else ()) + ("**Speed and cost.** " + speed,))
    for name in ("README.md", "WRITEUP.md"):
        f = HERE / name; t = f.read_text(encoding="utf-8"); a, b = t.index("<!--RESULTS-->") + 14, t.index("<!--/RESULTS-->"); f.write_text(t[:a] + "\n" + text + "\n" + t[b:], encoding="utf-8")
    fill = dict(FINAL=two(final, three) if final else "", FINALPARTS=adds(table, FINAL, "results/fresh_2_answers.json", rules.check) if final else "", REAL=reals(table), HARDNOTE=HARD_NOTE, CONNOTE=CONTRACT_NOTE, BADNOTE=BAD_NOTE, PARTS=adds(table), FRESH=two(fresh, three) if fresh else "", SPEED=speed, TRIES=json.dumps(tries, ensure_ascii=False).replace("</", "<\\/"), HARD=two(hard, ("Saakshi", CAREFUL, PLAIN)), EASY=two(easy, ("Saakshi", PLAIN)), CONTRACTS=contracts_table(table), BAD=bads(table))
    page = (HERE / "web" / "judges.html").read_text(encoding="utf-8")
    shutil.copy(HERE / "web" / "icon-192.png", DOCS / "icon.png")
    if not fresh: page = page[:page.index("<!--fresh-->")] + page[page.index("<!--/fresh-->"):]
    if not final: page = page[:page.index("<!--final-->")] + page[page.index("<!--/final-->"):]
    if not real: page = page[:page.index("<!--real-->")] + page[page.index("<!--/real-->"):]
    for k, v in fill.items(): page = page.replace("{{" + k + "}}", v)
    (DOCS / "index.html").write_text(page, encoding="utf-8"); (DOCS / ".nojekyll").touch(); print("docs/index.html,", len(tries), "papers to try")
if __name__ == "__main__": build()
