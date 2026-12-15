#!/usr/bin/env python3
"""Interventional TreeSHAP as an attribution baseline.

Path-dependent TreeSHAP (the default in every other script) attributes with
the tree's own cover distribution. Interventional SHAP instead breaks feature
dependence using a background sample. This measures, for seed 42 only, the
per-alert top-5 and the global top-5 under interventional SHAP, occludes them
with the same protocol, and reports how far they overlap the path-dependent
rankings. No training.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

N_ALERTS = 200
K = 5
N_BACKGROUND = 100
SEED = 42
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
OUT = H.ROOT / "results" / "interventional_shap.json"


def scores_by_alert(sv, n, n_feat, n_class, pred, binary):
    if isinstance(sv, list):
        arr = np.stack([np.asarray(x) for x in sv], axis=2)
    else:
        arr = np.asarray(sv)
        if arr.ndim == 2:
            return np.abs(arr)
        if arr.ndim == 3 and arr.shape[0] == n_class and arr.shape[1] == n:
            arr = arr.transpose(1, 2, 0)
    if binary:
        return np.abs(arr[:, :, arr.shape[2] - 1])
    return np.abs(arr[np.arange(n), :, pred])


def occlusion_stats(model, X_base, X_occ) -> dict:
    base = model.predict_proba(X_base)
    occ = model.predict_proba(X_occ)
    cls = base.argmax(axis=1)
    n = len(base)
    b = base[np.arange(n), cls]
    o = occ[np.arange(n), cls]
    return {"mean_probability_drop": round(float(np.mean(b - o)), 6),
            "flip_rate": round(float(np.mean(occ.argmax(axis=1) != cls)), 6)}


def main() -> None:
    import shap

    out: dict = {}
    for ds in DISPLAY:
        data = H.prepare_split(get_adapter(ds), SEED)
        median_vec = H.occlusion_replacement(data)
        X_train, X_test = data["X_train"], data["X_test"]
        names = data["feature_names"]
        for task in ("binary", "multiclass"):
            model = joblib.load(H.ROOT / "artifacts" / "models" / ds / f"seed_{SEED}" / f"{task}_lgbm.joblib")
            binary = task == "binary"
            y_pred = model.predict(X_test)
            if binary:
                alert_idx = np.where(y_pred == 1)[0]
            else:
                normal_id = list(data["class_names"]).index("normal")
                alert_idx = np.where(y_pred != normal_id)[0]
            rng = np.random.default_rng(SEED)
            n_want = 200 if binary else 50
            chosen = rng.choice(alert_idx, size=min(n_want, len(alert_idx)), replace=False)
            X_alerts = X_test.iloc[chosen].copy()
            pred = np.asarray(model.predict(X_alerts)).astype(int)
            n = len(X_alerts)

            bg_idx = np.random.default_rng(SEED + 1).choice(len(X_train), size=N_BACKGROUND, replace=False)
            X_bg = X_train.iloc[bg_idx]
            ex = shap.TreeExplainer(model, data=X_bg, feature_perturbation="interventional")
            ex.shap_values(X_alerts.iloc[: min(5, n)])
            sv = ex.shap_values(X_alerts, check_additivity=False)
            scores = scores_by_alert(sv, n, len(names), len(data["class_names"]), pred, binary)

            # Per-alert interventional top-5.
            X_vals = X_alerts.to_numpy(dtype=float).copy()
            for i in range(n):
                for j in np.argsort(scores[i])[::-1][:K]:
                    X_vals[i, j] = median_vec[j]
            X_occ = pd.DataFrame(X_vals, columns=names, index=X_alerts.index)
            per_alert = occlusion_stats(model, X_alerts, X_occ)

            # Global interventional top-5.
            glob = np.abs(scores).mean(axis=0)
            top = np.argsort(glob)[::-1][:K]
            X_g = X_alerts.copy()
            for j in top:
                X_g.iloc[:, j] = median_vec[j]
            global_stats = occlusion_stats(model, X_alerts, X_g)

            # Overlap with the path-dependent rankings on the same alerts.
            ex_path = shap.TreeExplainer(model, feature_perturbation="tree_path_dependent")
            ex_path.shap_values(X_alerts.iloc[: min(5, n)])
            scores_path = scores_by_alert(ex_path.shap_values(X_alerts), n, len(names),
                                          len(data["class_names"]), pred, binary)
            overlaps = []
            for i in range(n):
                a = set(np.argsort(scores[i])[::-1][:K])
                b = set(np.argsort(scores_path[i])[::-1][:K])
                overlaps.append(len(a & b) / K)
            path_global_top = set(np.argsort(np.abs(scores_path).mean(axis=0))[::-1][:K])
            global_overlap = len(path_global_top & {names[j] for j in top}) / K
            out.setdefault(ds, {})[task] = {
                "per_alert_interventional": per_alert,
                "global_interventional": global_stats,
                "global_interventional_top_features": [names[j] for j in top],
                "per_alert_top5_overlap_with_path": round(float(np.mean(overlaps)), 4),
                "global_top5_overlap_with_path": round(float(global_overlap), 4),
                "n_alerts": n,
            }
            print(f"{ds} {task}: interventional per-alert drop {per_alert['mean_probability_drop']:.4f}, "
                  f"global drop {global_stats['mean_probability_drop']:.4f}, "
                  f"top-5 overlap per alert {np.mean(overlaps):.2f}, global {global_overlap:.2f}",
                  flush=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
