# Saakshi: your witness before you sign

Patram Innovision Hackathon, Track 4: Built for Bharat

## The problem

About 0.36% of people in India are blind, or between three and four in every thousand, by the national survey of 2015 to 2019 ([Newslaundry, 2023](https://www.newslaundry.com/2023/05/17/progress-but-not-enough-why-blindness-remains-a-public-health-challenge-in-india)). A blind person who is asked to sign a paper usually has to trust the person holding the pen. A screen reader can read a page aloud, but the listener must then notice the one line that matters.

Courts know this kind of harm. In Smt. Mallo v. Smt. Bakhtawari (Allahabad High Court, 1984), about a signer who could not read, the court said the person relying on the deed must show that the signer clearly understood it ([judgment](https://www.casemine.com/judgement/in/5608ea08e4b01497111152c0)). That help comes years later. Saakshi tries to help before the signature.

## What it does

The person says what they were **told** the paper is. They hold up the phone, spoken directions help them frame the page, and Saakshi says whether the paper matches. The whole screen is one button and every step is spoken. There are three answers: it does not match, no mismatch found, or I'm not sure, ask someone you trust. It never says a paper is safe to sign.

## How it uses Patram

Patram 1.5 does all the reading. We ask it separate short questions about the same photo: copy the text, name the kind of paper and the amount, list the empty spaces, and say if the paper matches what the person was told. For a simple form, we then show Patram each sentence alone, on a small picture, and ask three yes or no questions: does it make the signer pay, does it give away property, does it let someone else act for them? Plain rules then check those answers against each other. An amount counts only if it is printed in the copied text. If the answers disagree and no rule settles it, Saakshi says it is not sure.

So Patram reads, and rules anyone can inspect decide. Every warning comes with its reason. The reason can be wrong: in 2 of the 20 lies caught in the harder test, a hidden gift was called a sale.

## How we tested it

We fixed the questions and rules before each test and read each set once. Lies and true stories are half each, so always warning would score badly. We compare with Patram asked one plain question, and with Patram told exactly what to look for.

<!--RESULTS-->
Four tests of 40 papers, 20 with a lie, each read once. Each cell shows lies caught, false alarms, and how many of the 40 it was not sure about.

| Test | Saakshi | Patram, told exactly what to look for | Plain Patram, one question |
| --- | --- | --- | --- |
| 1. Easier papers, first version | 20/20, 0/20, 0 | not asked | 20/20, 2/20, 0 |
| 2. Harder papers | 20/20, 3/20, 3 | 18/20, 5/20, 0 | 11/20, 3/20, 0 |
| 3. Fresh papers, before the redesign | 10/20, 0/20, 17 | 17/20, 3/20, 0 | 10/20, 0/20, 0 |
| 4. New papers, after the redesign | 17/20, 4/20, 8 | 19/20, 9/20, 0 | 10/20, 4/20, 0 |

**Test 4 is the one to judge us by.** Saakshi missed 0 lies outright: the ones it did not catch, it was not sure about. On all 40 papers it is right on 28, plain Patram on 26, and Patram told what to look for on 30. Gaps that small could be luck. Three of the four false alarms came from one honest note, that nobody signing becomes a guarantor. We then removed the question that was fooled by it. On these same answers that gives 17 of 20 lies caught, 1 of 20 false alarms and 8 not sure, but we had already seen them, so it is not a fair test.

**What each question adds, test 4**

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| All questions | 17 of 20 | 4 of 20 | 8 |
| Without asking about each sentence | 15 of 20 | 4 of 20 | 9 |
| Without the hidden promise question | 17 of 20 | 1 of 20 | 8 |
| Without the whole-paper question | 13 of 20 | 3 of 20 | 11 |
| Without either | 13 of 20 | 0 of 20 | 11 |
| Only kind and amount, checked against the copied text | 7 of 20 | 0 of 20 | 14 |

**Bad photos.** Fourteen of the harder papers, spoiled. Each cell shows the rules as they were, then the rules of test 3. We had seen these papers unspoiled, so the second number is not a fair test. When the bottom was cut off, Saakshi missed 3 lies, so the app now says it is not sure if it sees no place to sign.

| Photo | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Tilted | 5 of 7 / 6 of 7 | 4 of 7 / 0 of 7 | 4 / 2 |
| Dim | 7 of 7 / 7 of 7 | 2 of 7 / 0 of 7 | 2 / 1 |
| Blurry | 5 of 7 / 6 of 7 | 2 of 7 / 0 of 7 | 4 / 1 |
| Bottom cut off | 3 of 7 / 3 of 7 | 2 of 7 / 1 of 7 | 4 / 4 |

**Real contracts.** We ran the app's own check on the first page of 30 real non-disclosure agreements, 15 described with a lie. Saakshi caught 9 lies with 0 false alarms and was not sure on 8 pages. Plain Patram did better: 15 lies and 2 false alarms. Separately, on 120 pages from the public ContractNLI benchmark we tried answering only when three questions agree. It was right on 40 of 120 pages and one plain question on 79 of 120, so we did not keep it.

**Speed and cost.** These are estimates for one T4 GPU, from the times of the easier papers. A paper with money in it takes about 30 seconds: 2.0 pages a minute, or $2.93 of GPU time for 1,000 pages. A simple form takes about 55 seconds, because each sentence is asked about too: 1.1 pages a minute, or $5.32 of GPU time for 1,000 pages. We use Google Cloud's list price of $0.35 an hour. Patram runs in 4-bit so that it fits. We have not yet measured what that costs in accuracy.
<!--/RESULTS-->

## What went wrong, and what we changed

The harder test gave three false alarms. In two, a note saying "This is not a power of attorney" made Patram call the form a power of attorney. In the third, Patram gave the advance as the sale price. We changed three rules.

Then we tested on 40 fresh papers, worded by a separate AI helper that was not shown our rules or questions. It went badly: Saakshi caught 10 of 20 lies and was not sure on 17 of the 40 papers, while Patram told what to look for caught 17. Our rules leaned on particular words, and new wording left them unsure.

So we redesigned the check. Shown a whole page, Patram often misses one bad sentence. Shown that sentence alone, it did much better on papers we had already seen, so Saakshi now asks about each sentence of a simple form. On test 4 the gain was small: 17 lies caught with this step, 15 without it. We fixed the new rules and saved them in the repo before Patram read a second set of 40 papers, worded by another helper.

## Limits

- Not yet tested with blind people. That is the next step, before anyone relies on it.
- The papers in our own tests are made up, and we wrote the harder ones ourselves along with the rules. The contract benchmark uses real contracts, but they are business contracts in English, not Indian household papers.
- It reads one page at a time, and speaks and reads English only.
- Papers outside ten common kinds get a lighter check.
- It is not legal advice.

## Check it

`python run_all.py` works out every number above from Patram's saved answers in about three seconds, without a GPU.
