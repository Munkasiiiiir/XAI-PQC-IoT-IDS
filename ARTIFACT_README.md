# Reproducibility artefact

**Article:** The Price of an Alert: Detection, Explanation and Post-Quantum Signing in IoT Intrusion Detection
**Prepared for:** *Internet of Things* (Elsevier)

Everything behind the paper is in [`revision/`](revision/README.md). The commit named in the paper is the head of the branch `iot-submission`.

## Rebuild the paper from the stored results

No dataset is needed. It takes a few minutes. Requires Linux, Python 3.13, LibreOffice and poppler.

```bash
git checkout iot-submission
python3 -m venv .venv && . .venv/bin/activate
pip install -r revision/requirements.txt
bash revision/run_all.sh tables
```

This writes `revision/out/main.docx` (manuscript), `si.docx` (supplement), both PDFs, the highlights, the draft graphical abstract and the figures. The last step runs `revision/verify.py`, which

- checks that Tables S1 to S53, Figs. S1 to S5 and Notes 1 to 4 are all present, filled and cited, and that every reference resolves;
- recomputes every score in Table 4 from the stored predictions and row labels.

`cd revision && sha256sum -c SHA256SUMS` checks the files themselves; run it before rebuilding.

To compare the rebuilt manuscript with the submitted one, table by table, and to trace every score in Table 4 to its files:

```bash
python3 revision/compare.py YOUR_COPY_OF_THE_MANUSCRIPT.docx revision/out/main.docx
less revision/TABLE4_TRACE.csv
```

`bash revision/cite_commit.sh` checks that the commit is on GitHub and builds the manuscript that cites it. Before that, the manuscript carries an author note instead.

## Rerun the experiments

```bash
bash revision/setup_pqc.sh ~/pq && export RXIDS_PQ=~/pq   # OpenSSL 3.5.5 and PQClean 0586a824
bash revision/run_all.sh full                             # about 56 hours of training, then the timings
bash revision/armsrc/build.sh                             # instruction counts: see revision/armsrc/README.md
```

The ToN-IoT file is in the repository. Download the other two datasets from their authors and put the files in place first. Addresses and full SHA-256 hashes are in `datasets/registry.json`.

- `datasets/ToN_IoT/train_test_network.csv`
- `datasets/UNSW_NB15/UNSW_NB15_training-set.csv` and `UNSW_NB15_testing-set.csv`
- `datasets/Edge_IIoTset/ML-EdgeIIoT-dataset.csv`

## Where things are

| What | Where |
|---|---|
| Raw files and script behind each table and figure | `revision/TABLE_SOURCES.md` |
| Split assignments | `revision/manifests/` |
| Results per seed; predictions | `revision/res/`; `revision/pred/` |
| Raw timing records | `revision/tim/` |
| Processor and memory limits; compiled scoring; number of SHAP values | `revision/cap.py`; `ctree.py`; `kenv.py` and `jobs6.py` |
| Quota periods; session-only signing; batch-size check | `revision/cap2.py` and `hog.c`; `sesauth.py`; `batchlin.py`; summarised by `agg7.py` |
| Instruction counts; radio frames | `revision/icount.json` and `armsrc/`; `revision/agg6.py` |
| Versions | `revision/environment.txt`, `revision/requirements.txt` |

## Versions

| Software | Version | Where pinned |
|---|---|---|
| Python | 3.13.18 | `revision/environment.txt` |
| LightGBM; XGBoost; shap | 4.7.0; 3.5.0; 0.51.0 | `revision/requirements.txt` |
| Treelite; TL2cgen | 4.3.0; 1.0.0 | `revision/requirements.txt` |
| pqcrypto; cryptography | 1.0.0; 50.0.1 | `revision/requirements.txt` |
| OpenSSL | 3.5.5 (tag `openssl-3.5.5`) | `revision/setup_pqc.sh` |
| PQClean | 0586a824fc0d49df0b6b6e9179d8d15d06d0974f | `revision/setup_pqc.sh` |
| Valgrind; QEMU | 3.22.0; 8.2.2 | `revision/environment.txt` |

## Withheld files

| File | Why | How to get it |
|---|---|---|
| Raw Edge-IIoTset and UNSW-NB15 files | They belong to their authors | Download from the authors (`source_url` in `datasets/registry.json`, with SHA-256). The raw ToN-IoT file is included; see `datasets/ToN_IoT/README_SOURCE.txt` |
| Prepared data (`revision/*.pkl`) | Copies of the datasets | `prepare_data.py` |
| Stored timing models (`revision/tim/m`, `tim/m11`, `tim/capm`) | Hold rows of the datasets; about 360 MB | `tprep.py`, `tprep11.py` |
| All other trained models | Too large; an unconstrained forest alone can exceed 100 MB | Retrained by the job scripts from fixed seeds |
| Compiled trees (`revision/tim/ct`) and cryptographic libraries | Depend on the machine | `ctree.py`, `setup_pqc.sh`, `armsrc/build.sh` |
| The manuscript as a file | It cites this commit, so it cannot be part of it | `run_all.sh tables`, then `cite_commit.sh` |
| Cover letter, submission notes, working change logs and task lists | Correspondence and working notes, no data or results | Not needed |

## History of the results

The paper describes only the current results. The history is kept here.

- **`results/` and most of `src/` at commit e87da663:** a version that grouped only identical flows. The paper uses none of these scores. It uses only the dataset loaders in `src/adapters`, unchanged since that commit.
- **`revision/earlier/`:** the split code and scores of a second version, commit a6f1a11c in the co-author's fork (https://github.com/abdu11ahmahm00d/XAI-PQC-IoT-IDS). It forms the same groups as the paper on all three datasets but places them in folds with other code, so the test folds share 15% to 65% of their rows and scores differ slightly. Refitted with that code, 18 LightGBM models gave the stored macro-F1 to four decimals and 3 forests came within 0.0017, on newer library versions (`revision/split_lineage.json`). The current split code was written from the written description before the older code had been found.
- **Edge-IIoTset without the 11 artefact fields:** that second version reported LightGBM macro-F1 of 0.301 (binary) and 0.098 (multi-class) on a split regrouped after the fields were removed. `revision/freshsplit.py` repeats this with the paper's code and gives the same values. Table S14 shows them with the reason why that split is unusable.

The description of the older version is kept in `docs/ARTIFACT_README_older_version.md`.
