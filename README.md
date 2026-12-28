# Saakshi (साक्षी)

**Your witness before you sign.**

Blind people are often asked to sign papers they cannot read, and have to trust whoever is holding the pen. Saakshi compares **what a person was told** about a paper with **what the paper really says**, and warns them when the two do not match.

> "Stop. You were told this is a form to change your address. The paper says it is a loan that you must pay back, for Rs. 3,00,000."

Built for the Patram Innovision Hackathon by BharatGen, Track 4: Built for Bharat. Work in progress.

## How it works

1. [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) reads a photo of the paper. It answers three separate questions: copy the text, say what signing it means, and list the empty spaces. If an amount is missing, it is asked about the money again.
2. Plain rules, with no AI, check those answers against each other and against what the person was told.
3. The result is one of three: **mismatch**, **no mismatch found**, or **cannot tell, ask someone you trust**.

Saakshi never says a paper is safe to sign. It is not legal advice.

## Files

| File | Purpose |
|---|---|
| `papers.py` | Draws the made-up papers and their right answers |
| `reader.py` | The questions we ask Patram |
| `rules.py` | Compares the answers and decides |
| `evaluate.py` | Reads the papers and scores the results |
| `kaggle/` | One block to run the evaluation on a free Kaggle GPU |
| `samples/` | 16 practice papers and 40 final test papers |

## Run it

```bash
pip install -r requirements.txt
python papers.py             # draws the sample papers again
python tests/test_rules.py   # checks the rules, no GPU needed
```

Reading papers with Patram needs a GPU. On Kaggle, load Patram 1.5 into `readers` (one `ask(image, prompt, limit)` function per GPU), then run `kaggle/paste_final.py`.

## Results so far

First run on the 16 practice papers, with Patram 1.5 in 4-bit on two T4 GPUs: all 8 lies caught, no false alarms, and 1 true paper marked "cannot tell". We used this run to fix two mistakes, so it is not a final score. The 40 final papers have different wording and are scored separately.

## Limits

- Tested only on made-up papers in English, drawn by computer. Some are made to look like phone photos.
- Not yet tested with blind users.
- Every name, number and place in the samples is invented.
