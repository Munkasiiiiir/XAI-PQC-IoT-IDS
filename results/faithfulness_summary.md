# TreeSHAP faithfulness (8 seeds)

Mean +/- SD over seeds 42, 123, 2024, 7, 13, 19, 2025 and 2026.
High Spearman after randomisation means the ranking barely changed; a large occlusion drop means removing top features changed the decision.

| Dataset / task | Model randomisation rho | Data randomisation rho | Occlusion drop | Flip rate |
|---|---|---|---|---|
| ToN-IoT / binary | 0.942 +/- 0.010 | 0.852 +/- 0.017 | 0.00245 | 0.001 |
| ToN-IoT / multiclass | 0.986 +/- 0.006 | 0.935 +/- 0.011 | 0.87376 | 0.891 |
| UNSW-NB15 / binary | 0.764 +/- 0.021 | 0.184 +/- 0.073 | 0.09751 | 0.026 |
| UNSW-NB15 / multiclass | 0.921 +/- 0.016 | 0.536 +/- 0.027 | 0.54302 | 0.731 |
| Edge-IIoTset / binary | 0.980 +/- 0.005 | 0.920 +/- 0.014 | 0.32626 | 0.382 |
| Edge-IIoTset / multiclass | 0.995 +/- 0.001 | 0.963 +/- 0.004 | 0.50043 | 0.573 |

## Reading the result

The model-randomisation test shuffles leaf values while preserving tree structure. If the global |SHAP| ranking stays almost identical, the importance map is not strongly model-dependent. The data-randomisation test refits on permuted labels; a high Spearman there means the ranking survives label permutation and is therefore insensitive, which under Adebayo et al. is a failure of the sanity check, not a pass. The occlusion test replaces the top five features with the training median (numeric) or training mode (ordinal-encoded categorical) and measures the change in predicted-class probability and the class-flip rate.

Report these values as measured. Do not describe TreeSHAP as validated by these tests if the ranking barely changes or occlusion does not move the decision. Methods: arXiv:1810.03292 and arXiv:2002.11097.
