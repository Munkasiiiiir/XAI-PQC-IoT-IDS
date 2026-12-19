# Devlog

## 24 Nov 2026

Ran the three-dataset, three-seed batch: ToN-IoT, UNSW-NB15 and Edge-IIoTset at seeds 42, 123 and 2024. Each seed now fixes both the train/test split and the model seed, so the spread across seeds reflects the split choice as well as model initialisation.

The first attempt deduplicated after replacing `-` placeholders and removed 117k ToN-IoT rows. The original audit removes 20,569, so dedupe now happens on raw rows before cleaning. Seed 42 then reproduced the earlier multi-class LightGBM macro-F1 (0.9542 against 0.9539).

UNSW-NB15 and Edge-IIoTset were not in the repo. Their official download endpoints need an interactive login, so I used Hugging Face copies whose row counts and columns match the documented releases; hashes are in `datasets/registry.json`.

Numbers are in `results/runs.csv` and `results/*/findings.json`. Model binaries and raw CSVs stay outside git. Next step is the Results section from those findings, plus a decision on whether to keep the roughly 1 GB multiclass random-forest artifacts.

## 24 Nov 2026 (docs sync)

Updated human-facing docs to the multi-seed numbers so they no longer quote the old single-seed ToN-only snapshot (e.g. multi SHAP ~15.3 ms → **28.69±3.29** ms on ToN; binary SHAP ~2.0 → **3.35±0.44** ms). Touched `README.md`, `RESEARCH_PIPELINE.md`, `docs/Paper_Outline_Draft.md`, `results/joint_results_snapshot.txt`, `results/ids_summary.txt`, `results/ids_metrics.csv`, `results/xai_overhead.csv`, and `results/MULTISEED_SUMMARY.md`. Regenerated aggregate IDS/XAI CSVs from `findings_all.json`.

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

## 7 Dec 2026 - T5 reproducibility artifact

Added ARTIFACT_README.md generated by src/13_build_artifact_readme.py: table/figure-to-script map, measured environment and runtimes (24 runs, mean 5.8 min, total 138 min on i7-7700HQ), dataset SHA-256 hashes from datasets/registry.json, and a Zenodo deposit checklist. DOI minting still needs the user account; prepare-only step completed.

## 7 Dec 2026 - T6 cold read and PDF verification

Rebuilt DOCX and exported a 15-page PDF. Cold read from PDF text/renders plus number trace to ledgers: all headline values present, no stale single-seed values, 9 figures and 7 tables intact. Verdict FIX-THEN-SUBMIT (writing/cold_read.md): blockers are T1 metadata placeholders and IEEE template conversion, both outside T6 scope as planned. Hashes in writing/final_form.json.

## 7 Dec 2026 - Research strengthening R2-R4

Post-hoc analyses on saved models/ledgers (src/14_research_strengthening.py; plan writing/research_strengthening_plan.json). Binary operational: ToN-IoT ROC AUC 0.9999, TPR@FPR1% 1.000, ECE 0.0010; UNSW-NB15 AUC 0.9923, TPR@FPR0.1% 0.822, ECE 0.0179; Edge-IIoTset AUC 0.9923, TPR@FPR0.1% 0.860, ECE 0.0405. Confusions: UNSW backdoor/analysis/dos form a mutual triangle (recalls 0.18/0.15/0.34); Edge fingerprinting recall 0.772 but F1 0.209 (precision swamped by larger classes). Alert-path totals (detect+explain+sign): multi-class 37.5-51.6 ms, SHAP share 81-86%.

## 8 Dec 2026 - Deletion curves and manuscript research update

Ordered deletion (local SHAP vs random) on all 48 LightGBM models: local AUC drop exceeds random in five of six settings (gaps +0.154 to +0.434); ToN-IoT binary exception (gap -0.007, both near zero). Manuscript updated with R2 operational metrics, R3 confusion triangle, R4 alert-path totals and deletion-curve sentence. No retraining; saved models only.


## 9 Dec 2026 - Capacity-matched baselines and size-claim rewrite

Reviewer blocker: size and Pareto claim rested on an unconstrained Random Forest. Added src/16_fair_baselines.py (plan writing/fair_baselines_plan.json): pruned RF (depth 8, leaf 5), ExtraTrees (depth 12, leaf 2) and XGBoost (depth 6, 300/400 trees, lr 0.05) under the same eight seeds and splits, no test-set tuning; size measured from joblib bytes, binaries deleted. 48 combos, 240 fits.

