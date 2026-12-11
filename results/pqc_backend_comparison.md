# PQC backend comparison: portable pqcrypto 1.0.0 vs native OpenSSL

Both backends were measured on the same host with per-operation wall clock. `pqcrypto 1.0.0` wraps the Rust `backbone-ml-dsa` / `backbone-ml-kem` crates with their `soft` (portable, no SIMD) backend; the native numbers come from the OpenSSL 3.5.5 provider in `libcrypto`.

| Algorithm | Op | pqcrypto soft (ms) | native (ms) | soft / native |
|---|---|---:|---:|---:|
| ML-DSA-44 | sign | 12.444 +/- 1.889 | 1.046 | 11.9x |
| ML-DSA-44 | verify | 0.239 +/- 0.046 | 0.204 | 1.2x |
| ML-DSA-65 | sign | 16.158 +/- 2.255 | 1.646 | 9.8x |
| ML-DSA-65 | verify | 0.409 +/- 0.067 | 0.301 | 1.4x |
| ML-DSA-87 | sign | 23.136 +/- 4.636 | 1.988 | 11.6x |
| ML-DSA-87 | verify | 0.558 +/- 0.066 | 0.557 | 1.0x |
| ML-KEM-512 | encaps | 0.095 +/- 0.019 | 0.080 | 1.2x |
| ML-KEM-512 | decaps | 0.114 +/- 0.009 | 0.058 | 2.0x |
| ML-KEM-768 | encaps | 0.154 +/- 0.012 | 0.089 | 1.7x |
| ML-KEM-768 | decaps | 0.203 +/- 0.028 | 0.070 | 2.9x |
| ML-KEM-1024 | encaps | 0.197 +/- 0.019 | 0.133 | 1.5x |
| ML-KEM-1024 | decaps | 0.256 +/- 0.028 | 0.087 | 2.9x |

The gap is concentrated in signing: the portable soft backend spends about ten times longer than the native provider on ML-DSA sign, which is what turns a normal sign/verify asymmetry into the earlier implausible ratio. The native sign/verify ratio is about four to five, and the native numbers agree in order of magnitude with `openssl speed` on the same library.
