// Speaking, listening, beeps and buzzes. Uses what Chrome already has, so there is nothing to download.
const $ = id => document.getElementById(id); let ear = null, sound = null, kept = [], skip = () => {}, speech = 0, saying = 0;
const SYNTH = window.speechSynthesis, EAR = window.SpeechRecognition || window.webkitSpeechRecognition;

function amountInWords(n) {   // 350000 -> "3 lakh 50 thousand", so the phone's voice does not read out digits
  const out = []; for (const [size, name] of [[1e7, "crore"], [1e5, "lakh"], [1e3, "thousand"]]) { const c = Math.floor(n / size); if (c) { out.push(`${c} ${name}`); n -= c * size; } }
  if (n || !out.length) out.push(n); return out.join(" ");
}
const spoken = text => String(text).replace(/(?:Rs\.?|₹)\s*(\d[\d,]*)(?:\.\d+)?(?:\/-)?/g, (_, n) => amountInWords(+n.replace(/,/g, "")) + " rupees").replace(/_{2,}/g, " blank ");

let nice = false, stopped = () => {}; const player = new Audio();   // nice: the website has a Gnani voice. If it fails, the phone's own voice speaks
fetch("/api/start").then(r => r.json()).then(r => nice = !!r.voice).catch(() => {});
async function fetchVoice(text) { const c = new AbortController(), t = setTimeout(() => c.abort(), 7000); try { const r = await fetch("/api/voice", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }), signal: c.signal }); return r.ok ? URL.createObjectURL(await r.blob()) : null; } catch (e) { return null; } finally { clearTimeout(t); } }
const play = url => new Promise(end => { stopped = () => { player.pause(); end(false); }; player.onended = () => end(true); player.onerror = () => end(false); player.src = url; player.play().catch(() => end(false)); });

function hush() { speech++; stopped(); if (SYNTH) SYNTH.cancel(); if (ear) { ear.abort(); ear = null; } }
function say(text, cut = true) {   // finishes when the speaking ends. Says one sentence at a time, because Chrome cuts off long ones.
  return new Promise(end => {
    let over = false; saying++; const done = () => { if (over) return; over = true; saying--; clearTimeout(late); end(); }, late = setTimeout(done, (nice ? 16000 : 4000) + spoken(text).length * 130);   // some phones forget to say they finished
    skip = () => { stopped(); if (SYNTH) SYNTH.cancel(); done(); };
    if (cut) { stopped(); if (SYNTH) SYNTH.cancel(); kept = []; }
    const parts = spoken(text).split(/(?<=[.!?])\s+|\n+/).filter(s => /\w/.test(s)); if (!parts.length) return done();
    const phone = parts => { if (over) return; if (!SYNTH) return done(); parts.forEach((p, i) => { const u = new SpeechSynthesisUtterance(p); u.lang = "en-IN"; kept.push(u); if (i === parts.length - 1) u.onend = u.onerror = done; SYNTH.speak(u); }); };
    const mine = ++speech; if (!nice) return phone(parts);
    const runs = []; for (const p of parts) { if (p.length > 390) return phone(parts); runs.push([p.trim()]); }   // one sentence at a time, so the lines it always says are ready at once
    (async () => {
      let next = fetchVoice(runs[0].join(" "));
      for (let i = 0; i < runs.length; i++) {
        const url = await next; if (over || mine !== speech) return done(); if (i + 1 < runs.length) next = fetchVoice(runs[i + 1].join(" "));
        const ok = url && await play(url); if (url) URL.revokeObjectURL(url); if (over || mine !== speech) return done(); if (!ok) return phone(runs.slice(i).flat());
      }
      done();
    })();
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
