# Resource-Aware Explainable ML for Post-Quantum-Secured IoT Intrusion Detection

Software-only research pipeline extending Sharma & Rani (2025) with:

- **IDS:** LightGBM (primary) + Random Forest (baseline)
- **XAI:** alert-level TreeSHAP (+ faithfulness sanity checks)
- **PQC:** ML-KEM / ML-DSA software microbenchmarks (host PC)

**Supervisor guidance:** hardware integration (Raspberry Pi / ESP32) skipped.

## Status

Multi-seed cross-dataset benchmark completed (PR #1–#3):

- **3 datasets:** ToN-IoT (primary), UNSW-NB15, Edge-IIoTset
- **8 seeds:** `{42, 123, 2024, 7, 13, 19, 2025, 2026}` (each seed drives both the 80/20 split and model `random_state`)
- **24 dataset-seed runs** → **96 model rows** in `results/runs.csv`
- TreeSHAP faithfulness checks on all 48 LightGBM models
- Statistics: mean ± sd only (no p-values at n=8)

## Repository layout

```
datasets/             # ToN-IoT CSV + registry.json (UNSW/Edge raw CSVs local-only)
src/                  # multi-seed harness + faithfulness + refresh scripts
artifacts/            # processed splits + models (seed-scoped; mostly gitignored)
results/              # runs.csv, findings, faithfulness, PQC benchmarks
figures/              # manuscript figures (incl. *_8seed.png)
docs/                 # paper outline / supervisor memos
MULTISEED_RUNBOOK.md  # how to reproduce the runs
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas numpy scikit-learn lightgbm shap matplotlib seaborn joblib pyyaml pqcrypto cryptography python-docx

# Place raw CSVs per MULTISEED_RUNBOOK.md, then e.g.:
export PYTHONHASHSEED=0
python src/run_dataset.py --dataset ton_iot --seed 42
python src/aggregate.py

# Optional: TreeSHAP faithfulness (needs saved LightGBM models)
python src/06_xai_faithfulness.py --dataset ton_iot --seed 42
python src/aggregate_faithfulness.py
```

Legacy single-seed scripts (`src/02_preprocess.py` … `05_pqc_benchmark.py`) remain for reference; prefer the multi-seed harness above.

## Datasets

| Dataset | Role | Dedup rows | Features | Classes |
|---|---|---|---|---|
| ToN-IoT Network | Primary | 190,474 | 30 | 10 |
| UNSW-NB15 | Cross-eval | 257,673 | 42 | 10 |
| Edge-IIoTset (ML CSV) | Cross-eval | 156,986 | 42 | 15 |

Hashes and provenance: `datasets/registry.json`.  
Cite original dataset authors (not Hugging Face mirrors).

## Key results (n=8 seeds, mean ± sd)

| Dataset | Binary F1 (LGBM) | Multi macro-F1 (LGBM) | LGBM size | TreeSHAP binary | TreeSHAP multi |
|---|---|---|---|---|---|
| ToN-IoT | 0.9987±0.0001 | 0.9543±0.0016 | 25.5 MB | 3.50 ms/alert | 30.34 ms/alert |
| UNSW-NB15 | 0.9577±0.0008 | 0.5927±0.0077 | 26.4 MB | 4.40 ms/alert | 44.45 ms/alert |
| Edge-IIoTset | 0.9695±0.0008 | 0.8312±0.0015 | 35.9 MB | 2.59 ms/alert | 30.27 ms/alert |

- Cryptography (host-PC software only): ML-KEM-512 operations < 0.1 ms; ML-DSA-44 sign ~6.9 ms. See `results/pqc_benchmarks.csv`.
- Random Forest binaries are not committed; their sizes and every metric are in `results/runs.csv`.
- TreeSHAP faithfulness results are in `results/xai_faithfulness/`.
- Reproducibility artifact map (outputs, hashes, deposit steps): `ARTIFACT_README.md`.

Canonical tables: `results/MULTISEED_SUMMARY.md`, `results/runs.csv`, `results/findings_all.json`.  
Updated figures: `figures/*_8seed.png`.

## Notes

- Large model artifacts and UNSW/Edge raw CSVs are gitignored; ToN CSV may use Git LFS.
- This repository does **not** claim to be the first PQC+XAI+IDS system.
- PQC timings are host-PC software benchmarks only (not edge hardware).
- Cross-dataset macro-F1 is descriptive, not a significance test.
- Do not over-claim TreeSHAP “validation”: global rankings barely move under model randomisation; binary ToN occlusion barely flips decisions.
