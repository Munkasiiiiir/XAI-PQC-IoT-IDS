"""Size sweep for T-003: model size and macro-F1 across five sizes per learner.

LightGBM: num_leaves in {15, 31, 63, 127, 255} with n_estimators fixed.
Random Forest: max_depth in {4, 6, 8, 12, None} with fixed trees.
One dataset, both tasks, seed 42 (seed bands run after this pilot).
Writes results/size_sweep.csv incrementally so an outage costs one fit.
"""
import csv
import json
import sys
import time
from pathlib import Path

import io
import joblib
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
from adapters import get_adapter  # noqa: E402

ROOT = H.ROOT
OUT = ROOT / "results" / "size_sweep.csv"
SEED = 42
DATASET = sys.argv[1] if len(sys.argv) > 1 else "ton_iot"

LGBM_SIZES = [15, 31, 63, 127, 255]
RF_SIZES = [4, 6, 8, 12, None]


def size_mb(model) -> float:
    buf = io.BytesIO()
    joblib.dump(model, buf)
    return buf.tell() / 1e6


def main() -> int:
    adapter = get_adapter(DATASET)
    data = H.prepare_split(adapter, SEED)
    X_tr, y_tr = data["X_train"], data["y_multi_train"]
    X_te, y_te = data["X_test"], data["y_multi_test"]
    fields = ["dataset", "task", "learner", "setting", "macro_f1", "size_mb", "fit_s"]
    exists = OUT.exists()
    f = open(OUT, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=fields)
    if not exists:
        w.writeheader()

    for task, y in (("multiclass", y_tr), ("binary", data["y_bin_train"])):
        yte = y_te if task == "multiclass" else data["y_bin_test"]
        for leaves in LGBM_SIZES:
            t0 = time.time()
            m = LGBMClassifier(n_estimators=300, num_leaves=leaves, learning_rate=0.05,
                               n_jobs=8, random_state=SEED, verbose=-1)
            m.fit(X_tr, y)
            s = time.time() - t0
            f1 = f1_score(yte, m.predict(X_te), average="macro" if task == "multiclass" else "binary")
            w.writerow({"dataset": DATASET, "task": task, "learner": "LightGBM",
                        "setting": f"leaves={leaves}", "macro_f1": round(f1, 4),
                        "size_mb": round(size_mb(m), 3), "fit_s": round(s, 1)})
            f.flush()
            print(f"{task} lgbm leaves={leaves}: F1 {f1:.4f} size {size_mb(m):.2f} MB {s:.0f}s", flush=True)
        for depth in RF_SIZES:
            t0 = time.time()
            m = RandomForestClassifier(n_estimators=300, max_depth=depth, n_jobs=8,
                                       random_state=SEED)
            m.fit(X_tr, y)
            s = time.time() - t0
            f1 = f1_score(yte, m.predict(X_te), average="macro" if task == "multiclass" else "binary")
            w.writerow({"dataset": DATASET, "task": task, "learner": "RandomForest",
                        "setting": f"depth={depth}", "macro_f1": round(f1, 4),
                        "size_mb": round(size_mb(m), 3), "fit_s": round(s, 1)})
            f.flush()
            print(f"{task} rf depth={depth}: F1 {f1:.4f} size {size_mb(m):.2f} MB {s:.0f}s", flush=True)
    f.close()
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
