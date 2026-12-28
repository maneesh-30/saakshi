"""Compares what the person was told with what Patram read. No AI here, so every warning has a reason.

It never says a paper is safe to sign. It gives one of three answers:
MISMATCH, NO MISMATCH (found), or CANNOT TELL (ask someone you trust to read it).
"""
import json, re

# type -> (plain words, words that must appear in a paper of this type)
TYPES = {
 "address_change":    ("a form to change your address", r"change of address|new address|present address|address update|postal address"),
 "loan":              ("a loan that you must pay back", r"\bborrower\b|\bloan agreement\b|\blender\b|\bsum borrowed\b|\bloan amount\b"),
 "guarantee":         ("a promise to pay someone else's loan if they don't", r"\bguarantors?\b|\bsurety\b|\bguaranteed?\b"),
 "sale":              ("a sale of your property", r"\bsale deed\b|\bsellers?\b|\bvendor\b|\bpurchaser\b|\bbuyer\b|\bconveys?\b|\bsale price\b"),
 "gift":              ("giving your property away for free", r"\bgift(ed)?\b|\bdonor\b|\bdonee\b"),
 "power_of_attorney": ("letting someone else act and sign for you", r"\battorney\b"),
 "rent":              ("a rent agreement", r"\btenant\b|\blandlord\b|\blicensee\b|\bmonthly rent\b|\blicence fee\b"),
 "insurance":         ("buying insurance, with money taken from you every year", r"\binsurance\b|\bassurance\b|\bpremium\b|\bpolicy\b"),
 "life_certificate":  ("a certificate that you are alive, for your pension", r"\blife certificate\b|\bpensioner\b|\bis alive\b"),
 "cheque_book":       ("a request for a new cheque book", r"\bcheque book\b"),
}
MONEY = {"loan", "guarantee", "sale", "rent", "insurance"}
SIMPLE = {"address_change", "cheque_book", "life_certificate"}   # forms that should not bind the signer to anything else
# words a hidden promise of each kind would use
PROMISE = {
 "loan":              r"\bloan\b|\bborrow|\brepay|\bpay it back\b|\blent\b",
 "guarantee":         r"\bguarant|\bsurety\b|\bdues\b|\bowed\b",
 "sale":              r"\bsells?\b|\bconvey|\btransfers?\b",
 "gift":              r"\bgift|\btransfers?\b|\bfree of cost\b|\bgives? (up|away)\b",
 "power_of_attorney": r"\battorney\b|\bon behalf\b|\bauthori[sz]es?\b|\bappoints?\b",
 "insurance":         r"\binsurance\b|\bpolicy\b|\bpremium\b|\bassurance\b",
}

# the words printed next to the amount that matters in each kind of paper; a deposit or a fee is not the rent
MONEY_LABEL = {
 "loan":      r"loan amount|amount of (the )?loan|sum borrowed|\bloan of\b",
 "guarantee": r"amount guaranteed|guaranteed amount|liability|\bloan of\b",
 "sale":      r"sale price|\bprice\b|consideration",
 "rent":      r"monthly rent|\brent (is|of)\b|licen[cs]e fee",
 "insurance": r"premium",
}

def rupees(v):
    """'Rs. 3,00,000/-', '3 lakh' or 300000 -> 300000"""
    if isinstance(v, bool) or v is None: return None
    if isinstance(v, (int, float)): return int(v) or None
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s*(lakh|lac|crore|thousand)?", str(v), re.I)
    if not m: return None
    n = float(m.group(1).replace(",", "")) * {"lakh": 1e5, "lac": 1e5, "crore": 1e7, "thousand": 1e3}.get((m.group(2) or "").lower(), 1)
    return int(round(n)) or None

def first_json(text):
    for m in re.finditer(r"\{", text or ""):
        try: o = json.JSONDecoder().raw_decode(text[m.start():])[0]
        except ValueError: continue
        if isinstance(o, dict): return o
    return {}

def inr_words(n):
    s = str(n); head, tail = s[:-3], s[-3:]; parts = []
    while head: parts.insert(0, head[-2:]); head = head[:-2]
    return "Rs. " + ",".join(parts + [tail])

