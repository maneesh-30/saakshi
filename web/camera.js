const $ = id => document.getElementById(id), key = new URLSearchParams(location.search).get("k") || "";
const SAY = {   // what to say, and the arrow to show. It always says "the phone", so nobody moves the paper by mistake.
  lost: ["I can't see the paper yet. Raise the phone slowly.", ""], dark: ["It is too dark. Turn on a light.", ""],
  left: ["Move the phone left.", "←"], right: ["Move the phone right.", "→"], away: ["Move the phone away from you.", "↑"], towards: ["Move the phone towards you.", "↓"],
  higher: ["Raise the phone higher.", "⤢"], lower: ["Lower the phone a little.", "⤡"], "turn right": ["Turn the phone a little to the right.", "↻"], "turn left": ["Turn the phone a little to the left.", "↺"],
  flat: ["Hold the phone flat, facing the table.", ""], good: ["Good. Hold still.", ""],
};
let stream, timer, sound, lock, small = document.createElement("canvas"), pen = small.getContext("2d", { willReadFrequently: true });
let now, same, advice, spokenAt, spokenWhat, goodSince, lastCorners, startedAt, lostSince, hinted, story;

function say(text, cut = true) {
  if (!("speechSynthesis" in window)) return; if (cut) speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text); u.lang = "en-IN"; speechSynthesis.speak(u);
}
function beep(hz, ms, after = 0) {
  if (!sound) return; const o = sound.createOscillator(), g = sound.createGain(), t = sound.currentTime + after;
  o.frequency.value = hz; g.gain.setValueAtTime(0.25, t); g.gain.exponentialRampToValueAtTime(0.001, t + ms / 1000); o.connect(g).connect(sound.destination); o.start(t); o.stop(t + ms / 1000);
}
const buzz = p => navigator.vibrate && navigator.vibrate(p);
function show(id) { for (const s of ["start", "live", "done"]) $(s).hidden = s !== id; $("problem").textContent = ""; }
function trouble(text) { $("problem").textContent = text; say(text); }

async function begin() {
  if (!sound && window.AudioContext) sound = new AudioContext(); if (sound) sound.resume();
  say("Put the paper on a dark table. Hold the phone flat above it.");
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: "environment" }, width: { ideal: 2560 }, height: { ideal: 1920 } } }); }
  catch (e) { show("start"); return trouble(!navigator.mediaDevices ? "The camera needs a secure link that starts with https." : e.name === "NotAllowedError" ? "I need the camera. Please allow it in Chrome, then tap again." : "I could not open the camera. Close other camera apps, then tap again."); }
  $("video").srcObject = stream; await $("video").play(); show("live"); fit();
  if (navigator.wakeLock) navigator.wakeLock.request("screen").then(l => lock = l, () => {});
  now = same = advice = null; spokenAt = performance.now() + 1500; spokenWhat = null; goodSince = 0; lastCorners = null; startedAt = performance.now(); lostSince = startedAt; hinted = false; story = [];
  clearInterval(timer); timer = setInterval(look, 120);
}
function fit() {   // make the frame exactly the shape of the camera picture, so the outline sits on the paper
  const v = $("video"), s = $("stage"), k = Math.min(s.clientWidth / v.videoWidth, s.clientHeight / v.videoHeight); if (!v.videoWidth) return;
  $("frame").style.width = v.videoWidth * k + "px"; $("frame").style.height = v.videoHeight * k + "px"; $("outline").setAttribute("viewBox", `0 0 ${v.videoWidth} ${v.videoHeight}`);
}
function stop() { clearInterval(timer); if (stream) stream.getTracks().forEach(t => t.stop()); stream = null; if (lock) lock.release().catch(() => {}); lock = null; }

