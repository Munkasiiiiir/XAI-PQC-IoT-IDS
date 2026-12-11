#!/usr/bin/env python3
"""Fig. 8: primary post-quantum operation, portable vs native backend.

Reviewer objection: the PQC benchmark named no library, version or build, and
the reported sign/verify ratio suggested an unoptimised path. This figure puts
the portable pqcrypto soft backend beside the native OpenSSL provider, for the
operation that dominates each family (encapsulation for ML-KEM, signing for
ML-DSA), on a log scale because the signing gap spans an order of magnitude.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
RES = ROOT / "results"

NATIVE = {
    "ml_kem_512": "ML-KEM-512", "ml_kem_768": "ML-KEM-768", "ml_kem_1024": "ML-KEM-1024",
    "ml_dsa_44": "ML-DSA-44", "ml_dsa_65": "ML-DSA-65", "ml_dsa_87": "ML-DSA-87",
}


def main() -> None:
    soft = pd.read_csv(RES / "pqc_benchmarks.csv").set_index("algorithm")
    native = pd.read_csv(RES / "native_pqc_benchmarks.csv").set_index("algorithm")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    panels = [
        (axes[0], ["ml_kem_512", "ml_kem_768", "ml_kem_1024"], "ML-KEM encapsulation"),
        (axes[1], ["ml_dsa_44", "ml_dsa_65", "ml_dsa_87"], "ML-DSA signing"),
    ]
    width = 0.36
    for ax, algs, title in panels:
        xs = list(range(len(algs)))
        s_vals = [float(soft.loc[a, "encaps_or_sign_ms"]) for a in algs]
        n_vals = [float(native.loc[NATIVE[a], "op_mean_ms"]) for a in algs]
        ax.bar([x - width / 2 for x in xs], s_vals, width,
               label="Portable (pqcrypto 1.0.0 soft)", color="#2563eb")
        ax.bar([x + width / 2 for x in xs], n_vals, width,
               label="Native (OpenSSL 3.5.5)", color="#0d9488")
        for x, v in zip(xs, s_vals):
            ax.text(x - width / 2, v * 1.2, f"{v:.2f}", ha="center", fontsize=8)
        for x, v in zip(xs, n_vals):
            ax.text(x + width / 2, v * 1.2, f"{v:.2f}", ha="center", fontsize=8)
        ax.set_yscale("log")
        ax.set_xticks(xs, ["-".join(a.replace("ml_", "").split("_")).upper() for a in algs])
        ax.set_title(title)
        ax.set_ylabel("Milliseconds (log scale)")
        ax.grid(axis="y", alpha=0.3)
        ax.legend(fontsize=8)
    fig.suptitle("Primary PQC operation, portable vs native backend (500 iterations after warmup)")
    fig.tight_layout()
    out = FIG / "fig_pqc_latency_all.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
