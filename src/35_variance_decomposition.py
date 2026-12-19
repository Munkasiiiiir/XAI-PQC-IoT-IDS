"""Variance decomposition (T-004): split variance vs model-seed variance.

Two arms per dataset/task, LightGBM with the frozen hyperparameters:
  A. fixed split (base seed), varying model random_state
  B. fixed model random_state, varying split seed

Reports the variance of macro-F1 (multi-class) or F1 (binary) in each arm,
so "eight seeds" is not described as if it separated the two sources.

Writes results/variance_decomposition.csv incrementally.
"""
import csv
import sys
import time
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
from adapters import get_adapter  # noqa: E402

ROOT = H.ROOT
OUT = ROOT / "results" / "variance_decomposition.csv"
BASE = 42
DRAWS = [42, 7, 13, 19, 2025]
DATASETS = ["ton_iot", "unsw_nb15", "edge_iiot"]


def make_model(seed, task):
    n = 300 if task == "binary" else 400
    return LGBMClassifier(n_estimators=n, random_state=seed, n_jobs=H.THREADS,
                          **H.LGBM_COMMON)


def score(data, task, model_seed):
    ytr = data["y_multi_train"] if task == "multiclass" else data["y_bin_train"]
    yte = data["y_multi_test"] if task == "multiclass" else data["y_bin_test"]
    m = make_model(model_seed, task)
    m.fit(data["X_train"], ytr)
    avg = "macro" if task == "multiclass" else "binary"
    return f1_score(yte, m.predict(data["X_test"]), average=avg)


def main() -> int:
    fields = ["dataset", "task", "arm", "draw", "f1", "seconds"]
    exists = OUT.exists()
    f = open(OUT, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=fields)
    if not exists:
        w.writeheader()

    for ds in DATASETS:
        adapter = get_adapter(ds)
        base_data = H.prepare_split(adapter, BASE)
        for task in ("multiclass", "binary"):
            t0 = time.time()
            f1 = score(base_data, task, BASE)
            w.writerow({"dataset": ds, "task": task, "arm": "reference", "draw": BASE,
                        "f1": round(f1, 4), "seconds": round(time.time() - t0, 1)})
            f.flush()
            # A: fixed split, varying model seed
            for s in DRAWS:
                if s == BASE:
                    continue
                t0 = time.time()
                f1 = score(base_data, task, s)
                w.writerow({"dataset": ds, "task": task, "arm": "model_seed", "draw": s,
                            "f1": round(f1, 4), "seconds": round(time.time() - t0, 1)})
                f.flush()
            # B: fixed model seed, varying split
            for s in DRAWS:
                if s == BASE:
                    continue
                t0 = time.time()
                data = H.prepare_split(adapter, s)
                f1 = score(data, task, BASE)
                w.writerow({"dataset": ds, "task": task, "arm": "split", "draw": s,
                            "f1": round(f1, 4), "seconds": round(time.time() - t0, 1)})
                f.flush()
            print(f"{ds} {task}: done", flush=True)
    f.close()

    # summary
    rows = list(csv.DictReader(open(OUT, encoding="utf-8")))
    print("\narm variances (var of F1 across draws, incl. reference):", flush=True)
    for ds in DATASETS:
        for task in ("multiclass", "binary"):
            for arm in ("model_seed", "split"):
                vals = [float(r["f1"]) for r in rows
                        if r["dataset"] == ds and r["task"] == task and r["arm"] in (arm, "reference")
                        and (r["arm"] == arm or r["draw"] == str(BASE))]
                print(f"  {ds} {task} {arm}: n={len(vals)} mean={np.mean(vals):.4f} "
                      f"var={np.var(vals, ddof=1) if len(vals) > 1 else 0:.6f}", flush=True)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
