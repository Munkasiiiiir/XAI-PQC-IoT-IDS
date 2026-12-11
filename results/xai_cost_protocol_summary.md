# Explanation cost: all classes vs the predicted class

TreeSHAP returns one attribution per class. The all-class column is what a single `shap_values` call costs on a K-class booster; the predicted column is the cost of the one attribution an alert actually needs, measured with a one-output slice of the same trees.

| Dataset / task | K | Inference (ms) | SHAP all classes (ms) | SHAP predicted (ms) | x inference (all) | x inference (pred) |
|---|---:|---:|---:|---:|---:|---:|
| edge_iiot / binary | 1 | 0.0145 | 2.87 +/- 1.18 | 2.87 +/- 1.18 | 194.4 | 194.4 |
| edge_iiot / multiclass | 15 | 0.4133 | 38.00 +/- 16.67 | 2.18 +/- 0.36 | 92.4 | 5.3 |
| ton_iot / binary | 1 | 0.0249 | 3.56 +/- 0.44 | 3.56 +/- 0.44 | 146.7 | 146.7 |
| ton_iot / multiclass | 10 | 0.3228 | 30.18 +/- 3.13 | 2.81 +/- 0.34 | 95.5 | 8.8 |
| unsw_nb15 / binary | 1 | 0.0148 | 4.67 +/- 1.42 | 4.67 +/- 1.42 | 312.5 | 312.5 |
| unsw_nb15 / multiclass | 10 | 0.2412 | 49.91 +/- 12.13 | 4.74 +/- 0.75 | 205.1 | 19.6 |

## Alert-rate budget (single thread)

| Dataset / task | max alerts/s (all) | max alerts/s (pred) | CPU fraction at 10 alerts/s (all) | at 10 alerts/s (pred) |
|---|---:|---:|---:|---:|
| edge_iiot / binary | 348.1 | 348.1 | 0.03 | 0.03 |
| edge_iiot / multiclass | 26.3 | 459.5 | 0.38 | 0.02 |
| ton_iot / binary | 281.2 | 281.2 | 0.04 | 0.04 |
| ton_iot / multiclass | 33.1 | 355.8 | 0.30 | 0.03 |
| unsw_nb15 / binary | 214.1 | 214.1 | 0.05 | 0.05 |
| unsw_nb15 / multiclass | 20.0 | 211.1 | 0.50 | 0.05 |

## Per-seed spread (predicted class)

| Dataset / task | median | min | max |
|---|---:|---:|---:|
| edge_iiot / binary | 2.50 | 2.01 | 5.63 |
| edge_iiot / multiclass | 2.07 | 1.86 | 2.93 |
| ton_iot / binary | 3.53 | 3.07 | 4.29 |
| ton_iot / multiclass | 2.79 | 2.39 | 3.28 |
| unsw_nb15 / binary | 4.12 | 3.65 | 7.89 |
| unsw_nb15 / multiclass | 4.61 | 3.85 | 6.22 |
