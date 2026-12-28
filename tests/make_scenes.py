"""Makes pretend camera pictures of our sample papers on different tables, for tests/test_find.js."""
import json, pathlib, sys
import numpy as np
from PIL import Image, ImageFilter
root = pathlib.Path(__file__).parents[1]; out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); W, H = 600, 800
def table(kind, r):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); base = dict(wood=(120, 82, 52), dark=(45, 45, 50), blue=(60, 85, 130), grey=(120, 120, 122), white=(228, 226, 222))[kind]
    grain = (np.sin(x / 9 + 3 * np.sin(y / 70)) * 9)[..., None] if kind == "wood" else 0
    return Image.fromarray((np.array(base) + grain + r.normal(0, 4, (H, W, 3))).clip(0, 255).astype("uint8"))
def scene(page, kind, cx, cy, scale, turn, light, seed):
    """scale = paper height as a part of the picture; turn = degrees clockwise"""
    r = np.random.default_rng(seed); t = table(kind, r); h = int(H * scale); p = Image.open(root / "samples" / "print" / f"{page}.jpg").convert("RGB").resize((int(h / 1.414), h))
    m = Image.new("L", p.size, 255).rotate(-turn, expand=True); p = p.rotate(-turn, expand=True); t.paste(p, (int(cx * W - p.width / 2), int(cy * H - p.height / 2)), m)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); shade = light * np.linspace(0.75, 1.05, W, dtype=np.float32)[None, :] * (1 - 0.3 * np.exp(-(((x - 0.3 * W) / 200) ** 2 + ((y - 0.5 * H) / 160) ** 2)))
    return Image.fromarray((np.asarray(t) * shade[..., None]).clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1))
C = []
for i, k in enumerate(("wood", "dark", "blue", "grey")):
    p = f"p{i + 1:02d}"
    C += [(p, k, .5, .5, .82, 0, 1, "good"), (p, k, .5, .5, .80, 6, .8, "good"), (p, k, .30, .5, .5, 0, 1, "left"), (p, k, .72, .5, .5, 0, 1, "right"), (p, k, .5, .30, .5, 0, 1, "away"), (p, k, .5, .72, .5, 0, 1, "towards"),
          (p, k, .5, .5, .42, 0, 1, "lower"), (p, k, .5, .5, 1.5, 0, 1, "higher"), (p, k, .5, .5, .6, 25, 1, "turn right"), (p, k, .5, .5, .6, -25, 1, "turn left"), (p, k, .08, .5, .6, 0, 1, "left"), (p, k, .5, .5, .82, 0, .08, "dark")]
    C += [(None, k, 0, 0, 0, 0, 1, "lost")]
answers = []
for n, c in enumerate(C):
    im = table(c[1], np.random.default_rng(n)) if c[0] is None else scene(*c[:7], seed=n)
    im = im.resize((150, 200), Image.Resampling.BILINEAR).convert("RGBA"); (out / f"{n}.rgba").write_bytes(im.tobytes()); answers.append(dict(want=c[7], about=f"{c[1]} {c[2:7]}"))
(out / "answers.json").write_text(json.dumps(answers)); print(len(answers), "pretend camera pictures")
