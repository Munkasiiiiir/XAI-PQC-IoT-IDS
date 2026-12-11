# Alert protocol specification (ids-alert/1)

Implemented in `src/17_alert_protocol.py`; measured in `results/alert_protocol_findings.json`.

## Roles

- **Detector node** holds an ML-DSA-44 signing keypair and the gateway ML-KEM-768 public key.
- **Gateway** holds the ML-DSA-44 verification key, an ML-KEM-768 keypair, and an allow-list of model artifact hashes.

## Session setup (once per node)

1. Node calls `ML-KEM-768.encaps(gateway_pk)` and obtains `(ciphertext, shared_secret)`.
2. Gateway calls `ML-KEM-768.decaps(gateway_sk, ciphertext)` to recover the same secret.
3. Both sides run `HKDF-SHA256(salt=b"ids-alert/1", info=b"ids-alert-session")` to derive a 32-byte AES-256-GCM key.
4. The ciphertext travels with the first alert; no long-term symmetric secret is stored.

## Per-alert envelope

Canonical UTF-8 JSON, keys sorted, separators `,` and `:`, no whitespace:

| Field | Type | Meaning |
|---|---|---|
| `schema` | string | `ids-alert/1` |
| `dataset`, `seed`, `task` | string/int/string | provenance of the model and split |
| `model_sha256` | hex | SHA-256 of the serialized LightGBM artifact |
| `alert_id` | int | row index in the test split |
| `timestamp_ms` | int | UTC milliseconds at envelope creation |
| `class_id`, `class_name` | int/string | predicted class |
| `confidence` | float | predicted-class probability, 6 decimals |
| `feature_digest_sha256` | hex | SHA-256 of the float32 feature vector bytes |
| `top_k_shap` | array | five `{feature, value}` pairs, locally highest absolute SHAP for the predicted class |

## Send path

1. Serialize the envelope to canonical bytes `P`.
2. `S = ML-DSA-44.sign(node_sk, P)`.
3. `M = uint32be(len(P)) || P || S`.
4. `N = random(12)`, `C = AES-256-GCM.encrypt(key, N, M, aad=b"ids-alert/1")`.
5. Wire message is `N || C`.

## Receive path

1. Split nonce, decrypt; a tag failure rejects the alert.
2. Read the length prefix, split payload and signature.
3. `ML-DSA-44.verify(gateway_pk, P, S)`; a failure rejects the alert.
4. Parse JSON; require `schema == ids-alert/1` and `model_sha256` in the allow-list.

## What is deliberately not claimed

- Cryptography is not part of the detector `f_theta`; it authenticates the alert record.
- Timings are host-PC software timings, not MCU measurements.
- The classical comparator uses the same envelope and transport, so only the asymmetric primitives differ.
