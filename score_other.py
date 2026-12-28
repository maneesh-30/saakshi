"""Recomputes the small trial on papers outside the ten kinds, from the answers Patram gave (results/other_answers.json). No GPU needed."""
import json, pathlib
from answers import NOT_FOUND, checked
from app import plain
from other import judge_other, opinion
d = json.loads((pathlib.Path(__file__).parent / "results" / "other_answers.json").read_text(encoding="utf-8")); wrong = unsure = 0
for p in d["pairs"]:
    a = d["reads"][p["page"]]; text = plain(a["copy"]); honest, about = opinion(p["opinion"]); s = checked(about, text)
    v = judge_other(dict(kind="other", words=p["told"]), a, text, honest, "" if s == NOT_FOUND else s)["verdict"]
    bad = v == ("MISMATCH" if p["right"] == "same" else "NO MISMATCH"); wrong += bad; unsure += v == "CANNOT TELL"
    print("WRONG" if bad else "ok   ", v.ljust(12), p["told"], "/", d["pages"][p["page"]]["title"])
print(f"{len(d['pairs'])} descriptions: {len(d['pairs']) - wrong - unsure} right, {unsure} not sure, {wrong} wrong")
