#!/usr/bin/env python3
"""TreeSHAP faithfulness checks (added after the frozen plan).

Three tests per dataset/seed/task on the saved LightGBM models:
  1. model randomisation: shuffle leaf values, keep model structure,
     compare mean(|SHAP|) feature ranking with the original (Spearman).
  2. data randomisation: refit the same model on permuted labels,
     compare mean(|SHAP|) ranking with the original (Spearman).
  3. top-k occlusion: set the top-5 |SHAP| features to training medians
     and measure drop in predicted-class probability and class flips.

Adebayo et al. (Sanity Checks for Saliency Maps) motivate 1 and 2.
Kumar et al. (Problems with Shapley-value-based explanations) motivate
reporting these instead of treating global |SHAP| as self-evident.

This extension is recorded in writing/xai_faithfulness_plan.json. The
frozen preanalysis.json is not changed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

K_OCCLUSION = 5
N_ALERTS = 200


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "xai_faithfulness_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "reason": "Authoritative critiques of Shapley feature importance and saliency checks require faithfulness evidence.",
        "tests": ["model_parameter_randomisation", "data_label_randomisation", "top5_feature_occlusion"],
        "models": "saved LightGBM binaries per dataset/seed/task",
        "alerts": N_ALERTS,
        "k_occlusion": K_OCCLUSION,
        "interpretation": "Descriptive. Lower Spearman after randomisation and larger occlusion drops indicate more model/data-dependent explanations. No arbitrary pass threshold is imposed.",
        "selective_reporting": "none; all datasets, seeds and tasks are reported",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def randomise_leaf_values(model, seed: int):
    text = model.booster_.model_to_string()
    rng = np.random.default_rng(seed)

    def repl(match: re.Match) -> str:
        head, body = match.group(1), match.group(2)
        tokens = body.split()
        if len(tokens) < 2:
            return match.group(0)
        shuffled = rng.permutation(tokens)  # keep the original numeric strings
        return head + " ".join(shuffled)

    new_text = re.sub(r"^(leaf_value=)(.+)$", repl, text, flags=re.MULTILINE)
    return lgb.Booster(model_str=new_text)


def booster_proba(booster, X, task: str, class_count: int) -> np.ndarray:
    raw = booster.predict(X)
    if task == "binary":
        p = 1.0 / (1.0 + np.exp(-np.clip(raw, -500, 500)))
        return np.column_stack([1 - p, p])
    raw = np.asarray(raw)
    e = np.exp(raw - raw.max(axis=1, keepdims=True))
    p = e / e.sum(axis=1, keepdims=True)
    if p.shape[1] < class_count:
        p = np.hstack([p, np.zeros((len(p), class_count - p.shape[1]))])
    return p[:, :class_count]


def importance_vector(model, X_alerts, feature_names, class_names, task):
    explainer = shap.TreeExplainer(model, feature_perturbation="tree_path_dependent")
    sv = explainer.shap_values(X_alerts)
    table, _ = H._global_importance(sv, feature_names, None if task == "binary" else class_names)
    table = table.set_index("feature").reindex(feature_names).fillna(0.0)
    return table["mean_abs_shap"].to_numpy()


def run_one(dataset: str, seed: int, task_key: str):
    adapter = get_adapter(dataset)
    data = H.prepare_split(adapter, seed)
    model_path = H.ROOT / "artifacts" / "models" / dataset / f"seed_{seed}" / f"{task_key}_lgbm.joblib"
    if not model_path.exists():
        raise FileNotFoundError(model_path)
    model = joblib.load(model_path)

    X_test = data["X_test"]
    feature_names = data["feature_names"]
    class_names = data["class_names"]
    task = "binary" if task_key == "binary" else "multiclass"

    y_pred = model.predict(X_test)
    if task == "binary":
        alert_idx = np.where(y_pred == 1)[0]
    else:
        normal_id = list(class_names).index("normal")
        alert_idx = np.where(y_pred != normal_id)[0]
    if len(alert_idx) == 0:
        raise RuntimeError(f"No alerts for {dataset} seed {seed} {task_key}")

    rng = np.random.default_rng(seed)
    n = min(N_ALERTS, len(alert_idx))
    chosen = rng.choice(alert_idx, size=n, replace=False)
    X_alerts = X_test.iloc[chosen]

    orig_imp = importance_vector(model, X_alerts, feature_names, class_names, task)

    # 1. Model parameter randomisation.
    random_booster = randomise_leaf_values(model, seed + 1)
    rand_imp = importance_vector(random_booster, X_alerts, feature_names, class_names, task)
    rho_model = float(spearmanr(orig_imp, rand_imp).statistic)

    # 2. Data randomisation: refit on permuted training labels.
    if task == "binary":
        y_for_fit = data["y_bin_train"].copy()
    else:
        y_for_fit = data["y_multi_train"].copy()
    y_perm = rng.permutation(y_for_fit)
    null_model = H.build_model("lgbm", task, seed)
    null_model.fit(data["X_train"], y_perm)
    null_imp = importance_vector(null_model, X_alerts, feature_names, class_names, task)
    rho_data = float(spearmanr(orig_imp, null_imp).statistic)

    # 3. Top-k feature occlusion on the original model.
    top_idx = np.argsort(orig_imp)[::-1][:K_OCCLUSION]
    top_features = [feature_names[i] for i in top_idx]
    repl = H.occlusion_replacement(data)
    repl_map = dict(zip(feature_names, repl))
    X_occluded = X_alerts.copy()
    for c in top_features:
        X_occluded[c] = float(repl_map[c])

    baseline = model.predict_proba(X_alerts)
    perturbed = model.predict_proba(X_occluded)
    base_class = baseline.argmax(axis=1)
    base_conf = baseline[np.arange(n), base_class]
    new_conf = perturbed[np.arange(n), base_class]
    drop = float(np.mean(base_conf - new_conf))
    flip = float(np.mean(perturbed.argmax(axis=1) != base_class))

    return {
        "dataset": dataset,
        "seed": seed,
        "task": task_key,
        "n_alerts": int(n),
        "spearman_model_randomisation": round(rho_model, 4),
        "spearman_data_randomisation": round(rho_data, 4),
        "occlusion_top_k": K_OCCLUSION,
        "occlusion_top_features": top_features,
        "occlusion_mean_probability_drop": round(drop, 6),
        "occlusion_flip_rate": round(flip, 6),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--seed", required=True, type=int)
    ap.add_argument("--task", required=True, choices=["binary", "multiclass"])
    args = ap.parse_args()

    ensure_plan()
    H.ensure_occlusion_revision_plan()
    result = run_one(args.dataset, args.seed, args.task)
    out_dir = H.ROOT / "results" / "xai_faithfulness" / args.dataset / f"seed_{args.seed}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{args.task}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
