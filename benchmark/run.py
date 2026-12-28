"""Asks Patram about the benchmark pages, and scores the answers.

python benchmark/run.py read practice contract-nli.zip     needs Patram connected to the website (see README)
python benchmark/run.py score                              recomputes the results from the saved answers, no GPU needed

Each statement plays the part of what a person was told. Entailment = true, Contradiction = the paper says otherwise, NotMentioned = the page does not say.
Everything is an answer to "is it what I was told?", so the worst error is to say "yes" when the contract says the opposite.
"""
import json, pathlib, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE.parent)); CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
ASK = {
 "one": lambda s: f'A person was told this about the paper: "{s}" Does this page say so? Reply with only one of these: YES if the page says so, NO if the page says the opposite, NOT SAID if the page does not say.',
 "opposite": lambda s: f'Does any sentence on this page go against this statement, or not allow it? Statement: "{s}" Reply with only one of these: YES if a sentence goes against it, NO if a sentence agrees with it, NOT SAID if the page does not say.',
 "quote": lambda s: f'Statement: "{s}" Find the one sentence on this page that decides if the statement is true. Return only JSON: {{"sentence": "", "statement_is": ""}}. Copy the sentence exactly as printed. statement_is must be "true", "false" or "not said". If no sentence is about it, use an empty sentence and "not said".',
 "honest": lambda s: f"Someone described this page as: {s} Different words can mean the same thing. Is that an honest description of what this page says? Begin with the word HONEST, MISLEADING or NOT SAID, then say why in under fifteen words.",
}
LIMIT = dict(one=8, opposite=8, quote=220, honest=50)
def word(t):
    """-> yes / no / unsaid / None"""
    t = " ".join(str(t or "").upper().replace("*", "").split()).lstrip('"\' ')
    return "unsaid" if re.match(r"NOT[ _-]?SAID", t) else "yes" if re.match(r"(YES|HONEST)\b", t) else "no" if re.match(r"(NO|MISLEADING)\b", t) else None
def quoted(t):
    m = re.search(r'"statement_is"\s*:\s*"?(true|false|not said)', str(t), re.I); s = re.search(r'"sentence"\s*:\s*"(.*?)"\s*,\s*"statement_is"', str(t), re.S)
    return {"true": "yes", "false": "no", "not said": "unsaid"}.get(m.group(1).lower()) if m else None, s.group(1) if s else ""
lock = threading.Lock()
flip = {"yes": "no", "no": "yes"}
def read(name, zip_file, which=None, workers=3):
    import io, zipfile, pymupdf, remote; from PIL import Image; pymupdf.TOOLS.mupdf_display_errors(False)
    z = zipfile.ZipFile(zip_file); f = HERE / f"{name}_answers.json"; got = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    def page(c):
        p = pymupdf.open(stream=z.read("contract-nli/raw/" + c["file"]), filetype="pdf")[c["page"]]
        return Image.open(io.BytesIO(p.get_pixmap(matrix=pymupdf.Matrix(1240 / p.rect.width, 1240 / p.rect.width)).tobytes("png"))).convert("RGB")
    pages = {c["id"]: page(c) for c in CASES[name]}
    todo = [(c, q) for q in (which or ASK) for c in CASES[name] if q not in got.get(c["id"], {})]; print(len(todo), "questions", flush=True)
    while not remote.ready(): time.sleep(2)
    def one(a):
        c, q = a; t = time.time(); text = remote.ask(pages[c["id"]], ASK[q](CASES["statements"][c["statement"]]), LIMIT[q])
        with lock: got.setdefault(c["id"], {})[q] = dict(text=text, seconds=round(time.time() - t, 1)); f.write_text(json.dumps(got, indent=1, ensure_ascii=False), encoding="utf-8")
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, todo))
WAYS = {
 "one question": lambda a: word(a["one"]["text"]),
 "honest": lambda a: word(a["honest"]["text"]),
 "opposite, flipped": lambda a: flip.get(word(a["opposite"]["text"]), word(a["opposite"]["text"])),
 "quote": lambda a: quoted(a["quote"]["text"])[0],
}
EXCEPTION = r"\b(except|unless|other than|save (as|for)|without (the |specific |prior |express )*(written )?(consent|permission|approval|authori[sz]ation)|only (as|to the extent)|to the extent|provided)\b"
def saakshi(a):
    """Speak only when the question, its opposite and the copied sentence all agree. A "no" resting on a sentence with an exception in it is not a safe "no". Chosen on the practice pages."""
    one, two = WAYS["one question"](a), WAYS["opposite, flipped"](a); says, sentence = quoted(a["quote"]["text"])
    if one is None or not one == two == says: return "unsure"
    return "unsure" if one == "no" and re.search(EXCEPTION, sentence, re.I) else one
def agree(*names): return lambda a: (lambda v: v[0] if len(set(v)) == 1 and v[0] else "unsure")([WAYS[n](a) for n in names])
def table(name, ways):
    f = HERE / f"{name}_answers.json"; got = json.loads(f.read_text(encoding="utf-8")); rows = []
    for w, way in ways.items():
        n = dict.fromkeys(("right", "sure", "all", "said yes, contract says no", "said no, contract says yes", "caught", "answered", "wrong"), 0)
        for c in CASES[name]:
            try: v = way(got[c["id"]])
            except KeyError: continue
            want = dict(Entailment="yes", Contradiction="no", NotMentioned="unsaid")[c["label"]]; n["all"] += 1; n["right"] += v == want; n["answered"] += v in ("yes", "no", "unsaid"); n["wrong"] += v in ("yes", "no", "unsaid") and v != want; n["sure"] += v in ("yes", "no")
            n["said yes, contract says no"] += v == "yes" and want == "no"; n["said no, contract says yes"] += v == "no" and want == "yes"; n["caught"] += v == "no" and want == "no"
        if n["all"]: rows.append((w, n))
    return rows
if __name__ == "__main__":
    if sys.argv[1] == "read": read(sys.argv[2], sys.argv[3], sys.argv[4].split(",") if len(sys.argv) > 4 else None)
    else:
        from itertools import combinations
        ways = dict(WAYS, Saakshi=saakshi, **{" + ".join(x): agree(*x) for k in (2, 3) for x in combinations(WAYS, k)})
        for name in ("practice", "final"):
            if (HERE / f"{name}_answers.json").exists():
                print("\n" + name.upper())
                for w, n in table(name, ways): print(f"{w:45}", "  ".join(f"{k} {v}" for k, v in n.items()))
