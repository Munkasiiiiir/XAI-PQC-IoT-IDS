# Paired per-alert authentication path (same session, identical envelopes)

Envelope `ids-alert/1`, mean 557 B, 500 alerts; backend order alternated per alert. Session establishment is excluded; this is the per-alert sender+receiver cost.

| Backend | Sign (ms) | Verify (ms) | Encrypt (ms) | Decrypt (ms) | Total (ms) | vs classical |
|---|---:|---:|---:|---:|---:|---:|
| portable_pqc | 10.601 | 0.227 | 0.018 | 0.007 | 10.885 | 45.8x |
| native_pqc | 1.065 | 0.205 | 0.012 | 0.005 | 1.319 | 5.5x |
| classical | 0.081 | 0.114 | 0.009 | 0.004 | 0.238 | 1.0x |

Portable PQC is 8.2x the native provider on the same path and 45.8x classical; the native provider is 5.5x classical. The portable soft backend inflates the post-quantum penalty by an order of magnitude on signing, which is the source of the earlier ratio.
