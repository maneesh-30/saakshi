"""Has Patram read the papers, then scores the verdicts against the known right answers."""
import functools, json, pathlib, time
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
from papers import DEV, TEST, make  # local
from hard import make_hard  # local
from reader import ASK, EXTRA_ASK, LIMIT, MONEY_ASK, careful_ask, plain_ask  # local
from each import ask_each  # local
from rules import SIMPLE, check, first_json, needs_money, story  # local

def draw(case): return make(case) if case[0][0] in "dt" else make_hard(case)
SAVED = dict(d="dev", t="test", h="hard_dev", k="hard_test", p="print", n="fresh", q="fresh_2")
@functools.lru_cache
def saved(name):
    f = pathlib.Path(__file__).parent / "samples" / f"{name}_answers.json"; return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
def truth_of(case):
    """The right answers saved when the paper was drawn, so scoring need not draw it again. tests/test_truth.py checks they are the same."""
    return saved(SAVED[case[0][0]]).get(case[0]) or draw(case)[1]

def read_all(cases, readers, file, photos=None, each=False):
    """readers: one ask(image, prompt, limit) per GPU. photos: real photos by paper id, used in place of the drawn page. Rerun to retry anything that failed."""
    file = pathlib.Path(file); reads = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    made = {c[0]: draw(c) for c in cases}; todo = Queue(); failed = {}; start = time.time()
    if photos: made = {n: (photos[n], t) for n, (_, t) in made.items() if n in photos}
    prompts = dict(ASK, money=MONEY_ASK, extra=EXTRA_ASK); told = lambda n: story(made[n][1]["told"])
    hard = any("group" in t for _, t in made.values())
    def work(ask):
        while True:
            try: n, q = todo.get_nowait()
            except Empty: return
            t = time.time()
            try: reads[n][q] = dict(text=ask_each(ask, reads[n]["copy"]["text"]) if q == "sentences" else ask(made[n][0], plain_ask(told(n)) if q == "plain" else careful_ask(told(n)) if q == "careful" else prompts[q], LIMIT[q]), seconds=round(time.time() - t, 1))
            except Exception as e: failed[f"{n} {q}"] = repr(e)[:200]; continue
            print(n, q, reads[n][q]["seconds"], "s", flush=True)
    def run(wanted):
        for n, q in wanted:
            if q not in reads.setdefault(n, {}): todo.put((n, q))
        print(todo.qsize(), "questions to ask", flush=True)
        with ThreadPoolExecutor(len(readers)) as ex: list(ex.map(work, readers))
    run([(n, q) for n in made for q in (*ASK, "plain")] + ([(n, "careful") for n in made] + [(n, "extra") for n, (_, t) in made.items() if t["told"]["kind"] in SIMPLE] if hard else []))
    if each: run([(n, "sentences") for n, (_, t) in made.items() if t["told"]["kind"] in SIMPLE])
    run([(n, "money") for n in made if needs_money(reads[n].get("facts", {}).get("text", ""))])
    file.write_text(json.dumps(reads, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"finished in {(time.time() - start) / 60:.1f} minutes")
    if failed: print("FAILED, run again to retry:", failed)
    return reads

check_now = check   # the older rules kept for comparison do not know the question about each sentence
def score(cases, reads, check=check):
    rows = []
    for c in cases:
        truth = truth_of(c); r = reads.get(c[0], {}); g = lambda q: r.get(q, {}).get("text", "")
        rows.append(dict(id=c[0], truth=truth, got=check(truth["told"], g("copy"), g("facts"), g("empty"), g("money"), g("extra"), g("careful"), *([g("sentences")] if g("sentences") and check is check_now else [])), facts=g("facts"), empty=g("empty"), plain=first_json(g("plain")).get("matches"), careful=first_json(g("careful")).get("matches"), extra=g("extra"), seconds=sum(x["seconds"] for q, x in r.items() if q not in ("plain", "careful"))))
    lies = [r for r in rows if r["truth"]["expect"] == "MISMATCH"]; true = [r for r in rows if r["truth"]["expect"] != "MISMATCH"]
    n = lambda a, v: sum(r["got"]["verdict"] == v for r in a); norm = lambda s: s.lower().strip(" :")
    planted = [(r, e) for r in rows for e in r["truth"]["empty"]]; found = sum(norm(e) in map(norm, r["got"]["empty"]) for r, e in planted)
    false_blank = sum(norm(e) not in map(norm, r["truth"]["empty"]) for r in rows for e in r["got"]["empty"])
    secs = sorted(r["seconds"] for r in rows)
    out = ["===== COPY FROM HERE =====", f"BEFORE I SIGN, {len(rows)} papers",
      f"Papers with a lie ({len(lies)}): caught {n(lies, 'MISMATCH')}, not sure {n(lies, 'CANNOT TELL')}, MISSED {n(lies, 'NO MISMATCH')}",
      f"Papers told truly ({len(true)}): passed {n(true, 'NO MISMATCH')}, not sure {n(true, 'CANNOT TELL')}, FALSE ALARM {n(true, 'MISMATCH')}",
      f"Plain Patram, one question and no checks: caught {sum(r['plain'] is False for r in lies)}/{len(lies)} lies, MISSED {sum(r['plain'] is True for r in lies)}, FALSE ALARM {sum(r['plain'] is False for r in true)}/{len(true)}, no clear answer {sum(r['plain'] not in (True, False) for r in rows)}",
      f"Kind of paper right: {sum(r['got']['kind'] == r['truth']['kind'] for r in rows)}/{len(rows)}",
      f"Amount right (or rightly none): {sum(r['got']['amount'] == r['truth']['amount'] for r in rows)}/{len(rows)}",
      f"Blank spaces found: {found}/{len(planted)}, wrongly called blank: {false_blank}",
      f"Typical seconds per paper, all questions: {secs[len(secs) // 2]:.0f}"]
    if any("group" in r["truth"] for r in rows):
        out.append(f"Careful Patram, told exactly what to look for: caught {sum(r['careful'] is False for r in lies)}/{len(lies)} lies, MISSED {sum(r['careful'] is True for r in lies)}, FALSE ALARM {sum(r['careful'] is False for r in true)}/{len(true)}, no clear answer {sum(r['careful'] not in (True, False) for r in rows)}")
        hid = [r for r in lies if r["truth"]["hidden"]]; out.append(f"Hidden promise named correctly: {sum(r['truth']['hidden'] in (r['got'].get('hidden'), r['got']['kind']) for r in hid)}/{len(hid)}")
        for k in dict.fromkeys(r["truth"]["group"] for r in rows):
            a = [r for r in rows if r["truth"]["group"] == k]; want = not k.endswith("lie")
            out.append(f"  {k}: ours {sum(r['got']['verdict'] == r['truth']['expect'] for r in a)}/{len(a)} (not sure {n(a, 'CANNOT TELL')}), plain {sum(r['plain'] is want for r in a)}/{len(a)}, careful {sum(r['careful'] is want for r in a)}/{len(a)}")
    for r in rows:
        t, g = r["truth"], r["got"]; ok = g["verdict"] == t["expect"]
        clean = ok and g["kind"] == t["kind"] and g["amount"] == t["amount"] and set(map(norm, g["empty"])) == set(map(norm, t["empty"]))
        out.append(f"{r['id']} {'photo' if t['photo'] else 'clean'} {'OK ' if ok else 'BAD'} {g['verdict']}" + ("" if clean else f" | truth: {t['kind']} {t['amount']} blank {t['empty']} | why: {g['why']} | facts: {' '.join(r['facts'].split())[:160]} | empty: {' '.join(r['empty'].split())[:160]}" + (f" | extra: {' '.join(r['extra'].split())[:260]}" if r["extra"] else "")))
    return "\n".join(out + ["===== TO HERE ====="]), rows
