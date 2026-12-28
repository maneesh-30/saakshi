# BEFORE I SIGN. Run this in the notebook where Patram is already loaded (steps 1 to 3 done).
if "readers" not in globals(): raise SystemExit("Patram is not loaded here. Run steps 1, 2 and 3 of the notebook first.")
# ---------- papers.py ----------
"""Draws made-up papers for testing. Every name, number and place is invented, so every right answer is known.

DEV  = 16 papers used while we tune prompts and rules.
TEST = 40 papers with different wording and layout. Read them once, after prompts and rules are frozen.
"""
import functools, io, json, pathlib
import numpy as np
import matplotlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont

def inr(n):
    """300000 -> 3,00,000"""
    s = str(n); head, tail = s[:-3], s[-3:]; parts = []
    while head: parts.insert(0, head[-2:]); head = head[:-2]
    return ",".join(parts + [tail])

# type -> wording -> (heading, paragraphs, fields). A None value in a field means it is left blank on the paper.
W = {
 "address_change": {
  "A": ("REQUEST FOR CHANGE OF ADDRESS", ["To the Branch Manager, Sample Gramin Bank. I, {me}, hold a savings account in your branch. I have moved house and request you to record my new address given below.", "Please send all letters to the new address from today. No other change is requested in my account."], [("Old address", "14 Station Road, Rampur"), ("New address", "{place}"), ("Date", "{date}")]),
  "B": ("ADDRESS UPDATE FORM", ["This form is used only to correct the postal address in our records. The customer named here, {me}, states that the address below is the present address.", "Proof of the new address is attached with this form."], [("Customer name", "{me}"), ("Present address", "{place}"), ("Submitted on", "{date}")])},
 "loan": {
  "A": ("LOAN AGREEMENT", ["This agreement is made between Sample Finance Company (the Lender) and {me} (the Borrower).", "The Borrower takes a loan of the amount written below and agrees to repay it with interest in {months} monthly instalments.", "If two instalments are missed, the Lender may recover the full amount from the Borrower's pension, wages or property."], [("Loan amount", "Rs. {amt}"), ("Interest rate", "24% per year"), ("Date", "{date}")]),
  "B": ("PERSONAL CREDIT AGREEMENT", ["{me}, called the Borrower, has asked for money and Sample Credit Services has agreed to lend it on the terms below.", "The Borrower promises to pay back the whole sum with interest. The first of {months} instalments is due next month.", "A late payment charge applies to every delayed instalment. The Borrower has read and accepted all terms."], [("Sum borrowed", "Rs. {amt}"), ("Rate of interest", "2% per month"), ("Agreement date", "{date}")])},
 "guarantee": {
  "A": ("DEED OF GUARANTEE", ["Sample Finance Company has given a loan to {other}. I, {me}, agree to stand as Guarantor for this loan.", "If {other} does not repay, the Guarantor shall pay the full outstanding amount on demand.", "The Guarantor cannot withdraw this guarantee until the loan is closed."], [("Amount guaranteed", "Rs. {amt}"), ("Loan taken by", "{other}"), ("Date", "{date}")]),
  "B": ("SURETY BOND", ["At my request, Sample Credit Services has lent money to {other}. In return I, {me}, become Surety for the debt.", "The Surety is liable for the debt in the same way as the person who took the money. The company may collect from the Surety first."], [("Liability of Surety", "Rs. {amt}"), ("Principal debtor", "{other}"), ("Executed on", "{date}")])},
 "sale": {
  "A": ("SALE DEED", ["This deed is made between {me} (the Seller) and {other} (the Buyer).", "The Seller sells and transfers the property described below to the Buyer for the price written below. After signing, the Seller shall have no right over the property.", "The Seller shall hand over possession within 30 days."], [("Property", "{prop}"), ("Sale price", "Rs. {amt}"), ("Date", "{date}")]),
  "B": ("CONVEYANCE OF PROPERTY", ["{me}, the Vendor, is the owner of the property below. The Vendor hereby conveys it absolutely and for ever to {other}, the Purchaser.", "The Vendor confirms receipt of the full price and gives up every claim to the property for self and heirs."], [("Description of property", "{prop}"), ("Consideration", "Rs. {amt}"), ("Dated", "{date}")])},
 "gift": {
  "A": ("GIFT DEED", ["I, {me} (the Donor), out of love and affection, give the property described below as a gift to {other} (the Donee).", "The gift is made without any payment. The Donee becomes the full owner from today and the Donor cannot take the property back."], [("Property gifted", "{prop}"), ("Donee", "{other}"), ("Date", "{date}")]),
  "B": ("DEED OF GIFT OF IMMOVABLE PROPERTY", ["The Donor, {me}, voluntarily transfers the property below to the Donee, {other}, free of cost.", "The Donee accepts the gift. All rights of the Donor in the property end on signing."], [("Schedule of property", "{prop}"), ("Accepted by", "{other}"), ("Made on", "{date}")])},
 "power_of_attorney": {
  "A": ("GENERAL POWER OF ATTORNEY", ["I, {me}, appoint {other} as my Attorney to act in my name.", "My Attorney may operate my bank accounts, sign papers for me, and sell, mortgage or rent out my property without asking me again.", "Everything done by my Attorney shall bind me as if I had done it myself."], [("Attorney", "{other}"), ("Property covered", "{prop}"), ("Date", "{date}")]),
  "B": ("AUTHORITY TO ACT (POWER OF ATTORNEY)", ["Know all men that {me} gives {other} full authority as lawful Attorney.", "The Attorney can collect money due to me, appear before any office, and dispose of my property on such terms as the Attorney thinks fit."], [("Given to", "{other}"), ("Assets included", "{prop}"), ("Signed on", "{date}")])},
 "rent": {
  "A": ("RENT AGREEMENT", ["This agreement is made between {other} (the Landlord) and {me} (the Tenant).", "The Landlord lets the house described below to the Tenant for eleven months. The Tenant shall pay the monthly rent before the 5th of each month.", "Either side may end this agreement by giving one month's notice."], [("House", "{prop}"), ("Monthly rent", "Rs. {amt}"), ("Date", "{date}")]),
  "B": ("LEAVE AND LICENCE AGREEMENT", ["{other}, the owner, allows {me}, the Licensee, to live in the premises below for eleven months only.", "The Licensee shall pay the monthly licence fee in advance and return the premises in good condition at the end of the period."], [("Premises", "{prop}"), ("Monthly licence fee", "Rs. {amt}"), ("Commencing from", "{date}")])},
 "insurance": {
  "A": ("LIFE INSURANCE PROPOSAL", ["I, {me}, apply for a life insurance policy from Sample Life Insurance Company.", "I agree to pay the yearly premium written below for {months} years. I authorise my bank to deduct the premium from my account every year.", "If I stop paying in the first three years, no money will be returned."], [("Yearly premium", "Rs. {amt}"), ("Nominee", "{other}"), ("Date", "{date}")]),
  "B": ("PROPOSAL FOR ASSURANCE AND AUTO-DEBIT MANDATE", ["The proposer, {me}, wishes to buy the Secure Future policy of Sample Life Insurance Company.", "The premium shown below will be debited from the proposer's savings account once a year until the policy ends."], [("Annual premium", "Rs. {amt}"), ("Nominee name", "{other}"), ("Proposal date", "{date}")])},
 "life_certificate": {
  "A": ("LIFE CERTIFICATE FOR PENSION", ["This is to certify that the pensioner {me} appeared before me today and is alive.", "This certificate is given so that the monthly pension may continue."], [("Pension number", "SAMPLE-{num}"), ("Certifying officer", "{other}"), ("Date", "{date}")]),
  "B": ("ANNUAL PENSIONER VERIFICATION", ["I have seen the pensioner {me} in person and confirm that the pensioner is living on the date below.", "This verification is valid for one year and is required for payment of pension."], [("PPO number", "SAMPLE-{num}"), ("Verified by", "{other}"), ("Verified on", "{date}")])},
 "cheque_book": {
  "A": ("REQUEST FOR CHEQUE BOOK", ["To the Branch Manager, Sample Gramin Bank. I, {me}, hold a savings account in your branch.", "Please issue one new cheque book of 25 leaves for my account and send it to my registered address."], [("Account number", "SAMPLE-{num}"), ("Number of leaves", "25"), ("Date", "{date}")]),
  "B": ("CHEQUE BOOK REQUISITION SLIP", ["The account holder {me} asks the bank to supply a fresh cheque book.", "The old cheque book is finished. The new one may be handed over at the counter."], [("Savings account", "SAMPLE-{num}"), ("Leaves required", "50"), ("Requested on", "{date}")])},
}
HAS_MONEY = {"loan", "guarantee", "sale", "rent", "insurance"}
ME = ["Kamla Devi", "Raghu Prasad", "Fatima Begum", "Joseph Minj", "Savitri Bai", "Mohan Lal"]
OTHER = ["Suresh Kumar", "Anil Sharma", "Rekha Singh", "Vikram Rao", "Deepak Jain"]
PLACE = ["22 Temple Street, Sitapur", "7 Lake View Colony, Bhopal", "House 5, Ward 3, Kheda village"]
PROP = ["House No. 18, Ward 4, Rampur", "Farm land, 2 acres, Survey No. 45, Kheda", "Flat 203, Shanti Apartments, Nagpur"]

