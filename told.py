"""Turns what the person says they were told into a kind of paper and an amount. The app always reads it back to confirm."""
import re
from rules import rupees
WORDS = [
 ("guarantee", r"guarant|surety|someone else'?s loan|(his|her|their|brother'?s|friend'?s|son'?s) loan"),
 ("power_of_attorney", r"power of attorney|attorney|act for me|sign for me|on my behalf"),
 ("cheque_book", r"che(que|ck) ?book"),
 ("address_change", r"address"),
 ("life_certificate", r"life certificate|\balive\b|pension"),
 ("insurance", r"insurance|policy|premium"),
 ("gift", r"\bgift"),
 ("rent", r"\brent|tenant|lease|licen[cs]e"),
 ("sale", r"\bsale\b|\bsell|\bsold\b|\bbuy(ing|er)?\b"),
 ("loan", r"\bloan|borrow|\blend|credit"),
]
SMALL = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
UNIT = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lac": 100000, "crore": 10000000}

def digits(text):
    """'two lakh fifty thousand' and '2 lakh 50 thousand' -> '250000'. Plain numbers stay as they are."""
    num = r"(?:\d[\d,]*(?:\.\d+)?|" + "|".join(sorted(SMALL, key=len, reverse=True)) + r")"; unit = r"(?:hundred|thousand|lakh|lac|crore)s?"
    def value(m):
        total = part = 0
        for w in re.findall(rf"{num}|{unit}", m.group(0).lower()):
            u = w if w in UNIT else w.rstrip("s") if w.rstrip("s") in UNIT else None
            if u == "hundred": part = (part or 1) * 100
            elif u: total += (part or 1) * UNIT[u]; part = 0
            else: part += SMALL[w] if w in SMALL else float(w.replace(",", ""))
        return str(int(round(total + part)))
    return re.sub(rf"\b{num}(?:[\s-]+(?:and\s+)?(?:{num}|{unit}))*[\s-]+{unit}\b(?:[\s-]+(?:and\s+)?(?:{num}|{unit})\b)*", value, text, flags=re.I)

def understand(text):
    text = digits(text); kind = next((k for k, p in WORDS if re.search(p, text, re.I)), None)
    m = re.search(r"(?:rs\.?|₹|rupees)\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:lakhs?|lacs?|crores?|thousand))?|\d[\d,]*(?:\.\d+)?\s*(?:lakh|lac|crore|thousand|rupees)|\d[\d,]{2,}", text, re.I)
    return dict(kind=kind, amount=rupees(m.group(0)) if m else None)
