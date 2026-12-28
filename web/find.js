// Finds a sheet of paper in a small camera picture and decides what to tell the person. No AI, runs on the phone.
// Works in the browser and in Node, so it can be tested without a camera.
(function (root) {
  // px: RGBA bytes of a picture that is w by h. Returns null, or the paper's four corners and size as parts of the picture (0 to 1).
  function findPaper(px, w, h) {
    const n = w * h, grey = new Uint8Array(n), hist = new Uint32Array(256); let sum = 0;
    for (let i = 0; i < n; i++) {
      const r = px[i * 4], g = px[i * 4 + 1], b = px[i * 4 + 2];
      const light = 0.3 * r + 0.59 * g + 0.11 * b, colour = Math.max(r, g, b) - Math.min(r, g, b);
      grey[i] = Math.max(0, light - 0.6 * colour);          // paper is bright and has little colour
      hist[grey[i]]++; sum += light;
    }
    const brightness = sum / n;
    // Otsu: the brightness that best splits the picture into two groups
    let total = 0; for (let t = 0; t < 256; t++) total += t * hist[t];
    let below = 0, belowSum = 0, best = -1, cut = 128, gap = 0;
    for (let t = 0; t < 255; t++) {
      below += hist[t]; belowSum += t * hist[t]; if (!below || below === n) continue;
      const m0 = belowSum / below, m1 = (total - belowSum) / (n - below), v = below * (n - below) * (m1 - m0) ** 2;
      if (v > best) { best = v; cut = t; gap = m1 - m0; }
    }
    if (gap < 28) return { paper: null, brightness };
    // the largest bright patch
    const seen = new Uint8Array(n), stack = new Int32Array(n); let top = null;
    for (let s = 0; s < n; s++) {
      if (seen[s] || grey[s] <= cut) continue;
      let size = 0, k = 0; stack[k++] = s; seen[s] = 1;
      const c = { tl: [Infinity], tr: [-Infinity], br: [-Infinity], bl: [Infinity], x0: w, x1: 0, y0: h, y1: 0 };
      while (k) {
        const i = stack[--k], x = i % w, y = (i - x) / w; size++;
        if (x + y < c.tl[0]) c.tl = [x + y, x, y]; if (x - y > c.tr[0]) c.tr = [x - y, x, y];
        if (x + y > c.br[0]) c.br = [x + y, x, y]; if (x - y < c.bl[0]) c.bl = [x - y, x, y];
        if (x < c.x0) c.x0 = x; if (x > c.x1) c.x1 = x; if (y < c.y0) c.y0 = y; if (y > c.y1) c.y1 = y;
        if (x > 0 && !seen[i - 1] && grey[i - 1] > cut) { seen[i - 1] = 1; stack[k++] = i - 1; }
        if (x < w - 1 && !seen[i + 1] && grey[i + 1] > cut) { seen[i + 1] = 1; stack[k++] = i + 1; }
        if (y > 0 && !seen[i - w] && grey[i - w] > cut) { seen[i - w] = 1; stack[k++] = i - w; }
        if (y < h - 1 && !seen[i + w] && grey[i + w] > cut) { seen[i + w] = 1; stack[k++] = i + w; }
      }
      if (!top || size > top.size) top = Object.assign(c, { size });
    }
    if (!top || top.size < 0.04 * n) return { paper: null, brightness };
    const p = ["tl", "tr", "br", "bl"].map(k => [top[k][1], top[k][2]]);
    let area = 0; for (let i = 0; i < 4; i++) { const a = p[i], b = p[(i + 1) % 4]; area += a[0] * b[1] - b[0] * a[1]; }
    area = Math.abs(area) / 2;
    const edge = 2, touch = { left: top.x0 <= edge, right: top.x1 >= w - 1 - edge, top: top.y0 <= edge, bottom: top.y1 >= h - 1 - edge };
    const touches = Object.values(touch).filter(Boolean).length;
    if (!touches && (area < 1 || top.size / area < 0.72)) return { paper: null, brightness };   // not a four-sided shape
    const len = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
    const [tl, tr, br, bl] = p, up = len(tl, tr), down = len(bl, br), left = len(tl, bl), right = len(tr, br);
    const lean = Math.atan2((tl[0] - bl[0]) + (tr[0] - br[0]), (bl[1] - tl[1]) + (br[1] - tr[1])) * 180 / Math.PI;   // above 0: leaning clockwise
    return { brightness, paper: { corners: p.map(([x, y]) => [x / w, y / h]), touch, touches, lean, area: top.size / n,
      x: (top.x0 + top.x1) / 2 / w, y: (top.y0 + top.y1) / 2 / h, wide: (top.x1 - top.x0) / w, tall: (top.y1 - top.y0) / h,
      tilt: Math.max(Math.abs(up - down) / Math.max(up, down, 1), Math.abs(left - right) / Math.max(left, right, 1)) } };
  }

  // What to say next. The phone is held flat above the table, so the top of the picture is away from the person.
  function advise({ paper: p, brightness }) {
    if (brightness < 28) return "dark";
    if (!p) return "lost";
    const { left, right, top, bottom } = p.touch;
    if ((left && right) || (top && bottom) || p.touches >= 3) return "higher";
    if (left || right || top || bottom) {
      if (p.wide > 0.9 || p.tall > 0.9) return "higher";
      return left ? "left" : right ? "right" : top ? "away" : "towards";
    }
    if (Math.abs(p.lean) > 14) return p.lean > 0 ? "turn right" : "turn left";
    if (p.x < 0.40) return "left"; if (p.x > 0.60) return "right"; if (p.y < 0.40) return "away"; if (p.y > 0.60) return "towards";
    if (p.wide < 0.55 && p.tall < 0.60) return "lower";
    if (p.tilt > 0.22) return "flat";
    return "good";
  }
  const api = { findPaper, advise };
  if (typeof module !== "undefined") module.exports = api; else root.Paper = api;
})(this);
