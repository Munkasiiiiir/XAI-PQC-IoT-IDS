# Explanation cost: all classes vs the predicted class

TreeSHAP returns one attribution per class. The all-class column is what a single `shap_values` call costs on a K-class booster; the predicted column is the cost of the one attribution an alert actually needs, measured with a one-output slice of the same trees.

| Dataset / task | K | Inference (ms) | SHAP all classes (ms) | SHAP predicted (ms) | x inference (all) | x inference (pred) |
|---|---:|---:|---:|---:|---:|---:|
| edge_iiot / binary | 1 | 0.0126 | 2.15 +/- 0.15 | 2.15 +/- 0.15 | 172.1 | 172.1 |
| edge_iiot / multiclass | 15 | 0.3575 | 27.49 +/- 2.29 | 1.87 +/- 0.13 | 77.4 | 5.3 |
| ton_iot / binary | 1 | 0.0264 | 4.68 +/- 1.46 | 4.68 +/- 1.46 | 181.7 | 181.7 |
| ton_iot / multiclass | 10 | 0.4710 | 38.11 +/- 7.60 | 2.98 +/- 0.24 | 83.5 | 6.6 |
| unsw_nb15 / binary | 1 | 0.0154 | 4.78 +/- 0.77 | 4.78 +/- 0.77 | 313.9 | 313.9 |
| unsw_nb15 / multiclass | 10 | 0.3462 | 54.50 +/- 13.22 | 5.05 +/- 1.07 | 166.9 | 15.6 |

## Alert-rate budget (single thread)

| Dataset / task | max alerts/s (all) | max alerts/s (pred) | CPU fraction at 10 alerts/s (all) | at 10 alerts/s (pred) |
|---|---:|---:|---:|---:|
| edge_iiot / binary | 465.8 | 465.8 | 0.02 | 0.02 |
| edge_iiot / multiclass | 36.4 | 533.5 | 0.27 | 0.02 |
| ton_iot / binary | 213.7 | 213.7 | 0.05 | 0.05 |
| ton_iot / multiclass | 26.2 | 335.4 | 0.38 | 0.03 |
| unsw_nb15 / binary | 209.1 | 209.1 | 0.05 | 0.05 |
| unsw_nb15 / multiclass | 18.4 | 198.2 | 0.54 | 0.05 |

## Per-seed spread (predicted class)

| Dataset / task | median | min | max |
|---|---:|---:|---:|
| edge_iiot / binary | 2.15 | 1.99 | 2.42 |
| edge_iiot / multiclass | 1.84 | 1.74 | 2.12 |
| ton_iot / binary | 4.60 | 3.38 | 7.97 |
| ton_iot / multiclass | 2.90 | 2.67 | 3.40 |
| unsw_nb15 / binary | 4.83 | 3.60 | 5.89 |
| unsw_nb15 / multiclass | 4.79 | 3.82 | 6.70 |
