# Research strengthening summary

Post-hoc analyses on saved models and ledgers (no retraining).

## R2 Binary operational analysis (LightGBM, 8-seed mean ± SD)

| Dataset | ROC AUC | PR AUC | ECE | TPR@FPR0.1% | TPR@FPR1% |
|---|---:|---:|---:|---:|---:|
| ToN-IoT | 0.9999 ± 0.0001 | 1.0000 ± 0.0000 | 0.0025 ± 0.0005 | 0.992 ± 0.002 | 0.998 ± 0.001 |
| UNSW-NB15 | 0.9916 ± 0.0001 | 0.9954 ± 0.0001 | 0.0184 ± 0.0008 | 0.823 ± 0.010 | 0.900 ± 0.002 |
| Edge-IIoTset | 0.9925 ± 0.0002 | 0.9986 ± 0.0001 | 0.0384 ± 0.0008 | 0.883 ± 0.001 | 0.893 ± 0.002 |

## R3 Top confusions for weak classes (row-normalised, seed-averaged)

### ToN-IoT
- mitm: recall 0.871; predicted as: dos 0.045, password 0.023, normal 0.019
- xss: recall 0.002; predicted as: ransomware 0.997, injection 0.001, ddos 0.000
- ransomware: recall 0.994; predicted as: normal 0.006, xss 0.000, injection 0.000

### UNSW-NB15
- backdoor: recall 0.454; predicted as: dos 0.472, exploits 0.028, analysis 0.022
- analysis: recall 0.099; predicted as: dos 0.472, backdoor 0.274, normal 0.136
- dos: recall 0.668; predicted as: backdoor 0.180, exploits 0.101, analysis 0.019
- worms: recall 0.650; predicted as: exploits 0.212, dos 0.043, shellcode 0.029

### Edge-IIoTset
- fingerprinting: recall 0.753; predicted as: port_scanning 0.137, ddos_http 0.098, uploading 0.012
- uploading: recall 0.631; predicted as: ddos_http 0.137, port_scanning 0.068, fingerprinting 0.046
- ddos_http: recall 0.815; predicted as: fingerprinting 0.065, sql_injection 0.048, uploading 0.030
- sql_injection: recall 0.742; predicted as: ddos_http 0.104, password 0.055, xss 0.030

## R4 Alert-path budget, detect -> explain -> sign (ms, 8-seed means)

| Dataset | Task | Inference | TreeSHAP | ML-DSA sign | Total | SHAP share |
|---|---|---:|---:|---:|---:|---:|
| ToN-IoT | binary | 0.020 | 2.80 | 12.44 | 15.26 | 18.4% |
| ToN-IoT | multiclass | 0.233 | 24.08 | 12.44 | 36.75 | 65.5% |
| UNSW-NB15 | binary | 0.014 | 4.15 | 12.44 | 16.61 | 25.0% |
| UNSW-NB15 | multiclass | 0.244 | 53.41 | 12.44 | 66.10 | 80.8% |
| Edge-IIoTset | binary | 0.014 | 3.43 | 12.44 | 15.89 | 21.6% |
| Edge-IIoTset | multiclass | 0.421 | 29.35 | 12.44 | 42.21 | 69.5% |
