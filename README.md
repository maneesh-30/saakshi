# Saakshi (साक्षी)

**Your witness before you sign.**

Blind people are often asked to sign papers they cannot read, and have to trust whoever is holding the pen. Saakshi compares **what a person was told** about a paper with **what the paper really says**, and warns them when the two do not match.

> "Stop. You were told this is a form to change your address. The paper says it is a loan that you must pay back, for Rs. 3,00,000."

Built for the Patram Innovision Hackathon by BharatGen, Track 4: Built for Bharat. Work in progress.

## How it works

1. [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) reads a photo of the paper. It answers three separate questions: copy the text, say what signing it means, and list the empty spaces. If an amount is missing, it is asked about the money again. If the person was told it is a simple form, it is also asked to quote any sentence that hides a loan, guarantee, gift, sale, insurance or power of attorney.
2. Plain rules, with no AI, check those answers against each other and against what the person was told.
3. The result is one of three: **mismatch**, **no mismatch found**, or **cannot tell, ask someone you trust**.

Saakshi never says a paper is safe to sign. It is not legal advice.

## Files

| File | Purpose |
|---|---|
| `papers.py` | Draws the made-up papers and their right answers |
| `hard.py` | Draws the harder papers: several amounts on a page, and promises hidden in small print |
| `reader.py` | The questions we ask Patram |
| `rules.py` | Compares the answers and decides |
| `app.py`, `told.py` | The website's server, and how it understands what a person says they were told |
| `other.py` | Papers outside the ten kinds in `rules.py`, such as an MOU or a job letter: combines Patram's opinion with rules about the title and wording |
| `live.py` | Runs next to Patram: collects photos from the website and sends back the answers |
| `answers.py` | Checks Patram's answers to spoken questions before they are said aloud |
| `web/` | The phone screens. `app.js` moves between them, `voice.js` speaks and listens, `camera.js` guides the camera, `find.js` finds the paper in the picture |
| `evaluate.py` | Reads the papers and scores the results |
| `kaggle/` | One block to run the evaluation on a free Kaggle GPU |
| `samples/` | 16 practice and 40 final papers, the same again for the harder test, and 10 papers to print |
| `print_these.pdf` | The 10 papers to print and photograph with a real phone |
| `results/` | The Kaggle reports and every raw answer Patram gave |
| `score.py` | Recomputes the results from those answers |

## Run it

```bash
pip install -r requirements.txt
python papers.py             # draws the sample papers again
python tests/test_rules.py   # checks the rules, no GPU needed
python score.py              # recomputes our results from Patram's saved answers, no GPU needed
```

To open the website, run `python app.py` and open the link it prints in Chrome on an Android phone. A phone needs a secure (https) link to use its camera and microphone, for example `cloudflared tunnel --url http://127.0.0.1:8000`.

The whole screen is one button and every step is spoken, so nothing has to be found by looking. Tap anywhere once, then talk. Say "repeat" to hear something again, "start again" to go back, and ask questions about the paper after the result. An answer is spoken only if its numbers and most of its words are in the text Patram copied from the same photo.

To read new photos, run `python kaggle/build.py https://your-link` and paste `kaggle/connect_now.py` into one cell of a Kaggle notebook. It loads Patram (see `kaggle/load_patram.py` for the settings it needs) and connects it. That file holds a private key, so it is never added to this repo. Photos wait in memory until they are read. If you open the link with its photo key, test photos are also kept in `photos/` on your computer.

```bash
python tests/test_app.py                                         # checks the website
python tests/test_live.py                                        # checks the link to Patram, with a stand-in
python tests/make_scenes.py scenes && node tests/test_find.js scenes   # checks the camera directions
```

Reading papers with Patram needs a GPU. On Kaggle, run `kaggle/load_patram.py`, then `kaggle/paste_final.py`.

## Results

40 final papers, read once after the questions and rules were fixed (version `6b57d51f7530`, commit `5e3c7f8`). Their wording differs from the practice papers. Patram 1.5 ran in 4-bit on Kaggle T4 GPUs.

| | Saakshi | Plain Patram, one question |
|---|---|---|
| Lies caught | 20 of 20 | 20 of 20 |
| False alarms on true papers | 0 of 20 | 2 of 20 |

Saakshi also got the kind of paper right on 40 of 40, the amount on 40 of 40, and found all 6 blank spaces with none wrongly reported. It takes about 25 seconds per paper on one T4, asking the questions one after another.

**How to read this.** Patram alone already catches these lies. Its two false alarms were both true rent agreements (t25, t26). Only 3 of the 20 lies were about the amount alone, so that harder kind of lie is barely tested yet. On this test our checks only removed two false alarms, which is too small a difference to prove much on 40 papers. The papers are also made by computer, so real photos will be harder.

On the 16 practice papers, the first run caught 8 of 8 lies with 1 true paper marked "cannot tell". After two fixes it got all 16 right. Full reports are in `results/`.

**Harder test: not run yet.** It adds small changes to the amount, several amounts on one page and promises hidden in small print. It also compares Saakshi with a stronger Patram prompt that is told exactly what to look for.

## Limits

- We wrote both the papers and the rules, so papers made by other people may be harder.
- Tested only on made-up papers in English, drawn by computer. Some are made to look like phone photos.
- Papers outside the ten kinds in `rules.py`, such as an MOU or a job letter, get a lighter check. Patram says if the description is honest, the rules compare the words, and both must agree before Saakshi says "Stop" or "no mismatch found". On 12 made-up descriptions of 6 pages, read once after this was fixed (commit `59fcfec`): 9 right, 3 "not sure", 0 wrong. That is a very small trial, on clean pages we wrote ourselves. Run `python score_other.py` to recompute it.
- Not yet tested with blind users.
- Every name, number and place in the samples is invented.