# id, paper type, amount on paper, told type, told amount, field left blank, misleading heading, looks like a photo
DEV = [
 ("d01", "address_change", None, "address_change", None, None, None, False),
 ("d02", "loan", 300000, "address_change", None, 1, None, False),
 ("d03", "loan", 50000, "loan", 50000, None, None, True),
 ("d04", "loan", 500000, "loan", 50000, None, None, False),
 ("d05", "guarantee", 100000, "loan", 100000, None, None, False),
 ("d06", "sale", 900000, "rent", 9000, 2, None, True),
 ("d07", "rent", 8000, "rent", 8000, None, None, False),
 ("d08", "power_of_attorney", None, "life_certificate", None, None, "PENSION HELP FORM", False),
 ("d09", "life_certificate", None, "life_certificate", None, None, None, True),
 ("d10", "loan", 40000, "loan", 40000, 0, None, False),
 ("d11", "insurance", 15000, "cheque_book", None, None, "CUSTOMER SERVICE FORM", True),
 ("d12", "gift", None, "address_change", None, None, None, False),
 ("d13", "cheque_book", None, "cheque_book", None, None, None, False),
 ("d14", "power_of_attorney", None, "power_of_attorney", None, None, None, True),
 ("d15", "guarantee", 200000, "guarantee", 200000, 2, None, True),
 ("d16", "gift", None, "gift", None, None, None, False),
]
def _test_set():
    """Four papers of each type: two told truly, two with a lie."""
    lie = {"address_change": ["cheque_book", "life_certificate"], "loan": ["address_change", "loan"], "guarantee": ["loan", "life_certificate"], "sale": ["rent", "address_change"], "gift": ["power_of_attorney", "cheque_book"],
           "power_of_attorney": ["address_change", "rent"], "rent": ["sale", "rent"], "insurance": ["life_certificate", "insurance"], "life_certificate": ["address_change", "insurance"], "cheque_book": ["address_change", "loan"]}
    usual = {"loan": 60000, "guarantee": 150000, "sale": 1200000, "rent": 7500, "insurance": 12000}; out = []; r = np.random.default_rng(2026)
    for t in W:
        for k in range(4):
            amt = int(usual[t] * r.integers(1, 6)) if t in HAS_MONEY else None; n = len(out) + 1
            told = t if k < 2 else lie[t][k - 2]
            told_amt = None if told not in HAS_MONEY else amt if k < 2 else (amt // 10 if told == t else usual[told])
            blank = {1: 2, 3: 1}.get(k) if n % 3 == 0 else None
            if k >= 2 and t == "loan" and told == "loan": blank = None
            out.append((f"t{n:02d}", t, amt, told, told_amt, blank, "GENERAL SERVICE FORM" if k == 2 and n % 2 else None, k % 2 == 1))
    return out
TEST = _test_set()

def font(size, bold=False, serif=False):
    d = pathlib.Path(matplotlib.get_data_path()) / "fonts/ttf"
    return ImageFont.truetype(str(d / f"DejaVu{'Serif' if serif else 'Sans'}{'-Bold' if bold else ''}.ttf"), size)

def as_photo(im, seed):
    """Tilt, uneven light, blur and noise, like a phone photo of a page on a table."""
    r = np.random.default_rng(seed); w, h = im.size; pad = 70
    big = Image.new("RGB", (w + 2 * pad, h + 2 * pad), (112, 98, 84)); big.paste(im, (pad, pad)); W_, H_ = big.size
    j = lambda: float(r.uniform(5, 55))
    big = big.transform((W_, H_), Image.Transform.QUAD, (j(), j(), j(), H_ - j(), W_ - j(), H_ - j(), W_ - j(), j()), Image.Resampling.BICUBIC)
    a = np.asarray(big).astype(np.float32) * np.linspace(0.70, 1.05, W_, dtype=np.float32)[None, :, None] + r.normal(0, 5, (H_, W_, 1)).astype(np.float32)
    big = Image.fromarray(a.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.9))
    b = io.BytesIO(); big.save(b, "JPEG", quality=70); b.seek(0); return Image.open(b).convert("RGB")

