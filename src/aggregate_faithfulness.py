#!/usr/bin/env python3
"""Aggregate TreeSHAP faithfulness checks into findings and a summary table."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results" / "xai_faithfulness"
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
KEYS = ["spearman_model_randomisation", "spearman_data_randomisation",
        "occlusion_mean_probability_drop", "occlusion_flip_rate"]


def main() -> None:
    all_findings = {}
    md = [
        "# TreeSHAP faithfulness (8 seeds)",
        "",
        "Mean +/- SD over seeds 42, 123, 2024, 7, 13, 19, 2025 and 2026.",
        "High Spearman after randomisation means the ranking barely changed; "
        "a large occlusion drop means removing top features changed the decision.",
        "",
        "| Dataset / task | Model randomisation rho | Data randomisation rho | Occlusion drop | Flip rate |",
        "|---|---|---|---|---|",
    ]
    for key, disp in DISPLAY.items():
        tasks = {}
        for task in ("binary", "multiclass"):
            paths = sorted((BASE / key).glob(f"seed_*/{task}.json"))
            if not paths:
                continue
            rows = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            entry = {"n_seeds": len(rows)}
            for metric in KEYS:
                vals = np.array([r[metric] for r in rows], dtype=float)
                entry[metric] = {
                    "mean": round(float(vals.mean()), 6),
                    "sd": round(float(vals.std(ddof=1)) if len(vals) > 1 else 0.0, 6),
                    "min": round(float(vals.min()), 6),
                    "max": round(float(vals.max()), 6),
                }
            entry["top_features_frequency"] = {}
            for r in rows:
                for f in r["occlusion_top_features"]:
                    entry["top_features_frequency"][f] = entry["top_features_frequency"].get(f, 0) + 1
            tasks[task] = entry
            md.append(
                f"| {disp} / {task} | "
                f"{entry['spearman_model_randomisation']['mean']:.3f} "
                f"+/- {entry['spearman_model_randomisation']['sd']:.3f} | "
                f"{entry['spearman_data_randomisation']['mean']:.3f} "
                f"+/- {entry['spearman_data_randomisation']['sd']:.3f} | "
                f"{entry['occlusion_mean_probability_drop']['mean']:.5f} | "
                f"{entry['occlusion_flip_rate']['mean']:.3f} |"
            )
        all_findings[key] = tasks

    md += [
        "",
        "## Reading the result",
        "",
        "The model-randomisation test shuffles leaf values while preserving tree "
        "structure. If the global |SHAP| ranking stays almost identical, the "
        "importance map is not strongly model-dependent. The data-randomisation "
        "test refits on permuted labels; a high Spearman there means the ranking "
        "survives label permutation and is therefore insensitive, which under "
        "Adebayo et al. is a failure of the sanity check, not a pass. The "
        "occlusion test replaces the top five features with the training median "
        "(numeric) or training mode (ordinal-encoded categorical) and measures "
        "the change in predicted-class probability and the class-flip rate.",
        "",
        "Report these values as measured. Do not describe TreeSHAP as validated "
        "by these tests if the ranking barely changes or occlusion does not move "
        "the decision. Methods: arXiv:1810.03292 and arXiv:2002.11097.",
        "",
    ]
    (ROOT / "results" / "faithfulness_findings.json").write_text(
        json.dumps(all_findings, indent=2), encoding="utf-8")
    (ROOT / "results" / "faithfulness_summary.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote faithfulness findings and summary")


if __name__ == "__main__":
    main()
