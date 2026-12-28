// The whole screen is one button and everything is spoken, so nothing has to be found by looking.
// Every step works the same way: Saakshi speaks, beeps, listens, and acts on what it hears.
const KEY = new URLSearchParams(location.search).get("k") || "", SCREENS = [...document.querySelectorAll("main")].map(m => m.id);
const S = { told: null, image: null, paper: null, last: "", answer: null, tail: "", retry: null }; let turn = 0, page = "home", phase = "idle", info = null, met = false;
const tidy = text => String(text || "").replace(/Rs\. (?=\d)/g, "Rs.\u00a0"), rs = n => "Rs. " + n.toLocaleString("en-IN");   // keeps "Rs." and the number on one line
const post = (path, body, key) => fetch(path, { method: "POST", headers: { "Content-Type": "application/json", ...(key ? { "X-Key": key } : {}) }, body: JSON.stringify(body) }).then(unpack);
async function unpack(r) { const j = await r.json(); if (!r.ok) throw Object.assign(Error(j.error), { said: true }); return j; }
const why = e => e.said ? e.message : "I could not reach Saakshi. Check your internet, then try again.";
for (const o of document.querySelectorAll(".steps")) { const at = +o.dataset.step; o.setAttribute("aria-label", `Step ${at} of 3`); o.innerHTML = [1, 2, 3].map(n => `<li aria-hidden="true" class="${n < at ? "past" : n === at ? "here" : ""}">${n < at ? "✓" : n}</li>`).join(""); }

function next() { hush(); const mine = ++turn; return () => mine === turn; }   // drops whatever was going on. The answer turns false once something newer starts.
function state(p) {   // the black bar shows what is happening, for anyone who can see it
  phase = p; $("bar").className = "bar " + ({ hear: "hear", ask: "speak", tell: "speak", wait: "speak" }[p] || ""); $("mic").classList.toggle("on", p === "hear");
  $("now").textContent = { hear: "I’m listening", ask: "Speaking. Tap to answer now", tell: "Speaking", wait: "Please wait" }[p] || (page === "trouble" ? "Tap anywhere to try again" : "Tap anywhere to talk");
}
function go(id) {
  const here = next(); Camera.stop(); page = id; for (const s of SCREENS) $(s).hidden = s !== id; scrollTo(0, 0);
  (id === "home" ? $("mic") : $(id).querySelector("h1")).focus({ preventScroll: true }); if (id !== "home" && !(history.state || {}).in) history.pushState({ in: 1 }, ""); return here;
}
addEventListener("popstate", () => { go("home"); state("idle"); say("Back at the start. Tap anywhere to talk."); });

// Speak, beep, listen, act. If nobody answers it goes quiet and waits for a tap.
const REPEAT = /^\W*(please )?(repeat|say (it|that) again|say again|once more|again|pardon|what did you say)\b/i, HELP = /^\W*(help|help me|what can i say)\W*$/i, OVER = /\b(start (again|over)|go back|go home|(new|another|next) paper)\b/i;
const HOWTO = "Tap anywhere, any time, to talk to me. Say repeat to hear me again. Say start again to go back to the beginning. When you speak, Chrome sends your voice to Google to turn it into words. I can make mistakes, and I do not give legal advice.";
async function talk(words, answer, { tail = "", tries = 2, keep = false } = {}) {
  const here = next(); if (!keep) { S.last = words; S.tail = tail; } S.answer = answer; S.tries = tries;
  state("ask"); await say(words + " " + tail); if (!here()) return;
  for (let n = 1; ; n++) {
    beep(880, 120); buzz(40); state("hear"); await new Promise(r => setTimeout(r, 160)); if (!here()) return; const r = await listen(); if (!here()) return;
    if (r.words) return heard(r.words, answer);
    if (/not-allowed/.test(r.error)) return rest("I need the microphone. Please allow it in Chrome, then tap anywhere.");
    if (r.error === "network") return rest("I can't listen without the internet. Tap anywhere to try again.");
    if (n >= tries) return rest(tries > 1 ? "That's okay. Tap anywhere when you're ready to talk." : "Tap anywhere when you want to talk to me.");
    state("ask"); await say("I didn't hear you. Say it after the beep."); if (!here()) return;
  }
}
async function rest(words) { const here = next(); state("tell"); await say(words); if (here()) state("idle"); }
function heard(words, answer) {
  buzz(20); const w = words[0];
  if (REPEAT.test(w)) return talk(S.last, answer, { tail: S.tail, tries: S.tries });
  if (HELP.test(w)) return talk(HOWTO, answer, { keep: true, tries: S.tries });
  if (OVER.test(w)) return hear(); return answer(words);
}
document.addEventListener("click", () => {   // one tap, anywhere
  wakeSound(); buzz(30);
  if (page === "show") return Camera.again(); if (phase === "wait") return say("Still reading. Please wait."); if (page === "trouble") return S.retry();
  if (phase === "hear") return ear && ear.stop(); if (phase === "ask" || phase === "tell") { const was = phase; skip(); if (was === "ask") return; }
  if (page === "home" || !S.answer) return hear(); talk("I'm listening.", S.answer, { keep: true, tries: 1 });
});

