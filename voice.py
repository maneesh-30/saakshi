"""An optional, nicer voice from Gnani (https://docs.gnani.ai). Without a key the phone's own voice is used.

Everything spoken with it, including words read from the paper, is sent to Gnani. Sounds with words from a paper are kept in memory only.
python voice.py     asks for your Gnani key, hides it while you paste, and saves it in keys.json, which never goes to GitHub
"""
import collections, hashlib, http.client, json, os, pathlib, re, socket, ssl, threading, time
FILE = pathlib.Path(__file__).parent / "keys.json"; HOST, PATH = "api.vachana.ai", "/api/v1/tts/inference"; LINES = FILE.parent / "voice_lines"; VOICE = os.environ.get("GNANI_VOICE", "Sunaina")
LONGEST = 400; MOST = 40_000   # letters in one request, and letters paid for since the website started, so a stranger with the link can't run up a bill
kept = collections.OrderedDict(); lock = threading.Lock(); used = 0; last = 0.0
def key():
    try: return os.environ.get("GNANI_API_KEY") or json.loads(FILE.read_text()).get("gnani")
    except (OSError, ValueError): return None
line = None
def connect():
    """One line to Gnani, kept open, because opening a new one can take seconds."""
    ip = socket.getaddrinfo(HOST, 443, socket.AF_INET, socket.SOCK_STREAM)[0][4]; c = http.client.HTTPSConnection(HOST, timeout=8)
    c.sock = ssl.create_default_context().wrap_socket(socket.create_connection(ip, 8), server_hostname=HOST); return c
def fetch(text):
    global line
    body = json.dumps(dict(text=text, voice=VOICE, model="timbre-v3.0", language="en-IN", audio_config=dict(container="mp3", sample_rate=24000, bitrate="64k")))
    for again in (True, False):
        fresh = line is None
        try:
            line = line or connect(); line.request("POST", PATH, body, {"X-API-Key-ID": key(), "Content-Type": "application/json", "User-Agent": "saakshi"}); r = line.getresponse(); sound = r.read()
            if r.status != 200: raise ValueError(f"status {r.status}")
            return sound
        except (OSError, http.client.HTTPException):
            line = None
            if fresh or not again: raise
def stored(text): return LINES / (hashlib.sha256(f"{VOICE} {text}".encode()).hexdigest()[:20] + ".mp3")
def fixed():
    """The sentences Saakshi always says, taken from the app itself. They hold no words from any paper, so their sound is kept on this computer and plays at once."""
    from rules import TYPES
    said = [a or b for f in ("app.js", "camera.js") for a, b in re.findall(r'"((?:[^"\\]|\\.)*)"|`([^`$]*)`', (FILE.parent / "web" / f).read_text(encoding="utf-8"))]
    said += ["That matches what you were told. I cannot tell you whether it is a good idea to sign. I am not sure. Ask someone you trust to read it to you before you sign. That could make you pay money. That gives away property. That lets someone else act for you. Is that right?", "Stop."]
    said += [f"{a} {what}." for what, _ in TYPES.values() for a in ("You were told this is", "The paper says it is", "They told you: This is")]
    out = [s.strip() for x in said for s in re.split(r"(?<=[.!?])\s+", x)]; return list(dict.fromkeys(s for s in out if re.match(r"[A-Z][^<>{}=;]*[.!?]$", s) and (" " in s or s == "Stop.")))
def warm():
    if key(): LINES.mkdir(exist_ok=True); [speak(s, keep=True) for s in fixed() if not stored(s).exists()]
def speak(text, keep=False):
    """The sound of one short text, or None if the phone should speak it itself."""
    global used, last
    text = " ".join(str(text).split())
    if not text or len(text) > LONGEST or not key(): return None
    if stored(text).exists(): return stored(text).read_bytes()
    if text in kept: return kept[text]
    if not lock.acquire(timeout=5): return None   # Gnani takes one request at a time, one a second
    try:
        if text in kept: return kept[text]
        if used + len(text) > MOST: return None
        time.sleep(max(0, last + 1.05 - time.time())); used += len(text)
        try: sound = fetch(text)
        except Exception as e: print("Gnani voice failed, the phone will speak:", e if isinstance(e, ValueError) else type(e).__name__, flush=True); return None
        finally: last = time.time()
        if len(sound) < 200: return None
        if keep: stored(text).write_bytes(sound); return sound
        kept[text] = sound
        while len(kept) > 200: kept.popitem(last=False)
        return sound
    finally: lock.release()
if __name__ == "__main__":
    import getpass
    k = getpass.getpass("Paste your Gnani key and press Enter (it stays hidden): ").strip(); d = json.loads(FILE.read_text()) if FILE.exists() else {}
    if k: d["gnani"] = k; FILE.write_text(json.dumps(d)); s = speak("I am Saakshi, your witness before you sign."); print("Saved. The voice works." if s else "Saved, but Gnani did not answer with a voice. Check the key.")
