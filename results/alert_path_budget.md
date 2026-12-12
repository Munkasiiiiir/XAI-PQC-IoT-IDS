# Corrected alert-path budget (detect + explain alerted class + sign/verify)

The protocol JSON also stores a detect_explain_sign_verify_ms field, but it adds the all-class SHAP timing; the budget below adds the alerted-class cost instead. Components come from separate measurement sessions, so this is a budget, not one clock.

| Dataset / task | Inference | Alerted-class SHAP | Crypto total | Full path | Crypto share |
|---|---:|---:|---:|---:|---:|
| edge_iiot / binary | 0.0126 | 2.15 | 16.77 | 18.93 | 89% |
| edge_iiot / multiclass | 0.3575 | 1.87 | 15.28 | 17.51 | 87% |
| ton_iot / binary | 0.0264 | 4.68 | 12.30 | 17.01 | 72% |
| ton_iot / multiclass | 0.4710 | 2.98 | 12.61 | 16.07 | 79% |
| unsw_nb15 / binary | 0.0154 | 4.78 | 12.10 | 16.90 | 72% |
| unsw_nb15 / multiclass | 0.3462 | 5.05 | 12.15 | 17.55 | 69% |

## Native crypto backend (OpenSSL 3.5.5 provider)

Native crypto term is the paired per-alert authentication path from results/pqc_backend_path.json applied to the same inference and alerted-class SHAP terms. At this envelope size the crypto cost is effectively constant.

| Dataset / task | Full path (ms) | Crypto share | Sign share |
|---|---:|---:|---:|
| edge_iiot / binary | 3.71 | 42% | 33% |
| edge_iiot / multiclass | 3.79 | 41% | 33% |
| ton_iot / binary | 6.26 | 25% | 20% |
| ton_iot / multiclass | 5.01 | 31% | 25% |
| unsw_nb15 / binary | 6.35 | 24% | 20% |
| unsw_nb15 / multiclass | 6.95 | 22% | 18% |
