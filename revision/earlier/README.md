# Earlier split code and scores

Copies from the co-author's fork, https://github.com/abdu11ahmahm00d/XAI-PQC-IoT-IDS, branch `seed-extension`, commit 23eb2c2c6354f68bd4be62a554ff109279a11e2c (26 December 2026). They are kept for the record; no number in the paper comes from them.

- `src/harness.py`: the split and training code. The coarse split was added in commit a6f1a11c53257a98364718b3bc811dca904d7065.
- `results/findings_all.json`: the scores that version produced.
- `results/artefact_features.json`, `results/artefact_split_control.json`: its artefact audit, it reported 0.301 and 0.098 on the regrouped Edge-IIoTset split. `freshsplit.py` in the package gives the same two values; the paper cites that run (Table S14).
- `writing/coarse_stratified_split_plan.json`: its plan.

`../split_lineage.py` compares these splits with the current ones and refits some of the models.

The code was written for pandas 2. With pandas 3 its test for text columns no longer matches, numbers stored as text stay text, and Edge-IIoTset gets other groups. `split_lineage.py` therefore switches pandas 3 back to the older string type.