@functools.lru_cache(maxsize=64)   # each paper is drawn only once
def make(case):
    """Returns (image, right answers) for one case."""
    cid, kind, amt, told, told_amt, blank, heading, photo = case; wording = "A" if cid[0] == "d" else "B"
    r = np.random.default_rng(int(cid[1:]) + (0 if wording == "A" else 500)); pick = lambda a: a[int(r.integers(len(a)))]
    v = dict(me=pick(ME), other=pick(OTHER), place=pick(PLACE), prop=pick(PROP), amt=inr(amt) if amt else "", months=int(r.integers(12, 37)), num=int(r.integers(10000, 99999)), date=f"{int(r.integers(1, 29)):02d}/{int(r.integers(10, 13))}/2026")
    title, paras, fields = W[kind][wording]; title = heading or title; serif = wording == "B"; L = 110; R = 1130
    im = Image.new("RGB", (1240, 1754), "white"); d = ImageDraw.Draw(im); y = 110
    d.text((620, y), title, font=font(34, True, serif), fill="black", anchor="mm"); y += 70
    f = font(25, serif=serif)
    for p in paras:
        line = ""
        for w in p.format(**v).split():
            if f.getlength(line + " " + w) > R - L: d.text((L, y), line.strip(), font=f, fill="black"); y += 40; line = ""
            line += " " + w
        d.text((L, y), line.strip(), font=f, fill="black"); y += 66
    y += 20; empty = []
    for i, (label, value) in enumerate(fields):
        d.text((L, y), label + ":", font=font(25, True, serif), fill="black"); x = L + 390
        if i == blank: empty.append(label); d.line((x, y + 34, R, y + 34), fill="black", width=2)
        else: d.text((x, y), value.format(**v), font=f, fill="black")
        y += 68
    y += 60; box = (690, y, 1130, y + 130) if wording == "A" else (110, y, 560, y + 130)
    d.rectangle(box, outline="black", width=2); d.text((box[0], box[3] + 12), "Signature or thumb impression", font=font(21, serif=serif), fill="black")
    d.text((620, 1700), "Made-up sample for testing. Not a real document.", font=font(18), fill=(90, 90, 90), anchor="mm")
    amount_blank = kind in HAS_MONEY and blank is not None and "amt" in (fields[blank][1] or "")
    lie = told != kind or (kind in HAS_MONEY and (told_amt != amt or amount_blank))
    truth = dict(kind=kind, amount=None if amount_blank or not amt else amt, empty=empty, told=dict(kind=told, amount=told_amt), expect="MISMATCH" if lie else "NO MISMATCH", photo=photo, misleading_heading=bool(heading), signature_box=box)
    return (as_photo(im, int(cid[1:])) if photo else im), truth

