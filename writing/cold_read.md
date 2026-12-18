# Cold read — revised manuscript PDF

**Verdict:** FIX-THEN-SUBMIT (content blockers resolved; remaining are T1 metadata, IEEE template conversion and the Zenodo DOI)

## v3 copy — grouped split (blocker 6), 2026-12-13

**Built PDF:** `Neurocomputing_Manuscript_revised_jbw.pdf` (24 pages, paper 6 folder)
**Source:** `Neurocomputing_Manuscript_revised_jbw.docx`, built by `src/18_build_jbw_manuscript.py`
**Hashes:** PDF `39db0ce98cfe5cb8255be2da6e916a6ab493c59b81fece60f479f0c09a5dd498`; DOCX `e204c1e46568f5d4970934e71ede997da6f6224393810e30f612eb08c5f4f08e`
**Method:** audit script over PDF text (`cold_read_audit.py`) plus a full rerun of every split-dependent pipeline stage under the grouped split.

### What changed

- The split is now grouped on a stable hash of each leakage-filtered feature vector: identical vectors stay on one side, all rows are kept, and the test fold is the one closest to 20% of rows. Measured on the old split, 53.7% of ToN-IoT and 45.3% of UNSW-NB15 test rows shared a feature vector with training (4.1% on Edge-IIoTset); the grouped split reports zero.
- Every split-dependent result was regenerated: 24 benchmark runs, paired differences, operation analysis, XAI cost protocol, alert protocol, faithfulness, local faithfulness, deletion curves, capacity-matched baselines, sensitivity check and figures.
- ToN-IoT multi-class LightGBM drops from 0.9543 to 0.8192 ± 0.0016; xss falls from 0.929 to 0.004 and ransomware from 0.948 to 0.558, so the random-split score was substantially duplicate-driven.
- H1 is falsified as stated (LightGBM does not match the forest everywhere): Edge multi −0.0216 (0/8 wins), ToN multi −0.0831 (3/8, Random Forest bimodal 0.818/0.953), UNSW multi +0.0139 (8/8). H2 holds on UNSW-NB15 only.
- XGBoost is non-dominated in all six settings at 0.7–12.2 MB and beats LightGBM on both multi-class tasks where LightGBM is off the Pareto front (Edge 0.8602 vs 0.8488, ToN 0.8333 vs 0.8192).
- Alerted-class TreeSHAP costs 1.9–5.1 ms; all-class 27.5–54.5 ms (11–15×). Corrected alert-path budget: portable 16.1–18.9 ms (crypto 69–89%), native 3.7–7.0 ms (crypto 22–42%).
- Abstract trimmed to 246 words; it now names the forest's binary F1 lead on Edge-IIoTset.
- Minor review item 7 fixed: Table 1 roles are Primary/Secondary (no cross-evaluation implication), the abstract no longer says "cross-dataset", the DOCX metadata subject is neutral, dash-placeholder wording is unambiguous, PR AUC is reported, `-0.0000` is gone from the paired table, Table 3 does not repeat macro-F1 in the F1 column, and the conclusion has a no-single-winner paragraph.
- Gap list additions: an equal-effort MLP baseline (48 fits, 0.1 MB, macro-F1 0.9783/0.5611 ToN, 0.9231/0.4544 UNSW, 0.7835/0.6122 Edge binary/multi) is in Table 4 and Fig. 2; Table 5 adds alert share and alerted-class ms per 1,000 flows (1.6-3.4 s vs 23.7-37.0 s all-class).
- Attribution baselines (src/30): local SHAP gives the larger occlusion drop than both gain and permutation top-5 in all six settings, but the margin is thin on UNSW-NB15 multi-class (+0.040) and ToN-IoT binary (+0.008), stated as thin in §5.5.

### Findings

