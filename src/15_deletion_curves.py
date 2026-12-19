#!/usr/bin/env python3
"""Deletion-curve faithfulness: local-SHAP order vs random order removal.

Extension recorded in writing/deletion_curve_plan.json. For each saved
LightGBM model and seeded alert sample, features are replaced with training
medians in decreasing local |SHAP| order (and, separately, random order) at
k = 1, 3, 5, 10, 20, 30. Reports predicted-class probability drop curves.
A faithful local attribution should drop probability faster than random.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "local12", Path(__file__).resolve().parent / "12_local_faithfulness.py")
local12 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(local12)

KS = [1, 3, 5, 10, 20, 30]
N_ALERTS = 200
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "deletion_curve_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "prior_extensions": [
            "writing/xai_faithfulness_plan.json",
            "writing/xai_local_faithfulness_plan.json",
            "writing/research_strengthening_plan.json",
        ],
        "reason": "Single-step top-5 occlusion is weaker evidence than ordered deletion against a random-order baseline.",
        "tests": ["local_order_deletion_curve", "random_order_deletion_curve"],
        "k_values": KS,
        "alerts_per_model": N_ALERTS,
        "interpretation": "Descriptive. Local-order AUC drop above random-order AUC indicates per-alert attributions rank decision-critical features first. Report as measured.",
        "selective_reporting": "none; all datasets, seeds and tasks are reported",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def curve_stats(model, X_base, X_by_k: dict) -> dict:
    base = model.predict_proba(X_base)
    base_class = base.argmax(axis=1)
    n = len(base)
    base_conf = base[np.arange(n), base_class]
    drops, flips = {}, {}
    for k in KS:
        occ = model.predict_proba(X_by_k[k])
        new_conf = occ[np.arange(n), base_class]
        drops[k] = round(float(np.mean(base_conf - new_conf)), 6)
        flips[k] = round(float(np.mean(occ.argmax(axis=1) != base_class)), 6)
    xs = np.array(KS, dtype=float)
    ys = np.array([drops[k] for k in KS], dtype=float)
    auc = float(np.trapz(ys, xs) / xs.max())
    return {"drop_by_k": {str(k): drops[k] for k in KS},
            "flip_by_k": {str(k): flips[k] for k in KS},
            "auc_drop": round(auc, 6)}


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
    scores = local12.local_scores(sv, n, len(feature_names), len(class_names), pred, binary)

    median_vec = H.occlusion_replacement(data)
    base_vals = X_alerts.to_numpy(dtype=float)

    local_order = np.argsort(scores, axis=1)[:, ::-1]
    rng_rand = np.random.default_rng(seed + 999)
    random_order = np.array([rng_rand.permutation(len(feature_names)) for _ in range(n)])

    def build(order):
        out = {}
        for k in KS:
            vals = base_vals.copy()
            for i in range(n):
                vals[i, order[i, :k]] = median_vec[order[i, :k]]
            out[k] = pd.DataFrame(vals, columns=feature_names, index=X_alerts.index)
        return out

    local_res = curve_stats(model, X_alerts, build(local_order))
    random_res = curve_stats(model, X_alerts, build(random_order))
    return {
        "dataset": dataset,
        "seed": seed,
        "task": task_key,
        "n_alerts": int(n),
        "k_values": KS,
        "local": local_res,
        "random": random_res,
        "auc_drop_gap": round(local_res["auc_drop"] - random_res["auc_drop"], 6),
    }


def aggregate() -> None:
    base = H.ROOT / "results" / "xai_deletion_curves"
    findings = {}
    md = [
        "# Deletion curves: local-SHAP order vs random order (8 seeds)",
        "",
        "| Dataset / task | Local AUC drop | Random AUC drop | Gap | Local drop@10 | Random drop@10 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for ds, disp in DISPLAY.items():
        findings[ds] = {}
        for task in ("binary", "multiclass"):
            paths = sorted((base / ds).glob(f"seed_*/{task}.json"))
            if not paths:
                continue
            rows = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            def mean(vals):
                return round(float(np.mean(vals)), 6)
            def sd(vals):
                return round(float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0, 6)
            entry = {
                "local_auc_drop": {"mean": mean([r["local"]["auc_drop"] for r in rows]),
                                   "sd": sd([r["local"]["auc_drop"] for r in rows])},
                "random_auc_drop": {"mean": mean([r["random"]["auc_drop"] for r in rows]),
                                    "sd": sd([r["random"]["auc_drop"] for r in rows])},
                "gap": {"mean": mean([r["auc_drop_gap"] for r in rows]),
                        "sd": sd([r["auc_drop_gap"] for r in rows])},
                "local_drop_at_10": {"mean": mean([r["local"]["drop_by_k"]["10"] for r in rows]),
                                     "sd": sd([r["local"]["drop_by_k"]["10"] for r in rows])},
                "random_drop_at_10": {"mean": mean([r["random"]["drop_by_k"]["10"] for r in rows]),
                                      "sd": sd([r["random"]["drop_by_k"]["10"] for r in rows])},
            }
            findings[ds][task] = entry
            md.append(
                f"| {disp} / {task} | {entry['local_auc_drop']['mean']:.4f} | "
                f"{entry['random_auc_drop']['mean']:.4f} | {entry['gap']['mean']:+.4f} | "
                f"{entry['local_drop_at_10']['mean']:.4f} | {entry['random_drop_at_10']['mean']:.4f} |"
            )
    md += [
        "",
        "AUC drop is the k-averaged predicted-class probability drop over k=1,3,5,10,20,30.",
        "Positive gap means local SHAP order removes decision-critical features faster than random.",
        "",
    ]
    (H.ROOT / "results" / "deletion_curve_findings.json").write_text(
        json.dumps(findings, indent=2), encoding="utf-8")
    (H.ROOT / "results" / "deletion_curve_summary.md").write_text(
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
    out_dir = (H.ROOT / "results" / "xai_deletion_curves"
               / args.dataset / f"seed_{args.seed}")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{args.task}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
