import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from told import understand
CASES = [("It is a form to change my address", "address_change", None), ("they said it's a loan of 50,000 rupees", "loan", 50000), ("loan for 3 lakh", "loan", 300000), ("I am guaranteeing my brother's loan of Rs 2,00,000", "guarantee", 200000),
 ("pension paper to show I am alive", "life_certificate", None), ("rent agreement 8000 rupees", "rent", 8000), ("new cheque book", "cheque_book", None), ("they are selling my land for 1.5 crore", "sale", 15000000), ("just some paper", None, None), ("house number 18 address form", "address_change", None),
 ("a loan of two lakh fifty thousand rupees", "loan", 250000), ("loan of 1 lakh 50 thousand", "loan", 150000), ("insurance, twelve thousand five hundred a year", "insurance", 12500), ("sale of my one house", "sale", None)]
def test_understand():
    for text, kind, amount in CASES: assert understand(text) == dict(kind=kind, amount=amount), (text, understand(text))
if __name__ == "__main__": test_understand(); print(len(CASES), "sentences understood")
