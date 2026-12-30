# Reproducibility package

Everything needed to regenerate the tables, figures, manuscript and supplement. Put this folder in the root of the repository (next to `src/` and `datasets/`); it uses the dataset adapters in `../src` and the hashes in `../datasets/registry.json`.

## Quick rebuild (no datasets needed)

    python3 -m venv .venv && . .venv/bin/activate
    pip install -r revision/requirements.txt
    bash revision/run_all.sh tables

This reads the stored per-seed outputs in `res/`, `pred/` and `tim/` and writes `out/main.docx`, `out/si.docx`, their PDFs, `out/highlights.docx` and `out/fig/`. LibreOffice (`soffice`) and poppler (`pdfinfo`) make the PDFs. The script stops with an error if a result contradicts one of the checked sentences in the text.

## Full rerun

1. `datasets/ToN_IoT/train_test_network.csv` is in the repository. Download the other raw files from their authors and put them in place: `datasets/UNSW_NB15/UNSW_NB15_training-set.csv`, `datasets/UNSW_NB15/UNSW_NB15_testing-set.csv`, `datasets/Edge_IIoTset/ML-EdgeIIoT-dataset.csv`.
2. `bash revision/setup_pqc.sh ~/pq && export RXIDS_PQ=~/pq` builds OpenSSL 3.5.5 and the scalar PQClean libraries.
3. `bash revision/run_all.sh full`. It first moves the published outputs to `stored/`. If it is interrupted, the same command resumes the training jobs. On the two-core machine we used, the training jobs add up to about 56 hours of computing, shared by two workers. Run the timing stage with nothing else running.

## Contents

| Path | Content |
|---|---|
| `res/X_dataset_seed.json` | Output of one job and one seed; the job letters are the function names in `jobs.py`, `jobs2.py`, `jobs3.py`, `jobs4.py`, `jobs5.py` and `jobs6.py` |
| `pred/` | Test-row numbers (`idx_*`) and predicted labels per seed |
| `tim/pqc_NN.json`, `tim/ses_NN.json` | Raw timings of session NN, with start time |
| `tim/base_NN.json` | The same for ExtraTrees, the MLP and the full forest |
| `tim/af_NN.json`, `tim/thr_NN_T.json` | Edge-IIoTset path without artefact fields; batched against single calls with T threads |
| `tim/prep_*.json`, `tim/mem.json`, `cost23.json` | Slice checks, forest timings, peak memory, cost regression |
| `tim/cap_NN.json`, `tim/capmem.json` | Alert loop under processor quotas and memory limits (`cap.py`) |
| `tim/capp_NN.json`, `tim/sauth_NN.json`, `tim/blin_NN.json` | Quota and slice periods (`cap2.py`, `hog.c`); session-only signing (`sesauth.py`); explanation time by batch size (`batchlin.py`). `agg7.py` writes `iot2.json` |
| `tim/ct_NN.json`, `tim/kenv_NN.json` | Library against compiled scoring (`ctree.py`); envelope with 1 to 10 SHAP values (`kenv.py`) |
| `icount.json`, `armsrc/` | Instruction counts on x86-64 and 64-bit Arm, with the C harness and build notes |
| `iot_*.py`, `paper.py`, `si.py` | Text of the manuscript and supplement; every number is filled in from the result files |
| `TABLE_SOURCES.md` | For every table and figure, in the paper and the supplement: the raw files and the scripts behind it (`sources.py`) |
| `verify.py` | Checks that the supplement is complete, that every reference resolves, and that Table 4 follows from the stored predictions |
| `TABLE4_CELLS.csv` | Table 4, one line per row: means, difference, interval, raw and Holm-adjusted p, and the files behind it. `table4_check.py` recomputes them from the predictions, without the code the paper uses, and compares them with the manuscript |
| `TABLE4_TRACE.csv` | Table 4, one line per fit: split file, prediction file, their SHA-256 and the macro-F1 (`table4_trace.py`) |
| `refit_check.py` | Refits one seed of Table 4 from the raw files and compares split and predictions with the stored ones |
| `compare.py` | Compares all tables and the abstract of two built manuscripts |
| `facts.py`, `facts.json`, `host.json`, `seedcap.py` | Counts, versions, settings, sizes and seed numbers stated in the supplement, collected from the stored files and the code |
| `remeasure.py` | Repeats one timing session (Table 8) and the memory-limit runs (Table 10) and compares them with the stored values |
| `cite_commit.sh` | After the push: checks that the commit is public and builds the manuscript that cites it |
| `freshsplit.py` | Edge-IIoTset split regrouped without the artefact fields (Table S14) |
| `split_lineage.py`, `split_lineage.json`, `earlier/` | The split code and scores of an earlier version, compared with the current ones |
| `logs/` | Logs of the training jobs |
| `gabs.py` | Draft graphical abstract |
| `manifests/*_rows.csv.gz` | Row number, label, coarse group ID, exact group ID. Row numbers follow the order the adapters return |
| `manifests/*_group_folds.csv.gz` | Group ID to fold (0 to 4) for each of the eight seeds |
| `manifests/index.json` | Which fold is the test fold per seed, and SHA-256 of each file and each test set |
| `environment.txt`, `requirements.txt` | Operating system, processor, compiler, all installed packages; the subset the scripts need |
| `SHA256SUMS` | Hash of every file here |

Trained models are not stored; every script retrains them from the fixed seeds. The stored timings come from one two-core Intel Xeon virtual machine and will differ on other hardware.
