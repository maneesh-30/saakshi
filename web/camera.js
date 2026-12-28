// The guided camera. Camera.start() speaks directions until the paper is in the frame, takes the photo itself and hands it back.
const Camera = (() => {
const SAY = {   // what to say, and the arrow to show. It always says "the phone", so nobody moves the paper by mistake.
  lost: ["I can't see the paper yet. Raise the phone slowly.", ""], dark: ["It is too dark. Turn on a light.", ""],
  left: ["Move the phone left.", "←"], right: ["Move the phone right.", "→"], away: ["Move the phone away from you.", "↑"], towards: ["Move the phone towards you.", "↓"],
  higher: ["Raise the phone higher.", "⤢"], lower: ["Lower the phone a little.", "⤡"], "turn right": ["Turn the phone a little to the right.", "↻"], "turn left": ["Turn the phone a little to the left.", "↺"],
  flat: ["Hold the phone flat, facing the table.", ""], good: ["Good. Hold still.", ""],
};
const HOW = "Put the paper on a dark table. Rest your phone flat on the middle of the paper, then lift it up slowly. I will guide you and take the photo myself.";
let stream, timer, lock, finish, going = 0, small = document.createElement("canvas"), pen = small.getContext("2d", { willReadFrequently: true });
let now, same, advice, spokenAt, spokenWhat, goodSince, lastCorners, startedAt, lostSince, hinted, story, blurred, rest;

async function start() {
  stop(); const mine = going; $("tell").textContent = "Show me the paper"; $("arrow").firstChild.textContent = ""; $("shape").setAttribute("points", ""); $("stage").classList.remove("good");
  say(HOW); let s;
  try { s = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: "environment" }, width: { ideal: 2560 }, height: { ideal: 1920 } } }); }
  catch (e) { throw Error(!navigator.mediaDevices ? "The camera needs a secure link that starts with https." : e.name === "NotAllowedError" ? "I need the camera. Please allow it in Chrome, then try again." : "I could not open the camera. Close other camera apps, then try again."); }
  if (mine !== going) { s.getTracks().forEach(t => t.stop()); return new Promise(() => {}); }   // the person has already gone back
  stream = s; $("video").srcObject = s; await $("video").play(); if (mine !== going) return new Promise(() => {}); fit();
  if (navigator.wakeLock) navigator.wakeLock.request("screen").then(l => mine === going ? lock = l : l.release(), () => {});
  now = same = advice = null; spokenAt = performance.now() + 1500; spokenWhat = null; goodSince = 0; lastCorners = null; startedAt = performance.now(); lostSince = startedAt; hinted = false; story = []; blurred = 0; rest = 0;
  return new Promise(done => { finish = done; timer = setInterval(look, 120); });
}
function fit() {   // make the frame exactly the shape of the camera picture, so the outline sits on the paper
  const v = $("video"), s = $("stage"), k = Math.min(s.clientWidth / v.videoWidth, s.clientHeight / v.videoHeight); if (!v.videoWidth) return;
  $("frame").style.width = v.videoWidth * k + "px"; $("frame").style.height = v.videoHeight * k + "px"; $("outline").setAttribute("viewBox", `0 0 ${v.videoWidth} ${v.videoHeight}`);
}
function stop() { going++; clearInterval(timer); if (stream) stream.getTracks().forEach(t => t.stop()); stream = null; if (lock) lock.release().catch(() => {}); lock = null; }

