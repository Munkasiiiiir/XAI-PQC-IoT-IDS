#!/usr/bin/env python3
"""Per-alert (local) TreeSHAP occlusion faithfulness check.

Extension recorded in writing/xai_local_faithfulness_plan.json (revised in
writing/xai_occlusion_revision_plan.json); the frozen preanalysis is unchanged.
For each saved LightGBM model and a seeded sample of predicted alerts:
  - local occlusion: replace each alert's own top-5 |SHAP| features
    (for its predicted class) with a central value;
  - random-5 occlusion: replace five distinct uniformly random features;
  - global occlusion: replace the global top-5 features for every alert.
The central value is the training median for numeric features and the training
mode for ordinal-encoded categorical features, so a category always stays a
valid observed code. Reports mean predicted-class probability drop and flip.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

K = 5
N_ALERTS = 200
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "xai_local_faithfulness_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "prior_extension": "writing/xai_faithfulness_plan.json",
        "reason": "Global rankings were largely unchanged by leaf randomisation; test whether per-alert local attributions are decision-critical. Revised: add a random-5 control so local-versus-global is not confounded, and replace ordinal-coded categoricals with their mode.",
        "tests": ["per_alert_top5_occlusion", "per_alert_random5_occlusion", "global_top5_occlusion"],
        "models": "saved LightGBM binaries per dataset/seed/task",
        "alerts_per_model": N_ALERTS,
        "k_occlusion": K,
        "replacement": "numeric training median; categorical training mode",
        "interpretation": "Descriptive. Local top-5 is compared with a per-alert random-5 control (the fair baseline) and with global top-5. Larger local than random-5 drop/flip indicates per-alert attributions rank decision-critical features above chance. Report as measured either way.",
        "selective_reporting": "none; all datasets, seeds and tasks are reported",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def local_scores(sv, n: int, n_feat: int, n_class: int, pred: np.ndarray, binary: bool):
    """Return (n, f) absolute SHAP scores for each alert's predicted class."""
    if isinstance(sv, list):
        arr = np.stack([np.asarray(x) for x in sv], axis=2)  # (n, f, c)
    else:
        arr = np.asarray(sv)
        if arr.ndim == 2:
            return np.abs(arr)
        if arr.ndim == 3 and arr.shape[0] == n_class and arr.shape[1] == n:
            arr = arr.transpose(1, 2, 0)
    if arr.ndim != 3 or arr.shape[0] != n or arr.shape[1] != n_feat:
        raise ValueError(f"Unexpected SHAP shape {arr.shape} for n={n} f={n_feat}")
    if binary:
        # Positive-class attributions.
        idx = arr.shape[2] - 1
        return np.abs(arr[:, :, idx])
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
        "mean_absolute_change": round(float(np.mean(np.abs(base_conf - new_conf))), 6),
        "median_probability_drop": round(float(np.median(base_conf - new_conf)), 6),
        "flip_rate": round(float(np.mean(occ.argmax(axis=1) != base_class)), 6),
    }


def run_one(dataset: str, seed: int, task_key: str) -> dict:
    import shap

    adapter = get_adapter(dataset)
    data = H.prepare_split(adapter, seed)
    model_path = (H.ROOT / "artifacts" / "models" / dataset
                  / f"seed_{seed}" / f"{task_key}_lgbm.joblib")
    if not model_path.exists():
        raise FileNotFoundError(model_path)
    model = joblib.load(model_path)

    X_test = data["X_test"]
    feature_names = data["feature_names"]
    class_names = data["class_names"]
    binary = task_key == "binary"

    y_pred = model.predict(X_test)
    if binary:
        alert_idx = np.where(y_pred == 1)[0]
    else:
        normal_id = list(class_names).index("normal")
        alert_idx = np.where(y_pred != normal_id)[0]
    if len(alert_idx) == 0:
        raise RuntimeError(f"No alerts for {dataset} seed {seed} {task_key}")

    rng = np.random.default_rng(seed)
    n = min(N_ALERTS, len(alert_idx))
    chosen = rng.choice(alert_idx, size=n, replace=False)
    X_alerts = X_test.iloc[chosen].copy()
    pred = model.predict(X_alerts)
    pred = np.asarray(pred).astype(int)

    explainer = shap.TreeExplainer(model, feature_perturbation="tree_path_dependent")
    _ = explainer.shap_values(X_alerts.iloc[: min(10, n)])
    sv = explainer.shap_values(X_alerts)
    scores = local_scores(sv, n, len(feature_names), len(class_names), pred, binary)

    median_vec = H.occlusion_replacement(data)

    # Global top-5 from mean |SHAP| over the same alerts.
    global_imp = scores.mean(axis=0) if binary else np.abs(scores).mean(axis=0)
    # scores is already absolute; for binary local_scores returned abs too.
    global_top = np.argsort(global_imp)[::-1][:K]
    X_global = X_alerts.copy()
    for j in global_top:
        X_global.iloc[:, j] = median_vec[j]

    import pandas as pd

    # Per-alert local top-5.
    X_local_vals = X_alerts.to_numpy(dtype=float).copy()
    local_top_counts: Counter = Counter()
    for i in range(n):
        top = np.argsort(scores[i])[::-1][:K]
        for j in top:
            X_local_vals[i, j] = median_vec[j]
            local_top_counts[feature_names[j]] += 1
    X_local = pd.DataFrame(X_local_vals, columns=feature_names, index=X_alerts.index)

    # Per-alert random-5 control: five distinct uniformly random features.
    rng_rand = np.random.default_rng(seed + 777)
    X_random_vals = X_alerts.to_numpy(dtype=float).copy()
    for i in range(n):
        cols = rng_rand.choice(len(feature_names), size=K, replace=False)
        for j in cols:
            X_random_vals[i, j] = median_vec[j]
    X_random = pd.DataFrame(X_random_vals, columns=feature_names, index=X_alerts.index)

    local_stats = occlusion_stats(model, X_alerts, X_local)
    random_stats = occlusion_stats(model, X_alerts, X_random)
    global_stats = occlusion_stats(model, X_alerts, X_global)

    return {
        "dataset": dataset,
        "seed": seed,
        "task": task_key,
        "n_alerts": int(n),
        "k_occlusion": K,
        "local": local_stats,
        "random": random_stats,
        "global": global_stats,
        "global_top_features": [feature_names[j] for j in global_top],
        "local_top_feature_counts": dict(local_top_counts.most_common(10)),
    }


