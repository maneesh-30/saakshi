"""Picks the pages for the public benchmark from ContractNLI (Koreeda and Manning 2021, CC BY 4.0). Needs PyMuPDF.

python -I benchmark/pick.py contract-nli.zip      -> benchmark/cases.json (labels and page numbers only; the contracts are not copied here)

ContractNLI asks about a whole contract. Saakshi reads one page, so each case uses the one page that holds all the evidence its
annotators marked. For "NotMentioned" it is any page of that contract with enough text. Scores are therefore not comparable with published ones.
"""
import json, pathlib, random, re, sys, zipfile
import pymupdf
squeeze = lambda s: re.sub(r"[^a-z0-9]+", "", s.lower())
def usable(z, split):
    j = json.loads(z.read(f"contract-nli/{split}.json")); out = []
    for d in j["documents"]:
        if d["document_type"] != "search-pdf": continue
        try: T = [squeeze(p.get_text()) for p in pymupdf.open(stream=z.read("contract-nli/raw/" + d["file_name"]), filetype="pdf")]
        except Exception: continue
        long = [i for i, t in enumerate(T) if len(t) > 600]
        for k, a in d["annotation_sets"][0]["annotations"].items():
            if a["choice"] == "NotMentioned": pages = long
            else:
                ev = [e for e in (squeeze(d["text"][slice(*d["spans"][s])]) for s in a["spans"]) if len(e) > 12]
                pages = [i for i, t in enumerate(T) if ev and all(e in t for e in ev)][:1]
            if pages: out.append(dict(doc=d["id"], file=d["file_name"], statement=k, label=a["choice"], pages=pages))
    return out, {k: v["hypothesis"] for k, v in j["labels"].items()}
def choose(cases, each, seed):
    """The same number of each label, spread over the statements and contracts as evenly as the data allows."""
    r = random.Random(seed); picked = []
    for label in ("Entailment", "Contradiction", "NotMentioned"):
        pool = [c for c in cases if c["label"] == label]; r.shuffle(pool); used = {}
        for _ in range(each):
            c = min(pool, key=lambda c: (used.get(c["statement"], 0), used.get(c["doc"], 0))); pool.remove(c)
            for x in (c["statement"], c["doc"]): used[x] = used.get(x, 0) + 1
            picked.append(dict(doc=c["doc"], file=c["file"], page=r.choice(c["pages"]), statement=c["statement"], label=label))
    r.shuffle(picked); return picked
if __name__ == "__main__":
    pymupdf.TOOLS.mupdf_display_errors(False); z = zipfile.ZipFile(sys.argv[1]); out = {}
    for split, name, each in (("dev", "practice", 12), ("test", "final", 40)):
        cases, words = usable(z, split); out[name] = [dict(id=f"{name[0]}{i + 1:03}", **c) for i, c in enumerate(choose(cases, each, 2026))]
        print(name, len(out[name]), "cases from", len({c["doc"] for c in out[name]}), "contracts,", len({c["statement"] for c in out[name]}), "statements")
    (pathlib.Path(__file__).parent / "cases.json").write_text(json.dumps(dict(statements=words, **out), indent=1), encoding="utf-8", newline="\n")
