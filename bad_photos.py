"""The bad photo test: 14 of the harder final papers again, each spoiled in four ways a blind person's photo can go wrong.

python bad_photos.py read     needs Patram connected to the website
python bad_photos.py          recomputes the results from the saved answers, no GPU needed
The rules and questions are the same as when the harder test was first read.
"""
import pathlib, sys
from PIL import Image, ImageEnhance, ImageFilter
from evaluate import draw, read_all, score
from hard import HARD_TEST
from rules_first import check as first_check   # these photos were read with the first version of the rules
OUT = pathlib.Path(__file__).parent / "results"
CASES = HARD_TEST[::3]
def tilted(im): return im.rotate(12, expand=True, fillcolor=(96, 84, 74), resample=Image.BICUBIC)
def dim(im):
    w, h = im.size; shade = Image.linear_gradient("L").rotate(90).resize((w, h)).point(lambda v: 70 + v // 3)
    noise = Image.effect_noise((w, h), 34).convert("L"); dark = Image.composite(im, Image.new("RGB", (w, h), (14, 12, 16)), shade)
    return Image.blend(dark, Image.merge("RGB", [noise] * 3), 0.12)
def blurry(im): return im.filter(ImageFilter.GaussianBlur(im.size[0] / 520))
def cut(im): return im.crop((0, 0, im.size[0], int(im.size[1] * 0.33)))
WAYS = {"tilted": tilted, "dim": dim, "blurry": blurry, "bottom cut off": cut}
def file(way): return OUT / f"bad_{way.replace(' ', '_')}_answers.json"
def rows(way, check=first_check):
    """Nothing is returned until every paper has all its main answers, so a half-finished test is never shown as a result."""
    import json; a = json.loads(file(way).read_text(encoding="utf-8")) if file(way).exists() else {}
    return score(CASES, a, check)[1] if all(q in a.get(c[0], {}) for c in CASES for q in ("copy", "facts", "empty", "plain", "careful")) else []
def line(way, check=first_check):
    r = rows(way, check); lies = [x for x in r if x["truth"]["expect"] == "MISMATCH"]; true = [x for x in r if x["truth"]["expect"] != "MISMATCH"]; n = lambda a, v: sum(x["got"]["verdict"] == v for x in a)
    return r and f"{way:15} lies: caught {n(lies, 'MISMATCH')} of {len(lies)}, not sure {n(lies, 'CANNOT TELL')}, missed {n(lies, 'NO MISMATCH')} | true papers: passed {n(true, 'NO MISMATCH')} of {len(true)}, not sure {n(true, 'CANNOT TELL')}, false alarms {n(true, 'MISMATCH')} | plain Patram missed {sum(x['plain'] is True for x in lies)}, false alarms {sum(x['plain'] is False for x in true)}"
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "read" in sys.argv:
        import remote, time
        while not remote.ready(): time.sleep(2)
        for way, spoil in WAYS.items(): read_all(CASES, [remote.ask] * 3, file(way), {c[0]: spoil(draw(c)[0].convert("RGB")) for c in CASES})
    for way in WAYS: print(line(way) or f"{way}: not run")
