"""The Saakshi website. Needs only Python: run  python app.py  and open the link it prints.

New photos wait at the Desk until the computer running Patram (live.py) collects them and sends back its answers.
Sample papers use answers saved from a real Patram run (results/practice_answers.json).
"""
import base64, datetime, html, io, json, os, pathlib, queue, re, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from answers import NO_ADVICE, NOT_FOUND, checked, wants_advice
from each import EACH, EACH_LIMIT, SURE, lines, slip, yes
from reader import LIMIT, careful_ask
from other import judge_other, opinion, opinion_ask, said
from rules import MONEY, SIMPLE, TYPES, check, inr_words, needs_money, story
from told import understand
import voice
HERE = pathlib.Path(__file__).parent; PORT = int(os.environ.get("PORT", 8000)); MAX = 12_000_000
READS = pathlib.Path(os.environ.get("READS", HERE / "results" / "practice_answers.json"))
SAMPLES = json.loads((HERE / "samples" / "dev_answers.json").read_text(encoding="utf-8"))
SHOW = ["d02", "d04", "d06", "d08", "d10", "d11", "d03", "d01"]
PAGES = {f"/{f}": (f, k) for f, k in {"style.css": "text/css", "voice.js": "text/javascript", "camera.js": "text/javascript", "find.js": "text/javascript", "app.js": "text/javascript",
    "manifest.json": "application/manifest+json", "icon-192.png": "image/png", "icon-512.png": "image/png"}.items()} | {"/": ("index.html", "text/html")}
def keys():
    """One key to save test photos, one for the computer running Patram. Kept in keys.json, which never goes to GitHub."""
    f = HERE / "keys.json"; k = json.loads(f.read_text()) if f.exists() else {}
    if len(k) < 2: k = dict(photos=k.get("photos") or secrets.token_urlsafe(9), work=k.get("work") or secrets.token_urlsafe(24)); f.write_text(json.dumps(k))
    return os.environ.get("SAAKSHI_KEY") or k["photos"], os.environ.get("SAAKSHI_WORK_KEY") or k["work"]
KEY, WORK_KEY = keys()
PHOTOS = HERE / "photos"; KEEP = 200                              # photos from testing. Never pushed to GitHub.

def keep_photo(image_b64, about):
    raw = base64.b64decode(image_b64, validate=True)
    if raw[:3] != b"\xff\xd8\xff": raise ValueError("not a JPEG")
    PHOTOS.mkdir(exist_ok=True)
    if len(list(PHOTOS.glob("*.jpg"))) >= KEEP: raise OSError("full")
    name = datetime.datetime.now().strftime("%H-%M-%S-") + secrets.token_hex(2)
    (PHOTOS / f"{name}.jpg").write_bytes(raw); (PHOTOS / f"{name}.json").write_text(json.dumps(about)[:5000], encoding="utf-8"); return name

def saved(sample):
    r = json.loads(READS.read_text(encoding="utf-8")).get(sample) if READS.exists() else None
    return {q: a["text"] for q, a in r.items()} if r else None

