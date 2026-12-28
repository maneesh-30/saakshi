// Checks the directions on pretend camera pictures:  python tests/make_scenes.py <folder> && node tests/test_find.js <folder>
const fs = require("fs"), path = require("path"), { findPaper, advise } = require("../web/find.js"), dir = process.argv[2];
const all = JSON.parse(fs.readFileSync(path.join(dir, "answers.json"))); let ok = 0, ms = 0;
all.forEach((a, i) => {
  const px = fs.readFileSync(path.join(dir, i + ".rgba")), t = performance.now(), f = findPaper(px, 150, 200), got = advise(f); ms += performance.now() - t;
  if (got === a.want) ok++; else console.log("WRONG", i, a.about, "wanted", a.want, "got", got, JSON.stringify(f.paper && { x: +f.paper.x.toFixed(2), y: +f.paper.y.toFixed(2), wide: +f.paper.wide.toFixed(2), tall: +f.paper.tall.toFixed(2), lean: +f.paper.lean.toFixed(0), touch: f.paper.touches, tilt: +f.paper.tilt.toFixed(2) }), Math.round(f.brightness));
});
console.log(`${ok}/${all.length} directions right, ${(ms / all.length).toFixed(1)} ms each`); process.exit(ok === all.length ? 0 : 1);