- No stale pre-grouped values remain: `0.9987`, `0.9533`, `0.5927`, `0.8312`, `161.7`, `1039.2`, `30.2 ms`, `38.0 ms`, `49.9 ms`, `92 to 205`, `10.5 to 17.4`, `5.3 to 19.6`, `26.6 to 76.2`, `211 to 460`, `20 to 33`, `2.2 to 4.7` all absent; the stale scan is clean.
- Must-have numbers all present (28 checks), including 0.9543 (the cited pre-fix value), 0.8192, 0.8488, 0.8704, 0.6238, −0.0831, 38.1/27.5/54.5 ms and Table A2.
- BLOCKING — T1 placeholders unchanged: 2 `[Department`, 2 `[University`, 1 `[to be completed]`, 1 `[Funding statement`.
- BLOCKING for submission format — IEEE Access template still not applied (single-column review layout).
- New Table A2 discloses realised per-class test fractions; ToN-IoT scanning (5.8%) and xss (35.7%) depart most from nominal because a class can sit in a few large duplicate groups. This is stated in the limitations.

### Counts (v3)

- Pages: 24
- Words (PDF text): 11,832
- Tables: 9 (plus appendix Tables A1 and A2)
- Figures: 9 embedded

## v2 copy — JBW voice and corrected cost protocol (2026-12-11)

**Built PDF:** `Neurocomputing_Manuscript_revised_jbw.pdf` (21 pages, paper 6 folder)
**Source:** `Neurocomputing_Manuscript_revised_jbw.docx`, built by `src/18_build_jbw_manuscript.py`
**Hashes:** PDF `bbe98d530bbdfc06e2d0bf4b820e07c5a15af3396d5e3922fee67089604aec21`; DOCX `946d62fbb9dd0b466b20ba89b63adb78593067f154ff896f852fc9aa2ce6ce74`
**Method:** audit script over PDF text (`cold_read_audit.py`), page renders, and number trace to `results/xai_cost_protocol_summary.md`, `results/alert_path_budget.md`, `results/rf_explainer_cost_summary.md`, `results/pqc_benchmarks.csv`, `results/native_pqc_benchmarks.csv` and `results/pqc_backend_path.json`.

### What this copy is

- Prose rewrite in the JBW voice; data, claims, tables and figures are v1 except the corrected explanation-cost table, Fig. 4, the two-backend PQC tables, Fig. 8 and Fig. 9. The v1 builder (`src/10_build_revised_manuscript.py`) and its DOCX/PDF are untouched for provenance.
- Abstract: 249 words, 2025–26 style, no ±, no two-decimal latency, no model size, no per-dataset ρ.
- Title: "The Price of an Alert: Detection, Explanation and Post-Quantum Signing in IoT Intrusion Detection".

### Reviewer blocker 5 resolved — PQC benchmark provenance

- Table 7 now names both backends beside each parameter set: pqcrypto 1.0.0 (Rust `backbone-ml-dsa`/`backbone-ml-kem` crates, soft non-SIMD backend) and OpenSSL 3.5.5 libcrypto (MSYS2 x86-64, gcc -O2, -march=nocona, one-shot EVP via ctypes). CPU is an Intel i7-7700HQ, 500 iterations after 30 warmups, with SD, median, p95, min and max.
- The old 54× sign/verify ratio was an artefact of the portable soft path. Native ML-DSA-44 signs in 1.05 ± 0.67 ms (median 0.82, p95 2.38) and verifies in 0.20 ms, about 5×. Portable signing is about 12× slower than native, so the reviewer's suspicion was correct.
- New Table 9: paired authentication path on 500 identical envelopes, one session, backend order alternated. Portable 12.91 ms, native 1.56 ms, classical 0.29 ms per alert; portable/native 8.3×, portable/classical 44.7×, native/classical 5.4×.
- H4 restated: signing is the largest crypto operation on both backends, but a native provider makes explanation, not signing, the largest stage. Native full path 4.1–6.5 ms with crypto at 24–38%; portable full path 17.3–21.7 ms with crypto at 77–85%.
- Fig. 8 rebuilt to plot primary operation (encapsulation for ML-KEM, signing for ML-DSA) on both backends; Fig. 9 rebuilt to show native and portable auth path beside inference and TreeSHAP.