class Desk:
    """Photos and questions waiting for Patram. Kept in memory only, and forgotten after ten minutes."""
    def __init__(self): self.todo = queue.PriorityQueue(); self.jobs = {}; self.lock = threading.Lock(); self.seen = 0; self.count = 0; self.tests = False
    def open(self): return time.time() - self.seen < 45 or any(j["taken"] and not j["out"] and time.time() - j["taken"] < 150 for j in list(self.jobs.values()))
    def put(self, i): self.count += 1; self.todo.put((self.jobs[i]['kind'] == 'raw', self.count, i))   # a person's photo goes before our own tests
    def add(self, **job):
        with self.lock:
            for i in [i for i, j in self.jobs.items() if time.time() - j["made"] > 600]: del self.jobs[i]
            if sum(not j["taken"] and not j["out"] and j["kind"] not in ("part", "each") for j in self.jobs.values()) >= 6: raise OSError("busy")
            i = secrets.token_urlsafe(12); self.jobs[i] = dict(job, made=time.time(), taken=0, out=None); self.put(i); return i
    def take(self, wait=20):
        self.seen = time.time(); end = self.seen + wait
        while time.time() < end:
            try: i = self.todo.get(timeout=max(0.05, end - time.time()))[2]
            except queue.Empty: break
            j = self.jobs.get(i)
            if j and time.time() - j["made"] < 150: j["taken"] = time.time(); return dict(id=i, kind="raw" if j["kind"] in ("careful", "part") else j["kind"], image=j["image"], told=j.get("told"), question=j.get("question"), prompt=j.get("prompt"), limit=j.get("limit"))
        self.seen = time.time(); return {}
    def done(self, i, out):
        self.seen = time.time(); j = self.jobs.get(i)
        if not j: return
        if j["kind"] == "read" and j["told"]["kind"] == "other" and isinstance(out.get("answers"), dict):   # a paper outside the ten kinds: also ask its opinion
            j.update(kind="about", question=opinion_ask(j["told"]["words"]), answers=out["answers"], taken=0, first=out.get("seconds") or 0); return self.put(i)
        if j["kind"] == "read" and isinstance(out.get("answers"), dict):   # a second witness: one careful, direct question
            j.update(kind="careful", prompt=careful_ask(story(j["told"])), limit=LIMIT["careful"], answers=out["answers"], taken=0, first=out.get("seconds") or 0); return self.put(i)
        if j["kind"] == "careful" and j["told"]["kind"] in SIMPLE:   # a simple form: also ask about each sentence on its own
            found = lines(j["answers"].get("copy", "")); j["answers"]["careful"] = str(out.get("answer", "")); j["first"] += out.get("seconds") or 0
            if found:
                j.update(kind="each", image=None, rows=[dict(sentence=s) for s in found], left=len(found) * len(EACH), began=time.time())
                for n, s in enumerate(found):
                    b = io.BytesIO(); slip(s).save(b, "PNG"); picture = base64.b64encode(b.getvalue()).decode()
                    for q, ask in EACH.items():
                        k = secrets.token_urlsafe(12); self.jobs[k] = dict(kind="part", parent=i, row=n, q=q, image=picture, prompt=ask, limit=EACH_LIMIT, made=time.time(), taken=0, out=None); self.put(k)
                return
        if j["kind"] == "part":
            if j["q"] in SURE and j["prompt"] != SURE[j["q"]] and yes(out.get("answer")): j.update(prompt=SURE[j["q"]], taken=0, made=time.time()); return self.put(i)
            self.jobs.pop(i, None); p = self.jobs.get(j["parent"])
            if p:
                with self.lock:
                    if "answer" in out: p["rows"][j["row"]][j["q"]] = yes(out["answer"])
                    p["left"] -= 1; last = p["left"] == 0
                if last: p["out"] = dict(sentences=[r for r in p["rows"] if len(r) > 1], whole=all(len(r) == 1 + len(EACH) for r in p["rows"]), seconds=round(time.time() - p["began"], 1))
            return
        j["image"] = None; j["out"] = out
    def result(self, i):
        j = self.jobs.get(i)
        if not j: return 404, dict(error="I lost that photo. Please take it again.")
        if j["out"] is None: return (200, dict(waiting=True)) if time.time() - j["made"] < 180 else (504, dict(error="Patram took too long. Please try again."))
        o = j["out"]
        if j["kind"] == "read" and isinstance(o.get("answers"), dict): return 200, dict(whole(judge(j["told"], o["answers"])), source="live", seconds=o.get("seconds"))
        if j["kind"] == "careful": return 200, dict(whole(judge(j["told"], dict(j["answers"], careful=str(o.get("answer", ""))))), source="live", seconds=round(j["first"] + (o.get("seconds") or 0), 1))
        if j["kind"] == "each":
            rows = o["sentences"] if o["whole"] else [r for r in o["sentences"] if any(r.get(q) for q in EACH)]   # if an answer is missing, only a warning counts
            return 200, dict(whole(judge(j["told"], dict(j["answers"], each=json.dumps(rows)))), source="live", seconds=round(j["first"] + o["seconds"], 1))
        if j["kind"] == "about":
            text = plain(j["answers"].get("copy", "")); honest, about = opinion(o.get("answer")); s = checked(about, text)
            return 200, dict(whole(judge_other(j["told"], j["answers"], text, honest, "" if s == NOT_FOUND else s), text), text=text, source="live", seconds=round(j["first"] + (o.get("seconds") or 0), 1))
        if j["kind"] == "ask" and "answer" in o: return 200, dict(answer=checked(str(o["answer"]), j["text"], j["question"]), seconds=o.get("seconds"))
        if j["kind"] == "raw" and "answer" in o: return 200, dict(text=str(o["answer"]), seconds=o.get("seconds"))
        return 502, dict(error="Patram could not read that. Please try again.")