Result: XGBoost is non-dominated in all six settings (0.7-12.3 MB) and matches LightGBM multi-class macro-F1 within 0.011; Edge multi-class XGBoost 0.8340 at 12.3 MB beats LightGBM 0.8312 at 35.9 MB, so LightGBM is dominated there. Pruned RF shrinks to 1.3-9.3 MB but loses 3.6-12.3 points macro-F1 in multi-class. First launch died at 10:07 to a power cut; runner now upserts each model row so an outage costs at most one fit.

Manuscript: new Table 4 (tables 4-7 renumbered), abstract clause, Fig. 2 paragraph and Section 6.1 rewritten to a competitive-trade-off claim; joblib serialization and RF non-retention disclosed; deep-detector replacement explicitly disclaimed. Rebuilt DOCX/PDF, 16 pages.

## 10 Dec 2026 - Alert protocol replaces the summed joint claim

Reviewer blocker: the joint contribution added three unrelated clocks, stated no signed payload, and left novelty against [5]/[6] thin. Added src/17_alert_protocol.py and writing/alert_protocol.md.

Protocol: canonical ids-alert/1 JSON envelope (schema, provenance, model-artifact SHA-256, alert id, UTC ms, class, confidence, float32 feature-vector SHA-256, top-5 local SHAP) signed with ML-DSA-44; ML-KEM-768 encapsulation + HKDF-SHA256 derives an AES-256-GCM session key; gateway decrypts, verifies and checks the model hash against an allow-list. A classical ECDSA-P256/ECDH-P256 comparator runs the same envelope. 48 models x 100 alerts across eight seeds.

Result: ML-DSA-44 sign 13.9-16.5 ms, verify 0.30-0.36 ms, authentication path 14.3-17.0 ms/alert at ~3.0 KB versus 0.35-0.50 ms at ~0.7 KB classical; full detect-explain-sign-verify 17.2-63.7 ms/alert. Crypto components re-baselined to pqcrypto 1.0.0 at 500 iterations (ML-DSA-44 sign 12.44 ms in isolation; the old 6.90 ms came from a removed build). Table 7 is now generated from the CSV so prose cannot drift; a session-variance note is added. R2-R4 budget refreshed.

Manuscript: title drops "joint cost study" for "detection, explanation and alert-signing cost study"; new Table 8; Section 4.7 specifies the protocol; Section 5.7 reports measured end-to-end; Section 3.1 states crypto is not part of f-theta but authenticates its alert record; Section 2 names the envelope as the novelty. 17 pages.

## 10 Dec 2026 - Explanation cost disambiguated, paired RF comparator, JBW copy

Reviewer blocker: the per-alert TreeSHAP cost was confounded. Timing one shap_values call on a K-class booster and dividing by the number of alerts prices K attributions, not one. Added src/19_explanation_cost.py, which measures inference, the all-class call and the alerted-class attribution for all 48 LightGBM models. The alerted-class cost uses a one-output slice of the same ensemble (every K-th tree, num_class=1); on a synthetic check the slice reproduced the full model's class-c SHAP values exactly (max abs difference 0.0).

Result: multi-class alerted-class cost 2.2-4.7 ms/alert; all-class 30.2 ms ToN-IoT, 38.0 ms Edge-IIoTset, 49.9 ms UNSW-NB15 (10.5-17.4x the alerted-class attribution, 92-205x inference). Capacity on one thread: 211-460 alerts/s alerted-class versus 20-33 alerts/s all-class. Edge-IIoTset all-class ranges 26.6-76.2 ms across seeds, so the per-seed range is disclosed; Fig. 4 panel (b) shows it. Corrected alert-path budget 17.3-21.7 ms, cryptography 77-85%, signing alone 75-82%. H3 restated within dataset: alerted-class cost is flat in class count (multi/binary 0.76, 0.79, 1.01); class count affects only all-class attribution. Table 5 is now eight columns, Fig. 4 and Fig. 9 regenerated by src/21_cost_figure.py.

Random-Forest comparator: sklearn RF artifacts are not retained (multi-class files exceed 1 GB), so src/20_rf_explainer_cost.py refits the benchmark configuration. Standalone RF timings proved unreproducible (82.8, 178.3, 229.5 ms/alert for the same binary forest in three sessions; a scaling probe reproduced 82 ms at n = 20/50/200, pointing at host load, not batch size). The final protocol is paired (plan v4): both models fitted and timed in one process on identical alert rows, order alternated between repeats. Paired result: RF 67 ms binary and 474 ms multi-class, against LightGBM 2.3 and 21.9 ms all-class (29.2x and 21.3x), and 215x the alerted-class path. RF trees are shared across classes, so only its all-class number exists. Scope is ToN-IoT, seed 42.

