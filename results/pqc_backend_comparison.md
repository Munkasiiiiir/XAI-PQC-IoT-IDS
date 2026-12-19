# PQC backend comparison: portable pqcrypto 1.0.0 vs native OpenSSL

Both backends were measured on the same host with per-operation wall clock. `pqcrypto 1.0.0` wraps the Rust `backbone-ml-dsa` / `backbone-ml-kem` crates with their `soft` (portable, no SIMD) backend; the native numbers come from the OpenSSL 3.5.5 provider in `libcrypto`.

| Algorithm | Op | pqcrypto soft (ms) | native (ms) | soft / native |
|---|---|---:|---:|---:|
| ML-DSA-44 | sign | 12.679 +/- 14.785 | 0.941 | 13.5x |
| ML-DSA-44 | verify | 0.197 +/- 0.017 | 0.170 | 1.2x |
| ML-DSA-65 | sign | 14.383 +/- 1.481 | 1.675 | 8.6x |
| ML-DSA-65 | verify | 0.315 +/- 0.033 | 0.320 | 1.0x |
| ML-DSA-87 | sign | 20.811 +/- 3.306 | 1.780 | 11.7x |
| ML-DSA-87 | verify | 0.499 +/- 0.038 | 0.443 | 1.1x |
| ML-KEM-512 | encaps | 0.082 +/- 0.008 | 0.062 | 1.3x |
| ML-KEM-512 | decaps | 0.119 +/- 0.007 | 0.063 | 1.9x |
| ML-KEM-768 | encaps | 0.122 +/- 0.015 | 0.112 | 1.1x |
| ML-KEM-768 | decaps | 0.161 +/- 0.028 | 0.064 | 2.5x |
| ML-KEM-1024 | encaps | 0.192 +/- 0.016 | 0.108 | 1.8x |
| ML-KEM-1024 | decaps | 0.216 +/- 0.025 | 0.081 | 2.7x |

The gap is concentrated in signing: the portable soft backend spends about ten times longer than the native provider on ML-DSA sign, which is what turns a normal sign/verify asymmetry into the earlier implausible ratio. The native sign/verify ratio is about four to five, and the native numbers agree in order of magnitude with `openssl speed` on the same library.