def aggregate() -> None:
    base = H.ROOT / "results" / "xai_local_faithfulness"
    findings = {}
    md = [
        "# Local-alert TreeSHAP occlusion (8 seeds)",
        "",
        "Per-alert top-5 features replaced with the training median (numeric) "
        "or training mode (ordinal-encoded categorical), compared with a "
        "per-alert random-5 control and a fixed global top-5 on the same alerts.",
        "",
        "| Dataset / task | Local drop | Local flip | Random-5 drop | Random-5 flip | Global drop | Global flip |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for ds, disp in DISPLAY.items():
        findings[ds] = {}
        for task in ("binary", "multiclass"):
            paths = sorted((base / ds).glob(f"seed_*/{task}.json"))
            if not paths:
                continue
            rows = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            entry = {"n_seeds": len(rows)}
            for variant in ("local", "random", "global"):
                for metric in ("mean_probability_drop", "mean_absolute_change",
                               "median_probability_drop", "flip_rate"):
                    vals = np.array([r[variant][metric] for r in rows], dtype=float)
                    entry[f"{variant}_{metric}"] = {
                        "mean": round(float(vals.mean()), 6),
                        "sd": round(float(vals.std(ddof=1)) if len(vals) > 1 else 0.0, 6),
                    }
            findings[ds][task] = entry
            md.append(
                f"| {disp} / {task} | "
                f"{entry['local_mean_probability_drop']['mean']:.5f} "
                f"± {entry['local_mean_probability_drop']['sd']:.5f} | "
                f"{entry['local_flip_rate']['mean']:.3f} | "
                f"{entry['random_mean_probability_drop']['mean']:.5f} "
                f"± {entry['random_mean_probability_drop']['sd']:.5f} | "
                f"{entry['random_flip_rate']['mean']:.3f} | "
                f"{entry['global_mean_probability_drop']['mean']:.5f} | "
                f"{entry['global_flip_rate']['mean']:.3f} |"
            )
    md += [
        "",
        "Reading: the fair control for local relevance is the per-alert random-5 "
        "occlusion, not the fixed global top-5 (choosing each alert's own top-5 "
        "makes local>global expected by construction). Larger local than random-5 "
        "drop/flip indicates the per-alert attributions rank decision-critical "
        "features above chance. Report as measured; do not upgrade global-ranking "
        "claims unless the data support it.",
        "",
    ]
    (H.ROOT / "results" / "local_faithfulness_findings.json").write_text(
        json.dumps(findings, indent=2), encoding="utf-8")
    (H.ROOT / "results" / "local_faithfulness_summary.md").write_text(
        "\n".join(md), encoding="utf-8")
    print("\n".join(md))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--task", choices=["binary", "multiclass"])
    ap.add_argument("--aggregate", action="store_true")
    args = ap.parse_args()

    if args.aggregate:
        ensure_plan()
        H.ensure_occlusion_revision_plan()
        aggregate()
        return 0
    if not (args.dataset and args.seed is not None and args.task):
        ap.error("--dataset, --seed and --task are required (or use --aggregate)")

    ensure_plan()
    H.ensure_occlusion_revision_plan()
    result = run_one(args.dataset, args.seed, args.task)
    out_dir = (H.ROOT / "results" / "xai_local_faithfulness"
               / args.dataset / f"seed_{args.seed}")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{args.task}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