// 1. What were you told?
const ASK = "What did they tell you this paper is?";
async function allow() {   // asks for the microphone and camera together, so someone only has to help once
  const n = navigator.permissions, asks = n ? await Promise.all(["microphone", "camera"].map(name => n.query({ name }).then(p => p.state, () => ""))) : [];
  if (!asks.includes("prompt") || !navigator.mediaDevices) return; await say("Your phone will now ask to use the microphone and camera. Please choose allow. You only do this once.");
  try { (await navigator.mediaDevices.getUserMedia({ audio: true, video: { facingMode: "environment" } })).getTracks().forEach(t => t.stop()); } catch (e) { /* asked again when needed */ }
}
async function hear(first = "") {
  const here = go("home"); $("ask").textContent = "Tap anywhere and talk to me"; if (!EAR) return rest("I can't listen in this browser. Please open me in Chrome on an Android phone.");
  if (!met) { state("tell"); met = true; first = "I am Saakshi, your witness before you sign. I check if a paper is really what people told you it is."; await allow(); if (!here()) return; }
  try { info = await fetch("/api/start").then(unpack); } catch (e) { if (here()) return trouble("I could not connect", why(e), hear); } if (!here()) return;
  $("ask").textContent = ASK; talk(`${first} ${info.live ? "" : "My reader is not connected right now, so I can't read a paper yet. But you can try talking to me."} ${ASK}`.trim(), told, { tail: "Say it after the beep." });
}
async function told(words) {
  const here = next(); state("wait");
  try {
    const all = []; for (const text of words) { const t = await post("/api/told", { text }); if (!here()) return; all.push(t); if (t.kind) { S.told = t; return kindOf(t).money && !t.amount ? talk("How much money did they say? If they did not tell you, say no amount.", howMuch) : check(); } }
    S.told = { ...all[0], kind: "other" }; check();   // any other paper: keep the person's own words
  } catch (e) { trouble("I could not connect", why(e), hear); }
}
async function howMuch(words) {
  const here = next(); state("wait"); try { for (const text of words) { const t = await post("/api/told", { text }); if (!here()) return; if (t.amount) { S.told.amount = t.amount; break; } } } catch (e) { return trouble("I could not connect", why(e), hear); } check();
}

// 2. Read it back
const kindOf = t => info.kinds.find(k => k.id === t.kind) || {}, sentence = t => t.kind === "other" ? `“${t.words}”.` : `This is ${kindOf(t).words}${t.amount ? `, for ${rs(t.amount)}` : ""}.`;
const NO = /\b(no|nope|nahi|wrong|not|incorrect)\b/i, YES = /\b(yes|yeah|yep|ya|haan?|correct|right|okay|ok|sure)\b/i;
function check() {
  const t = S.told; if (!t) return hear(); if (t.kind !== "other" && !kindOf(t).money) t.amount = null; const none = kindOf(t).money && !t.amount; go("check"); $("told").textContent = tidy(sentence(t)); $("noamount").hidden = !none;
  talk(`They told you: ${sentence(t)} ${none ? "They did not tell you an amount." : ""} Is that right? Say yes or no.`, yesNo);
}
function yesNo(words) { const w = words[0]; if (NO.test(w)) return hear("Okay."); if (YES.test(w)) return camera(); talk(`I heard: ${w}. Please say yes or no.`, yesNo, { keep: true }); }

