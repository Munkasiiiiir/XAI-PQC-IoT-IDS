# TreeSHAP faithfulness (8 seeds)

Mean +/- SD over seeds 42, 123, 2024, 7, 13, 19, 2025 and 2026.
High Spearman after randomisation means the ranking barely changed; a large occlusion drop means removing top features changed the decision.

| Dataset / task | Model randomisation rho | Data randomisation rho | Occlusion drop | Flip rate |
|---|---|---|---|---|
| ToN-IoT / binary | 0.953 +/- 0.012 | 0.832 +/- 0.037 | 0.00720 | 0.001 |
| ToN-IoT / multiclass | 0.988 +/- 0.004 | 0.933 +/- 0.017 | 0.85400 | 0.871 |
| UNSW-NB15 / binary | 0.799 +/- 0.029 | 0.218 +/- 0.058 | 0.09471 | 0.018 |
| UNSW-NB15 / multiclass | 0.939 +/- 0.013 | 0.531 +/- 0.033 | 0.52566 | 0.710 |
| Edge-IIoTset / binary | 0.982 +/- 0.004 | 0.918 +/- 0.021 | 0.32976 | 0.380 |
| Edge-IIoTset / multiclass | 0.996 +/- 0.001 | 0.962 +/- 0.005 | 0.48465 | 0.589 |

## Reading the result

The model-randomisation test shuffles leaf values while preserving tree structure. If the global |SHAP| ranking stays almost identical, the importance map is not strongly model-dependent. The data-randomisation test refits on permuted labels; a high Spearman there means the ranking survives label permutation and is therefore insensitive, which under Adebayo et al. is a failure of the sanity check, not a pass. The occlusion test replaces the top five features with the training median (numeric) or training mode (ordinal-encoded categorical) and measures the change in predicted-class probability and the class-flip rate.

Report these values as measured. Do not describe TreeSHAP as validated by these tests if the ranking barely changes or occlusion does not move the decision. Methods: arXiv:1810.03292 and arXiv:2002.11097.
