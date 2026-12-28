"""Papers outside the ten kinds. The answers here are written by hand, in the shape Patram gives them."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from other import judge_other, names, said, title_of
MOU = "MEMORANDUM OF UNDERSTANDING\n\nThis Memorandum of Understanding is made between Sample Tools Private Limited and Example Foods Private Limited. Both parties agree to work together on a training programme for one year.\n\nEither party may end this understanding by giving 30 days notice in writing.\n\nSample Tools will pay Rs. 2,00,000 for the training material."
LOAN = "AGREEMENT\n\nThe Borrower takes a loan of the amount written below from the Lender and agrees to repay it with interest in 22 monthly instalments. The Lender may recover the full amount from the Borrower's wages.\n\nLoan amount: Rs. 3,00,000"
INTERN = "SampleAI\n\nwww.sampleai.example.com\n\nSAMPLE AI WORKS PRIVATE LIMITED\n\nCIN: U00000XX2026PTC000000\n\nINTERNSHIP OFFER LETTER\n\nDate: 09 August 2026\n\nTo,\n\nMeena Kumari\n\nSubject: Internship Offer\n\nDear Meena Kumari,\n\nWe are pleased to offer you an internship with our company. We look forward to having you work closely with our team and gain practical experience."
facts = lambda kind, money="null": dict(facts=f'{{"paper_type": "{kind}", "money_rupees": {money}}}', empty='{"empty": []}')
def go(words, text, a, **k): return judge_other(dict(kind="other", words=words, **k), dict(a, copy=text), text)
def test_words(): assert said("it is an mou document that is signed between 2 companies") == "an mou document that is signed between 2 companies" and said("they told me it is a job letter") == "a job letter" and names("an mou document that is signed between 2 companies") == ["mou"] and title_of(MOU) == "MEMORANDUM OF UNDERSTANDING"
def test_mou_fits(): r = go("it is an mou document that is signed between 2 companies", MOU, facts("other")); assert r["verdict"] == "NO MISMATCH" and "Rs. 2,00,000" in r["say"] and "not checked every condition" in r["say"], r
def test_loan_called_mou(): r = go("an mou between two companies", LOAN, facts("loan", 300000)); assert r["verdict"] == "MISMATCH" and "3,00,000" in r["say"]
def test_mou_that_reads_like_a_loan(): r = go("an mou", MOU + "\n\n" + LOAN, facts("loan", 300000)); assert r["verdict"] == "CANNOT TELL" and "also reads like" in r["why"]
def test_other_title(): r = go("a job offer letter", MOU, facts("other")); assert r["verdict"] == "CANNOT TELL" and "MEMORANDUM" in r["say"]
def test_nothing_named(): assert go("some document", MOU, facts("other"))["verdict"] == "CANNOT TELL"
def test_wrong_amount(): assert go("an mou", MOU, facts("other"), amount=50000)["verdict"] == "CANNOT TELL" and go("an mou", MOU, facts("other"), amount=200000)["verdict"] == "NO MISMATCH"
def test_signature_lines_are_not_blanks(): r = go("an mou", MOU, dict(facts("other"), empty='{"empty": ["Signed for Sample Tools:", "Start date:"]}')); assert r["empty"] == ["Start date"], r
def test_letterhead_is_not_the_title():
    assert title_of(INTERN) == "INTERNSHIP OFFER LETTER" and title_of("Sample Bank\n\n12 Main Road, Kheda\n\nDear Sir,\n\nSubject: Closing of savings account\n\nPlease note that the account is closed.") == "Closing of savings account"
    r = go("an internship offer letter", INTERN, dict(facts("other"), empty='{"empty": ["To,"]}')); assert r["verdict"] == "NO MISMATCH" and not r["empty"], r
def test_job_is_not_an_internship(): r = go("a job offer letter", INTERN, facts("other")); assert r["verdict"] == "CANNOT TELL" and "close, but not the same" in r["say"] and '"job"' in r["say"] and "INTERNSHIP OFFER LETTER" in r["say"], r
def test_job_is_an_appointment(): assert go("a job offer letter", "OFFER OF APPOINTMENT\n\nWe are pleased to offer you the post of Telephone Operator from 4 January 2027. Your salary shall be Rs. 18,000 per month. The first three months shall be a trial period.", facts("other"))["verdict"] == "NO MISMATCH"
def test_unreadable(): assert go("an mou", "MOU blurred", facts("other"))["verdict"] == "CANNOT TELL"
if __name__ == "__main__":
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]
    for n, f in tests: f()
    print(len(tests), "tests for other papers passed")
