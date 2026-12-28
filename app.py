"""The Saakshi website. Needs only Python: run  python app.py  and open the link it prints.

Sample papers use answers saved from a real Patram run (results/practice_answers.json).
For new photos, set PATRAM_URL and PATRAM_KEY to a computer where Patram is running.
"""
import base64, datetime, html, json, os, pathlib, re, secrets, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from rules import MONEY, TYPES, check, inr_words, needs_money, story
from told import understand
HERE = pathlib.Path(__file__).parent; PORT = int(os.environ.get("PORT", 8000)); MAX = 12_000_000
READS = pathlib.Path(os.environ.get("READS", HERE / "results" / "practice_answers.json"))
SAMPLES = json.loads((HERE / "samples" / "dev_answers.json").read_text(encoding="utf-8"))
SHOW = ["d02", "d04", "d06", "d08", "d10", "d11", "d03", "d01"]
PAGES = {f"/{f}": (f, k) for f, k in {"style.css": "text/css", "voice.js": "text/javascript", "camera.js": "text/javascript", "find.js": "text/javascript", "app.js": "text/javascript",
    "manifest.json": "application/manifest+json", "icon-192.png": "image/png", "icon-512.png": "image/png"}.items()} | {"/": ("index.html", "text/html")}
KEY = os.environ.get("SAAKSHI_KEY") or secrets.token_urlsafe(9)   # only people who have the full link can save photos here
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

def live(image_b64):
    url = os.environ.get("PATRAM_URL")
    if not url: return None
    q = urllib.request.Request(url, json.dumps(dict(image=image_b64)).encode(), {"Content-Type": "application/json", "X-Key": os.environ.get("PATRAM_KEY", "")})
    with urllib.request.urlopen(q, timeout=180) as r: return json.loads(r.read())

def judge(told, a):
    r = check(told, a.get("copy", ""), a.get("facts", ""), a.get("empty", ""), a.get("money", ""), a.get("extra", ""))
    if r["verdict"] == "NO MISMATCH" and r["kind"] in MONEY and not told.get("amount"):
        r["verdict"] = "MISMATCH"; r["why"] = f"You were not told an amount. The paper says {inr_words(r['amount'])}."; r["say"] = "Stop. " + r["why"]
    kind = r.get("hidden") or r["kind"]; paper = story(dict(kind=kind, amount=r["amount"] if kind in MONEY else None)) if kind in TYPES else None
    return dict(r, told=story(told), paper=paper, text=plain(a.get("copy", "")))

def plain(copied):
    """Patram's copy of the paper without its picture notes and tags, for showing and reading aloud."""
    t = re.sub(r"<img[^>]*>[^\n]*", "", copied); return html.unescape(re.sub(r"\n{3,}", "\n\n", re.sub(r"</?[a-zA-Z][^>]*>", "", t))).strip()

class Site(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", kind + ("; charset=utf-8" if kind.startswith("text") else "")); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in PAGES: return self.send(200, (HERE / "web" / PAGES[p][0]).read_bytes(), PAGES[p][1])
        if p == "/api/start":
            return self.send(200, dict(kinds=[dict(id=k, words=w, money=k in MONEY) for k, (w, _) in TYPES.items()], live=bool(os.environ.get("PATRAM_URL")),
                samples=[dict(id=s, told=SAMPLES[s]["told"], story=story(SAMPLES[s]["told"]), box=SAMPLES[s]["signature_box"], ready=bool(saved(s))) for s in SHOW]))
        s = p.removeprefix("/paper/").removesuffix(".jpg")
        if s in SAMPLES: return self.send(200, (HERE / "samples" / "dev" / f"{s}.jpg").read_bytes(), "image/jpeg")
        self.send(404, dict(error="Not found"))
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > MAX: return self.send(413, dict(error="That photo is too large."))
            q = json.loads(self.rfile.read(n))
            if self.path == "/api/photo":
                if not secrets.compare_digest(self.headers.get("X-Key", ""), KEY): return self.send(403, dict(error="Open the full link to save photos."))
                return self.send(200, dict(name=keep_photo(q.get("image", ""), q.get("about"))))
            if self.path == "/api/told": return self.send(200, understand(str(q.get("text", ""))[:500]))
            if self.path != "/api/check": return self.send(404, dict(error="Not found"))
            told = q.get("told") or {}
            if told.get("kind") not in TYPES: return self.send(400, dict(error="Choose what you were told first."))
            told = dict(kind=told["kind"], amount=int(told["amount"]) if told.get("amount") else None)
            if q.get("sample"):
                a = saved(q["sample"]) if q["sample"] in SAMPLES else None; source = "saved"
                if a is None: return self.send(503, dict(error="Patram's saved answers for the sample papers have not been added yet."))
            else:
                base64.b64decode(q.get("image", ""), validate=True); a = live(q["image"]); source = "live"
                if a is None: return self.send(503, dict(error="Patram is not connected, so I can only check the sample papers right now."))
            self.send(200, dict(judge(told, a), source=source))
        except (ValueError, KeyError, TypeError): self.send(400, dict(error="I could not understand that request."))
        except OSError: self.send(502, dict(error="I could not reach Patram. Please try again."))

if __name__ == "__main__":
    print(f"Saakshi is at http://localhost:{PORT}/?k={KEY}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Site).serve_forever()
