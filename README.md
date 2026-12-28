# Saakshi (साक्षी)

**Your witness before you sign.**

A blind person who is asked to sign a paper usually has to trust whoever is holding the pen. Saakshi compares **what a person was told** about a paper with **what the paper really says**, and warns them when the two do not match.

> "Stop. You were told this is a form to change your address. The paper says it is a loan that you must pay back, for Rs. 3,00,000."

Built for the Patram Innovision Hackathon by BharatGen, Track 4: Built for Bharat.

[![The film: the word Saakshi in red on a table, with dark glasses, a white cane and a pen](docs/film.jpg)](docs/film.mp4)

**For judges**

- [Watch the film](docs/film.mp4), two and a half minutes, narrated and captioned, with a recording of the real app
- [Read the write-up](docs/saakshi-writeup.pdf), two pages
- Open `docs/index.html` in a browser to try eight test papers. It needs no Patram and no server
- Run `python run_all.py` to work out every result again from Patram's saved answers. It takes a few seconds and needs no GPU

## How it works

1. [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) reads a photo of the paper. It answers four separate questions: copy the text, say what signing it means, list the empty spaces, and say if the whole paper matches what the person was told. If an amount is missing, it is asked about the money again. If the person was told it is a simple form, it is also asked to quote any sentence that hides a promise (used now only if the next step fails). Then it is shown each sentence alone, on a small picture, and asked if that sentence makes the signer pay, gives property away, or lets someone else act for them.
2. Plain rules, with no AI, check those answers against each other and against what the person was told.
3. The result is one of three: **mismatch**, **no mismatch found**, or **cannot tell, ask someone you trust**.

Saakshi never says a paper is safe to sign. It is not legal advice.

## Files

| File | Purpose |
|---|---|
| `papers.py` | Draws the made-up papers and their right answers |
| `hard.py` | Draws the harder papers: several amounts on a page, and promises hidden in small print |
| `reader.py` | The questions we ask Patram |
| `each.py` | Asks Patram about a simple form one sentence at a time |
| `rules.py` | Compares the answers and decides |
| `app.py`, `told.py` | The website's server, and how it understands what a person says they were told |
| `other.py` | Papers outside the ten kinds in `rules.py`, such as an MOU or a job letter: combines Patram's opinion with rules about the title and wording |
| `live.py` | Runs next to Patram: collects photos from the website and sends back the answers |
| `answers.py` | Checks Patram's answers to spoken questions before they are said aloud |
| `web/` | The phone screens. `app.js` moves between them, `voice.js` speaks and listens, `camera.js` guides the camera, `find.js` finds the paper in the picture |
| `evaluate.py` | Reads the papers and scores the results |
| `kaggle/` | One block to run the evaluation on a free Kaggle GPU |
| `samples/` | 16 practice and 40 final papers, the same again for the harder test, two sets of 40 fresh papers, and 10 papers to print |
| `print_these.pdf` | The 10 papers to print and photograph with a real phone |
| `results/` | The Kaggle reports and every raw answer Patram gave |
| `run_all.py` | Recomputes every result from those answers |
| `fresh.py`, `bad_photos.py`, `real_papers.py`, `benchmark/` | The fresh papers, the spoiled photos, 30 real contracts and the public contract benchmark |
| `rules_first.py`, `rules_second.py`, `rules_third.py` | The rules as they were when the harder test and the two fresh tests were read |
| `make_page.py`, `docs/` | Builds the judges' page from the saved answers |
| `WRITEUP.md` | The two-page write-up |

## Run it

```bash
pip install -r requirements.txt
python papers.py             # draws the sample papers again
python tests/test_rules.py   # checks the rules, no GPU needed
python run_all.py            # recomputes every result from Patram's saved answers, no GPU needed
```

To open the website, run `python app.py`. A phone needs a secure (https) link to use its camera and microphone, so also run, for example, `cloudflared tunnel --url http://127.0.0.1:8000`, and open the https link it prints in Chrome on an Android phone.