def story(told):
    """What the person was told, as a sentence."""
    return "This is " + TYPES[told["kind"]][0] + (f", for {inr_words(told['amount'])}." if told.get("amount") else ".")

def filled(label, copied):
    """True if the copied text shows a value on the same line as this label, so the space is not blank."""
    for m in re.finditer(re.escape(label) + r"\s*:?[ \t|*]*([^\n]*)", copied, re.I):
        rest = re.sub(r"[_.\-|*\s]+", " ", m.group(1)).strip()
        if rest and ":" not in rest and re.search(r"\d", rest): return True
    return False

def beside_label(kind, copied):
    """The amount printed right after the label for this kind of paper, if every such place gives the same one."""
    t = " ".join(re.sub(r"<[^>]+>|\|", " ", copied).split())
    found = {rupees(m.group("n")) for m in re.finditer(rf"(?:{MONEY_LABEL[kind]})\W{{0,6}}(?:is\W)?(?:Rs\.?|INR|\u20b9)\W{{0,2}}(?P<n>\d[\d,]*)", t, re.I)}
    return found.pop() if len(found) == 1 else None

def written_out(copied):
    """The amount that is also written in words, "Rs. 1,75,000 (Rupees One Lakh ... only)", if there is just one. Indian papers write the amount that matters this way."""
    t = " ".join(re.sub(r"<[^>]+>|\|", " ", copied).split())
    found = {rupees(m.group(1)) for m in re.finditer(r"(\d[\d,]*)\s*(?:/-)?\s*\((?:in words:?)?\s*[^()\d]*?\b(?:lakh|thousand|crore|hundred)\b[^()\d]*\)", t, re.I)}
    return found.pop() if len(found) == 1 else None

def main_amount(kind, copied, first, second):
    """The amount this kind of paper is about, and how we know. first and second are what Patram said, with the label it gave."""
    if written_out(copied): return written_out(copied), "words"
    if beside_label(kind, copied): return beside_label(kind, copied), "label"
    if first and in_text(first, copied): return first, "patram"
    amount, label = second
    return (amount, "patram") if amount and in_text(amount, copied) and (not label or re.search(MONEY_LABEL[kind], label, re.I)) else (None, "")

def needs_money(facts_text):
    """True if this kind of paper has an amount but the first reading did not give one, so we ask again."""
    o = first_json(facts_text); return str(o.get("paper_type", "")).strip().lower() in MONEY and rupees(o.get("money_rupees")) is None

BINDS = r"\b(agrees?|undertakes?|accepts?|appoints?|authori[sz]es?|transfers?|gives?|buys?|sells?|promises?|shall|stands?)\b"
DENIES = r"\b(not|no|never|cannot|nothing|nobody|none|neither)\b"
def denied(sentence):
    """True if the sentence says the form is NOT a promise: the denial comes before any binding word."""
    no, yes = re.search(DENIES, sentence, re.I), re.search(BINDS, sentence, re.I)
    return bool(no) and (not yes or no.start() < yes.start())

def words(s): return re.findall(r"[a-z0-9]+", str(s).lower())

def hidden_promise(told, copied, extra_text):
    """A sentence Patram quoted from a simple form that binds the signer. It counts only if it is really in the copied text."""
    o = first_json(extra_text); kind = str(o.get("paper_type", "")).strip().lower(); sentence = " ".join(str(o.get("sentence") or "").split())
    if told["kind"] not in SIMPLE or kind not in PROMISE or not re.search(PROMISE[kind], sentence, re.I) or denied(sentence): return None
    w = words(sentence); have = set(words(copied))
    return (kind, sentence) if len(w) >= 5 and sum(x in have for x in w) >= 0.85 * len(w) else None

def loose_ends(copied):
    """Sentences in a simple form that sound like a promise and are not clearly saying the opposite."""
    return [s for s in re.split(r"(?<!Rs\.)(?<=[.!?])\s+", " ".join(copied.split())) if any(re.search(p, s, re.I) for p in PROMISE.values()) and re.search(BINDS, s, re.I) and not denied(s)]

