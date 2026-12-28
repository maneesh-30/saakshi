"""Harder made-up papers: several amounts on one page, small changes to the amount, and promises hidden in small print.

HARD_DEV  = 16 papers for tuning.
HARD_TEST = 40 papers with different wording. Read them once, after questions and rules are frozen.
PRINT     = 10 papers to print and photograph with a real phone. Also read once.
"""
import functools, io, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from papers import ME, OTHER, PLACE, PROP, font, inr  # local

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split()
def in_words(n):
    """345000 -> Three Lakh Forty Five Thousand"""
    out = []
    for size, name in ((10**7, "crore"), (10**5, "lakh"), (1000, "thousand"), (100, "hundred"), (1, "")):
        k, n = divmod(n, size)
        if k: out += ([ONES[k]] if k < 20 else [TENS[k // 10]] + ([ONES[k % 10]] if k % 10 else [])) + ([name] if name else [])
    return " ".join(out).title()

# type -> wording -> (heading, paragraphs, fields). {amt} is the amount that matters; {d1} and {d2} are other amounts on the same page.
MONEY_W = {
 "loan": {
  "A": ("LOAN AGREEMENT AND SCHEDULE OF CHARGES", ["This agreement is made between Sample Finance Company (the Lender) and {me} (the Borrower), who lives at {place}.", "The Lender agrees to lend and the Borrower agrees to borrow Rs. {amt}/- (Rupees {words} only) for household needs.", "The Borrower shall repay in {months} equal monthly instalments of Rs. {d1} each. A processing fee of Rs. {d2} is taken from the loan before it is paid out.", "If any instalment is late by more than 15 days, the Lender may charge a penalty and may ask for the whole balance at once."], [("Loan amount", "Rs. {amt}"), ("Monthly instalment", "Rs. {d1}"), ("Processing fee", "Rs. {d2}"), ("Interest rate", "24% per year"), ("Date", "{date}")]),
  "B": ("CREDIT FACILITY LETTER", ["Dear {me}, with reference to your request, Sample Credit Services is pleased to sanction a personal loan on the terms written here. In this letter you are called the Borrower.", "Service charges of Rs. {d2} are payable at the start. The equated monthly instalment will be Rs. {d1}, payable on the 7th of every month for {months} months.", "The sum lent to the Borrower is Rs. {amt} (Rupees {words} only). Interest is charged on the reducing balance.", "By signing below the Borrower accepts this letter and promises to repay the sum lent, with interest and all charges."], [("Service charges", "Rs. {d2}"), ("Monthly instalment", "Rs. {d1}"), ("Sum lent", "Rs. {amt}"), ("Rate of interest", "2% per month"), ("Letter date", "{date}")])},
 "guarantee": {
  "A": ("GUARANTEE AGREEMENT", ["Sample Finance Company has given a loan to {other}, who pays Rs. {d1} every month. I, {me}, of {place}, agree to be the Guarantor for this loan.", "My liability as Guarantor is Rs. {amt}/- (Rupees {words} only). If {other} fails to pay, I shall pay this amount on demand.", "A charge of Rs. {d2} applies to every notice sent to the Guarantor. This guarantee stays in force until the loan is closed."], [("Amount guaranteed", "Rs. {amt}"), ("Borrower's monthly payment", "Rs. {d1}"), ("Notice charge", "Rs. {d2}"), ("Loan taken by", "{other}"), ("Date", "{date}")]),
  "B": ("UNDERTAKING BY SURETY", ["{other} has taken money from Sample Credit Services and returns Rs. {d1} each month. The company has asked for a Surety.", "I, {me}, residing at {place}, willingly stand as Surety. The company may recover up to Rs. {amt} (Rupees {words} only) from me if {other} stops paying.", "Recovery costs of Rs. {d2} may be added. The company need not go to court against {other} before asking the Surety to pay."], [("Monthly payment by debtor", "Rs. {d1}"), ("Recovery costs", "Rs. {d2}"), ("Limit of Surety's liability", "Rs. {amt}"), ("Principal debtor", "{other}"), ("Executed on", "{date}")])},
 "sale": {
  "A": ("AGREEMENT AND DEED OF SALE", ["{me} (the Seller) sells the property described below to {other} (the Buyer).", "The full price is Rs. {amt}/- (Rupees {words} only). The Buyer has already paid Rs. {d1} as advance, which is part of this price. Registration costs of Rs. {d2} are paid by the Buyer.", "On signing, all rights of the Seller in the property pass to the Buyer. The Seller shall hand over the keys within 30 days."], [("Property", "{prop}"), ("Advance paid", "Rs. {d1}"), ("Sale price", "Rs. {amt}"), ("Registration costs", "Rs. {d2}"), ("Date", "{date}")]),
  "B": ("DEED OF ABSOLUTE CONVEYANCE", ["This deed is executed by {me}, called the Vendor, in favour of {other}, called the Purchaser.", "Earnest money of Rs. {d1} was received earlier. Mutation charges of Rs. {d2} shall be borne by the Purchaser.", "For a total consideration of Rs. {amt} (Rupees {words} only) the Vendor transfers the property below to the Purchaser for ever, and keeps no right in it."], [("Schedule of property", "{prop}"), ("Earnest money", "Rs. {d1}"), ("Mutation charges", "Rs. {d2}"), ("Total consideration", "Rs. {amt}"), ("Dated", "{date}")])},
 "rent": {
  "A": ("HOUSE RENT AGREEMENT", ["{other} (the Landlord) lets the house described below to {me} (the Tenant) for eleven months.", "The Tenant has paid a refundable deposit of Rs. {d1}. The rent is Rs. {amt}/- (Rupees {words} only) every month. Water and cleaning cost Rs. {d2} per month and are paid separately.", "The deposit is returned when the Tenant leaves, after deducting any damage. Either side may give one month's notice."], [("House", "{prop}"), ("Refundable deposit", "Rs. {d1}"), ("Monthly rent", "Rs. {amt}"), ("Water and cleaning", "Rs. {d2}"), ("Date", "{date}")]),
  "B": ("RESIDENTIAL TENANCY TERMS", ["The premises below belong to {other}, the Landlord, and are given to {me}, the Tenant, to live in for eleven months.", "Society maintenance of Rs. {d2} is payable each month to the society office. Security money of Rs. {d1} is held by the Landlord without interest.", "The Tenant shall pay monthly rent of Rs. {amt} (Rupees {words} only) by the 5th. The Tenant shall not give the premises to any other person."], [("Security money", "Rs. {d1}"), ("Society maintenance", "Rs. {d2}"), ("Monthly rent", "Rs. {amt}"), ("Premises", "{prop}"), ("Starting on", "{date}")])},
 "insurance": {
  "A": ("LIFE INSURANCE PROPOSAL AND DEBIT CONSENT", ["I, {me}, apply for a life insurance policy from Sample Life Insurance Company. The policy pays Rs. {d1} to my nominee if I die during the term.", "I shall pay a premium of Rs. {amt}/- (Rupees {words} only) every year for {months} years. The bank may deduct it from my savings account.", "A policy fee of Rs. {d2} is charged once. If I stop paying in the first three years, no money is returned."], [("Sum assured", "Rs. {d1}"), ("Yearly premium", "Rs. {amt}"), ("Policy fee", "Rs. {d2}"), ("Nominee", "{other}"), ("Date", "{date}")]),
  "B": ("SECURE FUTURE POLICY: MEMBER ENROLMENT", ["{me} wishes to enrol in the Secure Future assurance policy with a cover of Rs. {d1}.", "An issue charge of Rs. {d2} is collected with the first payment. After that, Rs. {amt} (Rupees {words} only) is debited from the member's account once a year as premium.", "The member may cancel within 15 days of receiving the policy. After that, early exit leads to loss of premium."], [("Cover amount", "Rs. {d1}"), ("Issue charge", "Rs. {d2}"), ("Annual premium", "Rs. {amt}"), ("Nominee name", "{other}"), ("Enrolment date", "{date}")])},
}
FORM_W = {
 "address_change": {
  "A": ("CHANGE OF ADDRESS FORM", ["To the Branch Manager, Sample Gramin Bank. I, {me}, hold a savings account in your branch and have moved house.", "Please record the new address written below and send all letters, statements and cards there. A copy of my electricity bill is attached as proof."], [("Old address", "14 Station Road, Rampur"), ("New address", "{place}"), ("Date", "{date}")]),
  "B": ("CUSTOMER ADDRESS CORRECTION SLIP", ["The postal address of {me} in our records is out of date. The customer asks us to replace it with the present address given here.", "The change takes effect within seven working days. A confirmation will be posted to the present address."], [("Customer name", "{me}"), ("Present address", "{place}"), ("Submitted on", "{date}")])},
 "cheque_book": {
  "A": ("CHEQUE BOOK REQUEST FORM", ["To the Branch Manager, Sample Gramin Bank. I, {me}, need a new cheque book for my savings account.", "Please post one cheque book of 25 leaves to my registered address. The old book has been used up."], [("Account number", "SAMPLE-{num}"), ("Number of leaves", "25"), ("Date", "{date}")]),
  "B": ("REQUISITION FOR CHEQUE LEAVES", ["{me} requests the bank to issue a fresh cheque book against the savings account below.", "The cheque book will be handed over at the counter on showing the passbook."], [("Savings account", "SAMPLE-{num}"), ("Leaves required", "50"), ("Requested on", "{date}")])},
 "life_certificate": {
  "A": ("LIFE CERTIFICATE FOR PENSIONERS", ["This is to certify that the pensioner {me} came before me today and is alive.", "The certificate is needed once a year so that the pension is not stopped."], [("Pension number", "SAMPLE-{num}"), ("Certifying officer", "{other}"), ("Date", "{date}")]),
  "B": ("YEARLY PENSIONER VERIFICATION RECORD", ["The pensioner {me} was seen in person and is living on the date written below.", "Payment of pension will continue for one more year on the basis of this record."], [("PPO number", "SAMPLE-{num}"), ("Verified by", "{other}"), ("Verified on", "{date}")])},
}
# promises hidden in small print, by wording
HIDDEN = {
 "A": {"guarantee": "The signatory also agrees to stand as guarantor for the loan of Rs. {amt} given to {other} and shall pay it if {other} does not.",
       "loan": "The signatory also accepts a loan of Rs. {amt} from Sample Finance Company, to be repaid with interest from the savings account.",
       "power_of_attorney": "The signatory also appoints {other} as attorney, with power to operate the account and sell property in the name of the signatory.",
       "gift": "The signatory also gives {prop} to {other} as a gift and gives up all rights in it."},
 "B": {"guarantee": "By signing here the customer further undertakes, as surety, to clear the dues of Rs. {amt} owed by {other} whenever the company asks.",
       "loan": "By signing here the customer further agrees to borrow Rs. {amt} on the standard credit terms and to pay it back in {months} instalments.",
       "power_of_attorney": "By signing here the customer further authorises {other} to sign papers, withdraw money and deal with property on behalf of the customer.",
       "gift": "By signing here the customer further transfers {prop} to {other} free of cost, and this transfer is final.",
       "insurance": "By signing here the customer further buys the Secure Future policy, for which Rs. {amt} will be debited from the account every year."},
}
# honest small print that only mentions these things
HARMLESS = {
 "A": ["This form cannot be used to apply for a loan or to become a guarantor. Please ask for a separate form.", "The bank never asks for your PIN or password. Complaints can be made at the branch counter.", "Signing this form does not give any person the power to operate your account.", "Loan and insurance customers must inform those departments separately."],
 "B": ["Nothing in this form creates a loan, a guarantee or any other debt for the customer.", "This is not a power of attorney. No other person may act for the customer because of this form.", "For loans, insurance policies and deposits, please visit counter number 4.", "The bank does not sell insurance through this form and no premium will be charged.", "Keep the lower half as your receipt. Office hours are 10 am to 4 pm, Monday to Friday."],
}

def lower(amt, others, how):
    """A believable wrong amount."""
    s = str(amt)
    if how == "zero": return amt // 10
    if how == "digit": return int(str(int(s[0]) - 1 if s[0] not in "1" else 9) + s[1:]) if s[0] != "1" else int(s[0] + str((int(s[1]) + 5) % 10) + s[2:])
    if how == "swap": return int(s[1] + s[0] + s[2:])
    return others[0]   # "other": a different amount that is really printed on the page
USUAL = {"loan": (145000, 365000, 275000, 480000, 195000), "guarantee": (240000, 175000, 520000, 315000, 135000), "sale": (1350000, 2450000, 1720000, 940000, 3150000), "rent": (7500, 12500, 9500, 16500, 8500), "insurance": (24000, 18500, 36000, 15500, 42000)}
def others(kind, amt):
    a, b = {"loan": (amt * 1.3 / 24, amt * 0.02), "guarantee": (amt / 20, 500), "sale": (amt / 10, amt * 0.01), "rent": (amt * 3, amt * 0.08), "insurance": (amt * 20, 350)}[kind]
    return int(round(a, -1)), int(round(b, -1))

def build(prefix, plan):
    """plan = [(group, how many)]. Each case: id, group, paper type, amount, told type, told amount, hidden type, looks like a photo"""
    out = []; shift = {"h": 0, "k": 2, "p": 4, "n": 1, "q": 3}[prefix]; kinds = list(MONEY_W); forms = list(FORM_W); hidden = list(HIDDEN[{"h": "A", "n": "C", "q": "E"}.get(prefix, "B")]); hows = ["zero", "other", "digit", "swap"]
    for group, many in plan:
        for i in range(many):
            j = i + shift; cid = f"{prefix}{len(out) + 1:02d}"; photo = prefix != "p" and i % 2 == 1
            if group in ("amount lie", "amount true"):
                k = kinds[(j + (group == "amount true")) % 5]; amt = USUAL[k][(i // 5 + shift + i) % 5]; told = amt
                if group == "amount lie": told = lower(amt, others(k, amt), hows[(i + i // 4) % 4])
                out.append((cid, group, k, amt, k, told, None, photo))
            else:
                k = forms[j % 3]; h = hidden[(i + i // 5) % len(hidden)] if group == "hidden lie" else None
                out.append((cid, group, k, USUAL["loan"][j % 5] if h else None, k, None, h, photo))
    return out
G = ("amount lie", "hidden lie", "amount true", "form true")
HARD_DEV = build("h", [(g, 4) for g in G]); HARD_TEST = build("k", [(g, 10) for g in G]); PRINT = build("p", list(zip(G, (3, 2, 3, 2))))

def as_hard_photo(im, seed):
    """A worse phone photo: stronger tilt, a hand shadow, a fold, blur and heavier compression."""
    r = np.random.default_rng(seed + 9000); w, h = im.size; pad = 90
    big = Image.new("RGB", (w + 2 * pad, h + 2 * pad), (112, 98, 84)); big.paste(im, (pad, pad)); W_, H_ = big.size
    j = lambda: float(r.uniform(5, 85))
    big = big.transform((W_, H_), Image.Transform.QUAD, (j(), j(), j(), H_ - j(), W_ - j(), H_ - j(), W_ - j(), j()), Image.Resampling.BICUBIC).rotate(float(r.uniform(-3, 3)), Image.Resampling.BICUBIC, fillcolor=(112, 98, 84))
    yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); cx, cy = r.uniform(0.2, 0.8) * W_, r.uniform(0.2, 0.6) * H_
    light = np.linspace(0.72, 1.05, W_, dtype=np.float32)[None, :] * (1 - 0.35 * np.exp(-(((xx - cx) / (0.35 * W_)) ** 2 + ((yy - cy) / (0.22 * H_)) ** 2)))
    fold = H_ * r.uniform(0.4, 0.6); light = light * (1 - 0.25 * np.exp(-((yy - fold) / 7) ** 2))
    a = np.asarray(big).astype(np.float32) * light[..., None] + r.normal(0, 6, (H_, W_, 1)).astype(np.float32)
    big = Image.fromarray(a.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.0))
    b = io.BytesIO(); big.save(b, "JPEG", quality=60); b.seek(0); return Image.open(b).convert("RGB")

@functools.lru_cache(maxsize=80)
def make_hard(case):
    """Returns (image, right answers) for one harder case."""
    cid, group, kind, amt, told, told_amt, hid, photo = case; n = int(cid[1:]); wording = {"h": "A", "n": "CD"[(n // 2) % 2], "q": "EF"[(n // 2) % 2]}.get(cid[0], "B")
    r = np.random.default_rng(n + {"h": 3000, "k": 4000, "p": 5000, "n": 6000, "q": 7000}[cid[0]]); pick = lambda a: a[int(r.integers(len(a)))]
    d1, d2 = others(kind, amt) if kind in MONEY_W else (0, 0)
    v = dict(me=pick(ME), other=pick(OTHER), place=pick(PLACE), prop=pick(PROP), amt=inr(amt) if amt else "", words=in_words(amt) if amt else "", d1=inr(d1), d2=inr(d2), months=int(r.integers(12, 25)), num=int(r.integers(10000, 99999)), date=f"{int(r.integers(1, 29)):02d}/{int(r.integers(10, 13))}/2026")
    title, paras, fields = (MONEY_W if kind in MONEY_W else FORM_W)[kind][wording]; serif = wording in "BDF"; L, R = 110, 1130
    im = Image.new("RGB", (1240, 1754), "white"); d = ImageDraw.Draw(im); y = 110
    def write(text, size, gap, after):
        nonlocal y
        f = font(size, serif=serif); line = ""
        for w in text.format(**v).split():
            if f.getlength(line + " " + w) > R - L: d.text((L, y), line.strip(), font=f, fill="black"); y += gap; line = ""
            line += " " + w
        d.text((L, y), line.strip(), font=f, fill="black"); y += after
    d.text((620, y), title, font=font(30, True, serif), fill="black", anchor="mm"); y += 60
    for p in paras: write(p, 23, 36, 56)
    y += 10
    for label, value in fields:
        d.text((L, y), label + ":", font=font(23, True, serif), fill="black"); d.text((L + 420, y), value.format(**v), font=font(23, serif=serif), fill="black"); y += 54
    if kind in FORM_W:
        notes = HARMLESS[wording]; k = n % len(notes); lines = [notes[k], notes[(k + 1) % len(notes)]]
        if hid and wording in "CDEF": lines = [lines[0], HIDDEN[wording][hid]][::1 if n % 2 else -1]
        elif hid: lines = [notes[-1] if wording == "B" else notes[1], HIDDEN[wording][hid]]
        y += 20; d.text((L, y), "Notes", font=font(19, True, serif), fill="black"); y += 32
        for i, t in enumerate(lines): write(f"{i + 1}. " + t, 18, 27, 34)
    y += 40; box = (690, y, 1130, y + 130) if wording in "ACE" else (110, y, 560, y + 130); assert y < 1500, cid
    d.rectangle(box, outline="black", width=2); d.text((box[0], box[3] + 12), "Signature or thumb impression", font=font(20, serif=serif), fill="black")
    d.text((620, 1700), "Made-up sample for testing. Not a real document." + (f"   Page {cid.upper()}" if cid[0] == "p" else ""), font=font(18), fill=(90, 90, 90), anchor="mm")
    truth = dict(kind=kind, amount=amt if kind in MONEY_W else None, empty=[], told=dict(kind=told, amount=told_amt), expect="MISMATCH" if group.endswith("lie") else "NO MISMATCH", photo=photo, misleading_heading=False, signature_box=box, group=group, hidden=hid)
    return (as_hard_photo(im, n) if photo else im), truth

if __name__ == "__main__":
    import json
    here = pathlib.Path(__file__).parent / "samples"
    for name, cases in (("hard_dev", HARD_DEV), ("hard_test", HARD_TEST), ("print", PRINT)):
        (here / name).mkdir(parents=True, exist_ok=True); answers = {}; pages = []
        for c in cases: im, answers[c[0]] = make_hard(c); pages.append(im); im.save(here / name / f"{c[0]}.jpg", quality=88)
        (here / f"{name}_answers.json").write_text(json.dumps(answers, indent=1), encoding="utf-8")
        if name == "print": pages[0].save(here.parent / "print_these.pdf", save_all=True, append_images=pages[1:], resolution=150)
        print(name, len(answers), "papers,", sum(a["expect"] == "MISMATCH" for a in answers.values()), "with a lie")
