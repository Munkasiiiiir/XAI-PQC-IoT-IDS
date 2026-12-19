# Fair baseline comparison (8-seed means)

Capacity-matched baselines under the same splits and feature policy. No test-set tuning.

| Dataset | Task | Model | macro-F1 | Size MB | Infer ms/sample | Pareto |
|---|---|---|---:|---:|---:|---|
| Edge-IIoTset | binary | RandomForest | 0.9343 | 98.3 | 0.0073 | YES |
| Edge-IIoTset | binary | RandomForest-pruned | 0.9082 | 1.3 | 0.0053 | no |
| Edge-IIoTset | binary | ExtraTrees | 0.6567 | 2.9 | 0.0061 | no |
| Edge-IIoTset | binary | LightGBM | 0.9106 | 2.0 | 0.0122 | YES |
| Edge-IIoTset | binary | XGBoost | 0.9085 | 0.7 | 0.0034 | YES |
| Edge-IIoTset | multiclass | RandomForest | 0.8704 | 1029.7 | 0.0195 | YES |
| Edge-IIoTset | multiclass | RandomForest-pruned | 0.7767 | 4.8 | 0.0130 | YES |
| Edge-IIoTset | multiclass | ExtraTrees | 0.6443 | 19.1 | 0.0139 | no |
| Edge-IIoTset | multiclass | LightGBM | 0.8488 | 35.8 | 0.2694 | no |
| Edge-IIoTset | multiclass | XGBoost | 0.8602 | 12.2 | 0.0552 | YES |
| ToN-IoT | binary | RandomForest | 0.9945 | 16.0 | 0.0088 | no |
| ToN-IoT | binary | RandomForest-pruned | 0.9896 | 2.5 | 0.0057 | no |
| ToN-IoT | binary | ExtraTrees | 0.8981 | 2.2 | 0.0064 | no |
| ToN-IoT | binary | LightGBM | 0.9947 | 2.0 | 0.0222 | YES |
| ToN-IoT | binary | XGBoost | 0.9940 | 0.8 | 0.0046 | YES |
| ToN-IoT | multiclass | RandomForest | 0.9023 | 164.3 | 0.0147 | YES |
| ToN-IoT | multiclass | RandomForest-pruned | 0.7769 | 8.0 | 0.0141 | YES |
| ToN-IoT | multiclass | ExtraTrees | 0.5538 | 6.0 | 0.0134 | YES |
| ToN-IoT | multiclass | LightGBM | 0.8192 | 25.4 | 0.3099 | no |
| ToN-IoT | multiclass | XGBoost | 0.8333 | 9.6 | 0.0536 | YES |
| UNSW-NB15 | binary | RandomForest | 0.9412 | 272.8 | 0.0114 | no |
| UNSW-NB15 | binary | RandomForest-pruned | 0.9193 | 3.4 | 0.0056 | no |
| UNSW-NB15 | binary | ExtraTrees | 0.9102 | 8.8 | 0.0074 | no |
| UNSW-NB15 | binary | LightGBM | 0.9416 | 2.0 | 0.0151 | YES |
| UNSW-NB15 | binary | XGBoost | 0.9371 | 0.8 | 0.0038 | YES |
| UNSW-NB15 | multiclass | RandomForest | 0.6099 | 1077.7 | 0.0219 | no |
| UNSW-NB15 | multiclass | RandomForest-pruned | 0.4768 | 9.4 | 0.0120 | YES |
| UNSW-NB15 | multiclass | ExtraTrees | 0.4090 | 33.4 | 0.0139 | no |
| UNSW-NB15 | multiclass | LightGBM | 0.6238 | 26.4 | 0.2723 | YES |
| UNSW-NB15 | multiclass | XGBoost | 0.6010 | 11.9 | 0.0464 | YES |

Pareto: non-dominated on eight-seed mean macro-F1 versus serialized size among these five methods.