def sentences(copied): return [s for s in re.split(r"(?<!Rs\.)(?<=[.!?])\s+|\n+", copied) if s.strip()]

def only_denied(kind, copied):
    """True if the page talks about this kind of promise, but only to say it is NOT one: "This is not a power of attorney"."""
    said = [s for s in sentences(copied) if kind in PROMISE and re.search(PROMISE[kind], s, re.I)]
    return any(denied(s) for s in said) and not any(re.search(BINDS, s, re.I) and not denied(s) for s in said)

ADDS = {"pays": "could make you pay money", "gives": "gives away property", "acts": "lets someone else act for you"}
AMOUNT = r"(?:Rs\.?|INR|\u20b9)\s*\d"
def added(each_text):
    """What the separate look at each sentence found: (all sentences were checked, a sentence that binds the signer, what it does)."""
    try: rows = json.loads(each_text)
    except ValueError: return False, None, None
    for x in rows:
        for q, what in ADDS.items():
            if x.get(q): return True, x["sentence"], what
    return bool(rows), None, None

def check(told, copied, facts_text, empty_text, money_text="", extra_text="", careful_text="", each_text=""):
    """told = {'kind': ..., 'amount': ...}; the rest are Patram's raw answers. careful_text is its yes or no to a careful direct question: a second witness."""
    copied = copied or ""; facts = first_json(facts_text); kind = str(facts.get("paper_type", "")).strip().lower(); amount = rupees(facts.get("money_rupees"))
    doubt = first_json(careful_text).get("matches") is False
    m = first_json(money_text); said = [x for x in (amount, rupees(m.get("money_rupees"))) if x]; sure = ""
    if kind in MONEY: amount, sure = main_amount(kind, copied, amount, (rupees(m.get("money_rupees")), str(m.get("label") or "")))
    e = first_json(empty_text).get("empty"); empty = [str(x).strip(" :") for x in e if str(x).strip()] if isinstance(e, list) else []
    empty = [x for x in empty if not re.search(r"signature|thumb", x, re.I) and not filled(x, copied)]
    money_empty = [x for x in empty if re.search(r"amount|price|premium|\brent\b|fee|sum|liability|consideration", x, re.I)]
    out = dict(kind=kind or None, amount=amount, empty=empty)
    def answer(verdict, why): return dict(out, verdict=verdict, why=why, say=speak(verdict, why, empty, kind))
    if len(copied.split()) < 25: return answer("CANNOT TELL", "I could not read enough of this paper.")
    if added(each_text)[0]: extra_text = ""   # the look at each sentence replaces the whole-page question, which was fooled by honest notes
    extra = hidden_promise(told, copied, extra_text); out["hidden"] = extra[0] if extra else None
    if extra: return answer("MISMATCH", f"You were told this is {TYPES[told['kind']][0]}. But it also says: \"{extra[1].rstrip('.')}.\" That is {TYPES[extra[0]][0]}.")
    ends = loose_ends(copied) if told["kind"] in SIMPLE else []
    looked, sentence, what = added(each_text) if told["kind"] in SIMPLE else (False, None, None)
    if sentence:   # Patram, shown this sentence alone, says it binds the signer
        out["hidden"] = next((k for k, p in PROMISE.items() if re.search(p, sentence, re.I)), None)
        return answer("MISMATCH", f"You were told this is {TYPES[told['kind']][0]}. But it also says: \"{sentence.rstrip('.')}.\" That {what}.")
    money = [s for s in sentences(copied) if re.search(AMOUNT, s, re.I)] if told["kind"] in SIMPLE else []
    if looked and doubt and not money and not ends: doubt = False   # every sentence was checked on its own and none of them binds the signer
    if ends and doubt:   # the rules found the sentence and Patram, asked directly, also says the paper does not match
        out["hidden"] = next(k for k, p in PROMISE.items() if re.search(p, ends[0], re.I))
        return answer("MISMATCH", f"You were told this is {TYPES[told['kind']][0]}. But it also says: \"{re.sub(r'^[0-9]+[.] ', '', ends[0]).rstrip('.')}.\" That is {TYPES[out['hidden']][0]}.")
    own = told["kind"] in SIMPLE and re.search(TYPES[told["kind"]][1], copied, re.I); none = str(first_json(extra_text).get("paper_type", "")).strip().lower() == "none"
    if own and not ends and kind != told["kind"] and only_denied(kind, copied): kind = out["kind"] = told["kind"]   # Patram was misled by a note that says the opposite
    if doubt and own and not ends and none and any(only_denied(k, copied) for k in PROMISE): doubt = False           # the same note explains the doubt
    if kind not in TYPES: return answer("CANNOT TELL", "I could not work out what kind of paper this is.")
    seen = {k: len(re.findall(p, copied, re.I)) for k, (_, p) in TYPES.items()}
    if kind != told["kind"]:   # Patram read another kind of paper: the wording, or Patram asked directly, must back it up
        if not seen[kind] and not doubt: return answer("CANNOT TELL", "My two readings of this paper do not agree on what it is.")
        if max(seen.values()) >= 2 and seen[kind] * 2 < max(seen.values()) and not doubt: return answer("CANNOT TELL", "The wording points to more than one kind of paper.")
        return answer("MISMATCH", f"You were told this is {TYPES[told['kind']][0]}. The paper says it is {TYPES[kind][0]}" + (f", for {inr_words(amount)}." if amount and kind in MONEY else "."))
    if kind in MONEY:
        want = told.get("amount")
        if want and amount is None and want in said and in_text(want, copied) and first_json(careful_text).get("matches") is True: amount = want   # an unusual label, but Patram gave this amount twice and it is printed on the page
        if money_empty: return answer("MISMATCH", f"The space for {money_empty[0].lower()} is empty. Anyone could write a number there after you sign.")
        if want and not in_text(want, copied) and (amount or doubt): return answer("MISMATCH", f"You were told {inr_words(want)}. " + (f"The paper says {inr_words(amount)}." if amount else "I can't find that amount on the paper."))
        if want and doubt and amount and amount != want: return answer("MISMATCH", f"You were told {inr_words(want)}. The paper says {inr_words(amount)}.")
        if want and amount and amount != want: return answer("MISMATCH" if sure in ("words", "label") else "CANNOT TELL", f"You were told {inr_words(want)}. The paper says {inr_words(amount)}.")
        if amount is None and said and any(not in_text(x, copied) for x in said): return answer("CANNOT TELL", "My two readings of the amount do not agree.")
        if amount is None: return answer("CANNOT TELL", "I could not read the amount of money.")
        if not any(in_text(x, copied) for x in said) and first_json(careful_text).get("matches") is not True: return answer("CANNOT TELL", "I could not read the amount of money clearly.")   # only one reading found it, and Patram did not confirm it
    if kind in SIMPLE and loose_ends(copied): return answer("CANNOT TELL", f"One sentence sounds like an extra promise: \"{loose_ends(copied)[0].rstrip('.')}.\"")
    if money and looked: return answer("CANNOT TELL", f"This should be a simple form, but it mentions money: \"{money[0].strip().rstrip('.')}.\"")
    if doubt: return answer("CANNOT TELL", "The words I checked match what you were told, but when I looked at the whole paper again, something did not.")
    return answer("NO MISMATCH", f"The paper says it is {TYPES[kind][0]}" + (f", for {inr_words(amount)}" if kind in MONEY else "") + ". That matches what you were told.")

def in_text(amount, copied): return amount in {rupees(m) for m in re.findall(r"\d[\d,]*(?:\.\d+)?(?:\s*(?:lakh|lac|crore|thousand))?", copied, re.I)}

def speak(verdict, why, empty, kind):
    s = {"MISMATCH": "Stop. ", "CANNOT TELL": "I am not sure. "}.get(verdict, "") + why
    if empty and "is empty" not in why: s += " These spaces are empty: " + ", ".join(empty) + ". Ask for them to be filled in before you sign."
    if verdict == "CANNOT TELL": s += " Ask someone you trust to read it to you before you sign."
    if verdict == "NO MISMATCH": s += " I cannot tell you whether it is a good idea to sign."
    return s
