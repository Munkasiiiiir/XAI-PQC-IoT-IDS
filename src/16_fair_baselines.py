#!/usr/bin/env python3
"""Capacity-matched baselines for the size and quality claim.

Adds pruned Random Forest, ExtraTrees and XGBoost under the same eight-seed
protocol. Hyperparameters are fixed here, not tuned on test outcomes.
Serialized model size is measured with joblib in memory and only the byte
count is kept; binaries are not retained.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.metrics import f1_score
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
MODELS = ["RandomForest", "RandomForest-pruned", "ExtraTrees", "LightGBM", "XGBoost"]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "fair_baselines_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "reason": "Reviewer blocker: size comparison used an unconstrained Random Forest only.",
        "models": {
            "RandomForest": "existing: unlimited depth, balanced_subsample",
            "RandomForest-pruned": "max_depth=8, min_samples_leaf=5, 200/250 trees, balanced_subsample",
            "ExtraTrees": "max_depth=12, min_samples_leaf=2, 200/250 trees, balanced_subsample",
            "XGBoost": "max_depth=6, 300/400 trees, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, hist, deterministic",
        },
        "protocol": "same eight master seeds, same splits, same features, no test-set tuning",
        "serialization": "joblib; size recorded from serialized bytes before deletion",
        "selective_reporting": "none; all models, datasets, seeds and tasks reported",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def build_model(name: str, task: str, seed: int, y_train):
    n = 200 if task == "binary" else 250
    if name == "RandomForest":
        return RandomForestClassifier(
            n_estimators=n, max_depth=None, class_weight="balanced_subsample",
            random_state=seed, n_jobs=H.THREADS)
    if name == "RandomForest-pruned":
        return RandomForestClassifier(
            n_estimators=n, max_depth=8, min_samples_leaf=5,
            class_weight="balanced_subsample", random_state=seed, n_jobs=H.THREADS)
    if name == "ExtraTrees":
        return ExtraTreesClassifier(
            n_estimators=n, max_depth=12, min_samples_leaf=2,
            class_weight="balanced_subsample", random_state=seed, n_jobs=H.THREADS)
    if name == "XGBoost":
        n = 300 if task == "binary" else 400
        classes, counts = np.unique(y_train, return_counts=True)
        weights = {int(c): float(len(y_train) / (len(classes) * k)) for c, k in zip(classes, counts)}
        sw = np.array([weights[int(v)] for v in y_train])
        return XGBClassifier(
            n_estimators=n, max_depth=6, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            objective="binary:logistic" if task == "binary" else "multi:softprob",
            eval_metric="logloss" if task == "binary" else "mlogloss",
            tree_method="hist", deterministic=True, n_jobs=H.THREADS,
            random_state=seed, verbosity=0)
    raise ValueError(name)


def measure_size_bytes(model) -> int:
    """Serialized size in bytes, measured in memory.

    A disk temp file needs as much free space as the model itself (an
    unconstrained multi-class forest exceeds 1 GB), which failed on a nearly
    full disk; a BytesIO buffer gives the same joblib byte count from RAM.
    """
    buf = io.BytesIO()
    joblib.dump(model, buf)
    return buf.getbuffer().nbytes


def fit_eval(model, X_train, y_train, X_test, y_test, binary: bool) -> dict:
    t0 = time.perf_counter()
    if isinstance(model, XGBClassifier):
        classes, counts = np.unique(y_train, return_counts=True)
        weights = {int(c): float(len(y_train) / (len(classes) * k)) for c, k in zip(classes, counts)}
        sw = np.array([weights[int(v)] for v in y_train])
        model.fit(X_train, y_train, sample_weight=sw)
    else:
        model.fit(X_train, y_train)
    train_sec = time.perf_counter() - t0
    pred, infer_mean, _ = H.timed_predict(model, X_test)
    avg = "binary" if binary else "macro"
    return {
        "f1": float(f1_score(y_test, pred, average=avg, zero_division=0)),
        "macro_f1": float(f1_score(y_test, pred, average="macro", zero_division=0)),
        "infer_ms_per_sample": float(infer_mean / len(X_test) * 1000),
        "train_seconds": float(train_sec),
    }


def upsert_rows(rows: list[dict]) -> None:
    path = H.ROOT / "results" / "fair_baselines.csv"
    frame = pd.DataFrame(rows)
    if path.exists():
        old = pd.read_csv(path)
        old = old[~old["run_id"].isin(frame["run_id"])]
        pd.concat([old, frame], ignore_index=True).to_csv(path, index=False)
    else:
        frame.to_csv(path, index=False)


def run_one(dataset: str, seed: int, task: str) -> list[dict]:
    adapter = get_adapter(dataset)
    data = H.prepare_split(adapter, seed)
    binary = task == "binary"
    y_train = data["y_bin_train"] if binary else data["y_multi_train"]
    y_test = data["y_bin_test"] if binary else data["y_multi_test"]
    rows = []
    for name in MODELS:
        if name == "LightGBM":
            model = H.build_model("lgbm", task, seed)
        else:
            model = build_model(name, task, seed, y_train)
        metrics = fit_eval(model, data["X_train"], y_train, data["X_test"], y_test, binary)
        size_mb = measure_size_bytes(model) / (1024 * 1024)
        row = {
            "run_id": f"{dataset}_s{seed}_{task}_{name}",
            "dataset": dataset, "seed": seed, "task": task, "model": name,
            "macro_f1": round(metrics["macro_f1"], 6),
            "f1": round(metrics["f1"], 6),
            "model_size_mb": round(size_mb, 4),
            "infer_ms_per_sample": round(metrics["infer_ms_per_sample"], 6),
            "train_seconds": round(metrics["train_seconds"], 3),
        }
        rows.append(row)
        upsert_rows([row])
        print(f"  {dataset} {seed} {task} {name}: macroF1 {metrics['macro_f1']:.4f} size {size_mb:.1f}MB", flush=True)
    return rows


def aggregate() -> None:
    root = H.ROOT
    df = pd.read_csv(root / "results" / "fair_baselines.csv")
    summary = {}
    md = [
        "# Fair baseline comparison (8-seed means)",
        "",
        "Capacity-matched baselines under the same splits and feature policy. No test-set tuning.",
        "",
        "| Dataset | Task | Model | macro-F1 | Size MB | Infer ms/sample | Pareto |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for (ds, task), g in df.groupby(["dataset", "task"], sort=True):
        means = g.groupby("model")[["macro_f1", "f1", "model_size_mb", "infer_ms_per_sample"]].mean()
        points = [(m, float(r.model_size_mb), float(r.macro_f1)) for m, r in means.iterrows()]
        front = set()
        for m, s, f in points:
            if not any((s2 <= s and f2 >= f and (s2 < s or f2 > f)) for m2, s2, f2 in points):
                front.add(m)
        summary[ds] = summary.get(ds, {})
        summary[ds][task] = {
            "models": {m: {k: round(float(v), 6) for k, v in means.loc[m].items()} for m in means.index},
            "pareto_front": sorted(front),
        }
        for m in MODELS:
            if m not in means.index:
                continue
            r = means.loc[m]
            md.append(
                f"| {DISPLAY.get(ds, ds)} | {task} | {m} | {r.macro_f1:.4f} | "
                f"{r.model_size_mb:.1f} | {r.infer_ms_per_sample:.4f} | "
                f"{'YES' if m in front else 'no'} |"
            )
    md += ["", "Pareto: non-dominated on eight-seed mean macro-F1 versus serialized size among these five methods.", ""]
    (root / "results" / "fair_baselines_findings.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    (root / "results" / "fair_baselines_summary.md").write_text("\n".join(md), encoding="utf-8")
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
        aggregate()
        return 0
    if not (args.dataset and args.seed is not None and args.task):
        ap.error("--dataset, --seed and --task required (or --aggregate)")

    ensure_plan()
    rows = run_one(args.dataset, args.seed, args.task)
    upsert_rows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
