#!/usr/bin/env python3
"""Refresh README key results and generate 8-seed figure variants.

Writes new figures with an _8seed suffix; the original single-seed figures
are left untouched. All numbers are read from results/findings_all.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
RES = ROOT / "results"

DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
COLORS = {"LightGBM": "#1f4e79", "RandomForest": "#c44e52"}


def main() -> None:
    findings = json.loads((RES / "findings_all.json").read_text(encoding="utf-8"))

    # --- README key results -------------------------------------------------
    lines = [
        "## Key results (included, 8 seeds)",
        "",
        "Mean +/- SD over seeds 42, 123, 2024, 7, 13, 19, 2025 and 2026. "
        "Full ledger: `results/runs.csv`.",
        "",
        "| Dataset | Binary F1 (LGBM) | Multi macro-F1 (LGBM) | LGBM size | TreeSHAP binary | TreeSHAP multi |",
        "|---|---|---|---|---|---|",
    ]
    for key, disp in DISPLAY.items():
        by = findings[key]["by_task_model"]
        bf, mf = by["binary/LightGBM"], by["multiclass/LightGBM"]
        lines.append(
            f"| {disp} | {bf['f1']['mean']:.4f} +/- {bf['f1']['sd']:.4f} | "
            f"{mf['macro_f1']['mean']:.4f} +/- {mf['macro_f1']['sd']:.4f} | "
            f"{mf['model_size_mb']['mean']:.1f} MB | "
            f"{bf['ms_per_alert']['mean']:.2f} ms/alert | "
            f"{mf['ms_per_alert']['mean']:.2f} ms/alert |"
        )
    lines += [
        "",
        "- Cryptography (host-PC software only): ML-KEM-512 operations < 0.1 ms; "
        "ML-DSA-44 sign ~6.9 ms. See `results/pqc_benchmarks.csv`.",
        "- Random Forest binaries are not committed; their sizes and every metric "
        "are in `results/runs.csv`.",
        "- TreeSHAP faithfulness results are in `results/xai_faithfulness/`.",
        "",
        "See `results/MULTISEED_SUMMARY.md` and `results/findings_all.json`.",
        "",
    ]
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    start = text.index("## Key results")
    end = text.index("## Notes", start)
    new_text = text[:start] + "\n".join(lines) + "\n" + text[end:]
    readme.write_text(new_text, encoding="utf-8")
    print("README updated")

    # --- quality vs size ----------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for key, disp in DISPLAY.items():
        for model in ("LightGBM", "RandomForest"):
            e = findings[key]["by_task_model"][f"multiclass/{model}"]
            ax.scatter(e["model_size_mb"]["mean"], e["macro_f1"]["mean"],
                       color=COLORS[model], label=model if key == "ton_iot" else None)
            ax.annotate(disp, (e["model_size_mb"]["mean"], e["macro_f1"]["mean"]),
                        fontsize=8, xytext=(4, 4), textcoords="offset points")
    mlp_path = RES / "mlp_baseline_findings.json"
    if mlp_path.exists():
        mlp = json.loads(mlp_path.read_text(encoding="utf-8"))
        for key, disp in DISPLAY.items():
            e = mlp.get(key, {}).get("multiclass")
            if not e:
                continue
            ax.scatter(e["model_size_mb"], e["macro_f1"], marker="*", s=90,
                       color="black", zorder=5, label="MLP" if key == "ton_iot" else None)
            ax.annotate(disp + " MLP", (e["model_size_mb"], e["macro_f1"]),
                        fontsize=8, xytext=(4, -10), textcoords="offset points")
    ax.set_xscale("log")
    ax.set_xlabel("Model size (MB, log scale)")
    ax.set_ylabel("Multi-class macro-F1")
    ax.set_title("Detection quality vs model size (8-seed mean)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "fig_ids_quality_vs_size_8seed.png", dpi=160)
    plt.close(fig)

    # --- detect vs explain cost --------------------------------------------
    datasets = list(DISPLAY.values())
    ids = [findings[k]["by_task_model"]["multiclass/LightGBM"]["infer_ms_per_sample"]["mean"]
           for k in DISPLAY]
    xai = [findings[k]["by_task_model"]["multiclass/LightGBM"]["ms_per_alert"]["mean"]
           for k in DISPLAY]
    x = np.arange(len(datasets))
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(x - 0.2, ids, 0.4, label="IDS inference (ms/sample)")
    ax.bar(x + 0.2, xai, 0.4, label="TreeSHAP (ms/alert)")
    ax.set_yscale("log")
    ax.set_xticks(x, datasets)
    ax.set_ylabel("Milliseconds (log scale)")
    ax.set_title("Detection cost vs explanation cost (8-seed mean)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "fig_detect_vs_explain_cost_8seed.png", dpi=160)
    plt.close(fig)

    # --- global SHAP importance, averaged over seeds -----------------------
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5), sharex=False)
    for ax, (key, disp) in zip(axes, DISPLAY.items()):
        frames = []
        for p in sorted((RES / key).glob("seed_*/xai_global_importance_multiclass.csv")):
            frames.append(pd_read_csv(p))
        if not frames:
            ax.set_title(disp + " (no data)")
            continue
        import pandas as pd
        merged = pd_concat(frames)
        ax.barh(merged["feature"][::-1], merged["mean_abs_shap"][::-1], color="#1f4e79")
        ax.set_title(disp)
        ax.set_xlabel("mean(|SHAP|), 8-seed mean")
    fig.suptitle("TreeSHAP global importance, multi-class LightGBM")
    fig.tight_layout()
    fig.savefig(FIG / "shap_global_multiclass_lightgbm_8seed.png", dpi=160)
    plt.close(fig)

    # --- confusion matrix, ToN-IoT, averaged over seeds ---------------------
    mats = []
    for p in sorted((RES / "ton_iot").glob("seed_*/seed_metrics.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        mats.append(np.array(d["models"]["multiclass"]["LightGBM"]["confusion_matrix"], dtype=float))
    cm = np.mean(mats, axis=0)
    cm = cm / cm.sum(axis=1, keepdims=True)
    classes = json.loads((RES / "ton_iot" / "seed_42" / "seed_metrics.json").read_text(encoding="utf-8"))["class_names"]
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(classes)), classes, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(classes)), classes, fontsize=8)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title("ToN-IoT multi-class confusion (8-seed mean, row-normalised)")
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(FIG / "fig_cm_multiclass_lightgbm_8seed.png", dpi=160)
    plt.close(fig)

    # --- outline note -------------------------------------------------------
    outline = ROOT / "docs" / "Paper_Outline_Draft.md"
    note = [
        "",
        "---",
        "",
        "## Updated float versions (8 seeds)",
        "",
        "- `figures/fig_ids_quality_vs_size_8seed.png`",
        "- `figures/fig_detect_vs_explain_cost_8seed.png`",
        "- `figures/shap_global_multiclass_lightgbm_8seed.png`",
        "- `figures/fig_cm_multiclass_lightgbm_8seed.png`",
        "- `results/faithfulness_summary.md` (TreeSHAP sanity checks)",
        "",
        "Use these instead of the original single-seed figures. Numbers come from "
        "`results/findings_all.json`.",
        "",
    ]
    with outline.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(note))
    print("outline note appended")


def pd_read_csv(path: Path):
    import pandas as pd
    return pd.read_csv(path)


def pd_concat(frames):
    import pandas as pd
    return pd.concat(frames).groupby("feature", as_index=False)["mean_abs_shap"].mean().sort_values(
        "mean_abs_shap", ascending=False
    ).head(15).sort_values("mean_abs_shap")


if __name__ == "__main__":
    main()
