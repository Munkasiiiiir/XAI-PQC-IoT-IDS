# num_leaves sensitivity (grouped split)

Frozen value is 63; 31 and 127 are provenance checks, not tuning. Eight-seed headline numbers stay at 63.

| Dataset | Task | 31 | 63 | 127 | max |Δ| vs 63 |
|---|---|---:|---:|---:|---:|
| ton_iot | binary | 0.9975 | 0.9976 | 0.9978 | 0.0002 |
| ton_iot | multiclass | 0.8191 | 0.8189 | 0.8192 | 0.0003 |
| unsw_nb15 | binary | 0.9535 | 0.9558 | 0.9574 | 0.0024 |
| unsw_nb15 | multiclass | 0.6209 | 0.6251 | 0.6280 | 0.0041 |
| edge_iiot | binary | 0.9701 | 0.9695 | 0.9703 | 0.0008 |
| edge_iiot | multiclass | 0.8528 | 0.8480 | 0.8463 | 0.0048 |

Three-seed means. A large delta would mean the headline depends on 63; a small one means the choice is not load-bearing.
