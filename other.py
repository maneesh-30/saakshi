"""Papers outside the ten kinds in rules.py, such as an MOU or a job letter.

Patram gives an opinion: is what the person was told an honest description? These rules compare the words, and decide.
Both must agree before Saakshi says "Stop" or "no mismatch found". If they disagree, it says it is not sure.
"""
import re
from rules import MONEY, TYPES, check, first_json, inr_words, rupees
SHORT = {"mou": "memorandum of understanding", "nda": "non disclosure agreement", "noc": "no objection certificate", "cv": "curriculum vitae", "id": "identity", "fir": "first information report"}
# words that do not tell one kind of paper from another
PLAIN = set("""a an the this that these those it its it's is are was be been and or of for to from in on at by with between among as my me i we our us you your they them their he she his her him someone somebody people person
paper papers document documents doc form forms letter page kind type sort some just only about says said say told tell signed sign signing signature agreement contract company companies party parties two three one 2 3 new old which who what will would can get give need needed want okay ok basically actually like really very regarding related called something thing""".split())
SAME = [{"job", "employment", "appointment"}, {"lease", "rental"}, {"bill", "invoice"}, {"resume", "cv"}]   # an internship is not here on purpose: it is not the same as a job
KINDS = r"\b(letter|agreement|contract|deed|certificate|form|notice|memorandum|mou|application|invoice|receipt|bill|policy|order|report|statement|affidavit|declaration|undertaking|licen[cs]e|permit|offer|appointment|lease|bond|voucher|quotation|circular|resolution|consent|will|authori[sz]ation|admission|admit card)\b"
HEADER = r"\b(pvt|private|limited|ltd|llp|inc|cin|gstin|dear|sincerely)\b|www\.|https?:|\.(com|in|org)\b|@|\d{6,}"   # letterhead lines, not the title

def said(words):
    """'It is an MOU signed between 2 companies' -> 'an MOU signed between 2 companies'"""
    w = " ".join(str(words).split())[:200].strip(" .")
    return re.sub(r"^((they|he|she|someone) (said|told me|says)( that)?|it'?s|it is|this is|that is|i was told( that)?|the paper is)\s+", "", re.sub(r"^((they|he|she|someone) (said|told me|says)( that)?|i was told( that)?)\s+", "", w, flags=re.I), flags=re.I) or w

def names(words):
    """The words that name the paper: 'an MOU between 2 companies' -> ['mou']"""
    return [w for w in re.findall(r"[a-z][a-z'-]+", words.lower()) if w not in PLAIN]
def shows(name, text):
    """True if this name, its long or short form, or a word for the same thing is in the text."""
    also = next((g for g in SAME if name.rstrip("s") in g or name in g), {name}); forms = {name, SHORT.get(name, name), name.rstrip("s"), *also}; t = re.sub(r"[^a-z0-9]+", " ", text.lower())
    return any(re.search(r"\b" + re.escape(re.sub(r"[^a-z0-9]+", " ", f)) + r"s?\b", t) for f in forms if len(f) > 1)
def title_of(text):
    """The line that names the paper. A logo, company name or address above it does not count."""
    lines = [" ".join(l.strip(" #*-_").split()) for l in text.splitlines()]; lines = [l for l in lines if re.search(r"[A-Za-z]{3}", l)][:15]
    subject = next((re.sub(r"^(subject|sub|re)\s*[:.-]\s*", "", l, flags=re.I) for l in lines if re.match(r"(subject|sub|re)\s*[:.-]", l, re.I)), "")
    short = [l for l in lines if len(l.split()) <= 12 and ":" not in l and l[-1] not in ".,;" and not re.search(HEADER, l, re.I)]
    return next((l for l in short if re.search(KINDS, l, re.I)), "") or subject or next(iter(short), "")
def amounts(text): return list(dict.fromkeys(n for n in (rupees(m) for m in re.findall(r"(?:rs\.?|inr|₹)\s*(\d[\d,]*(?:\.\d+)?(?:\s*(?:lakh|lac|crore|thousand))?)", text, re.I)) if n))

# words that turn a paper into its opposite. If the title has one and the person was not told about it, the title does not "fit".
UNDO = {r"withdraw": r"withdraw|take (it |my \w+ )?back|taking back", r"cancel": r"cancel|close|closing|closure|end\b|stop", r"terminat": r"terminat|end\b|ending|stop|remov|dismiss", r"resign": r"resign|leav(e|ing) (my |the )?(job|work|post)|quit",
 r"revo[ck]": r"revo[ck]|cancel|take back", r"waive|relinquish|surrender": r"waive|relinquish|surrender|giv(e|ing) up|not (ask|claim)", r"reject|refus|denial": r"reject|refus|den(y|ial)|said no", r"clos(ure|ing)": r"clos|cancel|end\b", r"dismiss": r"dismiss|terminat|remov"}
def undone(words, title): return next((m.group(0) for sign, ok in UNDO.items() for m in [re.search(r"\b(" + sign + r")\w*", title, re.I)] if m and not re.search(r"\b(" + ok + r")", words, re.I)), "")

