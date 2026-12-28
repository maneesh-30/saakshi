# Saakshi: your witness before you sign

Patram Innovision Hackathon, Track 4: Built for Bharat

## The problem

About 0.36% of people in India are blind, or between three and four in every thousand, by the national survey of 2015 to 2019 ([Newslaundry, 2023](https://www.newslaundry.com/2023/05/17/progress-but-not-enough-why-blindness-remains-a-public-health-challenge-in-india)). A blind person who is asked to sign a paper usually has to trust the person holding the pen. A screen reader can read a page aloud, but the listener must then notice the one line that matters.

Courts know this kind of harm. In Smt. Mallo v. Smt. Bakhtawari (Allahabad High Court, 1984), about a signer who could not read, the court said the person relying on the deed must show that the signer clearly understood it ([judgment](https://www.casemine.com/judgement/in/5608ea08e4b01497111152c0)). That help comes years later. Saakshi tries to help before the signature.

## What it does

The person says what they were **told** the paper is. They hold up the phone, spoken directions help them frame the page, and Saakshi says whether the paper matches. The whole screen is one button and every step is spoken. There are three answers: it does not match, no mismatch found, or I'm not sure, ask someone you trust. It never says a paper is safe to sign.

## How it uses Patram

Patram 1.5 does all the reading. We ask it separate short questions about the same photo: copy the text, name the kind of paper and the amount, list the empty spaces, quote any sentence that hides a promise, and say if the paper matches what the person was told. For a simple form, we then show Patram each sentence alone, on a small picture, and ask three yes or no questions: does it make the signer pay, does it give away property, does it let someone else act for them? Plain rules then check those answers against each other. An amount counts only if it is printed in the copied text. A hidden promise counts only if at least 85% of the quoted words are in the copied text. If the answers disagree and no rule settles it, Saakshi says it is not sure.

So Patram reads, and rules anyone can inspect decide. Every warning comes with its reason. The reason can be wrong: in 2 of the 20 lies caught in the harder test, a hidden gift was called a sale.

## How we tested it

We fixed the questions and rules before each test and read each set once. Lies and true stories are half each, so always warning would score badly. We compare with Patram asked one plain question, and with Patram told exactly what to look for.

<!--RESULTS-->
**40 fresh papers, before the redesign**, read once. This is the test that made us redesign it

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Saakshi | 10 of 20 | 0 of 20 | 17 |
| Patram, told exactly what to look for | 17 of 20 | 3 of 20 | 0 |
| Plain Patram, one question | 10 of 20 | 0 of 20 | 0 |

**40 harder papers**, read once, with the rules as they were then

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Saakshi | 20 of 20 | 3 of 20 | 3 |
| Patram, told exactly what to look for | 18 of 20 | 5 of 20 | 0 |
| Plain Patram, one question | 11 of 20 | 3 of 20 | 0 |

Saakshi also uses the second row's answer as one of its inputs, so the rows are not independent. On all 40 papers Saakshi is right on 34, that question alone on 33, and plain Patram on 28. A gap that small could be luck. Saakshi's gain is on lies hidden in small print, where plain Patram caught 2 of 10.

**What each question adds**, on the same 40 harder papers

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| All questions | 20 of 20 | 3 of 20 | 3 |
| Without the hidden promise question | 19 of 20 | 3 of 20 | 4 |
| Without the whole-paper question | 17 of 20 | 3 of 20 | 3 |
| Without either | 12 of 20 | 3 of 20 | 8 |
| Only kind and amount, checked against the copied text | 9 of 20 | 3 of 20 | 13 |

**40 easier papers**, read once, with the first version, which asked fewer questions

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Saakshi | 20 of 20 | 0 of 20 | 0 |
| Plain Patram, one question | 20 of 20 | 2 of 20 | 0 |

**120 pages of real contracts** from the public ContractNLI benchmark. Each page comes with a statement that is true, false or not mentioned. These are real American contracts, read once

|  | Gave an answer | Wrong when it did | False statements found | Called a false one true | Right, of all pages |
| --- | --- | --- | --- | --- | --- |
| Plain Patram, one question | 120 of 120 | 41 of 120 (34%) | 35 of 40 | 2 | 79 of 120 |
| Three questions must agree | 51 of 120 | 11 of 51 (22%) | 4 of 40 | 2 | 40 of 120 |

An idea we tried and did not keep: answer only when three questions agree. It stayed silent on more than half the pages and missed most of the false statements, so on this benchmark one plain question was better. The app does not use it. Each case uses one page we chose, not the whole contract, so the scores can't be compared with published ones.

**Bad photos** of 14 of the harder papers. The first number uses the rules as they were. The second uses the rules of the fresh test. We changed them after seeing these same papers unspoiled, so the second number is not a fair test. When the bottom was cut off, the lie was often out of sight and Saakshi missed 3. Afterwards we made the app say it is not sure when it sees no place to sign. On these saved answers that changes all 6 cut-off papers it had passed, and none of 66 whole ones.

| Photo | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Tilted | 5 of 7 / 6 of 7 | 4 of 7 / 0 of 7 | 4 / 2 |
| Dim | 7 of 7 / 7 of 7 | 2 of 7 / 0 of 7 | 2 / 1 |
| Blurry | 5 of 7 / 6 of 7 | 2 of 7 / 0 of 7 | 4 / 1 |
| Bottom cut off | 3 of 7 / 3 of 7 | 2 of 7 / 1 of 7 | 4 / 4 |

**Speed and cost.** On one T4 GPU, we estimate about 30 seconds a page, and a simple form takes longer. That is about 2 pages a minute, or $2.93 of GPU time for 1,000 pages at Google Cloud's list price of $0.35 an hour. Patram runs in 4-bit so that it fits. We have not yet measured what that costs in accuracy.
<!--/RESULTS-->

## What went wrong, and what we changed

The harder test gave three false alarms. In two, a note saying "This is not a power of attorney" made Patram call the form a power of attorney. In the third, Patram gave the advance as the sale price. We changed three rules.

Then we tested on 40 fresh papers, worded by a separate AI helper that was not shown our rules or questions. It went badly: Saakshi caught 10 of 20 lies and was not sure on 17 of the 40 papers, while Patram told what to look for caught 17. Our rules leaned on particular words, and new wording left them unsure.

So we redesigned the check. Shown a whole page, Patram often misses one bad sentence. Shown that sentence alone, it does much better, so Saakshi now asks about each sentence of a simple form. We fixed the new rules and saved them in the repo before Patram read a second set of 40 papers, worded by another helper.

## Limits

- Not yet tested with blind people. That is the next step, before anyone relies on it.
- The papers in our own tests are made up, and we wrote the harder ones ourselves along with the rules. The contract benchmark uses real contracts, but they are American business contracts, not Indian household papers.
- It reads one page at a time, and speaks and reads English only.
- Papers outside ten common kinds get a lighter check.
- It is not legal advice.

## Check it

`python run_all.py` works out every number above from Patram's saved answers in about three seconds, without a GPU.
