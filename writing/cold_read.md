# Cold read — revised manuscript PDF

**Verdict:** FIX-THEN-SUBMIT

**Built PDF:** `Neurocomputing_Manuscript_revised.pdf` (15 pages, paper 6 folder)
**Source:** `Neurocomputing_Manuscript_revised.docx`
**Method:** read from the exported PDF text and page renders only, then traced numbers to `results/findings_all.json`, `results/runs.csv`, `results/faithfulness_findings.json`, `results/local_faithfulness_findings.json`, `results/paired_differences.csv` and `results/pqc_benchmarks.csv`.

## First glance

Competent. Title states method, topic and study design. Abstract gives the headline numbers (macro-F1 by dataset, SHAP cost, ML-DSA sign cost) and states the non-claim. Structure reads in order: introduction, related work, framework, methods, results, discussion, conclusion, declarations, appendix, references.

## Findings

### BLOCKING — author metadata placeholders (T1 open)

- Page 1: affiliation placeholders for a and b, highlighted.
- Page 1: corresponding-author email placeholder, highlighted.
- Page 12: funding statement placeholder, highlighted.

Smallest fix: supply the four facts (affiliations a/b, email, funding) and confirm CRediT roles. No other text change needed.

### BLOCKING for submission format — IEEE template not applied

- Current PDF is a single-column review layout, not the IEEE Access template.
- Smallest fix: convert into the IEEE Access template (Word or LaTeX) plus PDF at submission preparation. Target length stays under 20 pages.

### No new scientific defects found

- All spot-traced numbers present: ToN-IoT multi-class macro-F1 0.9543, UNSW-NB15 0.5927, Edge-IIoTset 0.8312; TreeSHAP 30.34 / 44.45 / 30.27 ms/alert; ML-DSA-44 sign 6.8974 ms; paired CIs; local occlusion 0.816 vs 0.625.
- No stale single-seed values found (old 15.294 ms joint-cost value absent).
- Global SHAP limitation stated in abstract, results and discussion. Local occlusion claim bounded to per-alert relevance.
- Weak classes correctly named: mitm (ToN-IoT), backdoor/analysis/dos (UNSW-NB15), fingerprinting (Edge-IIoTset).
- All nine figure captions and Tables 1–6 plus A1 present. References [1]–[20] present.

### Minor

- Fig. 5 panel labels are small at print size; readable on zoom. Acceptable, or regenerate larger if the template shrinks it further.
- Fig. 8 class labels use KEM_/DSA_ prefixes from the plotting script. Cosmetic only.

## Counts

- Pages: 15
- Words (PDF text): about 5,099 including tables and references
- Tables: 7 (incl. appendix Table A1)
- Figures: 9 embedded
