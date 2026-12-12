#!/usr/bin/env python3
"""num_leaves sensitivity for reviewer blocker 6.

The frozen plan fixes LightGBM at 63 leaves without a recorded rationale. This
check re-trains the same grouped split at 31, 63 and 127 leaves over three
seeds to show whether the detection conclusions depend on that value. It is a
provenance check, not a tuning run: 63 stays the reported configuration and no
test-set selection is performed.

Outputs:
  results/num_leaves_sensitivity.json
  results/num_leaves_sensitivity.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as H  # noqa: E402
from adapters import edge_iiot, ton_iot, unsw_nb15  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [42, 123, 2024]
LEAVES = [31, 63, 127]
ADAPTERS = [ton_iot, unsw_nb15, edge_iiot]


def fit_eval(data: dict, task: str, leaves: int, seed: int) -> float:
    cfg = dict(H.LGBM_COMMON)
    cfg["num_leaves"] = leaves
    n = 300 if task == "binary" else 400
    model = lgb.LGBMClassifier(n_estimators=n, random_state=seed, n_jobs=H.THREADS, **cfg)
    if task == "binary":
        model.fit(data["X_train"], data["y_bin_train"])
        pred = model.predict(data["X_test"])
        return float(f1_score(data["y_bin_test"], pred))
    model.fit(data["X_train"], data["y_multi_train"])
    pred = model.predict(data["X_test"])
    return float(f1_score(data["y_multi_test"], pred, average="macro"))


def main() -> None:
    rows = []
    for adapter in ADAPTERS:
        for seed in SEEDS:
            data = H.prepare_split(adapter, seed)
            for task in ("binary", "multiclass"):
                for leaves in LEAVES:
                    score = fit_eval(data, task, leaves, seed)
                    rows.append({"dataset": adapter.NAME, "seed": seed, "task": task,
                                 "num_leaves": leaves, "score": round(score, 6)})
                    print(f"{adapter.NAME} s{seed} {task} leaves={leaves} -> {score:.4f}",
                          flush=True)

    summary = []
    for adapter in ADAPTERS:
        for task in ("binary", "multiclass"):
            cell = [r for r in rows if r["dataset"] == adapter.NAME and r["task"] == task]
            means = {lv: float(np.mean([r["score"] for r in cell if r["num_leaves"] == lv]))
                     for lv in LEAVES}
            base = means[63]
            summary.append({
                "dataset": adapter.NAME, "task": task,
                "mean_f1_by_leaves": {str(k): round(v, 6) for k, v in means.items()},
                "max_abs_delta_vs_63": round(max(abs(v - base) for v in means.values()), 6),
                "spread": round(max(means.values()) - min(means.values()), 6),
            })

    (ROOT / "results" / "num_leaves_sensitivity.json").write_text(
        json.dumps({"seeds": SEEDS, "leaves": LEAVES, "rows": rows, "summary": summary},
                   indent=2), encoding="utf-8")

    lines = ["# num_leaves sensitivity (grouped split)", "",
             "Frozen value is 63; 31 and 127 are provenance checks, not tuning. "
             "Eight-seed headline numbers stay at 63.", "",
             "| Dataset | Task | 31 | 63 | 127 | max |Δ| vs 63 |",
             "|---|---|---:|---:|---:|---:|"]
    for s in summary:
        m = s["mean_f1_by_leaves"]
        lines.append(f"| {s['dataset']} | {s['task']} | {m['31']:.4f} | {m['63']:.4f} | "
                     f"{m['127']:.4f} | {s['max_abs_delta_vs_63']:.4f} |")
    lines += ["", "Three-seed means. A large delta would mean the headline depends on 63; "
              "a small one means the choice is not load-bearing."]
    (ROOT / "results" / "num_leaves_sensitivity.md").write_text("\n".join(lines) + "\n",
                                                                encoding="utf-8")
    print((ROOT / "results" / "num_leaves_sensitivity.md"))


if __name__ == "__main__":
    main()
