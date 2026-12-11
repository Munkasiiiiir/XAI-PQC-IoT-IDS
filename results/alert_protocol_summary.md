# Alert protocol: measured sign/verify and end-to-end cost (8 seeds)

Envelope `ids-alert/1`: canonical JSON with model artifact hash and top-5 local SHAP; signed, then AES-256-GCM over the length-prefixed payload. Session key from ML-KEM-768 (or ECDH-P256) + HKDF-SHA256. All times in ms per alert, mean of per-alert measurements.

| Dataset / task | Variant | Sign | Verify | Sender | Receiver | Total | Wire B |
|---|---|---:|---:|---:|---:|---:|---:|
| ToN-IoT / binary | ml_dsa_44+ml_kem_768 | 13.929 | 0.299 | 14.026 | 0.311 | 14.338 | 3016 |
| ToN-IoT / binary | ecdsa_p256+ecdh_p256 | 0.158 | 0.140 | 0.205 | 0.145 | 0.350 | 667 |
| ToN-IoT / multiclass | ml_dsa_44+ml_kem_768 | 14.863 | 0.320 | 14.969 | 0.331 | 15.300 | 3025 |
| ToN-IoT / multiclass | ecdsa_p256+ecdh_p256 | 0.194 | 0.155 | 0.251 | 0.162 | 0.412 | 676 |
| UNSW-NB15 / binary | ml_dsa_44+ml_kem_768 | 16.542 | 0.360 | 16.659 | 0.372 | 17.031 | 3020 |
| UNSW-NB15 / binary | ecdsa_p256+ecdh_p256 | 0.219 | 0.200 | 0.293 | 0.208 | 0.500 | 671 |
| UNSW-NB15 / multiclass | ml_dsa_44+ml_kem_768 | 16.177 | 0.347 | 16.292 | 0.359 | 16.651 | 3016 |
| UNSW-NB15 / multiclass | ecdsa_p256+ecdh_p256 | 0.173 | 0.150 | 0.225 | 0.156 | 0.381 | 667 |
| Edge-IIoTset / binary | ml_dsa_44+ml_kem_768 | 14.397 | 0.311 | 14.501 | 0.323 | 14.823 | 3023 |
| Edge-IIoTset / binary | ecdsa_p256+ecdh_p256 | 0.191 | 0.167 | 0.254 | 0.173 | 0.427 | 674 |
| Edge-IIoTset / multiclass | ml_dsa_44+ml_kem_768 | 14.247 | 0.348 | 14.354 | 0.359 | 14.713 | 3034 |
| Edge-IIoTset / multiclass | ecdsa_p256+ecdh_p256 | 0.173 | 0.147 | 0.223 | 0.152 | 0.376 | 685 |

Sender = canonicalisation + signature + AEAD encrypt. Receiver = AEAD decrypt + signature verify + schema/allow-list checks. Total is the per-alert authentication path only; add inference and TreeSHAP for the full detect-to-verify budget.
