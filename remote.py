"""Lets evaluate.py on this computer use the Patram that is connected to the website, so a test needs no new notebook cell.

ask(image, prompt, limit) sends the prompt exactly as written. Large pages travel as JPEG, quality 95.
"""
import base64, io, json, os, pathlib, time, urllib.error, urllib.request
SITE = os.environ.get("SAAKSHI_SITE", "http://127.0.0.1:8000")
def key(): return os.environ.get("SAAKSHI_WORK_KEY") or json.loads((pathlib.Path(__file__).parent / "keys.json").read_text())["work"]
def call(path, body=None):
    q = urllib.request.Request(SITE + path, json.dumps(body).encode() if body is not None else None, {"X-Key": key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(q, timeout=60) as r: return json.loads(r.read())
def ready():
    try: return call("/api/tests")["ready"]
    except OSError: return False
def packed(image):
    b = io.BytesIO(); image = image.convert("RGB"); image.save(b, "PNG")
    if b.tell() > 1_200_000: b = io.BytesIO(); image.save(b, "JPEG", quality=95)
    return base64.b64encode(b.getvalue()).decode()
def ask(image, prompt, limit, tries=4):
    data = packed(image)
    for n in range(tries):
        try:
            job = call("/api/raw", dict(image=data, prompt=prompt, limit=limit))["job"]
            while True:
                r = call("/api/job?id=" + job)
                if not r.get("waiting"): ask.seconds = r["seconds"]; return r["text"]
                time.sleep(0.4)
        except (urllib.error.HTTPError, OSError) as e:
            if n == tries - 1: raise
            time.sleep(3 * (n + 1))
            while not ready(): time.sleep(3)   # the connection dropped: wait for it
