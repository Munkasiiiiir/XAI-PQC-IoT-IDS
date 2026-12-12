# Split-validity diagnosis

Feature vectors hashed after leakage-column drops and harness coercion, before imputation/encoding. Straddle = a test row whose feature vector also appears in training under the listed seed.

## ToN-IoT

- rows after adapter dedupe: 190,474
- post-drop duplicate groups: 6,945 (54.57% of rows in a group; largest group 15,344)
- duplicate groups with conflicting binary label: 13
- duplicate groups with conflicting multi-class label: 169
- rows if dedupe moved after the drops: 93,468 (removes 97,006)
- mean test-row straddle fraction over 8 seeds: 53.743%

| seed | test rows | straddle rows | straddle % |
|---:|---:|---:|---:|
| 42 | 38,095 | 20,463 | 53.716 |
| 123 | 38,095 | 20,585 | 54.036 |
| 2024 | 38,095 | 20,450 | 53.682 |
| 7 | 38,095 | 20,497 | 53.805 |
| 13 | 38,095 | 20,440 | 53.655 |
| 19 | 38,095 | 20,401 | 53.553 |
| 2025 | 38,095 | 20,457 | 53.700 |
| 2026 | 38,095 | 20,494 | 53.797 |

Top single-feature separations (seed-42 train, |AUC|):

- proto: 0.8267
- dns_qtype: 0.75663
- dst_pkts: 0.75399
- dns_AA: 0.74909
- dns_qclass: 0.74892
- dns_RD: 0.74289
- dns_RA: 0.74142
- dns_rejected: 0.73648

## UNSW-NB15

- rows after adapter dedupe: 257,673
- post-drop duplicate groups: 15,712 (46.45% of rows in a group; largest group 483)
- duplicate groups with conflicting binary label: 414
- duplicate groups with conflicting multi-class label: 2,445
- rows if dedupe moved after the drops: 153,684 (removes 103,989)
- mean test-row straddle fraction over 8 seeds: 45.257%

| seed | test rows | straddle rows | straddle % |
|---:|---:|---:|---:|
| 42 | 51,535 | 23,369 | 45.346 |
| 123 | 51,535 | 23,289 | 45.191 |
| 2024 | 51,535 | 23,426 | 45.456 |
| 7 | 51,535 | 23,269 | 45.152 |
| 13 | 51,535 | 23,215 | 45.047 |
| 19 | 51,535 | 23,324 | 45.259 |
| 2025 | 51,535 | 23,307 | 45.226 |
| 2026 | 51,535 | 23,387 | 45.381 |

Top single-feature separations (seed-42 train, |AUC|):

- sttl: 0.8339
- dload: 0.83288
- ct_state_ttl: 0.8288
- dmean: 0.79417
- state: 0.77909
- dbytes: 0.76598
- dpkts: 0.76404
- ct_dst_sport_ltm: 0.74009

## Edge-IIoTset

- rows after adapter dedupe: 156,986
- post-drop duplicate groups: 1,771 (4.56% of rows in a group; largest group 3,507)
- duplicate groups with conflicting binary label: 149
- duplicate groups with conflicting multi-class label: 542
- rows if dedupe moved after the drops: 151,604 (removes 5,382)
- mean test-row straddle fraction over 8 seeds: 4.082%

| seed | test rows | straddle rows | straddle % |
|---:|---:|---:|---:|
| 42 | 31,398 | 1,284 | 4.089 |
| 123 | 31,398 | 1,251 | 3.984 |
| 2024 | 31,398 | 1,317 | 4.195 |
| 7 | 31,398 | 1,298 | 4.134 |
| 13 | 31,398 | 1,282 | 4.083 |
| 19 | 31,398 | 1,271 | 4.048 |
| 2025 | 31,398 | 1,272 | 4.051 |
| 2026 | 31,398 | 1,277 | 4.067 |

Top single-feature separations (seed-42 train, |AUC|):

- tcp.seq: 0.66526
- tcp.flags.ack: 0.62341
- tcp.checksum: 0.61985
- tcp.flags: 0.61711
- tcp.ack_raw: 0.61597
- mqtt.hdrflags: 0.60303
- mqtt.msgtype: 0.60303
- mqtt.len: 0.57695
