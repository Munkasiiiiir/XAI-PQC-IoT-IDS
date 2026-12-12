# Alert protocol: measured sign/verify and end-to-end cost (8 seeds)

Envelope `ids-alert/1`: canonical JSON with model artifact hash and top-5 local SHAP; signed, then AES-256-GCM over the length-prefixed payload. Session key from ML-KEM-768 (or ECDH-P256) + HKDF-SHA256. All times in ms per alert, mean of per-alert measurements.

| Dataset / task | Variant | Sign | Verify | Sender | Receiver | Total | Wire B |
|---|---|---:|---:|---:|---:|---:|---:|
| ToN-IoT / binary | ml_dsa_44+ml_kem_768 | 11.955 | 0.259 | 12.034 | 0.267 | 12.301 | 3016 |
| ToN-IoT / binary | ecdsa_p256+ecdh_p256 | 0.129 | 0.102 | 0.162 | 0.106 | 0.268 | 667 |
| ToN-IoT / multiclass | ml_dsa_44+ml_kem_768 | 12.259 | 0.263 | 12.340 | 0.273 | 12.613 | 3025 |
| ToN-IoT / multiclass | ecdsa_p256+ecdh_p256 | 0.131 | 0.114 | 0.167 | 0.118 | 0.285 | 676 |
| UNSW-NB15 / binary | ml_dsa_44+ml_kem_768 | 11.761 | 0.255 | 11.836 | 0.263 | 12.099 | 3020 |
| UNSW-NB15 / binary | ecdsa_p256+ecdh_p256 | 0.122 | 0.108 | 0.157 | 0.112 | 0.269 | 671 |
| UNSW-NB15 / multiclass | ml_dsa_44+ml_kem_768 | 11.818 | 0.254 | 11.891 | 0.263 | 12.154 | 3016 |
| UNSW-NB15 / multiclass | ecdsa_p256+ecdh_p256 | 0.138 | 0.115 | 0.177 | 0.119 | 0.297 | 667 |
| Edge-IIoTset / binary | ml_dsa_44+ml_kem_768 | 16.306 | 0.344 | 16.415 | 0.356 | 16.771 | 3023 |
| Edge-IIoTset / binary | ecdsa_p256+ecdh_p256 | 0.158 | 0.130 | 0.202 | 0.135 | 0.337 | 674 |
| Edge-IIoTset / multiclass | ml_dsa_44+ml_kem_768 | 14.843 | 0.319 | 14.947 | 0.330 | 15.277 | 3033 |
| Edge-IIoTset / multiclass | ecdsa_p256+ecdh_p256 | 0.185 | 0.166 | 0.251 | 0.172 | 0.424 | 684 |

Sender = canonicalisation + signature + AEAD encrypt. Receiver = AEAD decrypt + signature verify + schema/allow-list checks. Total is the per-alert authentication path only; add inference and TreeSHAP for the full detect-to-verify budget.
