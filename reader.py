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
LIMIT = {"copy": 700, "facts": 80, "empty": 80, "money": 60, "plain": 30}

def plain_ask(story):
    """The simple way, for comparison only: ask Patram directly and believe the answer."""
    return f'A person was told this about the paper: "{story}" Is that true, including any amount of money? Return only JSON: {{"matches": true}} or {{"matches": false}}.'
