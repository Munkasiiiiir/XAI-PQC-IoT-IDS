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

## Native crypto backend (OpenSSL 3.5.5 provider)

Native crypto term is the paired per-alert authentication path from results/pqc_backend_path.json applied to the same inference and alerted-class SHAP terms. At this envelope size the crypto cost is effectively constant.

| Dataset / task | Full path (ms) | Crypto share | Sign share |
|---|---:|---:|---:|
| edge_iiot / binary | 4.44 | 35% | 28% |
| edge_iiot / multiclass | 4.14 | 38% | 30% |
| ton_iot / binary | 5.14 | 30% | 24% |
| ton_iot / multiclass | 4.69 | 33% | 26% |
| unsw_nb15 / binary | 6.24 | 25% | 20% |
| unsw_nb15 / multiclass | 6.53 | 24% | 19% |
