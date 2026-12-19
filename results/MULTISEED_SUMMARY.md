# Multi-seed findings

n=8 seeds: mean +/- sd (min-max). Cross-dataset macro-F1 is descriptive, not a head-to-head test.

## edge_iiot

Seeds: 7, 13, 19, 42, 123, 2024, 2025, 2026

| task/model | macro-F1 (mean±sd) | F1 | size MB | infer ms | SHAP ms/alert |
|---|---|---|---|---|---|
| binary/LightGBM | 0.9106±0.0021 | 0.9696±0.0008 | 2.0 | 0.0140 | 3.43±1.73 |
| binary/RandomForest | 0.9343±0.0017 | 0.9802±0.0005 | 98.3 | 0.0096 | n/a |
| multiclass/LightGBM | 0.8488±0.0018 | 0.8488±0.0018 | 35.8 | 0.4209 | 29.35±2.96 |
| multiclass/RandomForest | 0.8704±0.0025 | 0.8704±0.0025 | 1029.7 | 0.0311 | n/a |

## ton_iot

Seeds: 7, 13, 19, 42, 123, 2024, 2025, 2026

| task/model | macro-F1 (mean±sd) | F1 | size MB | infer ms | SHAP ms/alert |
|---|---|---|---|---|---|
| binary/LightGBM | 0.9947±0.0010 | 0.9976±0.0004 | 2.0 | 0.0200 | 2.80±0.09 |
| binary/RandomForest | 0.9945±0.0009 | 0.9975±0.0004 | 16.0 | 0.0062 | n/a |
| multiclass/LightGBM | 0.8192±0.0016 | 0.8192±0.0016 | 25.4 | 0.2327 | 24.08±3.02 |
| multiclass/RandomForest | 0.9023±0.0701 | 0.9023±0.0701 | 164.3 | 0.0124 | n/a |

## unsw_nb15

Seeds: 7, 13, 19, 42, 123, 2024, 2025, 2026

| task/model | macro-F1 (mean±sd) | F1 | size MB | infer ms | SHAP ms/alert |
|---|---|---|---|---|---|
| binary/LightGBM | 0.9416±0.0005 | 0.9559±0.0004 | 2.0 | 0.0139 | 4.15±0.38 |
| binary/RandomForest | 0.9413±0.0008 | 0.9574±0.0006 | 272.8 | 0.0105 | n/a |
| multiclass/LightGBM | 0.6238±0.0054 | 0.6238±0.0054 | 26.4 | 0.2441 | 53.41±15.47 |
| multiclass/RandomForest | 0.6099±0.0073 | 0.6099±0.0073 | 1077.7 | 0.0224 | n/a |
