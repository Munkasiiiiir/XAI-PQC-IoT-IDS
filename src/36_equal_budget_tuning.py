"""Equal-budget tuning (T-010): is the frozen configuration competitive?

For each learner (LightGBM, Random Forest, XGBoost) the same budget of
eight sampled configurations is scored on a validation fold carved from
the training rows only, the best is refit on the full training set and
scored on the held-out test set, and compared with the frozen default.

Writes results/equal_budget_tuning.csv incrementally.
"""
import csv
import sys
import time
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
from adapters import get_adapter  # noqa: E402

ROOT = H.ROOT
OUT = ROOT / "results" / "equal_budget_tuning.csv"
SEED = 42
DATASET = sys.argv[1] if len(sys.argv) > 1 else "ton_iot"
TASK = sys.argv[2] if len(sys.argv) > 2 else "multiclass"
N_CONFIGS = 8

SPACES = {
    "LightGBM": [
        {"num_leaves": 31, "learning_rate": 0.05, "n_estimators": 300},
        {"num_leaves": 63, "learning_rate": 0.05, "n_estimators": 300},
        {"num_leaves": 127, "learning_rate": 0.03, "n_estimators": 400},
        {"num_leaves": 63, "learning_rate": 0.1, "n_estimators": 300},
        {"num_leaves": 31, "learning_rate": 0.1, "n_estimators": 400},
        {"num_leaves": 255, "learning_rate": 0.03, "n_estimators": 300},
        {"num_leaves": 63, "learning_rate": 0.05, "n_estimators": 500},
        {"num_leaves": 15, "learning_rate": 0.1, "n_estimators": 500},
    ],
    "RandomForest": [
        {"max_depth": None, "n_estimators": 300},
        {"max_depth": 12, "n_estimators": 300},
        {"max_depth": 16, "n_estimators": 400},
        {"max_depth": 20, "n_estimators": 300},
        {"max_depth": 10, "n_estimators": 500},
        {"max_depth": None, "n_estimators": 500, "max_features": "sqrt"},
        {"max_depth": 24, "n_estimators": 400},
        {"max_depth": 8, "n_estimators": 500},
    ],
    "XGBoost": [
        {"max_depth": 6, "n_estimators": 300, "learning_rate": 0.1},
        {"max_depth": 4, "n_estimators": 300, "learning_rate": 0.1},
        {"max_depth": 8, "n_estimators": 300, "learning_rate": 0.1},
        {"max_depth": 6, "n_estimators": 500, "learning_rate": 0.05},
        {"max_depth": 6, "n_estimators": 300, "learning_rate": 0.3},
        {"max_depth": 10, "n_estimators": 300, "learning_rate": 0.1},
        {"max_depth": 4, "n_estimators": 500, "learning_rate": 0.05},
        {"max_depth": 8, "n_estimators": 400, "learning_rate": 0.1},
    ],
}


def make(learner, cfg):
    if learner == "LightGBM":
        return LGBMClassifier(n_jobs=H.THREADS, random_state=SEED, verbose=-1,
                              class_weight="balanced", **cfg)
    if learner == "RandomForest":
        return RandomForestClassifier(n_jobs=H.THREADS, random_state=SEED,
                                      class_weight="balanced_subsample", **cfg)
    return XGBClassifier(n_jobs=H.THREADS, random_state=SEED, tree_method="hist",
                         eval_metric="mlogloss", **cfg)


def main() -> int:
    adapter = get_adapter(DATASET)
    data = H.prepare_split(adapter, SEED)
    ytr = data["y_multi_train"] if TASK == "multiclass" else data["y_bin_train"]
    yte = data["y_multi_test"] if TASK == "multiclass" else data["y_bin_test"]
    avg = "macro" if TASK == "multiclass" else "binary"
    X_tr, X_va, y_tr, y_va = train_test_split(data["X_train"], ytr, test_size=0.2,
                                             random_state=SEED, stratify=ytr)
    fields = ["dataset", "task", "learner", "config", "val_f1", "test_f1", "seconds"]
    exists = OUT.exists()
    f = open(OUT, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=fields)
    if not exists:
        w.writeheader()
    for learner, space in SPACES.items():
        best = (-1, None, "")
        for i, cfg in enumerate(space[:N_CONFIGS]):
            t0 = time.time()
            m = make(learner, cfg)
            m.fit(X_tr, y_tr)
            vf = f1_score(y_va, m.predict(X_va), average=avg)
            if vf > best[0]:
                best = (vf, cfg, f"cfg{i}")
            w.writerow({"dataset": DATASET, "task": TASK, "learner": learner,
                        "config": f"val_only cfg{i} {cfg}", "val_f1": round(vf, 4),
                        "test_f1": "", "seconds": round(time.time() - t0, 1)})
            f.flush()
            print(f"{learner} cfg{i}: val {vf:.4f} ({time.time() - t0:.0f}s)", flush=True)
        m = make(learner, best[1])
        m.fit(data["X_train"], ytr)
        tf = f1_score(yte, m.predict(data["X_test"]), average=avg)
        w.writerow({"dataset": DATASET, "task": TASK, "learner": learner,
                    "config": f"BEST {best[2]} {best[1]}", "val_f1": round(best[0], 4),
                    "test_f1": round(tf, 4), "seconds": ""})
        f.flush()
        print(f"{learner} best {best[2]}: val {best[0]:.4f} test {tf:.4f}", flush=True)
    f.close()
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
