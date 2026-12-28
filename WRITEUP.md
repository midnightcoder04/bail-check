# Bail Check: catching the paperwork errors that hold up bail

Patram Innovision Hackathon, Track 4 (Built for Bharat). Code: [github.com/midnightcoder04/bail-check](https://github.com/midnightcoder04/bail-check)

## The problem

A bail order must match the police First Information Report (FIR), which is often handwritten. When it doesn't, a person who has been granted bail can stay in jail:

- **2020, Allahabad High Court:** a man was held about 8 months after bail because the order left out his middle name ([Scroll](https://scroll.in/latest/981881/allahabad-hc-pulls-up-up-police-after-man-held-for-8-months-as-bail-order-didnt-have-his-full-name)).
- **2025, Supreme Court:** a jail held a man 28 days past his release order, citing a missing sub-section: 5 instead of 5(1). The Court ordered Rs 5 lakh in interim compensation ([Supreme Court Observer](https://www.scobserver.in/journal/supreme-court-grants-%E2%82%B95-lakhs-compensation-for-delay-in-prisoners-release-after-bail/), [LiveLaw](https://www.livelaw.in/top-stories/supreme-court-slams-up-govt-for-not-releasing-prisoner-over-clerical-omission-in-bail-order-5-lakh-interim-compensation-295703)).
- **2026, Madhya Pradesh High Court:** a typing slip left one of six sections out of a bail order. The papers were sent back, and the man spent about 12 more days in jail ([The Sootr](https://thesootr.com/state/madhya-pradesh/accused-remained-jail-12-days-after-bail-high-court-says-babu-judge-11203288)).

Most delays have other causes. In 2023 the Supreme Court recorded 5,000 undertrials in jail despite bail, many over bonds or other cases ([order](https://www.livelaw.in/pdf_upload/re-policy-strategy-for-grant-of-bail-456833.pdf)). So Bail Check, made for legal aid offices, does two jobs. It compares the police station, FIR number, year and offence sections and drafts a correction request, and it lists the bond, sureties and conditions still to be met.

**Feedback from Advocate Gaurav**, who saw the result screen. He agreed this problem has happened in the past. He told us we had called the FIR number the "case number", which the court gives separately, so we renamed it. A number the order doesn't clearly label now goes to a person. He sees potential in it as part of a verification system that makes legal papers easy for ordinary people to analyse, with steps they can act on. Each result now separates what needs action from what doesn't, marks the required steps, and explains common offences in plain words.

## Approach

**Patram1.5-7B reads both papers.** A small model (Qwen3.5-4B) only cross-checks it, and plain code compares.

- **Prompts that choose the region (OCR 3.0).** One narrow question per enlarged crop: header, action line, station stamp.
- **Two places, one fact.** The form states the offences twice. Patram reads both, and code rejects sections that don't exist in law.
- **Abstention.** Asked for every field at once, Patram made up 56 of 132 hidden fields. Asked directly, with "I don't know" allowed, it made up 6.
- **Accept or ask.** A value is accepted only if Patram's two readings agree or Qwen confirms it. The rest go to a person. Lookalikes such as 498A and 498 are shown side by side.

## Results

`python evaluate_all.py` prints these scores from saved readings (our own documents in three sets, added up here). We trained no model. Rules were fixed on 53 development reports, plus how often each section appears in 153 others. None are in the test set.

**Public benchmark:** 146 real handwritten FIRs ([ICDAR 2023](https://github.com/LegalDocumentProcessing/FIR_Dataset_ICDAR2023)), full-size Patram, scored once. To test the comparison, we built a typed bail order for each. The report's real station, FIR number, year and offences went into the fields of a court-order layout, with fictional names, dates and bond. We gave the pages the look of a scan, photocopy or phone photo, and planted one mistake in half.

| | Patram asked once | Bail Check |
|---|---|---|
| Police station right | 70 (48%) | 130 (89%) |
| FIR number right | 107 (73%) | 139 (95%) |
| Year right | 142 (97%) | 145 (99%) |
| All offence sections right | 72 (49%) | 121 (83%) |
| **Station, year and sections all right** | **34 (23%)** | **107 (73%)** |
| Accepted in full, but wrong | 46 of 80 | 11 of 106 |
| 73 pairs that agree: false alarm | 40 | 8 |
| 73 pairs that agree: shown to a person | 21 | 36 |
| 73 planted mistakes: named | 60 | 50 |
| 73 planted mistakes: shown to a person | 12 | 22 |
| 73 planted mistakes: missed | 1 | 1 |

Bail Check names fewer mistakes because it won't claim one from a value it hasn't confirmed. The gain from 23% to 73% is far beyond chance (p < 0.001). With the same method, Qwen alone got 98 reports fully right. GLM-OCR got 102 section lists right against Patram's 121, and Tesseract 0.

**Our own documents:** 40 pairs (80 pages), read by 8-bit Patram. We filled the fields of the police form and a court-order layout with fictional cases. In 10 reports the writing is a person's own, photographed on paper and placed on the form. The other 30 use handwriting fonts, and 6 of those use the new criminal law (BNS).

| Right, of those readable | Station | FIR number | Year | Sections | Bond | Sureties |
|---|---|---|---|---|---|---|
| Reports: asked once | 25 of 40 | 34 of 40 | 37 of 37 | 25 of 36 | | |
| Reports: Bail Check | 40 of 40 | 40 of 40 | 37 of 37 | 34 of 36 | | |
| Orders: Bail Check | 38 of 40 | 40 of 40 | 40 of 40 | 40 of 40 | 40 of 40 | 40 of 40 |

Every value was right in 36 of 40 pairs, against 17 when asked once.

**Compression.** The first three rows are the 53 development reports:

| | Full size | 8-bit | 4-bit |
|---|---|---|---|
| All offence sections right | 47 | 46 | 44 |
| Police station right | 45 | 45 | 45 |
| Accepted, and right | 32 of 32 | 31 of 32 | 30 of 30 |
| Real handwriting: pairs with every value right | 10 of 10* | 9 of 10 | 10 of 10 |
| Patram's time per report (median) | 59 s | 74 s | 51 s |
| Memory once loaded | 15.5 GB, two cards | 9.1 GB | 6.2 GB |

\*Run by hand on a separate PC. Its readings aren't in the repo, so the script doesn't print this figure. The README has the command to repeat it.

## Speed, and a cost legal aid can pay

On 2 x Tesla T4 at 8-bit, the whole pipeline reads about 0.5 pages a minute: 3 to 3.5 minutes per report and 1 per order.

| Price source (28 December 2026, before tax) | Two T4s, per hour | 1,000 pages | One case (2 pages) |
|---|---|---|---|
| [E2E Networks](https://www.e2enetworks.com/pricing), India: Rs 30 per T4, server included | Rs 60 | Rs 1,970 to 2,220 | about Rs 4 |
| The same at 4-bit (real-handwriting set) | Rs 60 | Rs 1,430 | about Rs 3 |
| Google Cloud: [$0.35 per T4](https://www.thundercompute.com/blog/nvidia-t4-pricing) and a small server | about Rs 83 | Rs 2,730 to 3,070 | about Rs 6 |

For scale, Delhi's legal services authority pays a panel lawyer [Rs 1,350 per bail application](https://cdnbbsr.s3waas.gov.in/s395b7a6d9a47c56ff9118bb45379fc884/uploads/2025/08/202508011960783529.pdf) in a magistrate's court. Rs 4 is about 0.3% of that. An office can try it free on Kaggle's GPUs.

## What failed

- **"Accepted" is not certain.** About 1 in 10 real reports accepted in full had an error, because both models can make the same mistake.
- **Patram's lead over Qwen is small.** On whole reports it could be chance (107 against 98, p = 0.15). Its clear advantage is honesty: 6 made-up fields of 132, against Qwen's 40. But it also refused 23 of 69 readable fields.
- **It read our 498A as 498, and accepted a crossed-out line.** We added a rule for each after seeing the error. Neither changes the counts for our own documents above.
- **It corrects what it copies.** On 60 photos of students' maths it kept only 24 of 40 mistakes, so we dropped a homework checker.

## Limits and next steps

We tested one form, from one police district, in English. We had no real bail orders to test on, so every order is one we built as described above. The BNS pages are fictional cases too. The FIR number rule was tested only on edited readings. Names aren't compared yet, so the 2020 error would be missed. No legal aid office has used it yet. Next: a legal aid trial, name checks, more states' forms, Hindi and Bengali, and the wider verification tool Advocate Gaurav described.

The dataset's licence (MIT text) allows this use. We removed names and left out sexual-offence cases. Uploads stay on the user's machine.
