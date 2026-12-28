# Bail Check

**Reads a handwritten police report and the bail order, and shows what could hold up release. It tells you when it is not sure.**

**[Open the live site](https://midnightcoder04.github.io/bail-check/)** to try the eight sample cases in your browser. Nothing to install.

In 2025 the Supreme Court of India ordered Rs 5 lakh in interim compensation for a man who stayed in jail 28 days after bail because a sub-section was missing from his release papers ([LiveLaw](https://www.livelaw.in/top-stories/supreme-court-slams-up-govt-for-not-releasing-prisoner-over-clerical-omission-in-bail-order-5-lakh-interim-compensation-295703)). A clerk can't catch an error that nobody flags. Advocate Gaurav, who saw the result screen, agreed that this problem has happened in the past, and sees potential in it as part of a verification system that makes legal papers easy for ordinary people to understand and act on. Bail Check compares the police station, FIR number, year and offence sections on both papers, down to the sub-section, and drafts a request to correct the order.

![The app's result for a sample case with fictional details: section 506 is in the handwritten police report but missing from the bail order.](docs/app.jpg)

It is made for district legal aid offices. Most people who stay in jail after getting bail are held up by sureties and bail conditions, not typing errors, so it also lists the bond, sureties and conditions still to be met.

Patram Innovision Hackathon, Track 4 (Built for Bharat). Patram1.5-7B does the document reading.

## Try it without a GPU

The [live site](https://midnightcoder04.github.io/bail-check/) has the same eight cases with their saved readings. Uploads are off there, because reading new pages needs a GPU. To run it on your own computer:

```bash
pip install pillow
python app.py
```

Open http://localhost:8765 and pick a case. The eight sample cases are fictional, filled into the fields of the police form and a court-order layout. Their readings came from Patram on two Tesla T4 cards and were saved.

## Read your own pages

You need two 16 GB GPUs and [access to Patram](https://huggingface.co/bharatgenai/Patram1.5-7B). The easiest way is Kaggle's free 2 x T4 machine: [open the notebook there](https://kaggle.com/kernels/welcome?src=https://github.com/midnightcoder04/bail-check/blob/main/run_on_kaggle.ipynb) and follow its three steps. It is also in this repo as [`run_on_kaggle.ipynb`](run_on_kaggle.ipynb).

On your own machine:

```bash
export HF_TOKEN=...            # an account with access to Patram
bash setup_gpu.sh              # Patram and the second model need different transformers versions
bash run_gpu.sh --live         # the app, now with uploads (JPG, PNG or PDF)
bash run_gpu.sh --pages report.jpg order.jpg     # or print the result for two pages
```

Reading one case takes about four minutes on two T4s. Pages stay on your machine. At Indian cloud prices for two T4s (Rs 60 an hour before tax), it costs about Rs 2 a page.

## Reproduce the numbers

```bash
pip install -r requirements.txt
python evaluate_all.py
```

This prints every result in [WRITEUP.md](WRITEUP.md) from the saved readings in a few seconds. It leaves out two figures: the student-maths copying test, which was an earlier idea, and the full-size result on real handwriting (10 of 10 pairs), which was run by hand on a separate PC without its readings being added here. `--read` reads our own pages again on your GPUs.

To repeat that full-size run, after `setup_gpu.sh`:

```bash
PATRAM_PYTHONPATH="$PWD/.patram_libs" python evaluate.py --set hand --read --bits 0 --saved answers_0.json
```

## How it works

1. **Patram reads each value several ways.** It gets narrow questions on enlarged crops, plus full copies. The offences are written in two places on the form, so it reads both.
2. **Plain code combines the readings** and rejects section numbers that don't exist.
3. **Every value gets a status.** *Accepted* means Patram read the same list in both places, or a second small model (Qwen3.5-4B) agrees. Otherwise it is *Check this*, or *Not readable* when Patram answers "I don't know" to a direct question. On screen, both appear under **Action needed** as *Confirm*, and **Show readings** lists every reading behind a value.
4. **The two papers are compared.** A value nobody confirmed is never compared. When the two numbers are easy to confuse in handwriting, such as 498A and 498, you see both papers side by side instead of a claim that they differ.

| File | What it does |
|---|---|
| `core/` | The reading rules and prompts, frozen before the final test |
| `reader.py` | Turns the readings into values with a status |
| `release.py`, `law.json` | Compares the papers, drafts the request, explains the sections |
| `app.py`, `static/`, `worker.py` | The app and the two model processes |
| `evaluate_all.py` | Prints every number |
| `benchmark/` | Saved readings and answer key for the 146 real reports, and `freeze.txt`, our log of what was fixed when |
| `own/`, `hand/`, `new/` | The 40 pairs we built, with answers |
| `make_*.py`, `place_hand.py` | How those pages were made |

## Know its limits

- **"Accepted" does not mean certain.** About 1 in 10 of the real reports accepted in full still had an error. Always compare with the page.
- It was built and tested on one form: the West Bengal FIR form from the Bidhannagar police district. Elsewhere, choose "Somewhere else" and the station will always go to a person.
- English only.
- The new law (BNS) and bracketed sub-sections were tested only on pages we built.
- We had no real bail orders to test on. Every order is one we built, as described below.
- The FIR number ("P.S. Case No." on West Bengal orders) is not the court's own case number. If the order doesn't clearly label the number, a person has to confirm it.
- This is a reading aid, not legal advice. Free legal aid in India: call 15100 (NALSA).

## How the test documents were made

| Set | Police report | Bail order |
|---|---|---|
| 146 public reports | Real handwritten FIRs from the ICDAR 2023 dataset | Built by us. The report's real station, FIR number, year and offences are typed into a court-order layout. Names, dates and bond are fictional. Half carry one planted mistake |
| `own/`, 20 pairs | The police form, filled in with fictional details in handwriting fonts. Some fields are smudged or left blank on purpose | The same fictional details, typed into the court-order layout |
| `hand/`, 10 pairs | Fictional details written by a person on paper, photographed, and placed on the form | As above |
| `new/`, 10 pairs | As `own/`, with the new law (BNS) in 6 and other Acts and lookalike sections in 4 | As above |

Our pages were also given the look of a scan, a photocopy or a phone photo. Each one says it is a specimen.

## Data and privacy

- The public benchmark is the [ICDAR 2023 FIR dataset](https://github.com/LegalDocumentProcessing/FIR_Dataset_ICDAR2023) by Chakraborty, Harit and Ghosh. Its licence is the MIT text, which allows any use if the notice is kept, so the notice and citation are in [`benchmark/DATASET_LICENSE.txt`](benchmark/DATASET_LICENSE.txt). The images are not copied here. They name real people, so the saved readings here keep only the scored fields.
- We trained no model. The rules were tuned on 53 reports and tested on 146 others. The code that combines readings also uses how often each offence section appears in 153 further reports, which are in neither group.
- We left out sexual-offence cases.
- Every name and event in `samples/`, `own/`, `hand/` and `new/` is invented. The writing in `hand/` is a team member's own, photographed on plain paper and placed onto blank forms digitally.

## Licence

Code: MIT. Answer key and saved readings from the FIR dataset: see `benchmark/DATASET_LICENSE.txt`. Patram1.5-7B: Apache 2.0. See each model's page for its terms.