function torch() {   // turn on the phone's light once, if it has one
  const t = stream && stream.getVideoTracks()[0], c = t && t.getCapabilities && t.getCapabilities();
  if (!c || !c.torch || t.lit) return false; t.lit = true; t.applyConstraints({ advanced: [{ torch: true }] }).catch(() => {}); return true;
}
function sharp(px, w, h) {   // how crisp the picture is: low when blurred
  let s = 0, n = 0; for (let y = 1; y < h - 1; y += 2) for (let x = 1; x < w - 1; x += 2) { const i = (y * w + x) * 4 + 1, d = 4 * px[i] - px[i - 4] - px[i + 4] - px[i - w * 4] - px[i + w * 4]; s += d * d; n++; } return s / n;
}
function look() {
  const v = $("video"); if (!v.videoWidth) return; const t = performance.now();
  small.width = 150; small.height = Math.round(150 * v.videoHeight / v.videoWidth); pen.drawImage(v, 0, 0, small.width, small.height);
  const px = pen.getImageData(0, 0, small.width, small.height).data, f = Paper.findPaper(px, small.width, small.height), a = Paper.advise(f);
  $("shape").setAttribute("points", f.paper ? f.paper.corners.map(([x, y]) => `${x * v.videoWidth},${y * v.videoHeight}`).join(" ") : "");
  same = a === now ? same + 1 : 1; now = a; if (same < 3) return;            // ignore flickers
  if (a !== advice) { advice = a; story.push([a, Math.round((t - startedAt) / 100) / 10]); $("tell").textContent = SAY[a][0]; $("arrow").textContent = SAY[a][1]; $("live").classList.toggle("good", a === "good"); if (a === "good") { buzz(60); beep(880, 120); } }
  if (a === "dark" && torch()) return say("It is dark. Turning on the light.");
  lostSince = a === "lost" ? lostSince || t : 0;
  if (lostSince && t - lostSince > 8000 && !hinted) { hinted = true; spokenAt = t; spokenWhat = a; return say("I still can't see the paper. If the table is white, put something dark under the paper."); }
  if ((lostSince && t - lostSince > 20000) || t - startedAt > 60000) { say("I will take the photo anyway."); return shoot("time ran out"); }
  const busy = window.speechSynthesis && speechSynthesis.speaking;
  if (a !== spokenWhat ? t - spokenAt > (a === "good" ? 0 : 1500) && (a === "good" || !busy) : t - spokenAt > 4500 && !busy) { spokenWhat = a; spokenAt = t; say(SAY[a][0]); }
  if (a !== "good") { goodSince = 0; lastCorners = null; return; }
  const moved = lastCorners ? Math.max(...f.paper.corners.map((c, i) => Math.hypot(c[0] - lastCorners[i][0], c[1] - lastCorners[i][1]))) : 1; lastCorners = f.paper.corners;
  if (moved > 0.025) goodSince = 0; else goodSince = goodSince || t;
  if (goodSince && t - goodSince > 900) shoot("steady", f.paper);
}
function shoot(how, paper) {
  const v = $("video"), W = v.videoWidth, H = v.videoHeight; if (!W) return; clearInterval(timer);
  let x0 = 0, y0 = 0, x1 = 1, y1 = 1;
  if (paper) { const xs = paper.corners.map(c => c[0]), ys = paper.corners.map(c => c[1]); x0 = Math.max(0, Math.min(...xs) - 0.03); x1 = Math.min(1, Math.max(...xs) + 0.03); y0 = Math.max(0, Math.min(...ys) - 0.03); y1 = Math.min(1, Math.max(...ys) + 0.03); }
  const w = (x1 - x0) * W, h = (y1 - y0) * H, k = Math.min(1, 1754 / Math.max(w, h)), c = document.createElement("canvas"); c.width = Math.round(w * k); c.height = Math.round(h * k);
  const g = c.getContext("2d"); g.drawImage(v, x0 * W, y0 * H, w, h, 0, 0, c.width, c.height); const crisp = Math.round(sharp(g.getImageData(0, 0, c.width, c.height).data, c.width, c.height));
  const url = c.toDataURL("image/jpeg", 0.9), took = Math.round((performance.now() - startedAt) / 100) / 10;
  stop(); beep(1200, 90); beep(1600, 140, 0.12); buzz([80, 60, 80]); $("photo").src = url; $("saved").textContent = ""; show("done"); $("done").querySelector("h1").focus(); say("Got it. I have the photo.", how === "steady");
  window.lastShot = { how, took, crisp, camera: [W, H], photo: [c.width, c.height], story };
  fetch("/api/photo", { method: "POST", headers: { "Content-Type": "application/json", "X-Key": key }, body: JSON.stringify({ image: url.split(",")[1], about: window.lastShot }) })
    .then(async r => { const j = await r.json(); $("saved").textContent = r.ok ? `Saved on the laptop as ${j.name}. It took ${took} seconds.` : j.error; }, () => $("saved").textContent = "The photo was not saved: I could not reach the laptop.");
}
$("start").onclick = begin; $("again").onclick = begin; $("now").onclick = () => shoot("button");
addEventListener("resize", () => stream && fit()); $("video").onresize = fit;
document.addEventListener("visibilitychange", () => { if (document.hidden && stream) { stop(); show("start"); } });
