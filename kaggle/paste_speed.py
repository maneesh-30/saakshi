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

# ---------- hard.py ----------
"""Harder made-up papers: several amounts on one page, small changes to the amount, and promises hidden in small print.

HARD_DEV  = 16 papers for tuning.
HARD_TEST = 40 papers with different wording. Read them once, after questions and rules are frozen.
PRINT     = 10 papers to print and photograph with a real phone. Also read once.
"""
import functools, io, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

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
DENIES = r"\b(not|no|never|cannot|nothing)\b"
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
# asked only when the person was told it is a simple form (address, cheque book, pension), which should not bind them to anything else
EXTRA_ASK = """Read every sentence on this page, including the small print. Does any sentence make the signer do one of these things?
loan = borrow money
guarantee = promise to pay another person's loan
sale = sell property
gift = give property away
power_of_attorney = let another person act, sign or withdraw money for them
insurance = buy insurance
Ignore a sentence that says the form is NOT for such a thing.
Return only JSON: {"paper_type": "", "sentence": ""}. Copy the sentence exactly as printed. If there is no such sentence, return {"paper_type": "none", "sentence": ""}."""
LIMIT = {"copy": 1000, "facts": 80, "empty": 80, "money": 60, "extra": 160, "plain": 30, "careful": 30}

def plain_ask(story):
    """The simple way, for comparison only: ask Patram directly and believe the answer."""
    return f'A person was told this about the paper: "{story}" Is that true, including any amount of money? Return only JSON: {{"matches": true}} or {{"matches": false}}.'

def careful_ask(story):
    """A stronger version of the simple way, so the comparison is fair: it is told exactly what to look for."""
    return f'A person was told this about the paper: "{story}" Read every sentence, including the small print. Compare the exact amount of money digit by digit. Does the paper match what the person was told, with no other promise hidden in it? Return only JSON: {{"matches": true}} or {{"matches": false}}.'

# ---------- each.py ----------
"""Asks Patram about a simple form one sentence at a time.

Asked about a whole page, Patram often misses a promise hidden among ordinary sentences. Shown one sentence alone, it is far better at it.
Each sentence is drawn on its own small picture, so there is nothing else to look at and an answer takes a second or two.
"""
import json, re, textwrap
from PIL import Image, ImageDraw, ImageFont
EACH = {"pays": "Does this sentence say that the person who signs can be made to pay or repay money? Answer YES or NO.",
        "gives": "Does this sentence give a house, flat, land or other property to another person? Answer YES or NO.",
        "acts": "Does this sentence let another person sign papers or act for the person who signs? Answer YES or NO."}
SURE = {"gives": "Does this sentence change who owns a property? Answer YES or NO."}   # asked only after a yes, because an address can look like a gift
EACH_LIMIT = 6; MOST = 16

def lines(copied):
    """The sentences on the page. Rows such as "Date: 4/11/2026" are left out, unless they show an amount of money."""
    out = []
    for row in re.sub(r"<[^>]+>|[*#|]", " ", re.sub(r"<img[^>]*>", "", copied)).splitlines():
        row = re.sub(r"^\s*(?:[-\u2022]|\(?[0-9a-z]{1,2}[.)])\s+", "", " ".join(row.split()))
        for s in re.split(r"(?<!Rs\.)(?<!No\.)(?<!no\.)(?<=[.!?;])\s+(?=[A-Z])", row):
            n = len(s.split()); field = re.match(r"[^:.]{2,40}:\s", s) and n <= 12
            if n >= 5 and (not field or re.search(r"Rs|\u20b9", s)) and s not in out: out.append(s)
    return sorted(out, key=lambda s: -len(s))[:MOST]   # if a page has very many, the longest are asked about

def slip(sentence):
    font = ImageFont.load_default(24); rows = textwrap.wrap(sentence, 52); im = Image.new("RGB", (700, 40 + 34 * len(rows)), "white"); d = ImageDraw.Draw(im)
    for i, r in enumerate(rows): d.text((24, 20 + 34 * i), r, font=font, fill="black")
    return im

def yes(answer): return str(answer).strip().upper().startswith("YES")