DESK = Desk(); CLOSED = "Patram is not connected right now, so I can't read papers yet."

SIGN = r"signature|thumb impression|sign here|signed by"
def whole(r, text=None):
    """A page with no place to sign may be cut off, and the missing part may hold the lie. So "no mismatch" is not said for it."""
    if r["verdict"] != "NO MISMATCH" or re.search(SIGN, text if text is not None else r["text"], re.I): return r
    more = "I can't see the place to sign, so part of the paper may be missing."
    if r["kind"] == "other": return dict(r, why=f"{r['why']} {more}", say=f"{r['say']} {more} Show me the other pages too.")   # often page one of several
    why = f"What I can see matches what you were told, but {more}"; return dict(r, verdict="CANNOT TELL", why=why, say=f"I am not sure. {why} Take the photo again with the whole page in it.")

def judge(told, a):
    r = check(told, a.get("copy", ""), a.get("facts", ""), a.get("empty", ""), a.get("money", ""), a.get("extra", ""), a.get("careful", ""), a.get("each", ""))
    if r["verdict"] == "NO MISMATCH" and r["kind"] in MONEY and not told.get("amount"):
        r["verdict"] = "MISMATCH"; r["why"] = f"You were not told an amount. The paper says {inr_words(r['amount'])}."; r["say"] = "Stop. " + r["why"]
    kind = r.get("hidden") or r["kind"]; paper = story(dict(kind=kind, amount=r["amount"] if kind in MONEY else None)) if kind in TYPES else None
    if r["verdict"] == "MISMATCH" and paper == story(told) and '" That ' in r["why"]: paper = f"It has a sentence that {r['why'].rsplit(chr(34) + ' That ', 1)[1]}"   # the right kind of paper, with something added
    return dict(r, told=story(told), paper=paper, text=plain(a.get("copy", "")))

def plain(copied):
    """Patram's copy of the paper without its picture notes and tags, for showing and reading aloud."""
    t = re.sub(r"<img[^>]*>[^\n]*", "", copied); return html.unescape(re.sub(r"\n{3,}", "\n\n", re.sub(r"</?[a-zA-Z][^>]*>", "", t))).strip()

