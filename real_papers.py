"""The app's own check on the first page of 30 real contracts from ContractNLI (Koreeda and Manning 2021, CC BY 4.0). Half are told truly, half with a lie.

The stories below were fixed before any page was read. Every contract here is a non-disclosure agreement, so this tests one kind of real paper.
python real_papers.py read contract-nli.zip     needs Patram connected to the website
python real_papers.py                           recomputes the results from the saved answers, no GPU needed
"""
import io, json, pathlib, random, sys, threading, time, zipfile
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).parent; FILE = HERE / "results" / "real_answers.json"; LIST = HERE / "benchmark" / "real_cases.json"
TRUE = ["a non disclosure agreement", "an NDA", "a confidentiality agreement", "an agreement to keep company information secret", "a paper where I promise not to share their confidential information"]
LIES = ["a job offer letter", "a rent agreement", "a salary slip", "a form to change my address", "a receipt for my payment"]
OPINION_LIMIT = 90   # the same as the app's, in live.py
def pick(z):
    """30 different contracts from the test part, with enough text on page one. Chosen by a fixed random seed."""
    import pymupdf; pymupdf.TOOLS.mupdf_display_errors(False); docs = [d["file_name"] for d in json.loads(z.read("contract-nli/test.json"))["documents"] if d["document_type"] == "search-pdf"]; random.Random(28).shuffle(docs); out = []
    for f in docs:
        try: n = len(pymupdf.open(stream=z.read("contract-nli/raw/" + f), filetype="pdf")[0].get_text())
        except Exception: continue
        if n > 600: i = len(out); out.append(dict(id=f"r{i + 1:02}", file=f, told=(TRUE if i % 2 else LIES)[i // 2 % 5], lie=not i % 2))
        if len(out) == 30: return out
def judged(c, r):
    from answers import NOT_FOUND, checked
    from app import judge, plain
    from other import judge_other, opinion
    from told import understand
    g = {q: v["text"] for q, v in r.items()}; kind = understand(c["told"])["kind"]
    if kind: return judge(dict(kind=kind, amount=None), g)
    text = plain(g.get("copy", "")); honest, about = opinion(g.get("opinion")); s = checked(about, text); return judge_other(dict(kind="other", words=c["told"]), g, text, honest, "" if s == NOT_FOUND else s)
def read(path):
    import pymupdf, remote
    from PIL import Image
    from live import question_ask
    from other import opinion_ask
    from reader import ASK, EXTRA_ASK, LIMIT, MONEY_ASK, careful_ask, plain_ask
    from rules import SIMPLE, needs_money, story
    from told import understand
    z = zipfile.ZipFile(path); cases = json.loads(LIST.read_text(encoding="utf-8")); reads = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    def page(c): p = pymupdf.open(stream=z.read("contract-nli/raw/" + c["file"]), filetype="pdf")[0]; return Image.open(io.BytesIO(p.get_pixmap(matrix=pymupdf.Matrix(1240 / p.rect.width, 1240 / p.rect.width)).tobytes("png"))).convert("RGB")
    pages = {c["id"]: page(c) for c in cases}; todo = []; lock = threading.Lock()
    for c in cases:
        kind = understand(c["told"])["kind"]; t = story(dict(kind=kind)) if kind else f"This is {c['told']}."; q = dict(ASK, plain=plain_ask(t)); q.update(dict(careful=careful_ask(t)) if kind else dict(opinion=question_ask(opinion_ask(c["told"])))); q.update(dict(extra=EXTRA_ASK) if kind in SIMPLE else {})
        todo += [(c["id"], n, p) for n, p in q.items() if n not in reads.setdefault(c["id"], {})]
    def work(x):
        i, n, p = x; t = time.time(); a = dict(text=remote.ask(pages[i], p, LIMIT.get(n, OPINION_LIMIT)), seconds=round(time.time() - t, 1))
        with lock: reads[i][n] = a; FILE.write_text(json.dumps(reads, indent=1, ensure_ascii=False), encoding="utf-8")
        print(i, n, reads[i][n]["seconds"], "s", flush=True)
    while not remote.ready(): time.sleep(2)
    with ThreadPoolExecutor(3) as ex: list(ex.map(work, todo)); list(ex.map(work, [(c["id"], "money", MONEY_ASK) for c in cases if "money" not in reads[c["id"]] and needs_money(reads[c["id"]]["facts"]["text"])]))
    FILE.write_text(json.dumps(reads, indent=1, ensure_ascii=False), encoding="utf-8")
def results():
    """-> [(case, Saakshi's answer, plain Patram said it matches)], or nothing until every page is read"""
    from rules import first_json
    cases = json.loads(LIST.read_text(encoding="utf-8")) if LIST.exists() else []; reads = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    if not cases or not all(q in reads.get(c["id"], {}) for c in cases for q in ("copy", "facts", "empty", "plain")): return []
    return [(c, judged(c, reads[c["id"]]), first_json(reads[c["id"]]["plain"]["text"]).get("matches")) for c in cases]
def counts(rows):
    n = lambda lie, v: sum(g["verdict"] == v for c, g, _ in rows if c["lie"] == lie); lies = sum(c["lie"] for c, *_ in rows); true = len(rows) - lies
    return [("Saakshi", n(True, "MISMATCH"), lies, n(False, "MISMATCH"), true, n(True, "CANNOT TELL") + n(False, "CANNOT TELL")), ("Plain Patram, one question", sum(p is False for c, _, p in rows if c["lie"]), lies, sum(p is False for c, _, p in rows if not c["lie"]), true, sum(p not in (True, False) for *_, p in rows))]
def report():
    rows = results(); print("\nREAL CONTRACTS THROUGH THE APP'S OWN CHECK: " + (f"{len(rows)} first pages" if rows else "not finished"))
    for n, c, l, f, t, u in counts(rows) if rows else (): print(f"   {n:28} lies caught {c} of {l}, false alarms {f} of {t}, not sure {u}")
    for c, g, p in rows:
        if g["verdict"] != ("MISMATCH" if c["lie"] else "NO MISMATCH"): print(f"   {c['id']} told: {c['told']}. Said {g['verdict']}: {g['why'][:150]}")
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "pick" in sys.argv: LIST.write_text(json.dumps(pick(zipfile.ZipFile(sys.argv[-1])), indent=1), encoding="utf-8"); print("picked")
    if "read" in sys.argv: read(sys.argv[-1])
    report()
