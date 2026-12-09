# Fair baseline comparison (8-seed means)

Capacity-matched baselines under the same splits and feature policy. No test-set tuning.

| Dataset | Task | Model | macro-F1 | Size MB | Infer ms/sample | Pareto |
|---|---|---|---:|---:|---:|---|
| Edge-IIoTset | binary | RandomForest | 0.9336 | 98.6 | 0.0117 | YES |
| Edge-IIoTset | binary | RandomForest-pruned | 0.9068 | 1.3 | 0.0075 | no |
| Edge-IIoTset | binary | ExtraTrees | 0.6623 | 2.9 | 0.0082 | no |
| Edge-IIoTset | binary | LightGBM | 0.9102 | 2.0 | 0.0153 | YES |
| Edge-IIoTset | binary | XGBoost | 0.9078 | 0.7 | 0.0048 | YES |
| Edge-IIoTset | multiclass | RandomForest | 0.8298 | 1039.2 | 0.0408 | no |
| Edge-IIoTset | multiclass | RandomForest-pruned | 0.7376 | 4.9 | 0.0187 | YES |
| Edge-IIoTset | multiclass | ExtraTrees | 0.6192 | 19.4 | 0.0196 | no |
| Edge-IIoTset | multiclass | LightGBM | 0.8312 | 35.9 | 0.4570 | no |
| Edge-IIoTset | multiclass | XGBoost | 0.8340 | 12.3 | 0.0733 | YES |
| ToN-IoT | binary | RandomForest | 0.9969 | 16.1 | 0.0111 | YES |
| ToN-IoT | binary | RandomForest-pruned | 0.9915 | 2.6 | 0.0069 | no |
| ToN-IoT | binary | ExtraTrees | 0.9010 | 2.2 | 0.0079 | no |
| ToN-IoT | binary | LightGBM | 0.9969 | 2.0 | 0.0269 | YES |
| ToN-IoT | binary | XGBoost | 0.9957 | 0.8 | 0.0042 | YES |
| ToN-IoT | multiclass | RandomForest | 0.9533 | 161.7 | 0.0199 | no |
| ToN-IoT | multiclass | RandomForest-pruned | 0.9181 | 8.0 | 0.0146 | YES |
| ToN-IoT | multiclass | ExtraTrees | 0.5754 | 6.1 | 0.0137 | YES |
| ToN-IoT | multiclass | LightGBM | 0.9543 | 25.5 | 0.3304 | YES |
| ToN-IoT | multiclass | XGBoost | 0.9518 | 9.7 | 0.0488 | YES |
| UNSW-NB15 | binary | RandomForest | 0.9468 | 276.3 | 0.0155 | YES |
| UNSW-NB15 | binary | RandomForest-pruned | 0.9192 | 3.4 | 0.0078 | no |
| UNSW-NB15 | binary | ExtraTrees | 0.9105 | 8.8 | 0.0097 | no |
| UNSW-NB15 | binary | LightGBM | 0.9440 | 2.0 | 0.0154 | YES |
| UNSW-NB15 | binary | XGBoost | 0.9383 | 0.8 | 0.0042 | YES |
| UNSW-NB15 | multiclass | RandomForest | 0.5847 | 1110.4 | 0.0302 | no |
| UNSW-NB15 | multiclass | RandomForest-pruned | 0.4696 | 9.3 | 0.0137 | YES |
| UNSW-NB15 | multiclass | ExtraTrees | 0.4077 | 33.6 | 0.0165 | no |
| UNSW-NB15 | multiclass | LightGBM | 0.5927 | 26.4 | 0.2708 | YES |
| UNSW-NB15 | multiclass | XGBoost | 0.5815 | 12.0 | 0.0495 | YES |

Pareto: non-dominated on eight-seed mean macro-F1 versus serialized size among these five methods.
