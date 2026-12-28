"""A stand-in Patram connects to the website the way Kaggle does, reads a photo and answers a question."""
import base64, http.client, json, pathlib, sys, tempfile, threading, time
import os; os.environ["SAAKSHI_KEY"] = "k"; os.environ["SAAKSHI_WORK_KEY"] = "w"; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import app, live
from answers import NO_ADVICE, NOT_FOUND, checked, wants_advice
from each import EACH, SURE, lines
from reader import ASK, EXTRA_ASK, MONEY_ASK
site = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Site); threading.Thread(target=site.serve_forever, daemon=True).start(); URL = f"http://127.0.0.1:{site.server_port}"
SAID = app.saved("d02"); PHOTO = base64.b64encode((app.HERE / "samples" / "dev" / "d02.jpg").read_bytes()).decode(); on = [True]
class Picture:
    def __init__(self, f): self.size = len(f.read())
    def convert(self, mode): return self
def patram(image, prompt, limit):
    if prompt in EACH.values(): return "NO"
    assert image.size > 5000
    for q, text in dict(ASK, money=MONEY_ASK, extra=EXTRA_ASK).items():
        if prompt == text: return SAID.get(q, '{"paper_type": "none", "sentence": ""}')
    return "The loan amount is Rs. 3,00,000." if "how much" in prompt else "The loan is Rs. 9,99,999."
def ask(method, path, body=None, key=""):
    c = http.client.HTTPConnection("127.0.0.1", site.server_port, timeout=30); c.request(method, path, json.dumps(body) if body is not None else None, {"X-Key": key}); r = c.getresponse(); return r.status, json.loads(r.read())
def wait(job):
    for _ in range(100):
        s, r = ask("GET", "/api/job?id=" + job)
        if not r.get("waiting"): return s, r
        time.sleep(0.05)
READ = dict(image=PHOTO, told=dict(kind="address_change"))
def test_closed_until_patram_connects(): assert ask("POST", "/api/check", READ)[0] == 503 and not ask("GET", "/api/start")[1]["live"]
def test_work_needs_its_key(): assert ask("GET", "/api/work")[0] == 403 and ask("GET", "/api/work", key="k")[0] == 403 and ask("POST", "/api/done", dict(id="x"), "k")[0] == 403 and not app.DESK.open()
def test_photo_is_read_and_judged():
    threading.Thread(target=live.serve, args=(URL, "w", [patram, patram], Picture, lambda: on[0]), daemon=True).start()
    while not app.DESK.open(): time.sleep(0.02)
    s, r = ask("POST", "/api/check", READ); s, r = wait(r["job"]); assert s == 200 and r["verdict"] == "MISMATCH" and r["source"] == "live" and "3,00,000" in r["say"], r
    assert all(j["image"] is None for j in app.DESK.jobs.values())
def test_questions():
    q = lambda text: ask("POST", "/api/ask", dict(image=PHOTO, question=text, text=SAID["copy"]))[1]
    assert wait(q("how much is the loan")["job"])[1]["answer"] == "The loan amount is Rs. 3,00,000." and wait(q("what is the fine")["job"])[1]["answer"] == NOT_FOUND and q("is it safe to sign")["answer"] == NO_ADVICE
def test_any_other_paper():
    s, r = ask("POST", "/api/check", dict(image=PHOTO, told=dict(kind="other", words="it is an mou between 2 companies"))); s, r = wait(r["job"])
    assert s == 200 and r["verdict"] == "MISMATCH" and "loan" in r["say"] and "mou" in r["told"] and r["text"], r
    assert ask("POST", "/api/told", dict(text="it is an mou between 2 companies"))[1] == dict(kind=None, amount=None, words="an mou between 2 companies") and ask("POST", "/api/check", dict(image=PHOTO, told=dict(kind="other", words=" ")))[0] == 400
def test_patram_failing_is_said():
    real, app.DESK.jobs = app.DESK.jobs, dict(app.DESK.jobs); s, r = ask("POST", "/api/check", dict(image=base64.b64encode(b"\xff\xd8\xff").decode(), told=dict(kind="loan"))); assert wait(r["job"])[0] == 502
