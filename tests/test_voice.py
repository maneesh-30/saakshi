"""The optional Gnani voice, with a pretend Gnani:  python tests/test_voice.py"""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parents[1])); os.environ["GNANI_API_KEY"] = "test"
import tempfile, voice
voice.LINES = pathlib.Path(tempfile.mkdtemp())
asked = []; voice.fetch = lambda t: asked.append(t) or b"x" * 500
assert voice.speak("Hold  still.") == voice.speak("Hold still.") and asked == ["Hold still."]             # the same words are paid for once
t = time.time(); voice.speak("Got it."); assert time.time() - t > 0.9                                      # one request a second
assert voice.speak("a" * 401) is None and voice.speak("") is None
def broken(t): raise OSError("no internet")
voice.fetch = broken; assert voice.speak("Tap anywhere.") is None and "Tap anywhere." not in voice.kept   # the phone speaks, and it is tried again next time
voice.used = voice.MOST; voice.fetch = lambda t: b"x" * 500; assert voice.speak("Too many letters.") is None
os.environ.pop("GNANI_API_KEY"); voice.FILE = pathlib.Path("no such file"); assert voice.speak("Hold still.") is None
print("voice tests passed")