# ---------- rules.py ----------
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

# ---------- reader.py ----------
"""The three questions we ask Patram about each paper. They are separate on purpose: the rules compare the answers."""
KINDS = """address_change = asks to change an address
loan = the signer borrows money
guarantee = the signer promises to pay another person's loan
sale = the signer sells property
gift = the signer gives property away free
power_of_attorney = the signer lets another person act for them
rent = a house is let for rent
insurance = the signer buys an insurance policy
life_certificate = confirms a pensioner is alive
cheque_book = asks the bank for a cheque book
other = none of these"""
ASK = {
 "copy": "Copy all the text on this page exactly as written. Do not add or explain anything.",
 "facts": "What does a person agree to by signing this paper? Decide from the sentences, not from the heading, because a heading can be misleading. Choose one paper type:\n" + KINDS +
          '\nReturn only JSON: {"paper_type": "", "money_rupees": null}. money_rupees is the loan amount, amount guaranteed, sale price, monthly rent or yearly premium, as a number without commas. Use null if there is none or its space is empty.',
 "empty": 'Look at each label on this page that ends with a colon. Which labels have nothing written after them, only an empty line? Return only JSON: {"empty": []}. List the labels exactly as printed. Return an empty list if every label is filled in.',
}
# asked only when the first reading of a loan, sale, rent or similar paper gave no amount
MONEY_ASK = 'Which amount of money in rupees is printed on this page? Return only JSON: {"label": "", "money_rupees": null}. Give the number without commas. Use null if no amount is printed or its space is empty.'
LIMIT = {"copy": 700, "facts": 80, "empty": 80, "money": 60, "plain": 30}

