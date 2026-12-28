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
