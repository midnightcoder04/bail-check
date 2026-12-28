# Bail Check: catching the paperwork errors that hold up bail

Patram Innovision Hackathon, Track 4 (Built for Bharat)

## Problem

In 2025 the Supreme Court of India ordered Rs 5 lakh in interim compensation for a man held 28 days after bail because a sub-section was missing from his release papers ([LiveLaw](https://www.livelaw.in/top-stories/supreme-court-slams-up-govt-for-not-releasing-prisoner-over-clerical-omission-in-bail-order-5-lakh-interim-compensation-295703)). The bail order must match a police First Information Report (FIR) that is often handwritten. A clerk can't catch an error that nobody flags. An advocate we asked agreed that this problem has happened in the past.

Bail Check is for district legal aid offices. It reads both papers, compares police station, FIR number, year and offence sections, and drafts a correction request. Sureties and bail conditions keep far more people in jail than typing errors do, so it also lists what is still to be met.

## Approach

**Patram1.5-7B reads both papers.** A small model (Qwen3.5-4B) only cross-checks it, and plain code does the comparing.

- **Prompts that choose the region (OCR 3.0).** Patram gets one narrow question per enlarged crop: the header, the action line, the round station stamp.
- **Two places, one fact.** The form states the offences twice. Patram reads both, and code aligns the readings and rejects sections that don't exist in law.
- **Abstention.** Direct questions allow "I don't know". Asked for every field at once, Patram made up 56 of 132 hidden fields. Asked directly, it made up 6.
- **Accept or ask.** A value is accepted only if Patram's two readings agree or Qwen confirms it. Anything else goes to a person and is never compared silently.
- **Lookalikes.** If two values differ only by a common misreading (498A and 498), the app shows both papers side by side and makes no claim.

## Results

We trained no model. Rules were fixed on 53 development reports before the tests, plus how often each section appears in 153 further reports. None of these are in the test set. `python evaluate_all.py` prints every result in this section.

**146 real handwritten FIRs** ([ICDAR 2023 dataset](https://github.com/LegalDocumentProcessing/FIR_Dataset_ICDAR2023)), full-size Patram, scored once:

| | Patram asked once | Bail Check |
|---|---|---|
| Police station right | 70 (48%) | 130 (89%) |
| Year right | 142 (97%) | 145 (99%) |
| FIR number right | 107 (73%) | 139 (95%) |
| All offence sections right | 72 (49%) | 121 (83%) |
| **Station, year and sections all right** | **34 (23%)** | **107 (73%)** |
| Accepted in full, but wrong | 46 of 80 | 11 of 106 |
| All four fields right | 26 (18%) | 103 (71%) |

The gain from 23% to 73% is far beyond chance (p < 0.001). 40 of the 146 reports go to a person, or 80 when the FIR number is included. With the same method, Qwen alone got 98 reports fully right, GLM-OCR 12 and Tesseract 0. The station and year prompts were built for Patram and Qwen, so GLM-OCR's fair comparison is sections: 102 against Patram's 121.

**The full check.** We paired each real report with a made-up bail order and planted a mistake in half of them:

| | Patram asked once | Bail Check |
|---|---|---|
| 73 pairs that agree: false alarm | 40 | 8 |
| 73 pairs that agree: sent to a person or shown side by side | 21 | 36 |
| 73 planted mistakes: named | 60 | 50 |
| 73 planted mistakes: sent to a person or shown side by side | 12 | 22 |
| 73 planted mistakes: missed | 1 | 1 |

Bail Check names fewer mistakes because it won't claim a mismatch from a value it hasn't confirmed. Those go to a person. It named a mismatch that wasn't there in 12 of the 146 pairs, against 65.

**Our own made-up pages**, 8-bit Patram, the version in the app:

| | Patram asked once | Bail Check |
|---|---|---|
| 20 pairs, script-font handwriting: every value right | 11 | 18 |
| 10 pairs, real handwriting: every value right | 4 | 9 |
| Accepted values right (both sets) | 273 of 283 | 282 of 283, plus one crossed-out line (see below) |
| Planted mistakes named (both sets, 17 visible) | 17 | 17 |
| Mismatches named where the papers agree | 5 | 1 |
| 10 pairs under the new criminal law (BNS), script font: every value right | 2 | 9 |

On the BNS pages every value Bail Check accepted was right (96 of 96, against 85 of 92). Of 7 planted mistakes it named 2, showed 2 side by side and sent 3 to a person. Patram asked once named 4, but dropped the bracketed sub-sections from most reports.

**Compression.** The first three rows are 53 development reports:

| | Full size | 8-bit | 4-bit |
|---|---|---|---|
| All offence sections right | 47 | 46 | 44 |
| Accepted, and right | 32 of 32 | 31 of 32 | 30 of 30 |
| Police station right | 45 | 45 | 45 |
| Real handwriting, whole pipeline: pairs with every value right | not run | 9 of 10 | 10 of 10 |
| Patram's time per report (median of 6 reports) | 59 s | 74 s | 51 s |
| Memory once loaded | 15.5 GB, two cards | 9.1 GB | 6.2 GB |

At 4-bit the real-handwriting set cost Rs 1,430 per 1,000 pages, against Rs 1,970 at 8-bit. One pair is too small a gap to call 4-bit better, and it got fewer section lists right on real reports.

**Speed and cost**, whole pipeline on 2 x Tesla T4: about 0.5 pages a minute, or 3 to 3.5 minutes per report and 1 minute per order. 1,000 pages cost Rs 1,970 to Rs 2,220 before tax, or about Rs 2 a page. That uses Rs 30 an hour per T4, server included, at [E2E Networks](https://www.e2enetworks.com/pricing) in India (list price, 28 December 2026). One 24 GB card could cost less, but we haven't tested that.

## What failed

- **"Accepted" is not certain.** About 1 in 10 real reports accepted in full had an error, because both models can make the same mistake.
- **Patram's lead over Qwen is small.** On whole reports it could be chance (107 against 98, p = 0.15). On sections it is modest (p = 0.04). Its clear advantage is honesty: 6 made-up fields of 132 against Qwen's 40.
- **Patram is over-cautious.** It refused 23 of 69 readable fields, so a refusal never overrides a value that its other readings confirm. Some readable values still go to a person.
- **It corrects what it copies.** On 60 photos of students' maths, a plain copy kept only 24 of 40 mistakes. We dropped a homework checker for this reason.
- **It read our own 498A as 498.** We added the side-by-side rule after seeing that error, using only slips from the development reports.
- **It accepted a crossed-out line.** On one handwritten page the sections were scribbled over, and the app accepted "224/186" and raised a false alarm. Patram had marked that text illegible, but our rules ignored the mark. We added a rule after scoring; the table shows the first score, and `evaluate_all.py` prints both.

## Limits and next steps

- We tested one form, from one police district, in English. Other forms need their own crops.
- All bail orders are made up, since real ones aren't public. The new criminal law (BNS) was tested only on made-up pages.
- Two sets use script fonts. The third is a team member's handwriting, photographed and placed on blank forms digitally.
- The advocate, who saw the result screen, told us we had called the FIR number the "case number", which is a separate number given by the court. We renamed it, and a number the order doesn't label as the FIR or P.S. case number now goes to a person. That rule is tested only on edited readings, because no test order had both numbers.
- No legal aid office has used it yet. That is the next step, followed by more states' forms, Hindi and Bengali, and one faster GPU.

The FIR dataset's licence (MIT text) allows this use. We removed names, left out sexual-offence cases, and keep uploads on the user's machine.
