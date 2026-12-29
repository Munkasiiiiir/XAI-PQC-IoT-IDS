# Resource-Aware Explainable ML for Post-Quantum-Secured IoT Intrusion Detection

Software-only research pipeline extending Sharma & Rani (2025) with:

- **IDS:** LightGBM (primary) + Random Forest (baseline)
- **XAI:** alert-level TreeSHAP
- **PQC:** ML-KEM / ML-DSA software microbenchmarks (host PC)

**Supervisor guidance:** hardware integration (Raspberry Pi / ESP32) skipped.

## Paper for *Internet of Things*

The current paper, "The Price of an Alert", is built from `revision/`. Start with [ARTIFACT_README.md](ARTIFACT_README.md). The results listed further down belong to an older version and are not used in the paper.

## Repository layout

```
datasets/ToN_IoT/     # ToN-IoT Network Train/Test CSV + audit
src/                  # preprocessing, IDS, XAI, PQC scripts
artifacts/            # processed splits + trained models
results/              # metrics, SHAP, PQC benchmarks
figures/              # manuscript figures
docs/                 # paper outline / supervisor memos
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas numpy scikit-learn lightgbm shap matplotlib seaborn joblib pyyaml pqcrypto cryptography python-docx

# Re-run pipeline (optional; results already included)
python src/02_preprocess.py
python src/03_train_ids.py
python src/04_xai_shap.py
python src/05_pqc_benchmark.py
```

## Dataset

Primary file: `datasets/ToN_IoT/train_test_network.csv`  
Source project: https://research.unsw.edu.au/projects/toniot-datasets  

Please cite the ToN_IoT authors (Alsaedi et al., 2020; Booij et al., 2022; Moustafa et al.) for academic use.

## Key results (included, 8 seeds)

Mean +/- SD over seeds 42, 123, 2024, 7, 13, 19, 2025 and 2026. Full ledger: `results/runs.csv`.

| Dataset | Binary F1 (LGBM) | Multi macro-F1 (LGBM) | LGBM size | TreeSHAP binary | TreeSHAP multi |
|---|---|---|---|---|---|
| ToN-IoT | 0.9976 +/- 0.0004 | 0.8192 +/- 0.0016 | 25.4 MB | 2.80 ms/alert | 24.08 ms/alert |
| UNSW-NB15 | 0.9559 +/- 0.0004 | 0.6238 +/- 0.0054 | 26.4 MB | 4.15 ms/alert | 53.41 ms/alert |
| Edge-IIoTset | 0.9696 +/- 0.0008 | 0.8488 +/- 0.0018 | 35.8 MB | 3.43 ms/alert | 29.35 ms/alert |

- Cryptography (host-PC software only): ML-KEM-512 operations < 0.1 ms; ML-DSA-44 sign ~6.9 ms. See `results/pqc_benchmarks.csv`.
- Random Forest binaries are not committed; their sizes and every metric are in `results/runs.csv`.
- TreeSHAP faithfulness results are in `results/xai_faithfulness/`.

See `results/MULTISEED_SUMMARY.md` and `results/findings_all.json`.

## Notes

- Large model artifacts are stored with **Git LFS**.
- This repository does **not** claim to be the first PQC+XAI+IDS system.
- PQC timings are host-PC software benchmarks only (not edge hardware).
