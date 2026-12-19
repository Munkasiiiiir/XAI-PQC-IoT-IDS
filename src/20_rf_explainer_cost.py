#!/usr/bin/env python3
"""Paired LightGBM vs Random-Forest TreeSHAP cost (post-review objection).

The paper explains with LightGBM but compares against Random Forest on size
and macro-F1. A reviewer objected that the explanation cost of the comparator
was never measured, so "LightGBM is cheaper to explain" could not be checked.
Random-Forest artifacts are not retained (a single multi-class file exceeds
1 GB), so this script refits the benchmark configuration
(``harness.build_model('rf', ...)``) for seed 42 and times its TreeSHAP cost.

The measurement is paired: LightGBM and Random Forest are timed in the same
process, on the same alert rows, with the order of the two explainers
alternated between repeats. Standalone runs of the Random Forest were not
reproducible: the same ToN-IoT binary forest measured 82.8, 178.3 and 229.5 ms
per alert in three sessions, and a scaling probe on one session reproduced the
82 ms figure at n = 20, 50 and 200, so the drift came from session state (a
TypeScript build held about 2.4 cores during the last run), not from batch size.
Pairing removes that drift from the ratio, which is the quantity the paper
needs; the absolute Random-Forest numbers remain host- and session-dependent
and are reported as such. The paired run measured 66.7 ms per alert for the
binary forest and 474.3 ms for the multi-class forest, against 2.28 and
21.89 ms for LightGBM all-class in the same session (ratios 29.2 and 21.3),
and 215 times the alerted-class attribution on the multi-class model.

Scope is ToN-IoT only (plan v4): sufficient to establish the direction and
size of the comparator gap, while the multi-class forest costs about 0.9 s per
alert and a three-dataset sweep would not change the conclusion.

Alert rows are those the deployed LightGBM detector flags, and Random Forest
explains the same rows. LightGBM's alerted-class column is the class-mix
weighted mean of the per-class one-output slices used in
``19_explanation_cost.py`` (validated exact there). Random-Forest trees are
shared across classes, so no one-output slice exists and only its all-class
number is reported.

The plan is hashed in writing/rf_explainer_cost_plan_v4.json; the frozen
preanalysis.json is not touched.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import shap

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

SEED = 42
N_ALERTS = 200
REPEATS = 3
WARMUP_ROWS = 10
OUT_ROOT = H.ROOT / "results" / "rf_explainer_cost"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "rf_explainer_cost_plan_v4.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "supersedes": [
            "writing/rf_explainer_cost_plan.json",
            "writing/rf_explainer_cost_plan_v2.json",
            "writing/rf_explainer_cost_plan_v3.json",
        ],
        "frozen_plan": "writing/preanalysis.json",
        "reason": (
            "The explanation-cost comparison had no Random-Forest point. A reviewer objected that "
            "the cheaper-explainer argument for LightGBM could not be checked against the comparator."
        ),
        "amendments": (
            "v1 measured every dataset and was stopped during ToN-IoT multi-class. v2 cut to 20 "
            "alerts and reported 178.3 ms/alert for the binary forest, twice the v1 value. v3 "
            "restored 200 alerts but ran while a TypeScript build held about 2.4 cores, and its "
            "binary forest reported 229.5 ms/alert with inference also doubled, so its absolute "
            "numbers are discarded. A scaling probe showed binary Random-Forest attribution is "
            "stable at 75-83 ms/alert for 20 to 200 alerts (74.6, 83.2, 82.0), which places the v2 "
            "and v3 values outside the batch-size explanation and inside session drift. v4 therefore "
            "measures the two explainers paired, in one process, on the same alert rows, alternating "
            "which explainer runs first between repeats, so the ratio does not depend on the "
            "session's thermal or load state. v4 is ToN-IoT only."
        ),
        "design": "paired: both models fitted in one process; identical alert rows; alternated order",
        "alert_rows": "indices predicted as an attack by the LightGBM detector; Random Forest explains "
                      "the same rows",
        "lightgbm": "artifacts/models/ton_iot/seed_42/<task>_lgbm.joblib (the benchmark model)",
        "random_forest": "harness.build_model('rf', task, 42): 200 trees (binary) / 250 trees "
                         "(multi-class), unlimited depth, balanced_subsample, eight threads",
        "seed": SEED,
        "alerts": N_ALERTS,
        "repeats": REPEATS,
        "warmup_rows": WARMUP_ROWS,
        "datasets": ["ton_iot"],
        "explainer": "shap.TreeExplainer(model, feature_perturbation='tree_path_dependent')",
        "lightgbm_alerted": "class-mix weighted mean of per-class one-output slices "
                            "(19_explanation_cost.slice_booster)",
        "random_forest_single_class": "not measurable by slicing; trees are shared across classes",
        "outputs": "results/rf_explainer_cost/paired_<dataset>_<task>.json and "
                   "results/rf_explainer_cost_summary.md",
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
    }


def load_slice_booster():
    spec = importlib.util.spec_from_file_location(
        "explanation_cost_helpers", Path(__file__).resolve().parent / "19_explanation_cost.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.slice_booster


def time_call(fn) -> float:
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0


def run_task(task: str, force: bool = False) -> dict:
    out_path = OUT_ROOT / f"paired_ton_iot_{task}.json"
    if out_path.exists() and not force:
        return {"skipped": str(out_path)}

    slice_booster = load_slice_booster()
    data = H.prepare_split(get_adapter("ton_iot"), SEED)
    X_test = data["X_test"]

    lgbm = joblib.load(H.ROOT / "artifacts" / "models" / "ton_iot" / f"seed_{SEED}" / f"{task}_lgbm.joblib")
    booster = lgbm.booster_
    rf = H.build_model("rf", task, SEED)
    rf.fit(data["X_train"], data["y_bin_train"] if task == "binary" else data["y_multi_train"])

    y_pred = lgbm.predict(X_test)
    if task == "binary":
        alert_idx = np.where(y_pred == 1)[0]
        n_classes = 1
        n_rf_classes = 2
    else:
        normal_id = list(data["class_names"]).index("normal")
        alert_idx = np.where(y_pred != normal_id)[0]
        n_classes = len(lgbm.classes_)
        n_rf_classes = len(data["class_names"])

    if len(alert_idx) == 0:
        raise RuntimeError(f"no alerts for ton_iot {task}")

    rng = np.random.default_rng(SEED)
    n = min(N_ALERTS, len(alert_idx))
    chosen = rng.choice(alert_idx, size=n, replace=False)
    X_alerts = X_test.iloc[chosen]
    if task != "binary":
        pred_cls = lgbm.predict(X_alerts)
        counts = np.bincount(pred_cls, minlength=n_classes)
    else:
        pred_cls = None
        counts = np.array([n])

    # Inference protocol of the benchmark.
    _, infer_lgbm_total, _ = H.timed_predict(lgbm, X_test, repeats=5)
    _, infer_rf_total, _ = H.timed_predict(rf, X_test, repeats=5)
    infer_lgbm_ms = infer_lgbm_total / len(X_test) * 1000.0
    infer_rf_ms = infer_rf_total / len(X_test) * 1000.0

    # Explainers: LightGBM all-class, LightGBM per-class slices, Random Forest all-class.
    lgbm_full = shap.TreeExplainer(booster, feature_perturbation="tree_path_dependent")
    lgbm_slices = []
    if n_classes == 1:
        lgbm_slices = [lgbm_full]
    else:
        for cls in range(n_classes):
            sliced = slice_booster(booster, n_classes, cls)
            lgbm_slices.append(shap.TreeExplainer(sliced, feature_perturbation="tree_path_dependent"))
    rf_full = shap.TreeExplainer(rf, feature_perturbation="tree_path_dependent")

    warm = X_alerts.iloc[: min(WARMUP_ROWS, len(X_alerts))]
    for ex in [lgbm_full, rf_full, *lgbm_slices]:
        ex.shap_values(warm)

    per_repeat = []
    for rep in range(REPEATS):
        lgbm_first = rep % 2 == 0
        rec = {}

        def measure_lgbm() -> None:
            rec["lgbm_all_s"] = time_call(lambda: lgbm_full.shap_values(X_alerts))
            if n_classes == 1:
                rec["lgbm_slice_s"] = [rec["lgbm_all_s"]]
                rec["lgbm_alerted_s"] = rec["lgbm_all_s"]
                return
            weights = counts[:n_classes] / counts[:n_classes].sum()
            rec["lgbm_slice_s"] = [
                time_call(lambda ex=ex: ex.shap_values(X_alerts)) for ex in lgbm_slices
            ]
            rec["lgbm_alerted_s"] = float(sum(w * s for w, s in zip(weights, rec["lgbm_slice_s"])))

        def measure_rf() -> None:
            rec["rf_all_s"] = time_call(lambda: rf_full.shap_values(X_alerts))

        if lgbm_first:
            measure_lgbm()
            measure_rf()
        else:
            measure_rf()
            measure_lgbm()
        rec["lgbm_first"] = lgbm_first
        per_repeat.append(rec)

    def mean_ms(key: str) -> tuple[float, float]:
        vals = np.array([r[key] for r in per_repeat]) / n * 1000.0
        return float(vals.mean()), float(vals.std(ddof=1))

    lgbm_all_ms, lgbm_all_sd = mean_ms("lgbm_all_s")
    lgbm_alerted_ms, lgbm_alerted_sd = mean_ms("lgbm_alerted_s")
    rf_all_ms, rf_all_sd = mean_ms("rf_all_s")

    ratio_like = np.array([r["rf_all_s"] / r["lgbm_all_s"] for r in per_repeat])
    ratio_path = np.array([r["rf_all_s"] / r["lgbm_alerted_s"] for r in per_repeat])

    rf_nodes = [int(t.tree_.node_count) for t in rf.estimators_]
    dump = booster.dump_model()
    lgbm_leaves = [int(t["num_leaves"]) for t in dump["tree_info"]]

    result = {
        "dataset": "ton_iot",
        "task": task,
        "seed": SEED,
        "plan_version": 4,
        "n_alerts": int(n),
        "n_classes": int(n_classes),
        "n_rf_classes": int(n_rf_classes),
        "alert_source": "lightgbm predictions; random forest explains the same rows",
        "order_alternated": [r["lgbm_first"] for r in per_repeat],
        "lgbm": {
            "n_trees": int(booster.num_trees()),
            "mean_leaves": float(np.mean(lgbm_leaves)),
            "inference_ms_per_sample": infer_lgbm_ms,
            "shap_all_classes_ms_per_alert": lgbm_all_ms,
            "shap_all_sd_ms": lgbm_all_sd,
            "shap_alerted_ms_per_alert": lgbm_alerted_ms,
            "shap_alerted_sd_ms": lgbm_alerted_sd,
            "class_mix": {str(c): int(counts[c]) for c in range(n_classes) if counts[c]},
        },
        "rf": {
            "n_trees": int(len(rf.estimators_)),
            "mean_nodes_per_tree": float(np.mean(rf_nodes)),
            "inference_ms_per_sample": infer_rf_ms,
            "shap_all_classes_ms_per_alert": rf_all_ms,
            "shap_all_sd_ms": rf_all_sd,
            "shap_alerted_ms_per_alert": None,
            "shap_alerted_note": "not measurable; trees are shared across classes",
        },
        "ratios": {
            "rf_all_over_lgbm_all": float(ratio_like.mean()),
            "rf_all_over_lgbm_all_sd": float(ratio_like.std(ddof=1)),
            "rf_all_over_lgbm_alerted": float(ratio_path.mean()),
            "rf_all_over_lgbm_alerted_sd": float(ratio_path.std(ddof=1)),
            "rf_infer_over_lgbm_infer": infer_rf_ms / infer_lgbm_ms,
        },
        "repeats": REPEATS,
        "warmup_rows": WARMUP_ROWS,
        "measured_utc": utc_now(),
        "machine": machine_info(),
    }
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def load_results() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT_ROOT.glob("paired_*.json"))]


def aggregate() -> None:
    rows = load_results()
    if not rows:
        print("no results")
        return
    lines = ["# Paired LightGBM vs Random-Forest TreeSHAP cost (seed 42, ToN-IoT, 200 alerts)", ""]
    lines.append(
        "Both explainers were timed in one process on the same alert rows, alternating order "
        "between repeats, so the ratios are insensitive to session load. Random-Forest trees are "
        "shared across classes, so it has no single-class number; its all-class cost is compared "
        "both with LightGBM all-class (like for like) and with the alerted-class attribution the "
        "alert path actually needs. Absolute values remain host-dependent."
    )
    lines.append("")
    lines.append("| Task | K | LGBM alerted (ms) | LGBM all (ms) | RF all (ms) | RF / LGBM all | RF / LGBM alerted |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        lines.append(
            f"| {r['task']} | {r['n_classes']} | "
            f"{r['lgbm']['shap_alerted_ms_per_alert']:.2f} | "
            f"{r['lgbm']['shap_all_classes_ms_per_alert']:.2f} | "
            f"{r['rf']['shap_all_classes_ms_per_alert']:.2f} | "
            f"{r['ratios']['rf_all_over_lgbm_all']:.1f}x | "
            f"{r['ratios']['rf_all_over_lgbm_alerted']:.1f}x |"
        )
    lines.append("")
    lines.append("| Task | LGBM trees | LGBM leaves/tree | RF trees | RF nodes/tree | LGBM infer (ms) | RF infer (ms) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        lines.append(
            f"| {r['task']} | {r['lgbm']['n_trees']} | {r['lgbm']['mean_leaves']:.0f} | "
            f"{r['rf']['n_trees']} | {r['rf']['mean_nodes_per_tree']:.0f} | "
            f"{r['lgbm']['inference_ms_per_sample']:.4f} | {r['rf']['inference_ms_per_sample']:.4f} |"
        )
    lines.append("")
    for r in rows:
        rep = r["ratios"]
        lines.append(
            f"- {r['task']}: per-repeat RF/LGBM-all ratio {rep['rf_all_over_lgbm_all']:.2f} "
            f"(SD {rep['rf_all_over_lgbm_all_sd']:.2f}); RF/alerted {rep['rf_all_over_lgbm_alerted']:.2f} "
            f"(SD {rep['rf_all_over_lgbm_alerted_sd']:.2f}); alert order {r['order_alternated']}."
        )
    md = H.ROOT / "results" / "rf_explainer_cost_summary.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(md.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=["ton_iot"])
    parser.add_argument("--task", choices=["binary", "multiclass"])
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--aggregate", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ensure_plan()
    if args.aggregate:
        aggregate()
        return
    if not args.dataset:
        parser.error("--dataset is required unless --aggregate")

    tasks = ["binary", "multiclass"] if args.all else [args.task]
    for task in tasks:
        started = time.time()
        res = run_task(task, force=args.force)
        if "skipped" in res:
            print(f"ton_iot {task} skipped", flush=True)
            continue
        print(
            f"ton_iot {task} done in {time.time() - started:.0f}s: "
            f"LGBM all {res['lgbm']['shap_all_classes_ms_per_alert']:.2f} ms, "
            f"alerted {res['lgbm']['shap_alerted_ms_per_alert']:.2f} ms, "
            f"RF all {res['rf']['shap_all_classes_ms_per_alert']:.2f} ms, "
            f"ratio all {res['ratios']['rf_all_over_lgbm_all']:.1f}x, "
            f"ratio alerted {res['ratios']['rf_all_over_lgbm_alerted']:.1f}x",
            flush=True,
        )


if __name__ == "__main__":
    main()