### Reviewer blocker 4 resolved — explanation cost

- Table 5 now reports two TreeSHAP quantities per setting: the alerted-class attribution (one output) and the all-class call (K outputs). The one-output slice of the LightGBM ensemble was validated exact (max abs difference 0.0) and measured on all 48 models.
- Multi-class alerted-class cost is 2.2–4.7 ms per alert; all-class is 30.2 ms on ToN-IoT, 38.0 ms on Edge-IIoTset and 49.9 ms on UNSW-NB15, 10.5–17.4 times the alerted-class attribution.
- Capacity: alerted-class sustains 211–460 alerts/s and uses 2–5% of a core at 10 alerts/s; all-class sustains 20–33 alerts/s and uses 30–50%.
- Edge-IIoTset per-seed range is disclosed (all-class 26.6–76.2 ms, mean 38.0, SD 16.7); Fig. 4(b) shows the spread.
- Corrected alert-path budget: portable backend 17.3–21.7 ms per alert, cryptography 77–85%, signing alone 75–82%; native backend 4.1–6.5 ms, cryptography 24–38%, explanation the largest stage.
- H3 restated within dataset: alerted-class cost is flat in class count (multi/binary 0.76, 0.79, 1.01); class count affects only all-class batch attribution.
- Random Forest comparator measured paired in one session on identical alerts: 67 ms (binary) and 474 ms (multi-class) per alert, against 2.3 and 21.9 ms for LightGBM all-class (29.2× and 21.3×), and 215× the alerted-class path. ToN-IoT, seed 42; RF trees are shared across classes, so only all-class is available. Standalone RF sessions drifted by more than 2×, hence the paired design and the ratio-first reporting.

### Findings

- BLOCKING — T1 placeholders: two affiliation lines, corresponding email, funding statement (highlighted). Counts in the PDF: 2 `[Department`, 2 `[University`, 1 `[to be completed]`, 1 `[Funding statement`.
- BLOCKING for submission format — IEEE Access template not applied; the PDF is a 21-page single-column review layout.
- No stale numbers: `30.34`, `44.45`, `30.27`, `82–184`, `explanation rather than cryptography`, `__RF_` and the old 15.294 joint cost are all absent. The stale scan in `cold_read_audit.py` is clean.
- All nine figure captions and Tables 1–9 plus A1 present; references [1]–[20] present.
- Fig. 4 was regenerated at true print size after the first build rendered its labels at about 4–5 pt; labels now sit near 7 pt and panel (b) is legible. Fig. 8 and Fig. 9 are legible at print size.
- Caveat: 21 pages. Re-check length after template conversion, since IEEE Access charges over-length pages.

### Counts (v2)

- Pages: 21
- Words (PDF text): 11,832
- Tables: 9 (plus appendix Table A1)
- Figures: 9 embedded

## v1 record — 17-page copy (2026-12-10)

**Built PDF:** `Neurocomputing_Manuscript_revised.pdf` (17 pages, paper 6 folder)
**Source:** `Neurocomputing_Manuscript_revised.docx`
**Method:** read from the exported PDF text and page renders only, then traced numbers to `results/findings_all.json`, `results/runs.csv`, `results/faithfulness_findings.json`, `results/local_faithfulness_findings.json`, `results/paired_differences.csv` and `results/pqc_benchmarks.csv`.

### First glance

Competent. Title states method, topic and study design. Abstract gives the headline numbers (macro-F1 by dataset, SHAP cost, ML-DSA sign cost) and states the non-claim. Structure reads in order: introduction, related work, framework, methods, results, discussion, conclusion, declarations, appendix, references.

### Findings

#### BLOCKING — author metadata placeholders (T1 open)

