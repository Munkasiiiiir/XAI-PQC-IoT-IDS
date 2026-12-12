#!/usr/bin/env python3
"""Resumable rerun of the split-dependent pipeline under the grouped split.

Every step is skipped when its output already exists, so the job can be
stopped and relaunched at any point. It exits early with BUDGET_REACHED when
less than ~15 minutes of the requested budget remain, which lets a caller
relaunch it and continue instead of being killed mid-step.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
LOG = ROOT / "_rerun_grouped2.log"

DATASETS = ["ton_iot", "unsw_nb15", "edge_iiot"]
SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
TASKS = ["binary", "multiclass"]
FAIR_MODELS = ["RandomForest", "RandomForest-pruned", "ExtraTrees", "LightGBM", "XGBoost"]

START = time.time()


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print(line, flush=True)


def run(label: str, args: list[str]) -> bool:
    log("START " + label)
    t0 = time.time()
    p = subprocess.run(
        [sys.executable, "-W", "ignore", *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    dt = time.time() - t0
    with LOG.open("a", encoding="utf-8") as fh:
        if p.stdout:
            fh.write(p.stdout if p.stdout.endswith("\n") else p.stdout + "\n")
        if p.stderr:
            fh.write(p.stderr if p.stderr.endswith("\n") else p.stderr + "\n")
    if p.returncode != 0:
        log(f"ERROR exit {p.returncode} ({dt:.0f}s) {label}")
        return False
    log(f"OK ({dt:.0f}s) {label}")
    return True


# ---------------------------------------------------------------- checks
def seed_metrics(ds: str, s: int) -> Path:
    return RES / ds / f"seed_{s}" / "seed_metrics.json"


def json_ok(p: Path) -> bool:
    """A JSON output counts as done only if it parses (a full disk can leave 0 bytes)."""
    if not p.exists():
        return False
    try:
        json.loads(p.read_text(encoding="utf-8"))
        return True
    except Exception:
        return False


def seed_done(ds: str, s: int) -> bool:
    p = seed_metrics(ds, s)
    if not p.exists():
        return False
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("split_mode") == "grouped_feature_hash"
    except Exception:
        return False


def all_seeds_done(ds: str | None = None) -> bool:
    ds_list = [ds] if ds else DATASETS
    return all(seed_done(d, s) for d in ds_list for s in SEEDS)


def fair_done(ds: str, s: int, t: str) -> bool:
    p = RES / "fair_baselines.csv"
    if not p.exists():
        return False
    import pandas as pd
    ids = {f"{ds}_s{s}_{t}_{m}" for m in FAIR_MODELS}
    return ids.issubset(set(pd.read_csv(p)["run_id"]))


def all_fair_done() -> bool:
    return all(fair_done(d, s, t) for d in DATASETS for s in SEEDS for t in TASKS)


def faith_done(ds: str, s: int, t: str) -> bool:
    return json_ok(RES / "xai_faithfulness" / ds / f"seed_{s}" / f"{t}.json")


def local_done(ds: str, s: int, t: str) -> bool:
    return json_ok(RES / "xai_local_faithfulness" / ds / f"seed_{s}" / f"{t}.json")


def deletion_done(ds: str, s: int, t: str) -> bool:
    return json_ok(RES / "xai_deletion_curves" / ds / f"seed_{s}" / f"{t}.json")


def alert_done(ds: str, s: int, t: str) -> bool:
    return json_ok(RES / "alert_protocol" / ds / f"seed_{s}" / f"{t}.json")


# ---------------------------------------------------------------- steps
def build_steps():
    steps = []

    for d in DATASETS:
        for s in SEEDS:
            if not seed_done(d, s):
                steps.append((f"run_dataset {d} {s}",
                              ["src/run_dataset.py", "--dataset", d, "--seed", str(s)]))
    if all_seeds_done():
        steps.append(("aggregate", ["src/aggregate.py"]))
        steps.append(("paired_differences", ["src/11_paired_differences.py"]))
        steps.append(("research_strengthening", ["src/14_research_strengthening.py"]))
        for d in DATASETS:
            steps.append((f"explanation_cost {d}",
                          ["src/19_explanation_cost.py", "--dataset", d, "--all"]))
        steps.append(("explanation_cost aggregate", ["src/19_explanation_cost.py", "--aggregate"]))
        steps.append(("rf_explainer_cost ton_iot",
                      ["src/20_rf_explainer_cost.py", "--dataset", "ton_iot", "--all"]))
        steps.append(("rf_explainer_cost aggregate", ["src/20_rf_explainer_cost.py", "--aggregate"]))

    for d in DATASETS:
        for s in SEEDS:
            for t in TASKS:
                if not alert_done(d, s, t):
                    steps.append((f"alert_protocol {d} {s} {t}",
                                  ["src/17_alert_protocol.py", "--dataset", d, "--seed", str(s), "--task", t]))
    if all(alert_done(d, s, t) for d in DATASETS for s in SEEDS for t in TASKS):
        steps.append(("alert_protocol aggregate", ["src/17_alert_protocol.py", "--aggregate"]))

    for d in DATASETS:
        for s in SEEDS:
            for t in TASKS:
                if not faith_done(d, s, t):
                    steps.append((f"faithfulness {d} {s} {t}",
                                  ["src/06_xai_faithfulness.py", "--dataset", d, "--seed", str(s), "--task", t]))
    if all(faith_done(d, s, t) for d in DATASETS for s in SEEDS for t in TASKS):
        steps.append(("aggregate_faithfulness", ["src/aggregate_faithfulness.py"]))

    for d in DATASETS:
        for s in SEEDS:
            for t in TASKS:
                if not local_done(d, s, t):
                    steps.append((f"local_faithfulness {d} {s} {t}",
                                  ["src/12_local_faithfulness.py", "--dataset", d, "--seed", str(s), "--task", t]))
    if all(local_done(d, s, t) for d in DATASETS for s in SEEDS for t in TASKS):
        steps.append(("local_faithfulness aggregate", ["src/12_local_faithfulness.py", "--aggregate"]))

    for d in DATASETS:
        for s in SEEDS:
            for t in TASKS:
                if not deletion_done(d, s, t):
                    steps.append((f"deletion_curves {d} {s} {t}",
                                  ["src/15_deletion_curves.py", "--dataset", d, "--seed", str(s), "--task", t]))
    if all(deletion_done(d, s, t) for d in DATASETS for s in SEEDS for t in TASKS):
        steps.append(("deletion_curves aggregate", ["src/15_deletion_curves.py", "--aggregate"]))

    # Fair baselines are the slowest block and feed only the capacity-matched
    # table, so they run after the explanation/alert measurements the
    # manuscript's main results depend on.
    for d in DATASETS:
        for s in SEEDS:
            for t in TASKS:
                if not fair_done(d, s, t):
                    steps.append((f"fair_baselines {d} {s} {t}",
                                  ["src/16_fair_baselines.py", "--dataset", d, "--seed", str(s), "--task", t]))
    if all_fair_done():
        steps.append(("fair_baselines aggregate", ["src/16_fair_baselines.py", "--aggregate"]))

    if not (RES / "num_leaves_sensitivity.json").exists():
        steps.append(("num_leaves_sensitivity", ["src/25_num_leaves_sensitivity.py"]))

    if all_seeds_done():
        steps.append(("figures_manuscript", ["src/09_make_manuscript_figures.py"]))
        steps.append(("figure_faithfulness", ["src/08_faithfulness_figure.py"]))
        steps.append(("figure_cost", ["src/21_cost_figure.py"]))
        steps.append(("figure_pqc", ["src/23_pqc_latency_figure.py"]))
        steps.append(("refresh_report_assets", ["src/07_refresh_report_assets.py"]))
        steps.append(("artifact_readme", ["src/13_build_artifact_readme.py"]))
    return steps


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-minutes", type=float, default=70.0)
    ap.add_argument("--reserve-minutes", type=float, default=15.0)
    args = ap.parse_args()

    log(f"=== orchestrator start (budget {args.budget_minutes:.0f} min) ===")
    steps = build_steps()
    if not steps:
        log("NOTHING_TO_DO")
        return 0
    log(f"pending steps at start: {len(steps)}")

    threshold = args.budget_minutes - args.reserve_minutes
    completed: set[str] = set()
    while True:
        steps = [(l, c) for l, c in build_steps() if l not in completed]
        if not steps:
            log("ORCHESTRATOR_DONE")
            return 0
        elapsed = (time.time() - START) / 60.0
        if elapsed > threshold:
            log(f"BUDGET_REACHED after {elapsed:.1f} min; {len(steps)} steps deferred")
            return 3
        label, cmd = steps[0]
        if not run(label, cmd):
            log(f"ORCHESTRATOR_STOPPED_ON_FAILURE: {label}")
            return 2
        completed.add(label)


if __name__ == "__main__":
    raise SystemExit(main())