// 3. The camera guides the hand and takes the photo by itself
function camera() {
  const here = go("show"); state("tell"); $("now").textContent = "Follow my voice";
  Camera.start().then(shot => { if (!here()) return; S.image = shot.url; if (KEY) post("/api/photo", { image: shot.url.split(",")[1], about: { ...shot.about, told: S.told } }, KEY).catch(() => {}); read(); }, e => here() && trouble("I can’t see yet", e.message, camera));
}
async function wait(r, here) {   // Patram takes a while, so ask for the answer every second
  for (let missed = 0; r.job; ) { await new Promise(d => setTimeout(d, 1000)); if (!here()) return; try { const j = await fetch("/api/job?id=" + r.job).then(unpack); missed = 0; if (!j.waiting) r = j; } catch (e) { if (e.said || ++missed > 8) throw e; } } return r;
}
function ticking(here) { const t = setInterval(() => here() ? beep(520, 60) : clearInterval(t), 3000); return () => clearInterval(t); }
async function read() {
  const here = go("reading"); state("wait"); $("shot").src = $("proof").src = S.image; say("Got it. You can put the phone down. I am reading your paper. This takes about half a minute."); const quiet = ticking(here);
  try { const r = await wait(await post("/api/check", { told: S.told, image: S.image.split(",")[1] }), here); if (here()) result(r); } catch (e) { if (here()) trouble("I could not read it", why(e), read); } finally { quiet(); }
}

// 4. The result, then any questions
const TITLE = { MISMATCH: "Stop", CANNOT: "I am not sure", NO: "No mismatch found" }, MENU = "Say repeat, read the whole paper, or another paper. Or ask me a question about it.";
function result(r) {
  S.paper = r; go("result"); const v = r.verdict.split(" ")[0], box = $("verdict"); box.className = "card " + v; box.querySelector("use").setAttribute("href", "#i-" + v); box.querySelector("h1 span").textContent = TITLE[v];
  box.querySelector("p").textContent = tidy(r.why) + (v === "CANNOT" ? " Ask someone you trust to read it to you before you sign." : v === "NO" ? " I cannot tell you whether it is a good idea to sign." : "");
  $("r-told").textContent = tidy(r.told); $("r-says").hidden = !r.paper || (v === "CANNOT" && r.kind !== "other"); $("r-paper").textContent = tidy(r.paper); $("r-empty").hidden = !r.empty.length; $("r-answer").hidden = $("r-whole").hidden = true;
  $("r-empty").querySelector("ul").replaceChildren(...r.empty.map(x => Object.assign(document.createElement("li"), { textContent: x }))); $("whole").textContent = r.text;
  if (v === "MISMATCH") { beep(300, 260); beep(300, 260, 0.35); buzz([300, 120, 300]); } else buzz(120);
  talk((v === "NO" ? "No mismatch found. " : "") + r.say, question, { tail: (v === "CANNOT" ? "Say new photo to try again. " : "") + MENU, tries: 1 });
}
async function question(words) {
  const w = words[0]; if (/\b(new|another|take) (a )?(photo|picture)\b/i.test(w)) return camera();
  if (/\bread\b.*\b(whole|all|everything|paper|it|full)\b|\b(whole|full) paper\b|^\W*read\W*$/i.test(w)) { $("r-whole").hidden = false; $("r-whole").scrollIntoView(); return talk(S.paper.text, question, { tail: MENU, tries: 1 }); }
  const here = next(); state("wait"); $("r-answer").hidden = false; $("q").textContent = `You asked: ${w}`; $("a").textContent = "Looking at the paper…"; $("r-answer").scrollIntoView({ block: "center" }); say("Let me look at the paper."); const quiet = ticking(here); let a;
  try { a = (await wait(await post("/api/ask", { image: S.image.split(",")[1], text: S.paper.text, question: w }), here) || {}).answer; } catch (e) { a = why(e); } finally { quiet(); }
  if (!here()) return; $("a").textContent = tidy(a); talk(a, question, { tail: "Ask me something else, or say another paper.", tries: 1 });
}
async function trouble(title, words, retry) { const here = go("trouble"); S.retry = retry; $("trouble").querySelector("h1").textContent = title; $("trouble").querySelector(".big").textContent = words; state("tell"); await say(words + " Tap anywhere to try again."); if (here()) state("idle"); }

$("mic").focus({ preventScroll: true }); state("idle");
