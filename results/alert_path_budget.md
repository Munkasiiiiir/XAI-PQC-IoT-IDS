# Corrected alert-path budget (detect + explain alerted class + sign/verify)

The protocol JSON also stores a detect_explain_sign_verify_ms field, but it adds the all-class SHAP timing; the budget below adds the alerted-class cost instead. Components come from separate measurement sessions, so this is a budget, not one clock.

| Dataset / task | Inference | Alerted-class SHAP | Crypto total | Full path | Crypto share |
|---|---:|---:|---:|---:|---:|
| edge_iiot / binary | 0.0145 | 2.87 | 14.82 | 17.71 | 84% |
| edge_iiot / multiclass | 0.4133 | 2.18 | 14.71 | 17.30 | 85% |
| ton_iot / binary | 0.0249 | 3.56 | 14.34 | 17.92 | 80% |
| ton_iot / multiclass | 0.3228 | 2.81 | 15.30 | 18.43 | 83% |
| unsw_nb15 / binary | 0.0148 | 4.67 | 17.03 | 21.72 | 78% |
| unsw_nb15 / multiclass | 0.2412 | 4.74 | 16.65 | 21.63 | 77% |
