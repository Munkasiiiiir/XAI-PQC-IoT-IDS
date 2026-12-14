#!/usr/bin/env python3
"""Attribution baselines for the per-alert occlusion claim.

The reviewer noted that local > global occlusion is not diagnostic on its
own: the fixed global top-5 is one competitor among several. This script
adds two standard global rankings, LightGBM gain importance and permutation
importance, and occludes each on the same alerts as the per-alert local
top-5 and the per-alert random-5 control. Outputs go to a new directory;
the existing local-faithfulness results are not touched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

K = 5
N_ALERTS = 200
SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
N_PERM_ROWS = 1000
N_PERM_REPEATS = 2
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
OUT_ROOT = H.ROOT / "results" / "xai_attribution_baselines"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "attribution_baselines_plan.json"
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "reason": ("Local > fixed-global occlusion is not diagnostic: add gain and "
                   "permutation importance as independent global rankings and occlude "
                   "them on the same alerts."),
        "rankings": ["local_shap_top5", "gain_top5", "permutation_top5", "random5"],
        "models": "saved LightGBM binaries per dataset/seed/task",
        "alerts_per_model": N_ALERTS,
        "k_occlusion": K,
        "permutation": {
            "rows": N_PERM_ROWS, "repeats": N_PERM_REPEATS,
            "scoring": "f1_macro", "random_state": "seed",
        },
        "replacement": "numeric training median; categorical training mode",
        "selective_reporting": "none; all datasets, seeds and tasks are reported",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def local_scores(sv, n: int, n_feat: int, n_class: int, pred: np.ndarray, binary: bool):
    if isinstance(sv, list):
        arr = np.stack([np.asarray(x) for x in sv], axis=2)
    else:
        arr = np.asarray(sv)
        if arr.ndim == 2:
            return np.abs(arr)
        if arr.ndim == 3 and arr.shape[0] == n_class and arr.shape[1] == n:
            arr = arr.transpose(1, 2, 0)
    if arr.ndim != 3 or arr.shape[0] != n or arr.shape[1] != n_feat:
        raise ValueError(f"Unexpected SHAP shape {arr.shape} for n={n} f={n_feat}")
    if binary:
        return np.abs(arr[:, :, arr.shape[2] - 1])
    return np.abs(arr[np.arange(n), :, pred])


def occlusion_stats(model, X_base, X_occ) -> dict:
    base = model.predict_proba(X_base)
    occ = model.predict_proba(X_occ)
    base_class = base.argmax(axis=1)
    n = len(base)
    base_conf = base[np.arange(n), base_class]
    new_conf = occ[np.arange(n), base_class]
    return {
        "mean_probability_drop": round(float(np.mean(base_conf - new_conf)), 6),
        "flip_rate": round(float(np.mean(occ.argmax(axis=1) != base_class)), 6),
    }


def occlude_top(X_alerts: pd.DataFrame, top: np.ndarray, median_vec: np.ndarray) -> pd.DataFrame:
    X = X_alerts.copy()
    for j in top:
        X.iloc[:, j] = median_vec[j]
    return X


def run_one(dataset: str, seed: int, task_key: str) -> dict:
    import shap

    adapter = get_adapter(dataset)
    data = H.prepare_split(adapter, seed)
    model_path = (H.ROOT / "artifacts" / "models" / dataset
                  / f"seed_{seed}" / f"{task_key}_lgbm.joblib")
    model = joblib.load(model_path)

    X_test = data["X_test"]
    feature_names = data["feature_names"]
    class_names = data["class_names"]
    binary = task_key == "binary"
    y_test = data["y_bin_test"] if binary else data["y_multi_test"]

    y_pred = model.predict(X_test)
    if binary:
        alert_idx = np.where(y_pred == 1)[0]
    else:
        normal_id = list(class_names).index("normal")
        alert_idx = np.where(y_pred != normal_id)[0]

    rng = np.random.default_rng(seed)
    n = min(N_ALERTS, len(alert_idx))
    chosen = rng.choice(alert_idx, size=n, replace=False)
    X_alerts = X_test.iloc[chosen].copy()
    pred = np.asarray(model.predict(X_alerts)).astype(int)

    explainer = shap.TreeExplainer(model, feature_perturbation="tree_path_dependent")
    _ = explainer.shap_values(X_alerts.iloc[: min(10, n)])
    sv = explainer.shap_values(X_alerts)
    scores = local_scores(sv, n, len(feature_names), len(class_names), pred, binary)

    gain = np.asarray(model.booster_.feature_importance(importance_type="gain"), dtype=float)
    gain_top = np.argsort(gain)[::-1][:K]

    perm_rows = rng.choice(len(X_test), size=min(N_PERM_ROWS, len(X_test)), replace=False)
    X_perm = X_test.iloc[perm_rows]
    y_perm = np.asarray(y_test)[perm_rows]
    perm = permutation_importance(model, X_perm, y_perm, scoring="f1_macro",
                                  n_repeats=N_PERM_REPEATS, random_state=seed, n_jobs=1)
    perm_top = np.argsort(perm.importances_mean)[::-1][:K]

    median_vec = H.occlusion_replacement(data)

    # Per-alert local top-5.
    X_local_vals = X_alerts.to_numpy(dtype=float).copy()
    for i in range(n):
        for j in np.argsort(scores[i])[::-1][:K]:
            X_local_vals[i, j] = median_vec[j]
    X_local = pd.DataFrame(X_local_vals, columns=feature_names, index=X_alerts.index)

    rng_rand = np.random.default_rng(seed + 777)
    X_random_vals = X_alerts.to_numpy(dtype=float).copy()
    for i in range(n):
        for j in rng_rand.choice(len(feature_names), size=K, replace=False):
            X_random_vals[i, j] = median_vec[j]
    X_random = pd.DataFrame(X_random_vals, columns=feature_names, index=X_alerts.index)

    return {
        "dataset": dataset, "seed": seed, "task": task_key, "n_alerts": int(n),
        "k_occlusion": K,
        "local": occlusion_stats(model, X_alerts, X_local),
        "random": occlusion_stats(model, X_alerts, X_random),
        "gain": occlusion_stats(model, X_alerts, occlude_top(X_alerts, gain_top, median_vec)),
        "permutation": occlusion_stats(model, X_alerts,
                                       occlude_top(X_alerts, perm_top, median_vec)),
        "gain_top_features": [feature_names[j] for j in gain_top],
        "permutation_top_features": [feature_names[j] for j in perm_top],
        "measured_utc": utc_now(),
    }


def aggregate() -> None:
    findings: dict = {}
    md = [
        "# Attribution-baseline occlusion (8 seeds)",
        "",
        "Each ranking's top-5 features replaced with the training median (numeric) "
        "or mode (categorical) on the same 200 alerts per model.",
        "",
        "| Dataset / task | Local drop | Local flip | Gain drop | Gain flip | Perm drop | Perm flip | Random drop | Random flip |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for ds, disp in DISPLAY.items():
        findings[ds] = {}
        for task in ("binary", "multiclass"):
            paths = sorted((OUT_ROOT / ds).glob(f"seed_*/{task}.json"))
            if not paths:
                continue
            rows = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            entry = {"n_seeds": len(rows)}
            for variant in ("local", "gain", "permutation", "random"):
                for metric in ("mean_probability_drop", "flip_rate"):
                    vals = np.array([r[variant][metric] for r in rows], dtype=float)
                    entry[f"{variant}_{metric}"] = {
                        "mean": round(float(vals.mean()), 6),
                        "sd": round(float(vals.std(ddof=1)) if len(vals) > 1 else 0.0, 6),
                    }
            findings[ds][task] = entry
            md.append(
                f"| {disp} / {task} | "
                f"{entry['local_mean_probability_drop']['mean']:.4f} | "
                f"{entry['local_flip_rate']['mean']:.3f} | "
                f"{entry['gain_mean_probability_drop']['mean']:.4f} | "
                f"{entry['gain_flip_rate']['mean']:.3f} | "
                f"{entry['permutation_mean_probability_drop']['mean']:.4f} | "
                f"{entry['permutation_flip_rate']['mean']:.3f} | "
                f"{entry['random_mean_probability_drop']['mean']:.4f} | "
                f"{entry['random_flip_rate']['mean']:.3f} |"
            )
    md += [
        "",
        "Reading: each global ranking is a fixed top-5, so it is a stronger "
        "control than the per-alert random-5 draw. If local SHAP does not beat "
        "gain and permutation occlusion, the local claim is not diagnostic.",
        "",
    ]
    (H.ROOT / "results" / "attribution_baselines_findings.json").write_text(
        json.dumps(findings, indent=2), encoding="utf-8")
    (H.ROOT / "results" / "attribution_baselines_summary.md").write_text(
        "\n".join(md), encoding="utf-8")
    print("\n".join(md))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=list(DISPLAY))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--task", choices=["binary", "multiclass"])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--aggregate", action="store_true")
    args = ap.parse_args()
    ensure_plan()
    if args.aggregate:
        aggregate()
        return 0

    def done(ds, seed, task):
        p = OUT_ROOT / ds / f"seed_{seed}" / f"{task}.json"
        if not p.exists():
            return False
        try:
            json.loads(p.read_text(encoding="utf-8"))
            return True
        except Exception:
            return False

    if args.all:
        for ds in DISPLAY:
            for seed in SEEDS:
                for task in ("binary", "multiclass"):
                    if done(ds, seed, task):
                        continue
                    out = OUT_ROOT / ds / f"seed_{seed}" / f"{task}.json"
                    out.parent.mkdir(parents=True, exist_ok=True)
                    res = run_one(ds, seed, task)
                    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
                    print(f"{ds} {seed} {task}: local {res['local']['mean_probability_drop']:.4f} "
                          f"gain {res['gain']['mean_probability_drop']:.4f} "
                          f"perm {res['permutation']['mean_probability_drop']:.4f} "
                          f"random {res['random']['mean_probability_drop']:.4f}", flush=True)
        return 0
    out = OUT_ROOT / args.dataset / f"seed_{args.seed}" / f"{args.task}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(run_one(args.dataset, args.seed, args.task), indent=2),
                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
