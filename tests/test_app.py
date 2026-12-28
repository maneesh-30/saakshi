"""Starts the website on a spare port and checks its answers, including that photos need the key."""
import base64, http.client, json, os, pathlib, sys, tempfile, threading
os.environ["SAAKSHI_KEY"] = "test-key"; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import app
app.PHOTOS = pathlib.Path(tempfile.mkdtemp())
site = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Site); threading.Thread(target=site.serve_forever, daemon=True).start()
def ask(method, path, body=None, key=None):
    c = http.client.HTTPConnection("127.0.0.1", site.server_port, timeout=10); c.request(method, path, json.dumps(body) if body is not None else None, {"X-Key": key} if key else {}); r = c.getresponse(); d = r.read()
    return r.status, json.loads(d) if r.getheader("Content-Type") == "application/json" else d
JPEG = base64.b64encode(b"\xff\xd8\xff\xe0 test").decode()
def test_pages(): assert all(ask("GET", p)[0] == 200 for p in ("/", "/?k=x", "/style.css", "/voice.js", "/camera.js", "/find.js", "/app.js", "/manifest.json", "/icon-192.png")) and ask("GET", "/rules.py")[0] == 404 and ask("GET", "/../app.py")[0] == 404
def test_photo_needs_key(): assert ask("POST", "/api/photo", dict(image=JPEG))[0] == 403 and ask("POST", "/api/photo", dict(image=JPEG), "wrong")[0] == 403 and not list(app.PHOTOS.iterdir())
def test_photo_is_kept(): assert ask("POST", "/api/photo", dict(image=JPEG, about={}), "test-key")[0] == 200 and len(list(app.PHOTOS.glob("*.jpg"))) == 1
def test_only_jpegs(): assert ask("POST", "/api/photo", dict(image=base64.b64encode(b"hello").decode()), "test-key")[0] == 400
def test_sample_lie_is_caught():
    s, r = ask("POST", "/api/check", dict(sample="d02", told=dict(kind="address_change"))); assert s == 200 and r["verdict"] == "MISMATCH" and r["say"].startswith("Stop")
def test_text_is_plain():
    s, r = ask("POST", "/api/check", dict(sample="d02", told=dict(kind="address_change"))); assert "<" not in r["text"] and "LOAN AGREEMENT" in r["text"] and r["paper"].endswith("Rs. 3,00,000.")
def test_no_patram_is_said_plainly():
    s, r = ask("POST", "/api/check", dict(image=JPEG, told=dict(kind="loan", amount=5000))); assert s == 503 and "not connected" in r["error"]
def test_new_photo_goes_through_the_same_rules():
    real, app.live = app.live, lambda image: app.saved("d04")
    try: s, r = ask("POST", "/api/check", dict(image=JPEG, told=dict(kind="loan", amount=50000)))
    finally: app.live = real
    assert s == 200 and r["source"] == "live" and r["verdict"] == "MISMATCH" and "5,00,000" in r["say"]
if __name__ == "__main__":
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]
    for n, f in tests: f()
    print(len(tests), "website tests passed")