Manuscript: src/18_build_jbw_manuscript.py now reads the RF result JSON, so no placeholder can ship. DOCX/PDF rebuilt: 20 pages, 219-word abstract, 9 figures, Tables 1-8 plus A1. Fig. 4 first rendered with ~4-5 pt labels at print size; regenerated at true print size (6.5 in) so labels sit near 7 pt. Cold read re-run: all must-have numbers present, stale strings absent (30.34, 44.45, 30.27, 82-184, "explanation rather than cryptography"); remaining blockers are T1 metadata and IEEE template conversion. writing/final_form.json and writing/cold_read.md now record the v2 copy; v1 hashes kept for provenance. Machine note: the disk filled to 0 bytes during the first paired attempt (Temp cleared), and a TypeScript build was consuming ~2.4 cores during the discarded v3 RF session.

## 11 Dec 2026 - PQC benchmark provenance, two-backend comparison

Reviewer blocker: Section 4.7 and Table 7 named no library, version, build or CPU; ML-DSA-44 sign 6.90 ms against verify 0.13 ms (about 54x) is implausible for optimised native code; only means over 100 iterations were reported although rejection-sampled signing is high-variance; the abstract, H4 and Section 6.4 leaned on it.

Root cause, confirmed by measurement: pqcrypto 1.0.0 is a Rust/pyo3 extension wrapping backbone-ml-dsa 0.2.0 and backbone-ml-kem 0.2.0 with their soft (portable, no-SIMD) backend — the unoptimised path the reviewer suspected. The classical comparator already used native OpenSSL via cryptography, so the PQC-vs-classical ratio was inflated by an unfair comparison.

Fix: added src/22_native_pqc_benchmark.py, a ctypes harness over the OpenSSL 3.5.5 libcrypto provider (MSYS2 x86-64, gcc -O2 -march=nocona), one-shot EVP_DigestSign/Verify and EVP_PKEY_encapsulate/decapsulate, fresh context per op, 500 iterations after 30 warmups, reporting mean, SD, median, p95, min and max. Native ML-DSA-44 sign 1.05 +/- 0.67 ms (median 0.82, p95 2.38), verify 0.20 ms; ML-KEM-768 encaps 0.089 ms, decaps 0.070 ms. Portable signing is about 12x slower than native; the native sign/verify ratio is about 5x, not 52x. openssl speed corroborates the native order of magnitude.

Paired same-session path (src/22): 500 identical envelopes, backend order alternated, portable vs native vs classical. Portable 12.91 ms, native 1.56 ms, classical 0.29 ms per alert; portable/native 8.3x, portable/classical 44.7x, native/classical 5.4x.

Manuscript: Table 7 now lists both backends per parameter set with SD; new Table 9 gives the paired path; Section 4.7 names libraries, versions, build flags, CPU and protocol; Section 5.7 restates the corrected ratios; H4 restated (signing largest on both backends, but native makes explanation the largest stage); Section 6.4, Section 2.3 irony, highlights, Section 5.3 capacity, abstract (249 words) and conclusion updated. src/19 now emits a native alert-path budget beside the portable one; Fig. 8 rebuilt by src/23_pqc_latency_figure.py (primary op, both backends, log scale); Fig. 9 rebuilt by src/21_cost_figure.py (native vs portable auth path). DOCX/PDF rebuilt: 21 pages, 9 figures, Tables 1-9 plus A1. Cold read clean; stale scan all False; Table 9 present.

## 13 Dec 2026 - Grouped split: evaluation validity (blocker 6)

Reviewer blocker: the random 80/20 split let rows that become feature-identical after identifier/leakage-column drops straddle train and test, so test scores could ride on memorised duplicates; the leakage sentinel covered numeric features only; the eight seeds were extended after three-seed variance; hyperparameters were frozen without a rationale.

Diagnosis (src/24_split_validity.py, plan writing/split_validity_plan.json): mean test-row straddle over eight seeds is 53.7% on ToN-IoT, 45.3% on UNSW-NB15 and 4.1% on Edge-IIoTset. After the leakage drops ToN-IoT has 6,945 duplicate groups (54.6% of rows, largest 15,344) and 169 with conflicting multi-class labels; UNSW-NB15 has 15,712 groups and 2,445 conflicts.

