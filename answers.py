"""Checks Patram's answer to a spoken question before it is said aloud. No AI here."""
import re
NOT_FOUND = "I could not find a clear answer to that on the paper."
NO_ADVICE = "I can't tell you whether to sign. I only check if the paper matches what you were told. Ask someone you trust before you sign."
ADVICE = r"\bshould (i|we)\b|\bcan i sign\b|\b(is|are) (it|this|that|they) (\w+ )?(safe|okay|ok|fine|good|legal|genuine|real|fake|fraud|a scam)\b|\bsafe to\b|\btrust\b|\bdo (i|we) sign\b"
SMALL = set("this that these those with from have will must your you they their what which when where there says said paper page does about into than then been being would could also only each every yes".split())

def wants_advice(question): return bool(re.search(ADVICE, question, re.I))
def numbers(t): return {n.replace(",", "").lstrip("0") for n in re.findall(r"\d[\d,]*", t)}

def checked(answer, copied, question=""):
    """The answer, only if its numbers and most of its words are really in the text Patram copied from the same photo."""
    a = " ".join(re.sub(r"<[^>]+>", " ", answer or "").split()); low = copied.lower()
    if not a or re.search(r"(does not|doesn't|not) (say|mention|state|specif)", a, re.I): return NOT_FOUND
    if numbers(a) - numbers(copied): return NOT_FOUND
    new = [w for w in re.findall(r"[a-z]{4,}", a.lower()) if w not in SMALL and w not in question.lower()]
    if new and sum(w in low or w.rstrip("s") in low for w in new) < 0.6 * len(new): return NOT_FOUND
    if not new and not numbers(a): return NOT_FOUND   # a bare yes or no cannot be checked, so it is not repeated
    return a if a[-1] in ".!?" else a + "."