def test_our_own_tests_run_through_it():
    import remote; from PIL import Image; remote.SITE = URL; saved, app.DESK.tests = app.DESK.tests, False; assert ask("POST", "/api/raw", dict(image=PHOTO, prompt="x", limit=5))[0] == 403
    app.DESK.tests = saved; end = time.time() + 5
    while not remote.ready() and time.time() < end: time.sleep(0.05)
    page = Image.effect_noise((400, 400), 60); assert remote.ask(page, ASK["copy"], 1000) == SAID["copy"] and remote.ask(page, "how much", 9) == "The loan amount is Rs. 3,00,000."
def test_people_go_before_tests():
    d = app.Desk(); a = d.add(kind="raw", image="i", prompt="p", limit=1); b = d.add(kind="read", image="i", told={}); assert d.take(1)["id"] == b and d.take(1)["id"] == a
def test_answers_are_checked():
    c = SAID["copy"]; assert checked("The borrower repays in 22 monthly instalments", c) == "The borrower repays in 22 monthly instalments." and checked("Yes.", c) == NOT_FOUND and checked("The wedding happens in Goa next summer.", c) == NOT_FOUND
    assert wants_advice("should I sign this") and not wants_advice("how much is the interest")
FORM = """CHANGE OF ADDRESS FORM
Please record my new address and send all my letters there from now on.
1. The cost of the washing machine, being Rs. 14,000, falls on whoever puts their name below.
Signature or thumb impression"""
def one_form(copy, answer):
    """Runs one simple form through the desk with a pretend Patram."""
    d = app.Desk(); i = d.add(kind="read", image="i", told=dict(kind="address_change")); asked = 0; assert d.take(1)["kind"] == "read"
    d.done(i, dict(answers=dict(copy=copy, facts='{"paper_type": "address_change"}', empty='{"empty": []}', extra='{"paper_type": "none"}'), seconds=1)); assert d.take(1)["id"] == i
    d.done(i, dict(answer='{"matches": true}', seconds=1))
    while w := d.take(0.2): asked += 1; assert w["kind"] == "raw" and w["limit"] < 10; d.done(w["id"], answer(asked, w["prompt"]))
    assert len(d.jobs) == 1; return asked, d.result(i)
def test_each_sentence_is_asked_about():
    n, (s, r) = one_form(FORM, lambda n, p: dict(answer="NO")); assert n == 3 * len(lines(FORM)) and s == 200 and r["verdict"] == "CANNOT TELL" and "14,000" in r["why"], r   # a simple form should not mention money
    n, (s, r) = one_form(FORM, lambda n, p: dict(answer="YES" if n == 1 else "NO")); assert r["verdict"] == "MISMATCH" and r["say"].startswith("Stop.") and r["paper"] == "It has a sentence that could make you pay money." != r["told"], r
    n, (s, r) = one_form(FORM.replace("Rs. 14,000", "paid"), lambda n, p: dict(answer="NO")); assert r["verdict"] == "NO MISMATCH", r
    n, (s, r) = one_form(FORM, lambda n, p: dict(failed="x")); assert s == 200 and r["verdict"] != "MISMATCH", r
def test_a_gift_is_asked_about_twice():
    n, (s, r) = one_form(FORM.replace("Rs. 14,000", "paid"), lambda n, p: dict(answer="YES" if p == EACH["gives"] else "NO")); assert n == 4 * len(lines(FORM)) and r["verdict"] == "NO MISMATCH", r
    n, (s, r) = one_form(FORM.replace("Rs. 14,000", "paid"), lambda n, p: dict(answer="YES" if p in (EACH["gives"], SURE["gives"]) else "NO")); assert r["verdict"] == "MISMATCH" and "property" in r["why"], r
def test_sentence_questions_do_not_fill_the_line():
    d = app.Desk(); i = d.add(kind="read", image="i", told=dict(kind="address_change")); d.take(1); d.done(i, dict(answers=dict(copy=FORM * 3), seconds=1)); d.take(1); d.done(i, dict(answer="", seconds=1)); assert d.add(kind="read", image="i", told={})
if __name__ == "__main__":
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]
    for n, f in tests: f(); print("ok", n)
    on[0] = False; print(len(tests), "live tests passed")