Fix (writing/grouped_split_plan.json): group on a stable hash of the cleaned feature vector before imputation/encoding (NaN preserved), keep every row, assign whole groups greedily largest-first to the fold with the fewest rows of the group's majority class, and take the fold closest to 20% of rows as test. The library StratifiedGroupKFold gave the same guarantee at ~45 s per split and is recomputed by every downstream script, so the greedy version (~5 s) replaced it. The sentinel now covers ordinal-encoded categoricals and a duplicate probe reports any test row whose vector occurs in training. Verified: test fractions 0.1987-0.2000 over 24 runs, zero twins, deterministic per seed and seed-sensitive. ToN-IoT class shares deviate (scanning 5.8%, xss 35.7% of rows in test) because a class can sit in a few huge duplicate groups; Table A2 discloses every realised per-class fraction.

Rerun (src/26_rerun_grouped.py, resumable and self-budgeting): all 24 benchmark runs plus paired differences, operational analysis, cost protocol, alert protocol, faithfulness, local faithfulness, deletion curves, capacity-matched baselines, leaf sensitivity and figures. Results: ToN-IoT multi-class LightGBM 0.9543 -> 0.8192 +/- 0.0016 (xss 0.929 -> 0.004, ransomware 0.948 -> 0.558); Random Forest is bimodal there (0.818 on three seeds, 0.953 on five) and is reported as instability. Edge-IIoTset multi-class Random Forest now leads (0.8704 vs 0.8488); UNSW-NB15 multi-class LightGBM leads (0.6238 vs 0.6099). H1 is falsified as stated; H2 holds only on UNSW-NB15. Paired differences are labelled split-to-split variability, not population confidence. XGBoost is non-dominated in all six settings at 0.7-12.2 MB and beats LightGBM on both multi-class tasks where LightGBM is off the front. Alerted-class TreeSHAP 1.9-5.1 ms, all-class 27.5-54.5 ms; alert-path budget portable 16.1-18.9 ms (crypto 69-89%), native 3.7-7.0 ms (crypto 22-42%). The 31/63/127-leaf check moves F1 by at most 0.0048.

Rerun infrastructure fixes: steps are recomputed each cycle instead of once; aggregate cannot loop; done-checks require valid JSON (a full disk left a 0-byte result); model size in src/16_fair_baselines.py is measured with an in-memory joblib buffer because a >1 GB forest could not be written to the nearly full disk. The pre-grouped results and artifacts are archived at `_pre_grouped_archive/`; the frozen preanalysis is untouched.

Manuscript: Table 3 and 5, Sections 4.2-4.4, 5.1-5.7, 6.1-6.3, the abstract (248 words) and highlights updated; new Table A2. DOCX/PDF rebuilt: 23 pages, 9 figures, Tables 1-9 plus A1-A2. Cold read v3 recorded in writing/cold_read.md and writing/final_form.json; stale scan all False.

## 15 Dec 2026 - Reporting and scope hygiene (minor review item 7)

Reviewer item: "cross-evaluation" wording with no train-A/test-B, a leaked venue note, unfilled author metadata, PR AUC listed but never reported, identical ROC AUC for two datasets, Table 3 repeating macro-F1 as F1, a "-0.0000" interval bound, and an incomplete highlight/abstract framing.

Fixed: Table 1 roles are Primary/Secondary; the DOCX metadata subject no longer names a journal; Section 4.1 says dash placeholders in fields become missing values; PR AUC (1.000, 0.995, 0.999) is reported in Section 5.1; Table 3 shows a dash for multi-class F1 with a caption note instead of repeating macro-F1; src/11_paired_differences.py formats zero without a sign; the abstract (246 words) and conclusion now name Random Forest's binary F1 lead on Edge-IIoTset and the no-single-winner detector result. The ROC AUC concern was already resolved by the grouped rerun (UNSW 0.9916, Edge 0.9925), and the "6-42x" highlight no longer exists. Author metadata (affiliations a/b, email, funding) remains open and needs the authors; the recorded venue decision is IEEE Access.

## 15 Dec 2026 - Equal-effort MLP baseline and flow-cost columns

Gap list: the size-quality comparison had no neural point, and the explainer protocol lacked alert share and cost per flow. Added src/28_mlp_baseline.py (one hidden layer of 64 units, standardised features, early stopping, same grouped split and eight seeds; rows upserted so an interrupted run resumes) and src/29_flow_cost.py (alert share from the seed confusion matrices times the cost-protocol ms/alert).