- Page 1: affiliation placeholders for a and b, highlighted.
- Page 1: corresponding-author email placeholder, highlighted.
- Page 12: funding statement placeholder, highlighted.

Smallest fix: supply the four facts (affiliations a/b, email, funding) and confirm CRediT roles. No other text change needed.

#### BLOCKING for submission format — IEEE template not applied

- Current PDF is a single-column review layout, not the IEEE Access template.
- Smallest fix: convert into the IEEE Access template (Word or LaTeX) plus PDF at submission preparation. Target length stays under 20 pages.

#### Reviewer blocker resolved — size claim (2026-12-09)

- Original claim compared LightGBM against an unconstrained Random Forest only.
- Five capacity-matched methods now evaluated under the same protocol (Table 4): pruned RF (depth 8), ExtraTrees (depth 12), XGBoost (depth 6), plus existing RF and LightGBM.
- XGBoost is non-dominated in all six dataset-task settings at 0.7-12.3 MB and matches LightGBM multi-class macro-F1 within 0.011; on Edge-IIoTset multi-class it is smaller and slightly better (0.8340 at 12.3 MB vs 0.8312 at 35.9 MB).
- Abstract, Fig. 2 paragraph and Section 6.1 now claim a competitive trade-off, not a universal Pareto advantage, and disclaim replacement of the deep detector of [5]. Serialization (joblib bytes) and RF non-retention disclosed.

#### Reviewer blocker resolved — integration (2026-12-10)

- The joint claim previously added three independent clocks and specified no signed payload.
- Added `src/17_alert_protocol.py` and `writing/alert_protocol.md`: a canonical `ids-alert/1` envelope (model-artifact SHA-256, feature-vector SHA-256, class, confidence, top-5 local SHAP) signed with ML-DSA-44, session key from ML-KEM-768 + HKDF-SHA256, AES-256-GCM transport, gateway verify and allow-list check; ECDSA/ECDH comparator over the same envelope.
- Measured on 48 models x 100 alerts: ML-DSA-44 sign 13.9-16.5 ms, verify 0.30-0.36 ms, authentication path 14.3-17.0 ms/alert at 3.0 KB, versus 0.35-0.50 ms/alert at 0.7 KB classical. Full detect-explain-sign-verify path 17.2-63.7 ms/alert.
- Crypto component table re-baselined to pqcrypto 1.0.0, 500 iterations (ML-DSA-44 sign 12.44 ms in isolation); a note states host-PC session variance and that the protocol measurement carries the joint claim.
- Section 3.1 now states cryptography is not part of fθ but authenticates its alert record; Section 2 names the envelope as the novelty and concedes it is not a new detector-crypto architecture.

#### No new scientific defects found

- All spot-traced numbers present: ToN-IoT multi-class macro-F1 0.9543, UNSW-NB15 0.5927, Edge-IIoTset 0.8312; TreeSHAP 30.34 / 44.45 / 30.27 ms/alert; ML-DSA-44 sign 6.8974 ms; paired CIs; local occlusion 0.816 vs 0.625.
- No stale single-seed values found (old 15.294 ms joint-cost value absent).
- Global SHAP limitation stated in abstract, results and discussion. Local occlusion claim bounded to per-alert relevance.
- Weak classes correctly named: mitm (ToN-IoT), backdoor/analysis/dos (UNSW-NB15), fingerprinting (Edge-IIoTset).
- All nine figure captions and Tables 1-8 plus A1 present. References [1]-[20] present.

#### Minor

- Fig. 5 panel labels are small at print size; readable on zoom. Acceptable, or regenerate larger if the template shrinks it further.
- Fig. 8 class labels use KEM_/DSA_ prefixes from the plotting script. Cosmetic only.

### Counts (v1)

- Pages: 17
- Words (PDF text): about 5,099 including tables and references
- Tables: 7 (incl. appendix Table A1)
- Figures: 9 embedded