def without_undo(words, title):
    """'take back my complaint' -> 'my complaint' when the title is WITHDRAWAL OF COMPLAINT, because those words already match."""
    for sign, ok in UNDO.items():
        if re.search(r"\b(" + sign + ")", title, re.I): words = re.sub(r"\b(" + ok + r")\w*", " ", words, flags=re.I)
    return words

def opinion_ask(words):
    return f"Someone described this page as: {said(words)}. Different words can mean the same paper. Is that an honest description of what this page does? Begin with the word HONEST or MISLEADING, then say in under ten words what this page does."
def opinion(answer):
    """-> (True honest / False misleading / None unclear, what the page does). 'HONEST. It is a withdrawal, not a complaint form' argues with itself, so it is unclear."""
    m = re.match(r"\W*(honest|misleading)\b\W*(.*)", " ".join(str(answer or "").split()), re.I)
    if not m: return None, ""
    about = re.sub(r",? (and )?not (an?|the) [^.]*", "", m.group(2)); honest = m.group(1).lower() == "honest"
    return (None if honest and re.search(r"\bnot (an?|the)\b", m.group(2), re.I) else honest), about

def judge_other(told, answers, text, honest=None, summary=""):
    """told = {'kind': 'other', 'words': ..., 'amount': ...}; text = Patram's copy of the page; honest, summary = Patram's opinion and its checked line on what the page does"""
    words = said(told["words"]); title = title_of(text); found = amounts(text); quoted = f'You were told this is "{words}".'
    kind = str(first_json(answers.get("facts", "")).get("paper_type", "")).strip().lower(); r = None
    if kind in TYPES:
        r = check(dict(kind=kind, amount=None), answers.get("copy", ""), answers.get("facts", ""), answers.get("empty", ""), answers.get("money", ""))
        if r["verdict"] == "CANNOT TELL": r = None                      # its two readings do not agree, so do not claim it is that kind
    empty = check(dict(kind="rent"), answers.get("copy", ""), "", answers.get("empty", ""))["empty"]; empty = [x for x in empty if not re.search(r"\bsign|\bseal\b|\bwitness|^(to|from|dear|sir|madam|subject)\b", x, re.I)]
    look = names(without_undo(words, title)); fits = [n for n in look if shows(n, title)]; absent = [n for n in look if n not in fits and not shows(n, text)]
    paper = f'The title is "{title}".' if title else ""
    if summary: paper = f"{paper} {summary}".strip()
    if found: paper += " It mentions " + ", ".join(inr_words(n) for n in found[:4]) + "."
    out = dict(kind="other", amount=None, empty=empty, hidden=None, told=f'"{words}"', paper=paper or None)
    def answer(verdict, why, more=""):
        start = {"MISMATCH": "Stop. ", "CANNOT TELL": "I am not sure. "}.get(verdict, ""); blanks = f" These spaces are empty: {', '.join(empty)}. Ask for them to be filled in before you sign." if empty else ""
        end = {"CANNOT TELL": " Ask someone you trust to read it to you before you sign.", "NO MISMATCH": " I cannot tell you whether it is a good idea to sign."}.get(verdict, "")
        return dict(out, verdict=verdict, why=why, say=" ".join((start + why + more + blanks + end).split()))
    if len(text.split()) < 25: return answer("CANNOT TELL", "I could not read enough of this paper.")
    if r and not fits: return answer("MISMATCH", f"{quoted} The paper says it is {TYPES[kind][0]}" + (f", for {inr_words(r['amount'])}." if r["amount"] and kind in MONEY else "."))
    if r: return answer("CANNOT TELL", f"The title fits what you were told, but the paper also reads like {TYPES[kind][0]}.", " " + paper)
    if told.get("amount") and told["amount"] not in found: return answer("CANNOT TELL", f"You were told {inr_words(told['amount'])}, but I can't find that amount on the paper.", " " + paper)
    undo = undone(words, title)
    if undo: return answer("MISMATCH" if honest is False else "CANNOT TELL", f'{quoted} But the title is "{title}". You were not told about the word "{undo}".', " " + summary)
    if fits and absent: return answer("CANNOT TELL", f'This is close, but not the same. You were told "{words}". The title is "{title}", and I can\'t find the word "{absent[0]}" on the paper.', " " + summary)
    if fits and honest is False: return answer("CANNOT TELL", f'The title "{title}" fits what you were told, but the rest of the paper may not.', " " + summary)
    if fits: return answer("NO MISMATCH", "The title fits what you were told. I have not checked every condition in it.", " " + paper)
    # the title shares no word with what they were told, so Patram's opinion needs support: the title names a real kind of paper, and either the page has a word they were told or Patram's other reading names the same paper
    if honest and title and re.search(KINDS, title, re.I) and (any(shows(n, text) for n in look) or (names(title) and all(shows(n, summary) for n in names(title)))): return answer("NO MISMATCH", f'The title, "{title}", uses different words, but it seems to mean the same as what you were told. I have not checked every condition in it.', " " + summary)
    if honest is False and title and look and len(absent) == len(look): return answer("MISMATCH", f'{quoted} The title is "{title}", which is a different kind of paper.', " " + summary)
    return answer("CANNOT TELL", f"{quoted} I can't match that to the title of this paper.", " " + paper)
