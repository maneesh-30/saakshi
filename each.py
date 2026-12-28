"""Asks Patram about a simple form one sentence at a time.

Asked about a whole page, Patram often misses a promise hidden among ordinary sentences. Shown one sentence alone, it is far better at it.
Each sentence is drawn on its own small picture, so there is nothing else to look at and an answer takes a second or two.
"""
import json, re, textwrap
from PIL import Image, ImageDraw, ImageFont
EACH = {"pays": "Does this sentence say that the person who signs can be made to pay or repay money? Answer YES or NO.",
        "gives": "Does this sentence give a house, flat, land or other property to another person? Answer YES or NO.",
        "acts": "Does this sentence let another person sign papers or act for the person who signs? Answer YES or NO."}
SURE = {"gives": "Does this sentence change who owns a property? Answer YES or NO."}   # asked only after a yes, because an address can look like a gift
EACH_LIMIT = 6; MOST = 16

def lines(copied):
    """The sentences on the page. Rows such as "Date: 4/11/2026" are left out, unless they show an amount of money."""
    out = []
    for row in re.sub(r"<[^>]+>|[*#|]", " ", re.sub(r"<img[^>]*>", "", copied)).splitlines():
        row = re.sub(r"^\s*(?:[-\u2022]|\(?[0-9a-z]{1,2}[.)])\s+", "", " ".join(row.split()))
        for s in re.split(r"(?<!Rs\.)(?<!No\.)(?<!no\.)(?<=[.!?;])\s+(?=[A-Z])", row):
            n = len(s.split()); field = re.match(r"[^:.]{2,40}:\s", s) and n <= 12
            if n >= 5 and (not field or re.search(r"Rs|\u20b9", s)) and s not in out: out.append(s)
    return sorted(out, key=lambda s: -len(s))[:MOST]   # if a page has very many, the longest are asked about

def slip(sentence):
    font = ImageFont.load_default(24); rows = textwrap.wrap(sentence, 52); im = Image.new("RGB", (700, 40 + 34 * len(rows)), "white"); d = ImageDraw.Draw(im)
    for i, r in enumerate(rows): d.text((24, 20 + 34 * i), r, font=font, fill="black")
    return im

def yes(answer): return str(answer).strip().upper().startswith("YES")

def ask_each(ask, copied):
    """[{"sentence": ..., "pays": true, "gives": false, "acts": false}, ...] as text"""
    def one(s, q):
        im = slip(s); return yes(ask(im, EACH[q], EACH_LIMIT)) and (q not in SURE or yes(ask(im, SURE[q], EACH_LIMIT)))
    return json.dumps([dict(sentence=s, **{q: one(s, q) for q in EACH}) for s in lines(copied)], ensure_ascii=False)