class Site(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", kind + ("; charset=utf-8" if kind.startswith("text") else "")); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def has(self, key): return secrets.compare_digest(self.headers.get("X-Key", "").encode(), key.encode())
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in PAGES: return self.send(200, (HERE / "web" / PAGES[p][0]).read_bytes(), PAGES[p][1])
        if p == "/api/start":
            return self.send(200, dict(kinds=[dict(id=k, words=w, money=k in MONEY) for k, (w, _) in TYPES.items()], live=DESK.open(), voice=bool(voice.key()),
                samples=[dict(id=s, told=SAMPLES[s]["told"], story=story(SAMPLES[s]["told"]), box=SAMPLES[s]["signature_box"], ready=bool(saved(s))) for s in SHOW]))
        if p == "/api/tests": return self.send(200, dict(ready=DESK.open() and DESK.tests)) if self.has(WORK_KEY) else self.send(403, dict(error="Wrong key."))
        if p == "/api/work" and self.has(WORK_KEY): DESK.tests = self.headers.get("X-Can") == "raw"
        if p == "/api/work": return self.send(200, DESK.take(0.1 if self.path.endswith("?now") else 20)) if self.has(WORK_KEY) else self.send(403, dict(error="Wrong key."))
        if p == "/api/job": return self.send(*DESK.result(self.path.partition("?id=")[2]))
        s = p.removeprefix("/paper/").removesuffix(".jpg")
        if s in SAMPLES: return self.send(200, (HERE / "samples" / "dev" / f"{s}.jpg").read_bytes(), "image/jpeg")
        self.send(404, dict(error="Not found"))
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > MAX: return self.send(413, dict(error="That photo is too large."))
            q = json.loads(self.rfile.read(n))
            if self.path == "/api/photo":
                if not self.has(KEY): return self.send(403, dict(error="Open the full link to save photos."))
                return self.send(200, dict(name=keep_photo(q.get("image", ""), q.get("about"))))
            if self.path == "/api/voice":
                s = voice.speak(q.get("text", "")); return self.send(200, s, "audio/mpeg") if s else self.send(503, dict(error="Use the phone's own voice."))
            if self.path == "/api/told": text = str(q.get("text", ""))[:500]; return self.send(200, dict(understand(text), words=said(text)))
            if self.path == "/api/done":
                if not self.has(WORK_KEY): return self.send(403, dict(error="Wrong key."))
                DESK.done(q.get("id"), q); return self.send(200, {})
            if self.path == "/api/raw":   # our own tests: any question about any page (remote.py)
                if not self.has(WORK_KEY): return self.send(403, dict(error="Wrong key."))
                if not (DESK.open() and DESK.tests): return self.send(503, dict(error=CLOSED))
                return self.send(200, dict(job=DESK.add(kind="raw", image=q["image"], prompt=str(q["prompt"]), limit=min(int(q["limit"]), 2000))))
            if self.path == "/api/ask":
                question = " ".join(str(q.get("question", "")).split())[:300]
                if wants_advice(question): return self.send(200, dict(answer=NO_ADVICE))
                if not DESK.open(): return self.send(503, dict(error=CLOSED))
                base64.b64decode(q.get("image", ""), validate=True); return self.send(200, dict(job=DESK.add(kind="ask", image=q["image"], question=question, text=str(q.get("text", ""))[:20000])))
            if self.path != "/api/check": return self.send(404, dict(error="Not found"))
            told = q.get("told") or {}
            if told.get("kind") == "other" and str(told.get("words", "")).strip() and not q.get("sample"): told = dict(kind="other", words=str(told["words"])[:200], amount=int(told["amount"]) if told.get("amount") else None)
            elif told.get("kind") not in TYPES: return self.send(400, dict(error="Choose what you were told first."))
            else: told = dict(kind=told["kind"], amount=int(told["amount"]) if told.get("amount") else None)
            if q.get("sample"):
                a = saved(q["sample"]) if q["sample"] in SAMPLES else None
                if a is None: return self.send(503, dict(error="Patram's saved answers for the sample papers have not been added yet."))
                return self.send(200, dict(judge(told, a), source="saved"))
            if base64.b64decode(q.get("image", ""), validate=True)[:3] != b"\xff\xd8\xff": raise ValueError("not a JPEG")
            if not DESK.open(): return self.send(503, dict(error=CLOSED))
            self.send(200, dict(job=DESK.add(kind="read", image=q["image"], told=told)))
        except (ValueError, KeyError, TypeError, AttributeError): self.send(400, dict(error="I could not understand that request."))
        except OSError: self.send(502, dict(error="Patram is busy. Please try again in a minute."))

if __name__ == "__main__":
    print(f"Saakshi is at http://localhost:{PORT}/?k={KEY}", flush=True)
    threading.Thread(target=voice.warm, daemon=True).start()   # makes the sound of any fixed sentence that is missing
    ThreadingHTTPServer.request_queue_size = 128   # the usual 5 turned phones away when several requests came at once
    ThreadingHTTPServer(("127.0.0.1", PORT), Site).serve_forever()