function torch() {   // turn on the phone's light once, if it has one
  const t = stream && stream.getVideoTracks()[0], c = t && t.getCapabilities && t.getCapabilities();
  if (!c || !c.torch || t.lit) return false; t.lit = true; t.applyConstraints({ advanced: [{ torch: true }] }).catch(() => {}); return true;
}
function sharp(px, w, h) {   // how crisp the picture is: low when blurred
  let s = 0, n = 0; for (let y = 1; y < h - 1; y += 2) for (let x = 1; x < w - 1; x += 2) { const i = (y * w + x) * 4 + 1, d = 4 * px[i] - px[i - 4] - px[i + 4] - px[i - w * 4] - px[i + w * 4]; s += d * d; n++; } return s / n;
}
function look() {
  const v = $("video"); if (!v.videoWidth) return; const t = performance.now(); if (t < rest) return;
  small.width = 150; small.height = Math.round(150 * v.videoHeight / v.videoWidth); pen.drawImage(v, 0, 0, small.width, small.height);
  const px = pen.getImageData(0, 0, small.width, small.height).data, f = Paper.findPaper(px, small.width, small.height), a = Paper.advise(f);
  $("shape").setAttribute("points", f.paper ? f.paper.corners.map(([x, y]) => `${x * v.videoWidth},${y * v.videoHeight}`).join(" ") : "");
  same = a === now ? same + 1 : 1; now = a; if (same < 3) return;            // ignore flickers
  if (a !== advice) { advice = a; story.push([a, Math.round((t - startedAt) / 100) / 10]); $("tell").textContent = SAY[a][0]; $("arrow").firstChild.textContent = SAY[a][1]; $("stage").classList.toggle("good", a === "good"); if (a === "good") { buzz(60); beep(880, 120); } }
  const resting = a === "dark" && t - startedAt < 15000;                      // the phone is still lying on the paper
  if (resting && a !== spokenWhat) $("tell").textContent = "Lift the phone up slowly."; if (a === "dark" && !resting && torch()) return say("It is dark. Turning on the light.");
  lostSince = a === "lost" ? lostSince || t : 0;
  if (lostSince && t - lostSince > 16000 && !hinted) { hinted = true; spokenAt = t; spokenWhat = a; return say("I still can't see the paper. If the table is white, put something dark under the paper."); }
  if ((lostSince && t - lostSince > 35000) || t - startedAt > 90000) { say("I will take the photo anyway."); return shoot("time ran out"); }
  const busy = window.speechSynthesis && speechSynthesis.speaking;
  if (a !== spokenWhat ? t - spokenAt > (a === "good" ? 0 : 1500) && (a === "good" || !busy) : t - spokenAt > 4500 && !busy) { spokenWhat = a; spokenAt = t; say(resting ? "Lift the phone up slowly." : SAY[a][0]); }
  if (a !== "good") { goodSince = 0; lastCorners = null; return; }
  const moved = lastCorners ? Math.max(...f.paper.corners.map((c, i) => Math.hypot(c[0] - lastCorners[i][0], c[1] - lastCorners[i][1]))) : 1; lastCorners = f.paper.corners;
  if (moved > 0.025) goodSince = 0; else goodSince = goodSince || t;
  if (goodSince && t - goodSince > 900) shoot("steady", f.paper);
}
function shoot(how, paper) {
  const v = $("video"), W = v.videoWidth, H = v.videoHeight; if (!W) return;
  let x0 = 0, y0 = 0, x1 = 1, y1 = 1;
  if (paper) { const xs = paper.corners.map(c => c[0]), ys = paper.corners.map(c => c[1]); x0 = Math.max(0, Math.min(...xs) - 0.03); x1 = Math.min(1, Math.max(...xs) + 0.03); y0 = Math.max(0, Math.min(...ys) - 0.03); y1 = Math.min(1, Math.max(...ys) + 0.03); }
  const w = (x1 - x0) * W, h = (y1 - y0) * H, k = Math.min(1, 1754 / Math.max(w, h)), c = document.createElement("canvas"); c.width = Math.round(w * k); c.height = Math.round(h * k);
  const g = c.getContext("2d"); g.drawImage(v, x0 * W, y0 * H, w, h, 0, 0, c.width, c.height); const crisp = Math.round(sharp(g.getImageData(0, 0, c.width, c.height).data, c.width, c.height));
  if (crisp < 12 && blurred < 2) { blurred++; rest = performance.now() + 5000; goodSince = 0; same = 0; lastCorners = null; spokenAt = performance.now(); return say("That photo is blurry. Hold still. I will take another."); }   // clear photos of print measure 47 or more, blurred ones about 3
  clearInterval(timer); const url = c.toDataURL("image/jpeg", 0.9), took = Math.round((performance.now() - startedAt) / 100) / 10;
  stop(); beep(1200, 90); beep(1600, 140, 0.12); buzz([80, 60, 80]); finish({ url, about: { how, took, crisp, camera: [W, H], photo: [c.width, c.height], blurred, story } });
}
addEventListener("resize", () => stream && fit()); $("video").onresize = () => stream && fit();
document.addEventListener("visibilitychange", () => { if (document.hidden && stream) { stop(); check(); } });
return { start, stop, again: () => { spokenAt = performance.now(); say(story && story.length ? $("tell").textContent : HOW); } };
})();
