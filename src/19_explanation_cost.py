#!/usr/bin/env python3
"""Explanation-cost protocol (added after a post-review objection).

The original TreeSHAP timings called ``explainer.shap_values`` once per alert
batch. For a K-class booster that call returns K attributions per alert, so the
reported "ms per alert" was the cost of explaining every class, not the class
that fired. This script measures both, on the same alerts:

  1. inference per sample (full test set, warmup + repeats);
  2. all-class TreeSHAP (K outputs per alert);
  3. predicted-class TreeSHAP, measured with a single-output slice of the same
     tree ensemble (validated to reproduce that class's SHAP values exactly).

It writes one JSON per dataset/seed/task under results/xai_cost_protocol/ and an
aggregate summary. The plan is hashed in writing/xai_cost_protocol_plan.json;
the frozen preanalysis.json is not touched. Existing result files are never
overwritten: a combo that already has a JSON is skipped unless --force.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import shap

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
N_ALERTS = 200
REPEATS = 3
WARMUP_ROWS = 10
OUT_ROOT = H.ROOT / "results" / "xai_cost_protocol"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "xai_cost_protocol_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "reason": (
            "A reviewer objected that the reported per-alert TreeSHAP cost is confounded: "
            "TreeSHAP returns one attribution per class, so timing shap_values() on a K-class "
            "booster prices K explanations per alert. The alert path needs only the predicted class."
        ),
        "measurements": [
            "inference_ms_per_sample",
            "shap_all_classes_ms_per_alert",
            "shap_predicted_class_ms_per_alert",
        ],
        "predicted_class_method": (
            "Single-output slice of the same LightGBM ensemble: keep every K-th tree, set "
            "num_class=1 and num_tree_per_iteration=1. On a synthetic check the slice reproduced "
            "the full model's class-c SHAP values exactly (max abs difference 0.0)."
        ),
        "alerts": N_ALERTS,
        "repeats": REPEATS,
        "warmup_rows": WARMUP_ROWS,
        "inference_protocol": "harness.timed_predict: warmup on 1000 rows, 5 repeats over the full test set",
        "models": "saved LightGBM binaries per dataset/seed/task",
        "seeds": SEEDS,
        "selective_reporting": "none; every dataset, seed and task is reported",
        "outputs": "results/xai_cost_protocol/<dataset>/seed_<s>/<task>.json and results/xai_cost_protocol_summary.md",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def machine_info() -> dict:
    import os

    return {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "threads": os.cpu_count(),
        "python": platform.python_version(),
        "shap": shap.__version__,
        "lightgbm": lgb.__version__,
    }


def split_booster(booster, n_classes: int) -> list[list[str]]:
    """Return the Tree= blocks of a LightGBM model string."""
    lines = booster.model_to_string().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("Tree="))
    blocks: list[list[str]] = []
    current: list[str] | None = None
    for line in lines[start:]:
        if line.startswith("Tree="):
            if current:
                blocks.append(current)
            current = [line]
        elif current is not None and line == "end of trees":
            break
        elif current is not None:
            current.append(line)
    if current:
        blocks.append(current)
    return blocks


def slice_booster(booster, n_classes: int, cls: int) -> lgb.Booster:
    """One-output slice holding only the trees that vote for ``cls``."""
    lines = booster.model_to_string().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("Tree="))
    head = [
        line
        for line in lines[:start]
        if not line.startswith(("num_class=", "num_tree_per_iteration=", "objective=", "tree_sizes="))
    ]
    head += ["num_class=1", "num_tree_per_iteration=1", "objective=regression"]
    blocks = split_booster(booster, n_classes)
    keep = [block for i, block in enumerate(blocks) if i % n_classes == cls]
    out = list(head)
    for j, block in enumerate(keep):
        out.append(f"Tree={j}")
        out.extend(block[1:])
    out.append("end of trees")
    return lgb.Booster(model_str="\n".join(out))


def timed(fn, repeats: int = REPEATS) -> tuple[float, float]:
    fn()
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return float(np.mean(times)), float(np.std(times))


def run_combo(dataset: str, seed: int, task: str, force: bool = False, data: dict | None = None) -> dict:
    out_dir = OUT_ROOT / dataset / f"seed_{seed}"
    out_path = out_dir / f"{task}.json"
    if out_path.exists() and not force:
        return {"skipped": str(out_path)}

    if data is None:
        adapter = get_adapter(dataset)
        data = H.prepare_split(adapter, seed)
    model_path = H.ROOT / "artifacts" / "models" / dataset / f"seed_{seed}" / f"{task}_lgbm.joblib"
    model = joblib.load(model_path)
    booster = model.booster_
    X_test = data["X_test"]

    y_pred = model.predict(X_test)
    if task == "binary":
        alert_idx = np.where(y_pred == 1)[0]
        n_classes = 1
    else:
        normal_id = list(data["class_names"]).index("normal")
        alert_idx = np.where(y_pred != normal_id)[0]
        n_classes = len(model.classes_)

    if len(alert_idx) == 0:
        raise RuntimeError(f"no alerts for {dataset} seed {seed} {task}")

    rng = np.random.default_rng(seed)
    n = min(N_ALERTS, len(alert_idx))
    chosen = rng.choice(alert_idx, size=n, replace=False)
    X_alerts = X_test.iloc[chosen]

    # Inference: same protocol already used by the benchmark.
    _, infer_total, infer_sd = H.timed_predict(model, X_test, repeats=5)
    infer_ms = infer_total / len(X_test) * 1000.0

    # All-class TreeSHAP.
    explainer = shap.TreeExplainer(booster, feature_perturbation="tree_path_dependent")
    explainer.shap_values(X_alerts.iloc[: min(WARMUP_ROWS, len(X_alerts))])
    all_mean, all_sd = timed(lambda: explainer.shap_values(X_alerts))
    all_ms = all_mean / n * 1000.0

    # Predicted-class TreeSHAP.
    counts = np.bincount(y_pred[chosen], minlength=max(2, n_classes))
    if n_classes == 1:
        pred_ms = all_ms
        per_class_ms = [all_ms]
        class_mix = {"single_output": int(n)}
    else:
        per_class_ms = []
        for cls in range(n_classes):
            sliced = slice_booster(booster, n_classes, cls)
            ex = shap.TreeExplainer(sliced, feature_perturbation="tree_path_dependent")
            ex.shap_values(X_alerts.iloc[: min(5, len(X_alerts))])
            mean_s, _ = timed(lambda ex=ex: ex.shap_values(X_alerts), repeats=REPEATS)
            per_class_ms.append(mean_s / n * 1000.0)
            del ex, sliced
        weights = counts[:n_classes] / counts[:n_classes].sum()
        pred_ms = float(sum(weights[c] * per_class_ms[c] for c in range(n_classes)))
        class_mix = {str(c): int(counts[c]) for c in range(n_classes) if counts[c]}

    dump = booster.dump_model()
    n_trees = int(booster.num_trees())
    leaves = [t["num_leaves"] for t in dump["tree_info"]]

    result = {
        "dataset": dataset,
        "seed": seed,
        "task": task,
        "n_alerts": int(n),
        "n_classes": int(n_classes),
        "n_trees_total": n_trees,
        "n_trees_per_output": n_trees // max(1, n_classes),
        "mean_leaves": float(np.mean(leaves)),
        "class_mix": class_mix,
        "inference_ms_per_sample": infer_ms,
        "inference_sd_seconds": infer_sd,
        "shap_all_classes_ms_per_alert": all_ms,
        "shap_all_sd_seconds": all_sd,
        "shap_predicted_class_ms_per_alert": pred_ms,
        "shap_per_class_ms": [float(x) for x in per_class_ms],
        "ratio_all_to_inference": all_ms / infer_ms,
        "ratio_predicted_to_inference": pred_ms / infer_ms,
        "all_ms_over_k": all_ms / max(1, n_classes),
        "repeats": REPEATS,
        "warmup_rows": WARMUP_ROWS,
        "measured_utc": utc_now(),
        "machine": machine_info(),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def load_results() -> list[dict]:
    rows = []
    for path in sorted(OUT_ROOT.rglob("*.json")):
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    return rows


def aggregate() -> None:
    rows = load_results()
    if not rows:
        print("no results")
        return
    df = pd.DataFrame(rows)
    summary = []
    for (ds, task), grp in df.groupby(["dataset", "task"]):
        entry = {
            "dataset": ds,
            "task": task,
            "seeds": int(len(grp)),
            "n_classes": int(grp["n_classes"].iloc[0]),
            "inference_ms_mean": float(grp["inference_ms_per_sample"].mean()),
            "inference_ms_sd": float(grp["inference_ms_per_sample"].std(ddof=1)),
            "all_ms_mean": float(grp["shap_all_classes_ms_per_alert"].mean()),
            "all_ms_sd": float(grp["shap_all_classes_ms_per_alert"].std(ddof=1)),
            "pred_ms_mean": float(grp["shap_predicted_class_ms_per_alert"].mean()),
            "pred_ms_sd": float(grp["shap_predicted_class_ms_per_alert"].std(ddof=1)),
            "ratio_all_mean": float(grp["ratio_all_to_inference"].mean()),
            "ratio_pred_mean": float(grp["ratio_predicted_to_inference"].mean()),
        }
        entry["pred_ms_median"] = float(grp["shap_predicted_class_ms_per_alert"].median())
        entry["pred_ms_min"] = float(grp["shap_predicted_class_ms_per_alert"].min())
        entry["pred_ms_max"] = float(grp["shap_predicted_class_ms_per_alert"].max())
        summary.append(entry)

    out = H.ROOT / "results" / "xai_cost_protocol_summary.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    lines = ["# Explanation cost: all classes vs the predicted class", ""]
    lines.append(
        "TreeSHAP returns one attribution per class. The all-class column is what a single "
        "`shap_values` call costs on a K-class booster; the predicted column is the cost of the "
        "one attribution an alert actually needs, measured with a one-output slice of the same trees."
    )
    lines.append("")
    lines.append("| Dataset / task | K | Inference (ms) | SHAP all classes (ms) | SHAP predicted (ms) | x inference (all) | x inference (pred) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for e in summary:
        lines.append(
            f"| {e['dataset']} / {e['task']} | {e['n_classes']} | {e['inference_ms_mean']:.4f} | "
            f"{e['all_ms_mean']:.2f} +/- {e['all_ms_sd']:.2f} | "
            f"{e['pred_ms_mean']:.2f} +/- {e['pred_ms_sd']:.2f} | "
            f"{e['ratio_all_mean']:.1f} | {e['ratio_pred_mean']:.1f} |"
        )
    lines.append("")
    lines.append("## Alert-rate budget (single thread)")
    lines.append("")
    lines.append("| Dataset / task | max alerts/s (all) | max alerts/s (pred) | CPU fraction at 10 alerts/s (all) | at 10 alerts/s (pred) |")
    lines.append("|---|---:|---:|---:|---:|")
    for e in summary:
        cap_all = 1000.0 / e["all_ms_mean"]
        cap_pred = 1000.0 / e["pred_ms_mean"]
        lines.append(
            f"| {e['dataset']} / {e['task']} | {cap_all:.1f} | {cap_pred:.1f} | "
            f"{10 * e['all_ms_mean'] / 1000:.2f} | {10 * e['pred_ms_mean'] / 1000:.2f} |"
        )
    lines.append("")
    lines.append("## Per-seed spread (predicted class)")
    lines.append("")
    lines.append("| Dataset / task | median | min | max |")
    lines.append("|---|---:|---:|---:|")
    for e in summary:
        lines.append(
            f"| {e['dataset']} / {e['task']} | {e['pred_ms_median']:.2f} | "
            f"{e['pred_ms_min']:.2f} | {e['pred_ms_max']:.2f} |"
        )
    md = H.ROOT / "results" / "xai_cost_protocol_summary.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Corrected alert-path budget: protocol crypto total + inference + alerted-class SHAP.
    proto_path = H.ROOT / "results" / "alert_protocol_findings.json"
    if proto_path.exists():
        proto = json.loads(proto_path.read_text(encoding="utf-8"))
        path_path = H.ROOT / "results" / "pqc_backend_path.json"
        paired = json.loads(path_path.read_text(encoding="utf-8")) if path_path.exists() else {}
        nat_total = float(paired["native_pqc"]["total"]["mean"]) if paired else 0.0
        nat_sign = float(paired["native_pqc"]["sign"]["mean"]) if paired else 0.0
        budget = []
        for e in summary:
            ds, task = e["dataset"], e["task"]
            try:
                var = proto[ds][task]["variants"]["ml_dsa_44+ml_kem_768"]
            except KeyError:
                continue
            crypto = float(var["total_ms"]["mean"])
            sign = float(var["sign_ms"]["mean"])
            full = crypto + e["inference_ms_mean"] + e["pred_ms_mean"]
            full_native = (nat_total if nat_total else crypto) + e["inference_ms_mean"] + e["pred_ms_mean"]
            budget.append({
                "dataset": ds, "task": task,
                "inference_ms": e["inference_ms_mean"],
                "shap_alerted_ms": e["pred_ms_mean"],
                "crypto_ms": crypto,
                "sign_ms": sign,
                "full_path_ms": full,
                "crypto_share": crypto / full,
                "sign_share": sign / full,
                "crypto_ms_native": round(nat_total, 4),
                "sign_ms_native": round(nat_sign, 4),
                "full_path_ms_native": full_native,
                "crypto_share_native": (nat_total or crypto) / full_native,
                "sign_share_native": (nat_sign or sign) / full_native,
            })
        if budget:
            (H.ROOT / "results" / "alert_path_budget.json").write_text(
                json.dumps(budget, indent=2), encoding="utf-8")
            bl = ["# Corrected alert-path budget (detect + explain alerted class + sign/verify)", ""]
            bl.append(
                "The protocol JSON also stores a detect_explain_sign_verify_ms field, but it adds the "
                "all-class SHAP timing; the budget below adds the alerted-class cost instead. "
                "Components come from separate measurement sessions, so this is a budget, not one clock."
            )
            bl.append("")
            bl.append("| Dataset / task | Inference | Alerted-class SHAP | Crypto total | Full path | Crypto share |")
            bl.append("|---|---:|---:|---:|---:|---:|")
            for b in budget:
                bl.append(
                    f"| {b['dataset']} / {b['task']} | {b['inference_ms']:.4f} | "
                    f"{b['shap_alerted_ms']:.2f} | {b['crypto_ms']:.2f} | {b['full_path_ms']:.2f} | "
                    f"{100 * b['crypto_share']:.0f}% |"
                )
            bl.append("")
            bl.append("## Native crypto backend (OpenSSL 3.5.5 provider)")
            bl.append("")
            bl.append(
                "Native crypto term is the paired per-alert authentication path from "
                "results/pqc_backend_path.json applied to the same inference and alerted-class "
                "SHAP terms. At this envelope size the crypto cost is effectively constant."
            )
            bl.append("")
            bl.append("| Dataset / task | Full path (ms) | Crypto share | Sign share |")
            bl.append("|---|---:|---:|---:|")
            for b in budget:
                bl.append(
                    f"| {b['dataset']} / {b['task']} | {b['full_path_ms_native']:.2f} | "
                    f"{100 * b['crypto_share_native']:.0f}% | {100 * b['sign_share_native']:.0f}% |"
                )
            (H.ROOT / "results" / "alert_path_budget.md").write_text(
                "\n".join(bl) + "\n", encoding="utf-8")

    print(md.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=["ton_iot", "unsw_nb15", "edge_iiot"])
    parser.add_argument("--seed", type=int)
    parser.add_argument("--task", choices=["binary", "multiclass"])
    parser.add_argument("--all", action="store_true", help="run every seed/task for the dataset")
    parser.add_argument("--aggregate", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ensure_plan()
    if args.aggregate:
        aggregate()
        return
    if not args.dataset:
        parser.error("--dataset is required unless --aggregate")

    combos = []
    if args.all:
        for seed in SEEDS:
            for task in ("binary", "multiclass"):
                combos.append((seed, task))
    else:
        combos = [(args.seed, args.task)]

    cache: dict[int, dict] = {}
    for seed, task in combos:
        started = time.time()
        needs_split = not (OUT_ROOT / args.dataset / f"seed_{seed}" / f"{task}.json").exists() or args.force
        data = None
        if needs_split:
            if seed not in cache:
                cache[seed] = H.prepare_split(get_adapter(args.dataset), seed)
            data = cache[seed]
        res = run_combo(args.dataset, seed, task, force=args.force, data=data)
        if "skipped" in res:
            print(f"{args.dataset} {seed} {task} skipped", flush=True)
            continue
        print(
            f"{args.dataset} {seed} {task} done in {time.time() - started:.0f}s: "
            f"infer {res['inference_ms_per_sample']:.3f} ms, "
            f"all {res['shap_all_classes_ms_per_alert']:.2f} ms, "
            f"pred {res['shap_predicted_class_ms_per_alert']:.2f} ms",
            flush=True,
        )


if __name__ == "__main__":
    main()