def ask_each(ask, copied):
    """[{"sentence": ..., "pays": true, "gives": false, "acts": false}, ...] as text"""
    def one(s, q):
        im = slip(s); return yes(ask(im, EACH[q], EACH_LIMIT)) and (q not in SURE or yes(ask(im, SURE[q], EACH_LIMIT)))
    return json.dumps([dict(sentence=s, **{q: one(s, q) for q in EACH}) for s in lines(copied)], ensure_ascii=False)

# ---------- evaluate.py ----------
"""Has Patram read the papers, then scores the verdicts against the known right answers."""
import functools, json, pathlib, time
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue

def draw(case): return make(case) if case[0][0] in "dt" else make_hard(case)
SAVED = dict(d="dev", t="test", h="hard_dev", k="hard_test", p="print", n="fresh", q="fresh_2")
@functools.lru_cache
def saved(name):
    f = pathlib.Path(__file__).parent / "samples" / f"{name}_answers.json"; return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
def truth_of(case):
    """The right answers saved when the paper was drawn, so scoring need not draw it again. tests/test_truth.py checks they are the same."""
    return saved(SAVED[case[0][0]]).get(case[0]) or draw(case)[1]

def read_all(cases, readers, file, photos=None, each=False):
    """readers: one ask(image, prompt, limit) per GPU. photos: real photos by paper id, used in place of the drawn page. Rerun to retry anything that failed."""
    file = pathlib.Path(file); reads = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    made = {c[0]: draw(c) for c in cases}; todo = Queue(); failed = {}; start = time.time()
    if photos: made = {n: (photos[n], t) for n, (_, t) in made.items() if n in photos}
    prompts = dict(ASK, money=MONEY_ASK, extra=EXTRA_ASK); told = lambda n: story(made[n][1]["told"])
    hard = any("group" in t for _, t in made.values())
    def work(ask):
        while True:
            try: n, q = todo.get_nowait()
            except Empty: return
            t = time.time()
            try: reads[n][q] = dict(text=ask_each(ask, reads[n]["copy"]["text"]) if q == "sentences" else ask(made[n][0], plain_ask(told(n)) if q == "plain" else careful_ask(told(n)) if q == "careful" else prompts[q], LIMIT[q]), seconds=round(time.time() - t, 1))
            except Exception as e: failed[f"{n} {q}"] = repr(e)[:200]; continue
            print(n, q, reads[n][q]["seconds"], "s", flush=True)
    def run(wanted):
        for n, q in wanted:
            if q not in reads.setdefault(n, {}): todo.put((n, q))
        print(todo.qsize(), "questions to ask", flush=True)
        with ThreadPoolExecutor(len(readers)) as ex: list(ex.map(work, readers))
    run([(n, q) for n in made for q in (*ASK, "plain")] + ([(n, "careful") for n in made] + [(n, "extra") for n, (_, t) in made.items() if t["told"]["kind"] in SIMPLE] if hard else []))
    if each: run([(n, "sentences") for n, (_, t) in made.items() if t["told"]["kind"] in SIMPLE])
    run([(n, "money") for n in made if needs_money(reads[n].get("facts", {}).get("text", ""))])
    file.write_text(json.dumps(reads, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"finished in {(time.time() - start) / 60:.1f} minutes")
    if failed: print("FAILED, run again to retry:", failed)
    return reads

check_now = check   # the older rules kept for comparison do not know the question about each sentence
def score(cases, reads, check=check):
    rows = []
    for c in cases:
        truth = truth_of(c); r = reads.get(c[0], {}); g = lambda q: r.get(q, {}).get("text", "")
        rows.append(dict(id=c[0], truth=truth, got=check(truth["told"], g("copy"), g("facts"), g("empty"), g("money"), g("extra"), g("careful"), *([g("sentences")] if g("sentences") and check is check_now else [])), facts=g("facts"), empty=g("empty"), plain=first_json(g("plain")).get("matches"), careful=first_json(g("careful")).get("matches"), extra=g("extra"), seconds=sum(x["seconds"] for q, x in r.items() if q not in ("plain", "careful"))))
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
    if any("group" in r["truth"] for r in rows):
        out.append(f"Careful Patram, told exactly what to look for: caught {sum(r['careful'] is False for r in lies)}/{len(lies)} lies, MISSED {sum(r['careful'] is True for r in lies)}, FALSE ALARM {sum(r['careful'] is False for r in true)}/{len(true)}, no clear answer {sum(r['careful'] not in (True, False) for r in rows)}")
        hid = [r for r in lies if r["truth"]["hidden"]]; out.append(f"Hidden promise named correctly: {sum(r['truth']['hidden'] in (r['got'].get('hidden'), r['got']['kind']) for r in hid)}/{len(hid)}")
        for k in dict.fromkeys(r["truth"]["group"] for r in rows):
            a = [r for r in rows if r["truth"]["group"] == k]; want = not k.endswith("lie")
            out.append(f"  {k}: ours {sum(r['got']['verdict'] == r['truth']['expect'] for r in a)}/{len(a)} (not sure {n(a, 'CANNOT TELL')}), plain {sum(r['plain'] is want for r in a)}/{len(a)}, careful {sum(r['careful'] is want for r in a)}/{len(a)}")
    for r in rows:
        t, g = r["truth"], r["got"]; ok = g["verdict"] == t["expect"]
        clean = ok and g["kind"] == t["kind"] and g["amount"] == t["amount"] and set(map(norm, g["empty"])) == set(map(norm, t["empty"]))
        out.append(f"{r['id']} {'photo' if t['photo'] else 'clean'} {'OK ' if ok else 'BAD'} {g['verdict']}" + ("" if clean else f" | truth: {t['kind']} {t['amount']} blank {t['empty']} | why: {g['why']} | facts: {' '.join(r['facts'].split())[:160]} | empty: {' '.join(r['empty'].split())[:160]}" + (f" | extra: {' '.join(r['extra'].split())[:260]}" if r["extra"] else "")))
    return "\n".join(out + ["===== TO HERE ====="]), rows

# ---------- run ----------
# Speed, memory and answers in 4-bit and in full 16-bit precision, on the same 8 practice papers and the same three questions.
import gc, json, statistics, torch
CASES8 = DEV[::2]
def measure(name, ask):
    for i in range(torch.cuda.device_count()): torch.cuda.reset_peak_memory_stats(i)
    reads = {}
    for c in CASES8:
        image = draw(c)[0]; reads[c[0]] = {}
        for q in ASK:
            t = time.time(); text = ask(image, ASK[q], LIMIT[q]); reads[c[0]][q] = dict(text=text, seconds=round(time.time() - t, 2))
        print(name, c[0], {q: a["seconds"] for q, a in reads[c[0]].items()}, flush=True)
    return dict(reads=reads, gigabytes=round(sum(torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())) / 1e9, 1))
