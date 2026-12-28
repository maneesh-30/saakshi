// Moves between the screens. Every screen is spoken, and after the first tap the main steps can be answered by voice.
const KEY = new URLSearchParams(location.search).get("k") || "";
const SCREENS = [...document.querySelectorAll("main")].map(m => m.id), rs = n => "Rs. " + n.toLocaleString("en-IN");
const S = { told: null, sample: null, image: null, talks: false, last: "" }; let turn = 0, info = null;
const tidy = text => String(text || "").replace(/Rs\. (?=\d)/g, "Rs.\u00a0");   // keeps "Rs." and the number on one line
const start = fetch("/api/start").then(r => r.json()).then(fill);

for (const o of document.querySelectorAll(".steps")) { const at = +o.dataset.step; o.setAttribute("aria-label", `Step ${at} of 3`); o.innerHTML = [1, 2, 3].map(n => `<li aria-hidden="true" class="${n < at ? "past" : n === at ? "here" : ""}">${n < at ? "✓" : n}</li>`).join(""); }

function go(id, words) {   // shows one screen and says what it is. Returns a test that turns false once the person moves on.
  hush(); Camera.stop(); const mine = ++turn; for (const s of SCREENS) $(s).hidden = s !== id;
  $("bar").hidden = id === "show" || id === "reading"; for (const b of $("bar").querySelectorAll("[data-go]")) b.toggleAttribute("aria-current", b.dataset.go === id); listening(false);
  scrollTo(0, 0); $(id).querySelector("h1").focus({ preventScroll: true }); if (id !== "home" && !(history.state || {}).in) history.pushState({ in: 1 }, "");
  if (words) S.last = words; return () => mine === turn;
}
addEventListener("popstate", () => home());
const post = (path, body, key) => fetch(path, { method: "POST", headers: { "Content-Type": "application/json", ...(key ? { "X-Key": key } : {}) }, body: JSON.stringify(body) }).then(async r => { const j = await r.json(); if (!r.ok) throw Object.assign(Error(j.error), { told: true }); return j; });

// Home: say what you were told
const ASK = "What did they tell you this paper is? Say it after the beep.";
function home() { S.sample = S.image = null; go("home", ASK); $("heard").textContent = "Like “a form to change my address” or “a loan of 50,000 rupees”."; }
function listening(on) { $("mic").classList.toggle("on", on); $("micdo").textContent = on ? "I’m listening" : "Tap here and say it"; }
async function hear(ask = ASK, tries = 0) {
  wakeSound(); const here = go("home", ASK); if (!EAR) return list("This browser can't listen. Please choose from the list.");
  await say(ask); if (!here()) return; beep(880, 120); buzz(40); listening(true); await new Promise(r => setTimeout(r, 150));
  const r = await listen(); if (!here()) return; listening(false);
  if (r.error === "not-allowed" || r.error === "service-not-allowed") { S.last = "I need the microphone. Allow it in Chrome, or choose from the list below."; $("heard").textContent = S.last; return say(S.last); }
  if (r.error === "network") return list("I can't listen without the internet. Please choose from the list.");
  if (r.error) return tries ? list("I still didn't hear anything. Please choose from the list.") : hear("I didn't hear you. Say it after the beep.", 1);
  S.talks = true; $("heard").textContent = `I heard “${r.words[0]}”.`;
  try { for (const words of r.words) { const t = await post("/api/told", { text: words }); if (!here()) return; if (t.kind) { S.told = t; return check(); } } } catch (e) { return trouble("I could not connect", "I could not reach Saakshi. Check your internet, then try again.", home); }
  return tries > 1 ? list(`I heard: ${r.words[0]}. I don't know that kind of paper. Please choose from the list.`) : hear(`I heard: ${r.words[0]}. I don't know that kind of paper. Try again, like, a loan of 50 thousand rupees. Say it after the beep.`, tries + 1);
}
$("mic").onclick = () => $("mic").classList.contains("on") ? ear && ear.stop() : hear();

// The list, for when speaking is not possible
function list(words = "Choose what they told you this paper is.") { go("list", words); say(words); }
function fill(j) {
  info = j; const cap = s => s[0].toUpperCase() + s.slice(1);
  for (const k of j.kinds) { const l = document.createElement("label"), i = document.createElement("input"); l.className = "pick"; i.type = "radio"; i.name = "kind"; i.value = k.id; i.required = true; i.onchange = () => $("money").hidden = !k.money; l.append(i, cap(k.words)); $("kinds").append(l); }
  for (const s of j.samples.filter(s => s.ready)) { const b = document.createElement("button"), p = document.createElement("span"), i = document.createElement("img"), t = document.createElement("em"); i.src = `/paper/${s.id}.jpg`; i.alt = ""; i.loading = "lazy"; t.textContent = "“" + tidy(s.story).replace(/^This is /, "It’s ") + "”"; p.append(i); b.append(p, t); b.onclick = () => { wakeSound(); S.told = s.told; S.sample = s.id; S.image = null; read(`/paper/${s.id}.jpg`); }; $("papers").append(b); }
  $("keeps").textContent = KEY ? "This is a test link, so photos are also kept on our laptop." : "We do not keep your photo.";
}
$("choose").onsubmit = e => { e.preventDefault(); const kind = $("kinds").querySelector(":checked").value, n = parseInt($("amount").value.replace(/\D/g, ""), 10); S.told = { kind, amount: $("money").hidden || !n ? null : n }; check(); };