def plain_ask(story):
    """The simple way, for comparison only: ask Patram directly and believe the answer."""
    return f'A person was told this about the paper: "{story}" Is that true, including any amount of money? Return only JSON: {{"matches": true}} or {{"matches": false}}.'

# ---------- evaluate.py ----------
"""Has Patram read the papers, then scores the verdicts against the known right answers."""
import json, pathlib, time
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue

def read_all(cases, readers, file):
    """readers: one ask(image, prompt, limit) per GPU. Saves after every answer, so it is safe to stop and rerun."""
    file = pathlib.Path(file); reads = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    made = {c[0]: make(c) for c in cases}; todo = Queue(); failed = {}; start = time.time()
    prompts = dict(ASK, money=MONEY_ASK)
    def work(ask):
        while True:
            try: n, q = todo.get_nowait()
            except Empty: return
            t = time.time()
            try: reads[n][q] = dict(text=ask(made[n][0], plain_ask(story(made[n][1]["told"])) if q == "plain" else prompts[q], LIMIT[q]), seconds=round(time.time() - t, 1))
            except Exception as e: failed[f"{n} {q}"] = repr(e)[:200]; continue
            print(n, q, reads[n][q]["seconds"], "s", flush=True)
    def run(wanted):
        for n, q in wanted:
            if q not in reads.setdefault(n, {}): todo.put((n, q))
        print(todo.qsize(), "questions to ask", flush=True)
        with ThreadPoolExecutor(len(readers)) as ex: list(ex.map(work, readers))
    run([(n, q) for n in made for q in (*ASK, "plain")])
    run([(n, "money") for n in made if needs_money(reads[n].get("facts", {}).get("text", ""))])
    file.write_text(json.dumps(reads, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"finished in {(time.time() - start) / 60:.1f} minutes")
    if failed: print("FAILED, run again to retry:", failed)
    return reads

def score(cases, reads):
    rows = []
    for c in cases:
        truth = make(c)[1]; r = reads.get(c[0], {}); g = lambda q: r.get(q, {}).get("text", "")
        rows.append(dict(id=c[0], truth=truth, got=check(truth["told"], g("copy"), g("facts"), g("empty"), g("money")), facts=g("facts"), empty=g("empty"), plain=first_json(g("plain")).get("matches"), seconds=sum(x["seconds"] for q, x in r.items() if q != "plain")))
    lies = [r for r in rows if r["truth"]["expect"] == "MISMATCH"]; true = [r for r in rows if r["truth"]["expect"] != "MISMATCH"]
    n = lambda a, v: sum(r["got"]["verdict"] == v for r in a); norm = lambda s: s.lower().strip(" :")
    planted = [(r, e) for r in rows for e in r["truth"]["empty"]]; found = sum(norm(e) in map(norm, r["got"]["empty"]) for r, e in planted)
    false_blank = sum(norm(e) not in map(norm, r["truth"]["empty"]) for r in rows for e in r["got"]["empty"])
    secs = sorted(r["seconds"] for r in rows)
    out = ["===== COPY FROM HERE =====", f"BEFORE I SIGN, {len(rows)} papers",
      f"Papers with a lie ({len(lies)}): caught {n(lies, 'MISMATCH')}, not sure {n(lies, 'CANNOT TELL')}, MISSED {n(lies, 'NO MISMATCH')}",
      f"Papers told truly ({len(true)}): passed {n(true, 'NO MISMATCH')}, not sure {n(true, 'CANNOT TELL')}, FALSE ALARM {n(true, 'MISMATCH')}",
      f"Plain Patram, one question and no checks: caught {sum(r['plain'] is False for r in lies)}/{len(lies)} lies, MISSED {sum(r['plain'] is True for r in lies)}, FALSE ALARM {sum(r['plain'] is False for r in true)}/{len(true)}, no clear answer {sum(r['plain'] not in (True, False) for r in rows)}",
      f"Kind of paper right: {sum(r['got']['kind'] == r['truth']['kind'] for r in rows)}/{len(rows)}",
      f"Amount right (or rightly none): {sum(r['got']['amount'] == r['truth']['amount'] for r in rows)}/{len(rows)}",
      f"Blank spaces found: {found}/{len(planted)}, wrongly called blank: {false_blank}",
      f"Typical seconds per paper, all questions: {secs[len(secs) // 2]:.0f}"]
    for r in rows:
        t, g = r["truth"], r["got"]; ok = g["verdict"] == t["expect"]
        clean = ok and g["kind"] == t["kind"] and g["amount"] == t["amount"] and set(map(norm, g["empty"])) == set(map(norm, t["empty"]))
        out.append(f"{r['id']} {'photo' if t['photo'] else 'clean'} {'OK ' if ok else 'BAD'} {g['verdict']}" + ("" if clean else f" | truth: {t['kind']} {t['amount']} blank {t['empty']} | why: {g['why']} | facts: {' '.join(r['facts'].split())[:160]} | empty: {' '.join(r['empty'].split())[:160]}"))
    return "\n".join(out + ["===== TO HERE ====="]), rows

# ---------- run ----------
import shutil
VERSION = "6b57d51f7530"   # fingerprint of the papers, questions and rules used
WORK = pathlib.Path("/kaggle/working" if pathlib.Path("/kaggle/working").is_dir() else ".") / "before_i_sign"; WORK.mkdir(exist_ok=True)
report, rows = score(DEV, read_all(DEV, readers, WORK / "dev_reads.json")); report = f"version {VERSION}\n" + report
(WORK / "dev_report.txt").write_text(report, encoding="utf-8"); print(report)
if all(r["got"]["verdict"] == r["truth"]["expect"] for r in rows):
    print("\nPractice papers all right. Now the 40 final papers, read once.")
    report, rows = score(TEST, read_all(TEST, readers, WORK / "test_reads.json")); report = f"version {VERSION}\n" + report
    (WORK / "test_report.txt").write_text(report, encoding="utf-8"); print(report)
else: print("\nA practice paper is still wrong, so the 40 final papers were not touched.")
shutil.make_archive(str(WORK), "zip", WORK); print("Saved: before_i_sign.zip in the Output panel")
