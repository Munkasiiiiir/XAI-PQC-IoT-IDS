# Paired per-alert authentication path (same session, identical envelopes)

Envelope `ids-alert/1`, mean 557 B, 500 alerts; backend order alternated per alert. Session establishment is excluded; this is the per-alert sender+receiver cost.

| Backend | Sign (ms) | Verify (ms) | Encrypt (ms) | Decrypt (ms) | Total (ms) | vs classical |
|---|---:|---:|---:|---:|---:|---:|
| portable_pqc | 12.548 | 0.273 | 0.032 | 0.010 | 12.909 | 44.7x |
| native_pqc | 1.240 | 0.247 | 0.018 | 0.007 | 1.555 | 5.4x |
| classical | 0.097 | 0.136 | 0.012 | 0.005 | 0.288 | 1.0x |

Portable PQC is 8.3x the native provider on the same path and 44.7x classical; the native provider is 5.4x classical. The portable soft backend inflates the post-quantum penalty by an order of magnitude on signing, which is the source of the earlier ratio.
