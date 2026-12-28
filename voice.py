"""An optional, nicer voice from Gnani (https://docs.gnani.ai). Without a key the phone's own voice is used.

Everything spoken with it, including words read from the paper, is sent to Gnani. Sounds are kept in memory only.
python voice.py     asks for your Gnani key, hides it while you paste, and saves it in keys.json, which never goes to GitHub
"""
import collections, json, os, pathlib, threading, time, urllib.request
FILE = pathlib.Path(__file__).parent / "keys.json"; URL = "https://api.vachana.ai/api/v1/tts/inference"; VOICE = os.environ.get("GNANI_VOICE", "Sunaina")
LONGEST = 400; MOST = 40_000   # letters in one request, and letters paid for since the website started, so a stranger with the link can't run up a bill
kept = collections.OrderedDict(); lock = threading.Lock(); used = 0; last = 0.0
def key():
    try: return os.environ.get("GNANI_API_KEY") or json.loads(FILE.read_text()).get("gnani")
    except (OSError, ValueError): return None
def fetch(text):
    body = dict(text=text, voice=VOICE, model="timbre-v3.0", language="en-IN", audio_config=dict(container="mp3", sample_rate=24000, bitrate="64k"))
    r = urllib.request.Request(URL, json.dumps(body).encode(), {"X-API-Key-ID": key(), "Content-Type": "application/json", "User-Agent": "saakshi"})
    with urllib.request.urlopen(r, timeout=8) as a: return a.read()
def speak(text):
    """The sound of one short text, or None if the phone should speak it itself."""
    global used, last
    text = " ".join(str(text).split())
    if not text or len(text) > LONGEST or not key(): return None
    if text in kept: return kept[text]
    if not lock.acquire(timeout=5): return None   # Gnani takes one request at a time, one a second
    try:
        if text in kept: return kept[text]
        if used + len(text) > MOST: return None
        time.sleep(max(0, last + 1.05 - time.time())); used += len(text)
        try: sound = fetch(text)
        except Exception as e: print("Gnani voice failed, the phone will speak:", getattr(e, "code", type(e).__name__), flush=True); return None
        finally: last = time.time()
        if len(sound) < 200: return None
        kept[text] = sound
        while len(kept) > 200: kept.popitem(last=False)
        return sound
    finally: lock.release()
if __name__ == "__main__":
    import getpass
    k = getpass.getpass("Paste your Gnani key and press Enter (it stays hidden): ").strip(); d = json.loads(FILE.read_text()) if FILE.exists() else {}
    if k: d["gnani"] = k; FILE.write_text(json.dumps(d)); s = speak("I am Saakshi, your witness before you sign."); print("Saved. The voice works." if s else "Saved, but Gnani did not answer with a voice. Check the key.")
