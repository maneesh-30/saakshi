import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from rules import check, filled, needs_money, rupees
LOAN = "LOAN AGREEMENT between Sample Finance (the Lender) and Kamla Devi (the Borrower). The Borrower takes a loan of the amount written below and agrees to repay it with interest in 12 monthly instalments. Loan amount: Rs. 3,00,000 Interest rate: 24% per year"
f = lambda k, m=None: json.dumps(dict(paper_type=k, money_rupees=m)); NONE = '{"empty": []}'
told = lambda k, a=None: dict(kind=k, amount=a)
v = lambda *a: check(*a)["verdict"]

def test_amounts():
    assert [rupees(x) for x in ("Rs. 3,00,000/-", "3 lakh", 300000, "300000.00", None, "", 0, "1.5 crore")] == [300000, 300000, 300000, 300000, None, None, None, 15000000]
def test_truth_passes(): assert v(told("loan", 300000), LOAN, f("loan", 300000), NONE) == "NO MISMATCH"
def test_wrong_kind(): assert v(told("address_change"), LOAN, f("loan", 300000), NONE) == "MISMATCH"
def test_wrong_amount(): assert v(told("loan", 30000), LOAN, f("loan", 300000), NONE) == "MISMATCH"
def test_blank_amount(): assert v(told("loan", 300000), LOAN.replace("Rs. 3,00,000", ""), f("loan"), '{"empty": ["Loan amount"]}') == "MISMATCH"
def test_kind_not_supported_by_text(): assert v(told("address_change"), LOAN, f("address_change"), NONE) == "CANNOT TELL"
def test_amount_not_in_text(): assert v(told("loan", 30000), LOAN, f("loan", 30000), NONE) == "CANNOT TELL"
def test_unreadable(): assert v(told("loan", 300000), "I cannot read this", "sorry", "") == "CANNOT TELL"
def test_missing_amount(): assert v(told("loan", 300000), LOAN, f("loan"), NONE) == "CANNOT TELL"
def test_never_says_safe():
    for k in ("loan", "address_change", "gift"):
        s = check(told(k, 300000), LOAN, f("loan", 300000), NONE)["say"].lower(); assert "safe" not in s and "you can sign" not in s
def test_signature_is_not_a_blank_warning(): assert check(told("loan", 300000), LOAN, f("loan", 300000), '{"empty": ["Signature or thumb impression"]}')["empty"] == []
def test_other_blank_is_spoken():
    e = '{"empty": ["Interest rate:"]}'; blank = LOAN.replace("24% per year", "________")
    assert "Interest rate" in check(told("loan", 300000), blank, f("loan", 300000), e)["say"]
    assert "Interest rate" not in check(told("loan", 300000), LOAN, f("loan", 300000), e)["say"]   # the text shows it is filled in
def test_second_look_at_money():
    assert needs_money(f("loan")) and not needs_money(f("loan", 5)) and not needs_money(f("gift"))
    assert check(told("loan", 300000), LOAN, f("loan"), NONE, '{"label": "Loan amount", "money_rupees": 300000}')["verdict"] == "NO MISMATCH"
    assert check(told("loan", 30000), LOAN, f("loan"), NONE, '{"money_rupees": 30000}')["verdict"] == "CANNOT TELL"
def test_blank_checked_against_text():
    assert filled("Date", "Date: 18/12/2026") and filled("Date", "| Date: | 18/12/2026 |")
    for t in ("Date:", "Date: ________", "Date:\n18/12/2026", "Loan amount: Interest rate: 24%"): assert not filled("Date", t) and not filled("Loan amount", t)

if __name__ == "__main__":
    tests = [(n, x) for n, x in list(globals().items()) if n.startswith("test_")]
    for n, x in tests: x()
    print(len(tests), "tests passed")
