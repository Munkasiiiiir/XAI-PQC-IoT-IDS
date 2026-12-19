#!/usr/bin/env python3
"""Alert share and cost per 1,000 flows.

The reviewer asked for ms/alert x alert fraction = cost per 1,000 flows.
The alert fraction is the share of test flows the detector flags as an
attack (binary: predicted attack; multi-class: predicted non-normal),
averaged over the eight seeds. Costs are the alerted-class and all-class
TreeSHAP means from the cost protocol. No new training or timing.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import harness as H

ROOT = H.ROOT
RES = ROOT / "results"
DATASETS = ["ton_iot", "unsw_nb15", "edge_iiot"]
SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
TASKS = ["binary", "multiclass"]


def alert_fraction(dataset: str, task: str) -> float:
    shares = []
    for seed in SEEDS:
        d = json.loads((RES / dataset / f"seed_{seed}" / "seed_metrics.json")
                       .read_text(encoding="utf-8"))
        cm = np.array(d["models"][task]["LightGBM"]["confusion_matrix"], dtype=float)
        pred = cm.sum(axis=0)
        n = pred.sum()
        if task == "binary":
            attack = pred[1]
        else:
            names = d["class_names"]
            attack = n - pred[names.index("normal")]
        shares.append(attack / n)
    return float(np.mean(shares))


def main() -> None:
    out: dict = {}
    for ds in DATASETS:
        out[ds] = {}
        for task in TASKS:
            pred_ms, all_ms = [], []
            for seed in SEEDS:
                p = RES / "xai_cost_protocol" / ds / f"seed_{seed}" / f"{task}.json"
                d = json.loads(p.read_text(encoding="utf-8"))
                pred_ms.append(d["shap_predicted_class_ms_per_alert"])
                all_ms.append(d["shap_all_classes_ms_per_alert"])
            share = alert_fraction(ds, task)
            out[ds][task] = {
                "alert_fraction": round(share, 4),
                "alerted_ms": round(float(np.mean(pred_ms)), 3),
                "all_ms": round(float(np.mean(all_ms)), 3),
                "alerted_ms_per_1000_flows": round(float(np.mean(pred_ms)) * share * 1000, 1),
                "all_ms_per_1000_flows": round(float(np.mean(all_ms)) * share * 1000, 1),
            }
            print(f"{ds} {task}: alert share {share:.3f}, "
                  f"alerted {out[ds][task]['alerted_ms_per_1000_flows']:.0f} ms / 1k flows, "
                  f"all-class {out[ds][task]['all_ms_per_1000_flows']:.0f} ms / 1k flows",
                  flush=True)
    path = RES / "flow_cost.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