Result: the MLP is 0.1 MB, macro-F1 0.9783/0.5611 on ToN-IoT, 0.9231/0.4544 on UNSW-NB15 and 0.7835/0.6122 on Edge-IIoTset (binary/multi-class). It is the smallest model measured, competitive on binary and well behind on multi-class. Alert shares are 0.777/0.777 (ToN), 0.606/0.678 (UNSW) and 0.815/0.860 (Edge); the multi-class alerted-class cost is therefore 1.6-3.4 s per 1,000 flows against 23.7-37.0 s all-class. The shares are properties of the attack-heavy test splits, not deployment base rates, and the text says so.

Manuscript: Table 4 gains the MLP rows (marked outside the five-method Pareto front), Fig. 2 gains its points, Section 5.1 and 6.1 describe it, and Table 5 gains alert-share and ms/1k-flows columns. DOCX/PDF rebuilt: 23 pages; cold read updated.

## 15 Dec 2026 - Attribution baselines for the local-occlusion claim

Gap list: local > fixed-global occlusion is not diagnostic without independent global rankings. Added src/30_attribution_baselines.py (plan writing/attribution_baselines_plan.json): for every dataset/seed/task it occludes the top-5 by local SHAP, LightGBM gain importance, permutation importance (1,000 rows, two repeats, macro-F1) and the random-5 control on the same 200 alerts. Output in results/xai_attribution_baselines/, findings in results/attribution_baselines_findings.json.

Result: local SHAP gives the larger probability drop than both gain and permutation top-5 in all six settings, but the margin over the better global ranking is +0.008 on ToN-IoT binary and +0.040 on UNSW-NB15 multi-class, against +0.15 on ToN-IoT multi-class and +0.14 on Edge-IIoTset multi-class. On UNSW-NB15 multi-class local (0.5723) is only just above permutation (0.5325) and gain (0.5239), so the local claim there is thin and is labelled thin. Section 5.5 states this; the random-5 control is still far below every global ranking.

DOCX/PDF rebuilt: 23 pages; cold read updated.

## 15 Dec 2026 - Batch versus single-sample TreeSHAP timing

Gap list: the cost protocol times one shap_values call on 200 alerts and divides by their number, so the per-alert cost is a batch quotient. Added src/31_batch_vs_single.py, which re-times the same all-class call and the same one-output slices one alert at a time (seed 42, all datasets and tasks; no training).

Result: single-sample calls cost about ten times the batch quotient. The alerted-class call is 13.4 ms/alert on ToN-IoT, 33.8 on UNSW-NB15 and 17.2 on Edge-IIoTset (10.6 to 10.7x); the all-class call is 5.4 to 11.2x. The reported per-alert figures therefore assume alerts are explained in batches; a deployment that explains each alert as it arrives pays the single-sample cost. Section 5.3 states this, and the limitations call the figures a batching-dependent lower bound.

DOCX/PDF rebuilt: 24 pages; cold read updated.

## 15 Dec 2026 - Interventional SHAP comparison

Gap list: interventional SHAP was the last missing attribution baseline. Added src/32_interventional_shap.py (plan writing/interventional_shap_plan.json): for seed 42 it attributes with a background sample of 100 training rows, occludes the per-alert and global top-5, and measures the top-5 overlap with path-dependent SHAP. Binary settings use 200 alerts, multi-class 50, because the interventional call is one to two orders of magnitude slower. The additivity assertion is disabled: the interventional estimator is not additive to LightGBM's predict output and SHAP raises on it.

Result: the per-alert top-5 sets overlap 0.81 to 0.93 between the two estimators and the occlusion drops are of the same order (Edge-IIoTset multi-class 0.804 against 0.843), but the global top-5 sets overlap 0.00 in all six settings. The two estimators therefore agree per alert and disagree entirely on global importance, which supports the paper's choice to claim only the local result. Section 5.5 states it.

DOCX/PDF rebuilt: 24 pages; cold read updated.

## 15 Dec 2026 - Assumptions and fragility pass

Reviewer list of nine assumptions. Seven were already stated where they arise: the grouped split and the dedup step order (Sections 4.2 and 5.1), seed non-independence (4.4), joblib serialization (4.8), host-PC scope (4.5, 4.7, 6.5), hyperparameter provenance (4.3) and the refusal to read the global |SHAP| ranking as meaningful (5.4, 6.3).

