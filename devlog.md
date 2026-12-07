# Devlog

## 24 Nov 2026

Ran the three-dataset, three-seed batch: ToN-IoT, UNSW-NB15 and Edge-IIoTset at seeds 42, 123 and 2024. Each seed now fixes both the train/test split and the model seed, so the spread across seeds reflects the split choice as well as model initialisation.

The first attempt deduplicated after replacing `-` placeholders and removed 117k ToN-IoT rows. The original audit removes 20,569, so dedupe now happens on raw rows before cleaning. Seed 42 then reproduced the earlier multi-class LightGBM macro-F1 (0.9542 against 0.9539).

UNSW-NB15 and Edge-IIoTset were not in the repo. Their official download endpoints need an interactive login, so I used Hugging Face copies whose row counts and columns match the documented releases; hashes are in `datasets/registry.json`.

Numbers are in `results/runs.csv` and `results/*/findings.json`. Model binaries and raw CSVs stay outside git. Next step is the Results section from those findings, plus a decision on whether to keep the roughly 1 GB multiclass random-forest artifacts.

## 25 Nov 2026

Kept eight seeds per dataset (42, 123, 2024, 7, 13, 19, 2025, 2026). The five new seeds came after reading the three-seed results, so they are logged in writing/preanalysis_extension.json with a separate hash. The frozen plan is unchanged and every run is reported.

Random Forest binaries used 8.1 GB and are reproducible from the raw CSV and seed, so they are removed after their size is written to the ledger. LightGBM binaries are kept. Ledger hash was the same before and after cleanup.

## 25 Nov 2026 - eight seeds and folder move

Added seeds 7, 13, 19, 2025 and 2026. There are now 96 run rows, eight per dataset. Macro-F1 for multiclass LightGBM is 0.9543 +/- 0.0016 on ToN-IoT, 0.5927 +/- 0.0077 on UNSW-NB15 and 0.8312 +/- 0.0015 on Edge-IIoTset. The variance estimate is tighter than with three seeds.

The project now sits in C:\Users\YourName\Documents\Papers\paper 6\XAI-PQC-IoT-IDS. Random Forest binaries are not kept; their sizes and all metrics are in results/runs.csv.

## 29 Nov 2026 - TreeSHAP faithfulness checks

Ran model-randomisation, data-randomisation and top-5 occlusion tests on all 48 saved LightGBM models (three datasets, eight seeds, two tasks). Recorded the extension in writing/xai_faithfulness_plan.json; the frozen plan is unchanged.

Result to report honestly: global |SHAP| rankings are almost unchanged by leaf-value randomisation (Spearman 0.799-0.996 across settings), and data randomisation leaves ToN-IoT and Edge rankings high. Occlusion moves multiclass decisions substantially but binary ToN-IoT barely moves (drop 0.0075, flip 0). The XAI section must not present global importance as validated. See results/faithfulness_summary.md.

README and four figures were regenerated from the eight-seed findings with new _8seed filenames; the originals were left in place.

## 7 Dec 2026 - Manuscript revision

Rebuilt the Neurocomputing draft as a clean Word file with real tables, nine embedded figures, completed references and corrected discussion. UNSW weak classes are now backdoor, analysis and dos; Edge fingerprinting is named. Random Forest latency advantage over LightGBM is stated explicitly. Affiliation, email and funding placeholders remain highlighted because those facts are not in the repository.

## 7 Dec 2026 - T2 paired seed analysis

Computed paired LightGBM minus Random Forest differences from results/runs.csv (src/11_paired_differences.py). Multi-class macro-F1 diffs: UNSW-NB15 +0.0080 (95% CI +0.0028 to +0.0132, 8/8), Edge-IIoTset +0.0015 (+0.0004 to +0.0025, 7/8), ToN-IoT +0.0010 (-0.0007 to +0.0028, 4/8). Binary diffs favour Random Forest on Edge and UNSW. Manuscript wording updated to comparable multi-class quality, not broad superiority. Outputs: results/paired_differences.csv and .md. No new model runs.

## 7 Dec 2026 - T3 local-alert faithfulness

Ran per-alert top-5 occlusion on all 48 LightGBM models (src/12_local_faithfulness.py; plan in writing/xai_local_faithfulness_plan.json). Local occlusion exceeds global occlusion in all six settings: Edge multiclass drop 0.816 vs 0.625, ToN multiclass 0.932 vs 0.888, ToN binary still small 0.039 vs 0.008. Manuscript now claims local decision relevance only; global-ranking limitation unchanged. Outputs: results/local_faithfulness_findings.json and summary.md. No new model training.

## 7 Dec 2026 - T4 venue decision

Chose IEEE Access as primary venue in writing/venue_decision.json/.md. Scope explicitly welcomes applied measurement studies including negative results; binary review; publisher-stated 4-6 weeks; APC ,160 plus taxes (re-verify at submission). Neurocomputing held as fallback only: no neural model in this study, and Elsevier guide pages returned 403/bot checks, so its metrics/limits stay null rather than guessed.
