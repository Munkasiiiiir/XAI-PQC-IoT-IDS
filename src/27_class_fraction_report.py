#!/usr/bin/env python3
"""Per-class realised test fractions for the grouped split.

The split keeps every row, so total class counts are seed-independent; one
prepared split per dataset gives them. Per-seed test supports are read from
the completed run records. Output: results/grouped_split_class_fractions.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import harness as H
from adapters import get_adapter

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ["ton_iot", "unsw_nb15", "edge_iiot"]
SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]


def main() -> None:
    out: dict = {}
    for ds in DATASETS:
        adapter = get_adapter(ds)
        d = H.prepare_split(adapter, 42)
        names = d["class_names"]
        totals = np.bincount(d["y_multi_train"], minlength=len(names)) + np.bincount(
            d["y_multi_test"], minlength=len(names)
        )
        per_class: dict[str, list[float]] = {c: [] for c in names}
        fractions: list[float] = []
        for seed in SEEDS:
            path = ROOT / "results" / ds / f"seed_{seed}" / "seed_metrics.json"
            m = json.loads(path.read_text(encoding="utf-8"))
            fractions.append(float(m["realized_test_fraction"]))
            pc = m["models"]["multiclass"]["LightGBM"]["per_class"]
            for idx, c in enumerate(names):
                entry = pc.get(c)
                if entry is None:
                    continue
                per_class[c].append(float(entry["support"]) / float(totals[idx]))
        classes = {}
        for idx, c in enumerate(names):
            vals = per_class[c]
            if not vals:
                continue
            classes[c] = {
                "total_rows": int(totals[idx]),
                "test_fraction_mean": float(np.mean(vals)),
                "test_fraction_min": float(np.min(vals)),
                "test_fraction_max": float(np.max(vals)),
            }
        out[ds] = {
            "display": adapter.DISPLAY,
            "realized_test_fraction_min": min(fractions),
            "realized_test_fraction_max": max(fractions),
            "classes": classes,
        }
        print(f"{ds}: {len(classes)} classes", flush=True)

    path = ROOT / "results" / "grouped_split_class_fractions.json"
    path.write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
