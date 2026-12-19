#!/usr/bin/env python3
"""Fig. 4 replacement: per-sample inference against per-alert TreeSHAP.

The original figure plotted one TreeSHAP number per dataset, taken from a
single ``shap_values`` call on a K-class booster. That call returns K
attributions per alert, so the bar mixed the cost of K explanations with the
cost of one alert. This figure separates the two quantities measured by
``src/19_explanation_cost.py``:

  * inference, milliseconds per sample (full test set, harness protocol);
  * TreeSHAP, predicted class only, milliseconds per alert;
  * TreeSHAP, all K classes, milliseconds per alert.

Panel (a) shows eight-seed means for multi-class models. Panel (b) shows the
per-seed spread of the all-class number, because the Edge-IIoTset mean hides a
wide between-seed range that a single SD does not convey.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
RES = ROOT / "results" / "xai_cost_protocol"
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}


def load() -> pd.DataFrame:
    rows = []
    for path in sorted(RES.rglob("*.json")):
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    if not rows:
        raise SystemExit("no results under results/xai_cost_protocol; run src/19_explanation_cost.py --all")
    return pd.DataFrame(rows)


def main() -> None:
    df = load()
    multi = df[df["task"] == "multiclass"]

    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.5), gridspec_kw={"width_ratios": [1.2, 1.0]})

    # Panel (a): three quantities per dataset, eight-seed means.
    ax = axes[0]
    labels = []
    for i, (ds, disp) in enumerate(DISPLAY.items()):
        g = multi[multi["dataset"] == ds]
        if g.empty:
            continue
        infer = float(g["inference_ms_per_sample"].mean())
        pred = float(g["shap_predicted_class_ms_per_alert"].mean())
        allc = float(g["shap_all_classes_ms_per_alert"].mean())
        labels.append(disp)
        y = i
        ax.barh(y + 0.26, infer, height=0.22, color="#2563eb", label="Inference (ms/sample)" if i == 0 else None)
        ax.barh(y, pred, height=0.22, color="#16a34a", label="TreeSHAP, alerted class (ms/alert)" if i == 0 else None)
        ax.barh(y - 0.26, allc, height=0.22, color="#ea580c", label="TreeSHAP, all classes (ms/alert)" if i == 0 else None)
        for val, off in ((infer, 0.26), (pred, 0.0), (allc, -0.26)):
            ax.text(val * 1.12, y + off, f"{val:.2f}", va="center", fontsize=6.6)
    ax.set_yticks(range(len(labels)), labels, fontsize=7.4)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(0.02, 400)
    ax.set_xlabel("Milliseconds (log scale)", fontsize=7.4)
    ax.set_title("(a) Multi-class LightGBM, eight-seed means", fontsize=8.2)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.44), ncol=1, frameon=False,
              fontsize=6.2, handlelength=1.2, labelspacing=0.25)
    ax.tick_params(axis="x", labelsize=7)
    ax.grid(axis="x", alpha=0.3)

    # Panel (b): per-seed spread of the all-class cost.
    ax = axes[1]
    for i, (ds, disp) in enumerate(DISPLAY.items()):
        g = multi[multi["dataset"] == ds].sort_values("seed")
        if g.empty:
            continue
        ax.scatter(g["shap_all_classes_ms_per_alert"], np.full(len(g), i), s=12,
                   color="#ea580c", alpha=0.75, edgecolor="white", linewidth=0.4, zorder=3)
        ax.plot([g["shap_all_classes_ms_per_alert"].min(), g["shap_all_classes_ms_per_alert"].max()],
                [i, i], color="#94a3b8", linewidth=1.0, zorder=1)
    ax.set_yticks(range(len(DISPLAY)), list(DISPLAY.values()), fontsize=7.4)
    ax.invert_yaxis()
    ax.set_xlabel("All-class TreeSHAP, ms per alert", fontsize=7.4)
    ax.set_title("(b) Between-seed spread, all-class cost", fontsize=8.2)
    ax.tick_params(axis="x", labelsize=7)
    ax.grid(axis="x", alpha=0.3)

    fig.tight_layout()
    out = FIG / "fig_detect_vs_explain_cost_v3.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(out)

    # Fig. 9 replacement: auth-path components, native vs portable, ToN-IoT multi-class.
    budget = json.loads((ROOT / "results" / "alert_path_budget.json").read_text(encoding="utf-8"))
    b = next(x for x in budget if x["dataset"] == "ton_iot" and x["task"] == "multiclass")
    path = json.loads((ROOT / "results" / "pqc_backend_path.json").read_text(encoding="utf-8"))
    items = [
        ("IDS inference (ms/sample)", b["inference_ms"]),
        ("TreeSHAP, alerted class (ms/alert)", b["shap_alerted_ms"]),
        ("Auth path, native (ms/alert)", path["native_pqc"]["total"]["mean"]),
        ("Auth path, portable (ms/alert)", path["portable_pqc"]["total"]["mean"]),
    ]
    items.sort(key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    ax.barh([k for k, _ in items], [v for _, v in items],
            color=["#2563eb", "#16a34a", "#0d9488", "#ea580c"])
    for i, (_, v) in enumerate(items):
        ax.text(v * 1.12, i, f"{v:.3f}".rstrip("0").rstrip("."), va="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(0.01, 120)
    ax.set_xlabel("Milliseconds (log scale)")
    ax.set_title("Alert-path components, ToN-IoT multi-class (log scale)")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    out2 = FIG / "fig_joint_cost_components_v2.png"
    fig.savefig(out2, dpi=300)
    plt.close(fig)
    print(out2)


if __name__ == "__main__":
    main()
