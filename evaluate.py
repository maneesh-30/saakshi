"""Has Patram read the papers, then scores the verdicts against the known right answers."""
import json, pathlib, time
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
from papers import DEV, TEST, make      # local
from reader import ASK, LIMIT, MONEY_ASK, plain_ask  # local
from rules import check, first_json, needs_money, story  # local

def read_all(cases, readers, file):
    """readers: one ask(image, prompt, limit) per GPU. Saves after every answer, so it is safe to stop and rerun."""
    file = pathlib.Path(file); reads = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    made = {c[0]: make(c) for c in cases}; todo = Queue(); failed = {}; start = time.time()
    prompts = dict(ASK, money=MONEY_ASK)
    def work(ask):
        while True:
            try: n, q = todo.get_nowait()
            except Empty: return
            t = time.time()
            try: reads[n][q] = dict(text=ask(made[n][0], plain_ask(story(made[n][1]["told"])) if q == "plain" else prompts[q], LIMIT[q]), seconds=round(time.time() - t, 1))
            except Exception as e: failed[f"{n} {q}"] = repr(e)[:200]; continue
            print(n, q, reads[n][q]["seconds"], "s", flush=True)
    def run(wanted):
        for n, q in wanted:
            if q not in reads.setdefault(n, {}): todo.put((n, q))
        print(todo.qsize(), "questions to ask", flush=True)
        with ThreadPoolExecutor(len(readers)) as ex: list(ex.map(work, readers))
    run([(n, q) for n in made for q in (*ASK, "plain")])
    run([(n, "money") for n in made if needs_money(reads[n].get("facts", {}).get("text", ""))])
    file.write_text(json.dumps(reads, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"finished in {(time.time() - start) / 60:.1f} minutes")
    if failed: print("FAILED, run again to retry:", failed)
    return reads

def score(cases, reads):
    rows = []
    for c in cases:
        truth = make(c)[1]; r = reads.get(c[0], {}); g = lambda q: r.get(q, {}).get("text", "")
        rows.append(dict(id=c[0], truth=truth, got=check(truth["told"], g("copy"), g("facts"), g("empty"), g("money")), facts=g("facts"), empty=g("empty"), plain=first_json(g("plain")).get("matches"), seconds=sum(x["seconds"] for q, x in r.items() if q != "plain")))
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
    for r in rows:
        t, g = r["truth"], r["got"]; ok = g["verdict"] == t["expect"]
        clean = ok and g["kind"] == t["kind"] and g["amount"] == t["amount"] and set(map(norm, g["empty"])) == set(map(norm, t["empty"]))
        out.append(f"{r['id']} {'photo' if t['photo'] else 'clean'} {'OK ' if ok else 'BAD'} {g['verdict']}" + ("" if clean else f" | truth: {t['kind']} {t['amount']} blank {t['empty']} | why: {g['why']} | facts: {' '.join(r['facts'].split())[:160]} | empty: {' '.join(r['empty'].split())[:160]}"))
    return "\n".join(out + ["===== TO HERE ====="]), rows
