# MLP baseline (8-seed means)

One hidden layer of 64 units, standardised features, early stopping; same grouped split and seeds as every other model.

| Dataset | Task | macro-F1 | F1 | Size MB | Infer ms/sample |
|---|---|---:|---:|---:|---:|
| Edge-IIoTset | binary | 0.7835 | 0.9494 | 0.1 | 0.0009 |
| Edge-IIoTset | multiclass | 0.6122 | 0.6122 | 0.1 | 0.0013 |
| ToN-IoT | binary | 0.9783 | 0.9904 | 0.1 | 0.0007 |
| ToN-IoT | multiclass | 0.5611 | 0.5611 | 0.1 | 0.0011 |
| UNSW-NB15 | binary | 0.9231 | 0.9447 | 0.1 | 0.0009 |
| UNSW-NB15 | multiclass | 0.4544 | 0.4544 | 0.1 | 0.0013 |