For a more natural voice, run `python voice.py` once and paste a [Gnani](https://docs.gnani.ai) key. This is optional. Everything Saakshi says is then sent to Gnani, including words read from the paper. Without a key, or if Gnani fails, the phone's own voice speaks.

The whole screen is one button and every step is spoken, so nothing has to be found by looking. Tap anywhere once, then talk. Say "repeat" to hear something again, "start again" to go back, and ask questions about the paper after the result. An answer is spoken only if its numbers and most of its words are in the text Patram copied from the same photo.

To read new photos, run `python kaggle/build.py https://your-link` and paste `kaggle/connect_now.py` into one cell of a Kaggle notebook. It loads Patram (see `kaggle/load_patram.py` for the settings it needs) and connects it. That file holds a private key, so it is never added to this repo. Photos wait in memory until they are read. The link `app.py` prints ends in `?k=` and a key. Opened with that key, the website also keeps every photo in `photos/` on your computer. Leave the key out to keep none.

```bash
python tests/test_app.py                                         # checks the website
python tests/test_live.py                                        # checks the link to Patram, with a stand-in
python tests/make_scenes.py scenes && node tests/test_find.js scenes   # checks the camera directions
```

Reading papers with Patram needs a GPU. On Kaggle, run `kaggle/load_patram.py`, then `kaggle/paste_final.py`.

## Results

<!--RESULTS-->
**40 new papers, after the redesign**, read once, with the rules fixed beforehand

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Saakshi | 17 of 20 | 4 of 20 | 8 |
| Patram, told exactly what to look for | 19 of 20 | 9 of 20 | 0 |
| Plain Patram, one question | 10 of 20 | 4 of 20 | 0 |

Saakshi missed 0 lies outright: the ones it did not catch, it was not sure about. On all 40 papers it is right on 28, plain Patram on 26, and Patram told what to look for on 30. Gaps that small could be luck. Three of the four false alarms came from one honest note, that nobody signing becomes a guarantor. We then removed the question that was fooled by it. On these same answers that gives 17 of 20 lies caught, 1 of 20 false alarms and 8 not sure, but we had already seen them, so it is not a fair test.

**What each question adds**, on the same 40 papers

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| All questions | 17 of 20 | 4 of 20 | 8 |
| Without asking about each sentence | 15 of 20 | 4 of 20 | 9 |
| Without the hidden promise question | 17 of 20 | 1 of 20 | 8 |
| Without the whole-paper question | 13 of 20 | 3 of 20 | 11 |
| Without either | 13 of 20 | 0 of 20 | 11 |
| Only kind and amount, checked against the copied text | 7 of 20 | 0 of 20 | 14 |

**40 fresh papers, before the redesign**, read once. This is the test that made us redesign it

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Saakshi | 10 of 20 | 0 of 20 | 17 |
| Patram, told exactly what to look for | 17 of 20 | 3 of 20 | 0 |
| Plain Patram, one question | 10 of 20 | 0 of 20 | 0 |

**30 real contracts through the app's own check.** The first page of each, half told truly and half with a lie. All are non-disclosure agreements, so this is one kind of paper, and the lies are about the kind of paper only

|  | Lies caught | False alarms | Not sure |
| --- | --- | --- | --- |
| Saakshi | 9 of 15 | 0 of 15 | 8 |
| Plain Patram, one question | 15 of 15 | 2 of 15 | 0 |

Plain Patram did better here: it was right on 28 of 30 pages. Saakshi gave 0 false alarms, but it was not sure on 8 pages, often because it could not work out the kind of paper, and it warned about only 9 of the 15 lies. We have not changed the rules since. Email addresses are removed from the saved answers.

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

**120 pages of real contracts** from the public ContractNLI benchmark. Each page comes with a statement that is true, false or not mentioned. These are real business contracts, read once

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

**Speed and cost.** These are estimates for one T4 GPU, from the times of the easier papers. A paper with money in it takes about 30 seconds: 2.0 pages a minute, or $2.93 of GPU time for 1,000 pages. A simple form takes about 55 seconds, because each sentence is asked about too: 1.1 pages a minute, or $5.32 of GPU time for 1,000 pages. We use Google Cloud's list price of $0.35 an hour. Patram runs in 4-bit so that it fits. We have not yet measured what that costs in accuracy.
<!--/RESULTS-->

## Limits

- We wrote both the rules and most of the papers, so papers made by other people may be harder.
- The app itself was tested only on made-up papers in English, drawn by computer. Some are made to look like phone photos.
- Papers outside the ten kinds in `rules.py`, such as an MOU or a job letter, get a lighter check. The rules compare what the person said with the title and the text, and Patram says if the description is honest. If the title is a different kind of paper and nothing they said is on the page, Saakshi warns them. If the signs point both ways, it says it is not sure. On 12 made-up descriptions of 6 pages, read once after this was fixed (commit `59fcfec`): 9 right, 3 "not sure", 0 wrong. That is a very small trial, on clean pages we wrote ourselves. Run `python score_other.py` to recompute it.
- Not yet tested with blind users.
- Every name, number and place in the samples is invented.
