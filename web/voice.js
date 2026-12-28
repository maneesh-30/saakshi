// Speaking, listening, beeps and buzzes. Uses what Chrome already has, so there is nothing to download.
const $ = id => document.getElementById(id); let ear = null, sound = null, kept = [], skip = () => {};
const SYNTH = window.speechSynthesis, EAR = window.SpeechRecognition || window.webkitSpeechRecognition;

function amountInWords(n) {   // 350000 -> "3 lakh 50 thousand", so the phone's voice does not read out digits
  const out = []; for (const [size, name] of [[1e7, "crore"], [1e5, "lakh"], [1e3, "thousand"]]) { const c = Math.floor(n / size); if (c) { out.push(`${c} ${name}`); n -= c * size; } }
  if (n || !out.length) out.push(n); return out.join(" ");
}
const spoken = text => String(text).replace(/(?:Rs\.?|₹)\s*(\d[\d,]*)(?:\.\d+)?(?:\/-)?/g, (_, n) => amountInWords(+n.replace(/,/g, "")) + " rupees").replace(/_{2,}/g, " blank ");

function hush() { if (SYNTH) SYNTH.cancel(); if (ear) { ear.abort(); ear = null; } }
function say(text, cut = true) {   // finishes when the speaking ends. Says one sentence at a time, because Chrome cuts off long ones.
  return new Promise(end => {
    let over = false; const done = () => { if (over) return; over = true; clearTimeout(late); end(); }, late = setTimeout(done, 4000 + spoken(text).length * 130);   // some phones forget to say they finished
    skip = () => { if (SYNTH) SYNTH.cancel(); done(); };
    if (!SYNTH) return done(); if (cut) { SYNTH.cancel(); kept = []; }
    const parts = spoken(text).split(/(?<=[.!?])\s+|\n+/).filter(s => /\w/.test(s)); if (!parts.length) return done();
    parts.forEach((p, i) => { const u = new SpeechSynthesisUtterance(p); u.lang = "en-IN"; kept.push(u); if (i === parts.length - 1) u.onend = u.onerror = done; SYNTH.speak(u); });
  });
}
function listen() {   // hears one sentence. Gives { words: [best guess, next guess, ...] } or { error }
  return new Promise(done => {
    if (!EAR) return done({ error: "none" }); if (ear) ear.abort();
    const me = ear = new EAR(); let out = { error: "no-speech" }; me.lang = "en-IN"; me.maxAlternatives = 5;
    me.onresult = e => out = { words: [...e.results[0]].map(a => a.transcript.trim()).filter(Boolean) }; me.onerror = e => { if (!out.words) out = { error: e.error }; };
    const stop = setTimeout(() => me.stop(), 12000); me.onend = () => { clearTimeout(stop); if (ear === me) ear = null; done(out); };
    try { me.start(); } catch (e) { clearTimeout(stop); done({ error: "busy" }); }
  });
}
function wakeSound() { if (!sound && window.AudioContext) sound = new AudioContext(); if (sound) sound.resume(); }
function beep(hz, ms, after = 0) {
  if (!sound) return; const o = sound.createOscillator(), g = sound.createGain(), t = sound.currentTime + after;
  o.frequency.value = hz; g.gain.setValueAtTime(0.25, t); g.gain.exponentialRampToValueAtTime(0.001, t + ms / 1000); o.connect(g).connect(sound.destination); o.start(t); o.stop(t + ms / 1000);
}
const buzz = p => navigator.vibrate && navigator.vibrate(p);
