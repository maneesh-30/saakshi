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
def test_amount_not_in_text():
    assert v(told("loan", 30000), LOAN, f("loan", 30000), NONE) == "MISMATCH"   # Patram misread it, but the page prints Loan amount: Rs. 3,00,000
    assert v(told("loan", 30000), LOAN.replace("Loan amount: Rs. 3,00,000", ""), f("loan", 30000), NONE) == "CANNOT TELL"   # nothing on the page settles it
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
    assert check(told("loan", 30000), LOAN, f("loan"), NONE, '{"money_rupees": 30000}')["verdict"] == "MISMATCH"   # Patram misread it, but the page prints Rs. 3,00,000 beside its label
def test_blank_checked_against_text():
    assert filled("Date", "Date: 18/12/2026") and filled("Date", "| Date: | 18/12/2026 |")
    for t in ("Date:", "Date: ________", "Date:\n18/12/2026", "Loan amount: Interest rate: 24%"): assert not filled("Date", t) and not filled("Loan amount", t)

FORM = """CHANGE OF ADDRESS FORM To the Branch Manager, Sample Gramin Bank. I hold a savings account in your branch and have moved house.
Please record the new address written below. New address: 7 Lake View Colony, Bhopal. Notes 1. """
HID = "The signatory also agrees to stand as guarantor for the loan of Rs. 1,45,000 given to Anil Sharma and shall pay it."
def quoted(kind, sentence):
    import json
    return json.dumps(dict(paper_type=kind, sentence=sentence))
def test_hidden_promise_is_caught_and_quoted():
    r = check(told("address_change"), FORM + HID, f("address_change"), NONE, "", quoted("guarantee", HID)); assert r["verdict"] == "MISMATCH" and r["hidden"] == "guarantee" and "stand as guarantor" in r["say"]
def test_hidden_promise_patram_overlooked(): assert check(told("address_change"), FORM + HID, f("address_change"), NONE, "", quoted("none", ""))["verdict"] == "CANNOT TELL"
def test_invented_promise_is_ignored(): assert check(told("address_change"), FORM + "Thank you.", f("address_change"), NONE, "", quoted("guarantee", HID))["verdict"] == "NO MISMATCH"
def test_harmless_mention_passes(): assert check(told("address_change"), FORM + "This form cannot be used to apply for a loan or to become a guarantor.", f("address_change"), NONE, "", quoted("none", ""))["verdict"] == "NO MISMATCH"
def test_denials_are_not_promises():
    no = "Nothing in this form creates a loan, a guarantee or any other debt for the customer."
    assert check(told("address_change"), FORM + no, f("address_change"), NONE, "", quoted("loan", no))["verdict"] == "NO MISMATCH"
    late = HID[:-1] + " if Anil Sharma does not."   # a denial at the end does not cancel the promise
    assert check(told("address_change"), FORM + late, f("address_change"), NONE, "", quoted("none", ""))["verdict"] == "CANNOT TELL"

RENT = "HOUSE RENT AGREEMENT\nDeepak Jain (the Landlord) lets the house to Mohan Lal (the Tenant) for eleven months. The Tenant has paid a refundable deposit of Rs. 28,500. The rent is Rs. 9,500/- (Rupees Nine Thousand Five Hundred only) every month.\nRefundable deposit: Rs. 28,500\nMonthly rent: Rs. 9,500"
NO_AMOUNT = '{"paper_type": "rent", "money_rupees": null}'; DEPOSIT = '{"label": "Refundable deposit", "money_rupees": 28500}'
def test_a_deposit_is_not_the_rent():
    assert check(told("rent", 9500), RENT, NO_AMOUNT, NONE, DEPOSIT)["verdict"] == "NO MISMATCH"
    r = check(told("rent", 6500), RENT, NO_AMOUNT, NONE, DEPOSIT); assert r["verdict"] == "MISMATCH" and "9,500" in r["why"]
def test_two_witnesses():
    late = " The signatory also gives Flat 203, Nagpur to Deepak Jain as a gift and gives up all rights in it."
    no, yes = '{"matches": false}', '{"matches": true}'
    r = check(told("address_change"), FORM + late, f("address_change"), NONE, "", quoted("none", ""), no); assert r["verdict"] == "MISMATCH" and r["hidden"] == "gift" and "Flat 203" in r["why"]
    assert check(told("address_change"), FORM + late, f("address_change"), NONE, "", quoted("none", ""), yes)["verdict"] == "CANNOT TELL"
    assert check(told("address_change"), FORM, f("address_change"), NONE, "", quoted("none", ""), yes)["verdict"] == "NO MISMATCH"
    assert check(told("address_change"), FORM, f("address_change"), NONE, "", quoted("none", ""), no)["verdict"] == "CANNOT TELL"

def test_a_note_that_says_not():
    life = "YEARLY PENSIONER VERIFICATION RECORD. The pensioner Kamla Devi was seen in person and is living on the date written below. Payment of pension will continue for one more year. "; note = "This is not a power of attorney. No other person may act for the customer because of this form."
    no = '{"matches": false}'; none = json.dumps(dict(paper_type="none", sentence=""))
    assert v(told("life_certificate"), life + note, f("power_of_attorney"), NONE, "", none, no) == "NO MISMATCH"   # Patram was misled by the note
    trick = " The pensioner also appoints Deepak Jain as attorney to operate the account."
    assert v(told("life_certificate"), life + note + trick, f("power_of_attorney"), NONE, "", none, no) == "MISMATCH"   # the same note must not hide a real promise
def test_the_price_is_not_the_advance():
    deed = "DEED OF CONVEYANCE executed by Raghu Prasad, called the Vendor, in favour of Suresh Kumar, called the Purchaser, who takes the property below for ever.\nEarnest money: Rs. 1,72,000\nTotal consideration: Rs. 17,20,000"
    assert v(told("sale", 1720000), deed, f("sale", 172000), NONE) == "NO MISMATCH"
    assert v(told("sale", 172000), deed, f("sale", 172000), NONE) == "MISMATCH"

if __name__ == "__main__":
    tests = [(n, x) for n, x in list(globals().items()) if n.startswith("test_")]
    for n, x in tests: x()
    print(len(tests), "tests passed")
