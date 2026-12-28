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
def understand(text):
    kind = next((k for k, p in WORDS if re.search(p, text, re.I)), None)
    m = re.search(r"(?:rs\.?|₹|rupees)\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:lakhs?|lacs?|crores?|thousand))?|\d[\d,]*(?:\.\d+)?\s*(?:lakh|lac|crore|thousand|rupees)|\d[\d,]{2,}", text, re.I)
    return dict(kind=kind, amount=rupees(m.group(0)) if m else None)
