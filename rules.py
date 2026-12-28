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

def needs_money(facts_text):
    """True if this kind of paper has an amount but the first reading did not give one, so we ask again."""
    o = first_json(facts_text); return str(o.get("paper_type", "")).strip().lower() in MONEY and rupees(o.get("money_rupees")) is None

def check(told, copied, facts_text, empty_text, money_text=""):
    """told = {'kind': ..., 'amount': ...}; the rest are Patram's raw answers."""
    copied = copied or ""; facts = first_json(facts_text); kind = str(facts.get("paper_type", "")).strip().lower(); amount = rupees(facts.get("money_rupees"))
    if amount is None and kind in MONEY: amount = rupees(first_json(money_text).get("money_rupees"))
    e = first_json(empty_text).get("empty"); empty = [str(x).strip(" :") for x in e if str(x).strip()] if isinstance(e, list) else []
    empty = [x for x in empty if not re.search(r"signature|thumb", x, re.I) and not filled(x, copied)]
    money_empty = [x for x in empty if re.search(r"amount|price|premium|\brent\b|fee|sum|liability|consideration", x, re.I)]
    out = dict(kind=kind or None, amount=amount, empty=empty)
    def answer(verdict, why): return dict(out, verdict=verdict, why=why, say=speak(verdict, why, empty, kind))
    if len(copied.split()) < 25: return answer("CANNOT TELL", "I could not read enough of this paper.")
    if kind not in TYPES: return answer("CANNOT TELL", "I could not work out what kind of paper this is.")
    seen = {k: len(re.findall(p, copied, re.I)) for k, (_, p) in TYPES.items()}
    if not seen[kind]: return answer("CANNOT TELL", "My two readings of this paper do not agree on what it is.")
    if max(seen.values()) >= 2 and seen[kind] * 2 < max(seen.values()): return answer("CANNOT TELL", "The wording points to more than one kind of paper.")
    if kind != told["kind"]: return answer("MISMATCH", f"You were told this is {TYPES[told['kind']][0]}. The paper says it is {TYPES[kind][0]}" + (f", for {inr_words(amount)}." if amount and in_text(amount, copied) and kind in MONEY else "."))
    if kind in MONEY:
        want = told.get("amount")
        if money_empty: return answer("MISMATCH", f"The space for {money_empty[0].lower()} is empty. Anyone could write a number there after you sign.")
        if amount is None: return answer("CANNOT TELL", "I could not read the amount of money.")
        if not in_text(amount, copied): return answer("CANNOT TELL", "My two readings of the amount do not agree.")
        if want and amount != want: return answer("MISMATCH", f"You were told {inr_words(want)}. The paper says {inr_words(amount)}.")
    return answer("NO MISMATCH", f"The paper says it is {TYPES[kind][0]}" + (f", for {inr_words(amount)}" if kind in MONEY else "") + ". That matches what you were told.")

def in_text(amount, copied): return amount in {rupees(m) for m in re.findall(r"\d[\d,]*(?:\.\d+)?(?:\s*(?:lakh|lac|crore|thousand))?", copied, re.I)}

def speak(verdict, why, empty, kind):
    s = {"MISMATCH": "Stop. ", "CANNOT TELL": "I am not sure. "}.get(verdict, "") + why
    if empty and "is empty" not in why: s += " These spaces are empty: " + ", ".join(empty) + ". Ask for them to be filled in before you sign."
    if verdict == "CANNOT TELL": s += " Ask someone you trust to read it to you before you sign."
    if verdict == "NO MISMATCH": s += " I cannot tell you whether it is a good idea to sign."
    return s
