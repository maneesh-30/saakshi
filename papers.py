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

if __name__ == "__main__":
    here = pathlib.Path(__file__).parent / "samples"
    for name, cases in (("dev", DEV), ("test", TEST)):
        (here / name).mkdir(parents=True, exist_ok=True); answers = {}
        for c in cases: im, answers[c[0]] = make(c); im.save(here / name / f"{c[0]}.jpg", quality=90)
        (here / f"{name}_answers.json").write_text(json.dumps(answers, indent=1), encoding="utf-8")
        print(name, len(answers), "papers,", sum(a["expect"] == "MISMATCH" for a in answers.values()), "with a lie,", sum(a["photo"] for a in answers.values()), "photo-like,", sum(bool(a["empty"]) for a in answers.values()), "with a blank")
