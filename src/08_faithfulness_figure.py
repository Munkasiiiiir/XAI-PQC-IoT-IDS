#!/usr/bin/env python3
"""Plot the 8-seed TreeSHAP faithfulness findings."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "results" / "faithfulness_findings.json").read_text(encoding="utf-8"))
labels = [f"{d} / {t}" for d in data for t in ("binary", "multiclass")]
rho_model = [data[d][t]["spearman_model_randomisation"]["mean"] for d in data for t in ("binary", "multiclass")]
rho_data = [data[d][t]["spearman_data_randomisation"]["mean"] for d in data for t in ("binary", "multiclass")]
drop = [data[d][t]["occlusion_mean_probability_drop"]["mean"] for d in data for t in ("binary", "multiclass")]
flip = [data[d][t]["occlusion_flip_rate"]["mean"] for d in data for t in ("binary", "multiclass")]

x = np.arange(len(labels))
fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
axes[0].bar(x - 0.2, rho_model, 0.4, label="Model randomisation")
axes[0].bar(x + 0.2, rho_data, 0.4, label="Data randomisation")
axes[0].axhline(0.5, color="grey", linestyle="--", linewidth=1)
axes[0].set_ylim(0, 1.05)
axes[0].set_ylabel("Spearman rho vs original")
axes[0].set_title("Global |SHAP| ranking after randomisation (8-seed mean)")
axes[0].legend()
axes[0].grid(axis="y", alpha=0.3)

axes[1].bar(x - 0.2, drop, 0.4, label="Probability drop")
axes[1].bar(x + 0.2, flip, 0.4, label="Flip rate")
axes[1].set_ylim(0, 1.05)
axes[1].set_ylabel("Change after top-5 occlusion")
axes[1].set_title("Occlusion of top-5 features (8-seed mean)")
axes[1].legend()
axes[1].grid(axis="y", alpha=0.3)
axes[1].set_xticks(x, labels, rotation=30, ha="right", fontsize=8)

fig.tight_layout()
out = ROOT / "figures" / "fig_faithfulness_8seed.png"
fig.savefig(out, dpi=160)
print(out)