// Check: read it back before going on
const kindOf = id => info.kinds.find(k => k.id === id), sentence = t => `This is ${kindOf(t.kind).words}${t.amount ? `, for ${rs(t.amount)}` : ""}.`;
const YES = /\b(yes|yeah|yep|ya|haan?|correct|right|okay|ok|show|sure)\b/i, NO = /\b(no|nope|nahi|wrong|again|change|not)\b/i;
async function check() {
  await start; const t = S.told; if (!kindOf(t.kind).money) t.amount = null; const missing = kindOf(t.kind).money && !t.amount;
  const words = `They told you: ${sentence(t)} ${missing ? "They did not tell you an amount. " : ""}Is that right?`, here = go("check", words); $("told").textContent = tidy(sentence(t)); $("noamount").hidden = !missing;
  if (!S.talks) return say(words);
  for (let i = 0; i < 2; i++) { await say(i ? "Say yes or no, or tap the bottom of the screen." : words + " Say yes or no."); if (!here()) return; beep(880, 120); const r = await listen(); if (!here()) return; const w = (r.words || [""])[0]; if (NO.test(w)) return hear(); if (YES.test(w)) return camera(); }
}
$("yes").onclick = () => { wakeSound(); camera(); }; $("no").onclick = () => EAR ? hear() : list();

// Show: the guided camera takes the photo by itself
function camera() {
  S.sample = null; const here = go("show", "Put the paper on a dark table. Hold the phone flat above it.");
  Camera.start().then(shot => { if (!here()) return; S.image = shot.url; if (KEY) post("/api/photo", { image: shot.url.split(",")[1], about: { ...shot.about, told: S.told } }, KEY).catch(() => {}); read(shot.url); }, e => here() && trouble("I can’t see yet", e.message, camera));
}

// Reading, then the result
async function read(picture) {
  const here = go("reading", "Reading your paper."); $("shot").src = $("proof").src = picture; say(S.sample ? "Reading this paper." : "Got it. I am reading your paper. This takes about half a minute.");
  const tick = setInterval(() => here() ? beep(520, 60) : clearInterval(tick), 4000);
  try { const r = await post("/api/check", S.sample ? { told: S.told, sample: S.sample } : { told: S.told, image: S.image.split(",")[1] }); if (here()) result(r); }
  catch (e) { if (here()) trouble("I could not read it", e.told ? e.message : "I could not reach Saakshi. Check your internet, then try again.", S.sample ? () => read(picture) : camera); }
  finally { clearInterval(tick); }
}
const TITLE = { MISMATCH: "Stop", CANNOT: "I am not sure", NO: "No mismatch found" };
async function result(r) {
  const v = r.verdict.split(" ")[0], here = go("result", v === "NO" ? "No mismatch found. " + r.say : r.say), box = $("verdict"); box.className = "card " + v; box.querySelector("use").setAttribute("href", "#i-" + v); box.querySelector("h1 span").textContent = TITLE[v];
  box.querySelector("p").textContent = tidy(r.why) + (v === "CANNOT" ? " Ask someone you trust to read it to you before you sign." : v === "NO" ? " I cannot tell you whether it is a good idea to sign." : "");
  $("r-told").textContent = tidy(r.told); $("r-says").hidden = !r.paper || v === "CANNOT"; $("r-paper").textContent = tidy(r.paper); $("r-empty").hidden = !r.empty.length;
  $("r-empty").querySelector("ul").replaceChildren(...r.empty.map(x => Object.assign(document.createElement("li"), { textContent: x }))); $("whole").textContent = r.text; $("r-whole").hidden = true; $("read").hidden = !r.text;
  $("source").textContent = r.source === "saved" ? "This is a made-up paper. Patram read it earlier and we saved its answers." : "";
  if (v === "MISMATCH") { beep(300, 260); beep(300, 260, 0.35); buzz([300, 120, 300]); } else buzz(120);
  await say(S.last); if (!here() || !S.talks) return;
  await say("Say repeat, read the paper, or check another.", false); if (!here()) return; beep(880, 120); const h = await listen(); if (!here()) return; const w = (h.words || [""])[0];
  if (/another|new|home/i.test(w)) return hear(); if (/repeat|again/i.test(w)) return say(S.last); if (/read|whole|paper/i.test(w)) readAll();
}
function readAll() { $("r-whole").hidden = false; $("r-whole").querySelector("h2").focus(); hush(); say($("whole").textContent); }
$("read").onclick = readAll; $("again").onclick = () => { hush(); say(S.last); };
function trouble(title, words, retry) { go("trouble", words); const t = $("trouble"); t.querySelector("h1").textContent = title; t.querySelector(".big").textContent = words; $("retry").onclick = () => { wakeSound(); retry(); }; say(words); }

for (const b of document.querySelectorAll("[data-go]")) b.onclick = () => ({ home, list: () => list(), check, samples: () => { const w = "Try a made-up paper. Each card says what someone told you."; go("samples", w); say(w); } })[b.dataset.go]();
S.last = ASK;