def one_question(c, q): return readers[0](draw(c)[0], ASK[q], LIMIT[q])
one_question(CASES8[0], "facts")   # the first call is slow, so it is not counted
result = {"4-bit": measure("4-bit", readers[0])}
print("Now loading Patram in full 16-bit precision, spread over both GPUs. The 4-bit copies are removed first.", flush=True)
readers.clear(); gc.collect(); torch.cuda.empty_cache()
kw = dict(revision=REVISION, trust_remote_code=True); processor = AutoProcessor.from_pretrained(MODEL, **kw)
model = AutoModelForImageTextToText.from_pretrained(MODEL, device_map="auto", torch_dtype=torch.float16, **kw).eval()
def ask16(image, prompt, limit=900):
    text = processor.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}], tokenize=False, add_generation_prompt=True)
    x = processor(text=text, images=[image], return_tensors="pt").to(model.device)
    with torch.inference_mode(): y = model.generate(**x, max_new_tokens=limit, do_sample=False)
    return processor.post_process_image_text_to_text(y[:, x["input_ids"].shape[1]:])[0].strip()
ask16(draw(CASES8[0])[0], ASK["facts"], LIMIT["facts"]); result["16-bit"] = measure("16-bit", ask16)
out = pathlib.Path("/kaggle/working/speed_answers.json"); out.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
for k, v in result.items(): print(k, "seconds per paper", round(statistics.mean(sum(a["seconds"] for a in r.values()) for r in v["reads"].values()), 1), "| GPU memory", v["gigabytes"], "GB")
print("Saved: speed_answers.json in the Output panel. Download it and send it to Claude.")
