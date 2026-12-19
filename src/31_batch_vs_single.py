#!/usr/bin/env python3
"""Batch versus single-sample TreeSHAP timing.

The cost protocol times one shap_values call on 200 alerts and divides by
their number. This re-times the same explainer calls one alert at a time
with the same slices, so the reported per-alert costs can be checked for a
batching artefact. Seed 42 only; no training and no new models.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

N_ALERTS = 200
REPEATS = 3
OUT = H.ROOT / "results" / "batch_vs_single.json"


def load_cost_module():
    path = Path(__file__).resolve().parent / "19_explanation_cost.py"
    spec = importlib.util.spec_from_file_location("cost19", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def time_batch(fn, repeats: int = REPEATS) -> float:
    fn()
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return float(np.mean(times))


def main() -> None:
    cost19 = load_cost_module()
    import shap

    out: dict = {}
    for ds in ["ton_iot", "unsw_nb15", "edge_iiot"]:
        data = H.prepare_split(get_adapter(ds), 42)
        for task in ["binary", "multiclass"]:
            model = joblib.load(H.ROOT / "artifacts" / "models" / ds / "seed_42" / f"{task}_lgbm.joblib")
            booster = model.booster_
            n_classes = 1 if task == "binary" else len(model.classes_)
            X_test = data["X_test"]
            y_pred = model.predict(X_test)
            if task == "binary":
                alert_idx = np.where(y_pred == 1)[0]
            else:
                normal_id = list(data["class_names"]).index("normal")
                alert_idx = np.where(y_pred != normal_id)[0]
            rng = np.random.default_rng(42)
            chosen = rng.choice(alert_idx, size=min(N_ALERTS, len(alert_idx)), replace=False)
            X = X_test.iloc[chosen].reset_index(drop=True)
            n = len(X)

            # All-class call.
            ex_all = shap.TreeExplainer(booster, feature_perturbation="tree_path_dependent")
            ex_all.shap_values(X.iloc[:5])
            batch_all = time_batch(lambda: ex_all.shap_values(X)) / n * 1000
            single_all = time_batch(lambda: [ex_all.shap_values(X.iloc[i:i + 1]) for i in range(n)]) / n * 1000

            # One-output slice for the most frequent predicted class.
            entry = {"n_alerts": n, "n_classes": int(n_classes),
                     "all_batch_ms": round(batch_all, 4),
                     "all_single_ms": round(single_all, 4)}
            if n_classes > 1:
                pred = np.asarray(model.predict(X)).astype(int)
                cls = int(np.bincount(pred, minlength=n_classes).argmax())
                sliced = cost19.slice_booster(booster, n_classes, cls)
                ex_slice = shap.TreeExplainer(sliced, feature_perturbation="tree_path_dependent")
                ex_slice.shap_values(X.iloc[:5])
                batch_pred = time_batch(lambda: ex_slice.shap_values(X)) / n * 1000
                single_pred = time_batch(lambda: [ex_slice.shap_values(X.iloc[i:i + 1]) for i in range(n)]) / n * 1000
                entry.update({"slice_class": cls,
                              "pred_batch_ms": round(batch_pred, 4),
                              "pred_single_ms": round(single_pred, 4)})
            out.setdefault(ds, {})[task] = entry
            print(f"{ds} {task}: all batch {batch_all:.3f} single {single_all:.3f} ms/alert"
                  + (f"; slice batch {entry['pred_batch_ms']:.3f} single {entry['pred_single_ms']:.3f}"
                     if "pred_batch_ms" in entry else ""), flush=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
