"""Runs next to Patram (on Kaggle). It collects photos from the website, asks Patram, and sends the answers back.

The rules are not run here: the website decides, using the same rules.py that was tested.
"""
import base64, io, json, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from reader import ASK, EXTRA_ASK, LIMIT, MONEY_ASK  # local
from rules import SIMPLE, needs_money  # local

def question_ask(question):
    """A question the person asks aloud after the paper has been read."""
    return f'Answer this question using only what is printed on this page: "{question}" Reply in one short sentence that uses the words and numbers on the page, not only yes or no. If the page does not answer it, reply exactly: The paper does not say.'

def read_paper(image, told, readers):
    """Same questions as the evaluation. The long one (copy) runs on one GPU while the short ones run on the other."""
    first, last = readers[0], readers[-1]
    def short():
        a = {q: last(image, ASK[q], LIMIT[q]) for q in ("facts", "empty")}
        if needs_money(a["facts"]): a["money"] = last(image, MONEY_ASK, LIMIT["money"])
        if told["kind"] in SIMPLE: a["extra"] = last(image, EXTRA_ASK, LIMIT["extra"])
        return a
    with ThreadPoolExecutor(2) as ex:
        copy = ex.submit(first, image, ASK["copy"], LIMIT["copy"]); rest = ex.submit(short); return dict(rest.result(), copy=copy.result())

def one_at_a_time(ask):
    lock = threading.Lock()
    def safe(*a):
        with lock: return ask(*a)
    return safe

def serve(url, key, readers, open_image, forever=lambda: True):
    """Keeps asking the website for work, once per GPU. Stop the cell to stop it."""
    readers = [one_at_a_time(r) for r in readers]
    helpers = [threading.Thread(target=collect, args=(url, key, readers, r, open_image, forever, False), daemon=True) for r in readers[1:]]
    for h in helpers: h.start()
    collect(url, key, readers, readers[0], open_image, forever, True)

def collect(url, key, readers, mine, open_image, forever, talk):
    up = None
    def call(path, body=None):
        q = urllib.request.Request(url + path, json.dumps(body).encode() if body is not None else None, {"X-Key": key, "Content-Type": "application/json", "User-Agent": "saakshi-reader", "X-Can": "raw"})
        with urllib.request.urlopen(q, timeout=60) as r: return json.loads(r.read())
    while forever():
        try: job = call("/api/work" if up else "/api/work?now")   # the first call returns at once, to show it works
        except Exception as e:
            if up is not False and talk: print("Cannot reach the website, still trying:", repr(e)[:120], flush=True)
            up = False; time.sleep(4); continue
        if not up and talk: print("Connected to the website. Keep this cell running.", flush=True)
        up = True
        if not job.get("id"): continue
        t = time.time(); out = dict(id=job["id"])
        try:
            image = open_image(io.BytesIO(base64.b64decode(job["image"]))).convert("RGB")
            if job["kind"] == "read": out["answers"] = read_paper(image, job["told"], readers)
            elif job["kind"] == "raw": out["answer"] = mine(image, job["prompt"], job["limit"])   # our own tests, sent exactly as written
            else: out["answer"] = readers[-1](image, question_ask(job["question"]), 90)
        except Exception as e: out["failed"] = repr(e)[:200]
        out["seconds"] = round(time.time() - t, 1); print(job["kind"], "failed: " + out["failed"] if "failed" in out else "done", "in", out["seconds"], "s", flush=True)
        for _ in range(3):
            try: call("/api/done", out); break
            except Exception as e: print("Could not send the answer, trying again:", repr(e)[:120], flush=True); time.sleep(2)
