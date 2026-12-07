#!/usr/bin/env python3
"""Generate the revised manuscript figures that were missing or stale."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
RES = ROOT / "results"
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}


def box(ax, xy, wh, title, lines, fc):
    x, y = xy
    w, h = wh
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03",
                                facecolor=fc, edgecolor="#334155", linewidth=1.2))
    ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=11,
            weight="bold", color="#0f172a")
    ax.text(x + w / 2, y + h - 0.42, "\n".join(lines), ha="center", va="top",
            fontsize=9.5, color="#1e293b")


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    findings = json.loads((RES / "findings_all.json").read_text(encoding="utf-8"))
    pqc = pd.read_csv(RES / "pqc_benchmarks.csv").set_index("algorithm")

    # Fig. 1 — three-plane framework.
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.2)
    ax.axis("off")
    box(ax, (0.2, 1.7), (3.0, 2.1), "Detection plane",
        ["Leakage-filtered flows", "LightGBM + Random Forest", "binary / multi-class alerts"], "#dbeafe")
    box(ax, (3.55, 1.7), (3.0, 2.1), "Explanation plane",
        ["Predicted alerts only", "TreeSHAP attributions", "faithfulness sanity checks"], "#fef3c7")
    box(ax, (6.9, 1.7), (2.9, 2.1), "Crypto plane",
        ["ML-KEM / ML-DSA", "ECDH / ECDSA baselines", "host-PC software timings"], "#dcfce7")
    box(ax, (2.4, 0.25), (5.2, 0.95), "Joint ledger",
        ["quality - size - inference - SHAP ms/alert - crypto ms"], "#e2e8f0")
    for (x1, y1, x2, y2) in [(3.2, 2.75, 3.55, 2.75), (5.05, 1.7, 4.55, 1.2),
                            (1.7, 1.7, 3.4, 1.2), (8.35, 1.7, 6.2, 1.2)]:
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->",
                                     mutation_scale=14, color="#334155", linewidth=1.3))
    fig.tight_layout()
    fig.savefig(FIG / "fig1_three_plane_framework.png", dpi=300)
    plt.close(fig)

    # Fig. 4 v2 — detect vs explain, labelled values on a log scale.
    labels, ids, shap = [], [], []
    for key, disp in DISPLAY.items():
        e = findings[key]["by_task_model"]["multiclass/LightGBM"]
        labels.append(disp)
        ids.append(e["infer_ms_per_sample"]["mean"])
        shap.append(e["ms_per_alert"]["mean"])
    y = range(len(labels))
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.barh([i + 0.21 for i in y], ids, height=0.38, color="#2563eb", label="IDS inference (ms/sample)")
    ax.barh([i - 0.21 for i in y], shap, height=0.38, color="#ea580c", label="TreeSHAP (ms/alert)")
    for i, v in enumerate(ids):
        ax.text(v * 1.15, i + 0.21, f"{v:.2f}", va="center", fontsize=9)
    for i, v in enumerate(shap):
        ax.text(v * 1.08, i - 0.21, f"{v:.1f}", va="center", fontsize=9)
    ax.set_yticks(list(y), labels)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(0.1, 160)
    ax.set_xlabel("Milliseconds per sample / alert (log scale)")
    ax.set_title("Detection cost vs explanation cost (multi-class, 8-seed mean)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.30), ncol=2, frameon=False)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "fig_detect_vs_explain_cost_8seed_v2.png", dpi=300)
    plt.close(fig)

    # Fig. 5 v2 — global SHAP, largest feature at the top.
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.6), sharex=False)
    for ax, (key, disp) in zip(axes, DISPLAY.items()):
        frames = []
        for p in sorted((RES / key).glob("seed_*/xai_global_importance_multiclass.csv")):
            frames.append(pd.read_csv(p))
        merged = (pd.concat(frames).groupby("feature", as_index=False)["mean_abs_shap"].mean()
                  .sort_values("mean_abs_shap", ascending=False).head(15)
                  .sort_values("mean_abs_shap"))
        ax.barh(merged["feature"], merged["mean_abs_shap"], color="#1f4e79")
        ax.set_title(disp, fontsize=17)
        ax.set_xlabel("mean(|SHAP|)", fontsize=13)
        ax.tick_params(axis="y", labelsize=13)
        ax.tick_params(axis="x", labelsize=12)
    fig.suptitle("TreeSHAP global importance, multi-class LightGBM", fontsize=18)
    fig.tight_layout()
    fig.savefig(FIG / "shap_global_multiclass_lightgbm_8seed_v2.png", dpi=300)
    plt.close(fig)

    # Fig. 8 v2 — latency for every PQC parameter set.
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=False)
    kem = ["ml_kem_512", "ml_kem_768", "ml_kem_1024"]
    dsa = ["ml_dsa_44", "ml_dsa_65", "ml_dsa_87"]
    for ax, algs, cols, title in [
        (axes[0], kem, ["keygen_ms", "encaps_or_sign_ms", "decaps_or_verify_ms"], "ML-KEM"),
        (axes[1], dsa, ["keygen_ms", "encaps_or_sign_ms", "decaps_or_verify_ms"], "ML-DSA"),
    ]:
        x = range(len(algs))
        width = 0.25
        series = [pqc.loc[a, cols].astype(float).to_numpy() for a in algs]
        for j, lab in enumerate(["KeyGen", "Encaps/Sign", "Decaps/Verify"]):
            vals = [s[j] for s in series]
            ax.bar([i + (j - 1) * width for i in x], vals, width=width, label=lab)
            if title == "ML-DSA" and lab == "Encaps/Sign":
                for i, v in enumerate(vals):
                    ax.text(i, v + 0.35, f"{v:.1f}", ha="center", fontsize=8)
        ax.set_xticks(list(x), [a.replace("ml_", "").upper() for a in algs])
        ax.set_title(title)
        ax.set_ylabel("Milliseconds")
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend()
    axes[1].legend()
    fig.suptitle("Host-PC PQC latency, 100 iterations after warmup")
    fig.tight_layout()
    fig.savefig(FIG / "fig_pqc_latency_all.png", dpi=300)
    plt.close(fig)

    # Fig. 9 v2 — joint alert-path cost for representative ToN-IoT multi-class means.
    e = findings["ton_iot"]["by_task_model"]["multiclass/LightGBM"]
    items = [
        ("TreeSHAP (ms/alert)", e["ms_per_alert"]["mean"]),
        ("ML-DSA-44 sign (ms)", float(pqc.loc["ml_dsa_44", "encaps_or_sign_ms"])),
        ("IDS inference (ms/sample)", e["infer_ms_per_sample"]["mean"]),
        ("ML-KEM-512 encaps (ms)", float(pqc.loc["ml_kem_512", "encaps_or_sign_ms"])),
    ]
    items.sort(key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    ax.barh([k for k, _ in items], [v for _, v in items],
            color=["#2563eb", "#16a34a", "#ea580c", "#dc2626"])
    for i, (_, v) in enumerate(items):
        ax.text(v * 1.12, i, f"{v:.3f}".rstrip("0").rstrip("."), va="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(0.01, 120)
    ax.set_xlabel("Milliseconds (log scale)")
    ax.set_title("Alert-path software costs (log scale)")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "fig_joint_cost_components_8seed.png", dpi=300)
    plt.close(fig)

    print("figures written")


if __name__ == "__main__":
    main()
