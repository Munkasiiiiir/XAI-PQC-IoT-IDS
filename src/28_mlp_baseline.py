#!/usr/bin/env python3
"""Small MLP baseline under the same grouped split and eight-seed protocol.

The reviewer asked for an equal-effort neural point in the size-quality
comparison. The MLP is deliberately small (one hidden layer of 64 units),
standardises features on training statistics, and early-stops on a
validation slice. Rows are upserted after each fit, so an interrupted run
resumes without repeating completed work.
"""
from __future__ import annotations

import argparse
import io
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

import harness as H
from adapters import get_adapter

ROOT = H.ROOT
OUT = ROOT / "results" / "mlp_baseline.csv"
FINDINGS = ROOT / "results" / "mlp_baseline_findings.json"
SUMMARY = ROOT / "results" / "mlp_baseline_summary.md"

DATASETS = ["ton_iot", "unsw_nb15", "edge_iiot"]
SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
TASKS = ["binary", "multiclass"]
MODEL = "MLP"
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}


def measure_size_mb(model) -> float:
    """Serialized size in memory (a disk temp file is not needed)."""
    buf = io.BytesIO()
    joblib.dump(model, buf)
    return buf.getbuffer().nbytes / 1e6


def run_one(dataset: str, seed: int, task: str) -> dict:
    data = H.prepare_split(get_adapter(dataset), seed)
    X_train, X_test = data["X_train"], data["X_test"]
    if task == "binary":
        y_train, y_test = data["y_bin_train"], data["y_bin_test"]
    else:
        y_train, y_test = data["y_multi_train"], data["y_multi_test"]
    scaler = StandardScaler().fit(X_train)
    X_train = scaler.transform(X_train)
    X_test = scaler.transform(X_test)
    model = MLPClassifier(
        hidden_layer_sizes=(64,), batch_size=1024, max_iter=200,
        early_stopping=True, n_iter_no_change=5, validation_fraction=0.1,
        random_state=seed,
    )
    t0 = time.perf_counter()
    model.fit(X_train, y_train)
    train_seconds = time.perf_counter() - t0
    t0 = time.perf_counter()
    pred = model.predict(X_test)
    infer_ms = (time.perf_counter() - t0) / len(y_test) * 1000
    return {
        "run_id": f"{dataset}_s{seed}_{task}_{MODEL}",
        "dataset": dataset, "seed": seed, "task": task, "model": MODEL,
        "accuracy": round(accuracy_score(y_test, pred), 6),
        "f1": round(f1_score(y_test, pred,
                            average="binary" if task == "binary" else "macro"), 6),
        "macro_f1": round(f1_score(y_test, pred, average="macro"), 6),
        "train_seconds": round(train_seconds, 3),
        "infer_ms_per_sample": round(infer_ms, 6),
        "model_size_mb": round(measure_size_mb(model), 6),
        "epochs": int(model.n_iter_),
    }


def upsert(rows: list[dict]) -> None:
    frame = pd.DataFrame(rows)
    if OUT.exists():
        old = pd.read_csv(OUT)
        old = old[~old["run_id"].isin(frame["run_id"])]
        pd.concat([old, frame], ignore_index=True).to_csv(OUT, index=False)
    else:
        frame.to_csv(OUT, index=False)


def aggregate() -> None:
    df = pd.read_csv(OUT)
    summary: dict = {}
    md = [
        "# MLP baseline (8-seed means)",
        "",
        "One hidden layer of 64 units, standardised features, early stopping; "
        "same grouped split and seeds as every other model.",
        "",
        "| Dataset | Task | macro-F1 | F1 | Size MB | Infer ms/sample |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for (ds, task), g in df.groupby(["dataset", "task"], sort=True):
        means = g[["macro_f1", "f1", "model_size_mb", "infer_ms_per_sample"]].mean()
        summary.setdefault(ds, {})[task] = {
            k: round(float(v), 6) for k, v in means.items()
        }
        md.append(
            f"| {DISPLAY.get(ds, ds)} | {task} | {means.macro_f1:.4f} | "
            f"{means.f1:.4f} | {means.model_size_mb:.1f} | "
            f"{means.infer_ms_per_sample:.4f} |"
        )
    FINDINGS.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    SUMMARY.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=DATASETS)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--task", choices=TASKS)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--aggregate", action="store_true")
    args = ap.parse_args()
    if args.aggregate:
        aggregate()
        return 0
    if args.all:
        done = set()
        if OUT.exists():
            done = set(pd.read_csv(OUT)["run_id"])
        for ds in DATASETS:
            for seed in SEEDS:
                for task in TASKS:
                    rid = f"{ds}_s{seed}_{task}_{MODEL}"
                    if rid in done:
                        continue
                    t0 = time.time()
                    row = run_one(ds, seed, task)
                    upsert([row])
                    print(f"{rid} done in {time.time() - t0:.0f}s: "
                          f"macro_f1 {row['macro_f1']:.4f}, size {row['model_size_mb']:.2f} MB",
                          flush=True)
        return 0
    if not (args.dataset and args.seed is not None and args.task):
        ap.error("--dataset, --seed and --task required (or --all / --aggregate)")
    row = run_one(args.dataset, args.seed, args.task)
    upsert([row])
    print(json.dumps(row, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