Three additions: Section 4.6 now says occlusion is off-manifold by construction but that every compared ranking uses the same replacement, so ranking comparisons are unaffected while absolute drops are not deployment effects; Section 4.7 argues the detect-explain-sign order from the envelope itself (the signed payload contains the explanation, so it must precede the signature, and the signature covers both decision and reason); and Section 6.5 states that the grouped split is not a temporal split because the released CSVs carry no usable timestamp. Section 5.4 also cites the interventional result (global top-5 overlap 0.00) as estimator dependence.

DOCX/PDF rebuilt: 24 pages; cold read updated.

## 15 Dec 2026 - Internal-contradiction pass

Reviewer list of four contradictions. Two quoted text that no longer exists in the current build: there is no "locked multi-seed protocol" sentence (Section 4.4 discloses the seed extension and Section 2.1 says only that no post-hoc hyperparameter search was run), and the occlusion numbers 0.48465/0.589 and 0.816/0.625 predate the grouped rerun.

Fixed: the fourth highlight now says the global ranking barely moves under label permutation, which is a failed sanity check, instead of framing it as survival; Section 6.3 says a stable ranking is the failing outcome, not a pass; Table 6's caption states that its occlusion figures are the fixed global top-5 while Section 5.5 reports the per-alert local and random-5 values; and Section 5.3 adds that model size does not order the costs either (all binary LightGBM models are 2.0 MB but range 2.15-4.78 ms, and Edge-IIoTset multi-class is both the largest model and the cheapest at 1.87 ms).

DOCX/PDF rebuilt: 24 pages; cold read updated.

## 15 Dec 2026 - Author-question pass

Reviewer questions answered from the current artifacts, and two clarifications added where the paper left a question open. Section 4.5 now says inference is one vectorised batch predict over the test set divided by its row count, not a per-row loop. Section 4.2 now says proto and service are kept because they are protocol and Zeek service labels, not identifiers or port proxies.

The remaining questions are answered by existing text or data: no re-dedupe is done because identical post-drop vectors are grouped (§4.2); no timestamp or port field remains in the 30 ToN-IoT features; the all-class cost does cover K outputs (Table 5 separates it from the alerted class); the 6.9 ms ML-DSA figure came from a removed build and both current backends are named in Table 7; pruned RF at 8.0 MB is 0.042 macro-F1 behind LightGBM on ToN-IoT multi-class, so no; hyperparameters were frozen before the campaign with no test tuning (§4.3); and Table 6's global and Section 5.5's local occlusion do use the same 200 alerts per model (same sampling code and seed), differing only in ranking.

DOCX/PDF rebuilt: 24 pages; cold read updated.

## 15 Dec 2026 - Nadeau-Bengio corrected paired test

Fix list (statistics): the paired intervals were naive t intervals over eight overlapping resamples of one dataset. src/11_paired_differences.py now applies the Nadeau-Bengio correction (variance scaled by 1/k + n_test/n_train, df = k-1) and writes the corrected interval and p-value beside the mean difference and sign count; the naive interval is kept in the CSV for comparison. Section 4.4 names the test and Section 5.1 reports the outcome.

Result: every paired difference is significant at p < 0.05 under the correction except UNSW-NB15 binary macro-F1 (+0.0003, p = 0.084). Edge binary p < 0.001, ToN multi-class p = 0.0009 (despite the bimodal forest), UNSW multi-class p < 0.001.

DOCX/PDF rebuilt: 24 pages; cold read updated.

## 15 Dec 2026 - PQC benchmark at 1,000 iterations

Fix list item 2: the component benchmark used 500 iterations. The 500-iteration outputs were archived at `_pqc_500_archive/` and a hashed plan (writing/pqc_benchmark_iters1000_plan.json) records the change; src/05_pqc_benchmark.py now defaults to 1,000 iterations and src/22_native_pqc_benchmark.py was run with --iters 1000.

Result: portable ML-DSA-44 sign 12.44 ms unchanged in order, native ML-DSA-44 sign 0.94 +/- 0.65 ms (median 0.72, p95 2.23), verify 0.17 ms; ML-KEM-768 encaps 0.11 ms, decaps 0.06 ms. The paired path is now portable 10.89 ms, native 1.32 ms, classical 0.24 ms per alert (portable/native 8.25x, portable/classical 45.8x, native/classical 5.55x). Because the absolute values move between sessions, Sections 6.4 and 7 now state the sign ordering and the ratio rather than a specific portable signing millisecond value. Section 5.3 also now says the alerted-class multi/binary ratios (0.64-1.06) sit below the tree-count ratio (1.33), and gives the per-1,000-trees cost (4.7-15.9 ms).

DOCX/PDF rebuilt: 24 pages; cold read updated.
