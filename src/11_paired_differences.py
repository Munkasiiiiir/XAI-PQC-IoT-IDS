#!/usr/bin/env python3
"""Paired LightGBM minus Random Forest differences across the eight seeds.

Reads results/runs.csv only. For each dataset and task it reports, for the
primary metric (binary F1; multi-class macro-F1) and for macro-F1 in both
tasks: mean paired difference, SD of the difference, wins, and a
Nadeau-Bengio corrected resampled t statistic with its interval and p-value.
The correction accounts for the k resamples sharing one dataset; a naive t
interval over the same differences is optimistic. Effect sizes lead.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "runs.csv"
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}


def paired(g: pd.DataFrame, metric: str) -> dict:
    piv = g.pivot(index="seed", columns="model", values=metric).dropna()
    diff = (piv["LightGBM"] - piv["RandomForest"]).to_numpy(dtype=float)
    mean = float(diff.mean())
    sd = float(diff.std(ddof=1)) if len(diff) > 1 else 0.0
    se = sd / np.sqrt(len(diff)) if len(diff) > 1 else 0.0
    lo, hi = stats.t.interval(0.95, len(diff) - 1, loc=mean, scale=se)
    k = len(diff)
    n_train = float(g["n_train"].iloc[0])
    n_test = float(g["n_test"].iloc[0])
    if k > 1 and sd > 0:
        # Nadeau-Bengio: var of the mean with k overlapping resamples of one dataset.
        se_nb = float(np.sqrt((1.0 / k + n_test / n_train) * sd ** 2 / k))
        t_nb = mean / se_nb
        p_nb = float(2 * (1 - stats.t.cdf(abs(t_nb), k - 1)))
        lo_nb, hi_nb = stats.t.interval(0.95, k - 1, loc=mean, scale=se_nb)
    else:
        se_nb = t_nb = p_nb = float("nan")
        lo_nb = hi_nb = float("nan")
    return {
        "n_seeds": int(len(diff)),
        "mean_diff": round(mean, 6),
        "sd_diff": round(sd, 6),
        "ci95_low": round(float(lo), 6),
        "ci95_high": round(float(hi), 6),
        "nb_se": round(se_nb, 6),
        "t_nb": round(t_nb, 4),
        "p_nb": round(p_nb, 6),
        "ci95_nb_low": round(float(lo_nb), 6),
        "ci95_nb_high": round(float(hi_nb), 6),
        "lgbm_wins": int((diff > 0).sum()),
        "ties": int((diff == 0).sum()),
    }


def main() -> None:
    runs = pd.read_csv(RUNS)
    rows = []
    for (ds, task), g in runs.groupby(["dataset", "task"], sort=True):
        primary = "f1" if task == "binary" else "macro_f1"
        for metric, role in [(primary, "primary"), ("macro_f1", "macro_f1")]:
            if metric == "macro_f1" and role == "primary" and task == "multiclass":
                pass  # same metric; still emitted once below via role primary
            stats_d = paired(g, metric)
            rows.append({
                "dataset": ds,
                "task": task,
                "metric": metric,
                "role": role,
                **stats_d,
                "by_seed_diff": ";".join(
                    f"{int(s)}:{v:+.4f}" for s, v in
                    (g.pivot(index="seed", columns="model", values=metric)
                     .assign(d=lambda d: d["LightGBM"] - d["RandomForest"])["d"]
                     .sort_index().items())
                ),
            })
    # Drop the duplicate multi-class macro_f1 row (primary == macro_f1 there).
    df = pd.DataFrame(rows)
    df = df[~((df["task"] == "multiclass") & (df["role"] == "macro_f1"))].reset_index(drop=True)

    out_csv = ROOT / "results" / "paired_differences.csv"
    df.to_csv(out_csv, index=False)

    lines = [
        "# Paired seed differences (LightGBM minus Random Forest)",
        "",
        "Eight paired seeds per dataset/task. Diff = LightGBM - Random Forest on the same seed.",
        "",
        "| Dataset | Task | Metric | Mean diff | SD diff | NB interval | p (NB) | LGBM wins |",
        "|---|---|---|---:|---:|---|---:|---:|",
    ]
    def signed(v: float, nd: int = 4) -> str:
        # Avoid "-0.0000": a value that rounds to zero is shown without a sign.
        if abs(v) < 0.5 * 10 ** -nd:
            v = 0.0
        return f"{v:+.{nd}f}"

    for _, r in df.iterrows():
        lines.append(
            f"| {DISPLAY.get(r['dataset'], r['dataset'])} | {r['task']} | {r['metric']} | "
            f"{signed(r['mean_diff'])} | {r['sd_diff']:.4f} | "
            f"[{signed(r['ci95_nb_low'])}, {signed(r['ci95_nb_high'])}] | {r['p_nb']:.4f} | {r['lgbm_wins']}/8 |"
        )
    lines += [
        "",
        "Reading: the interval and p-value use the Nadeau-Bengio correction for eight "
        "overlapping resamples of one shared dataset, so they are not population confidence "
        "intervals; a naive t interval over the same differences is narrower. A sign count "
        "of 8/8 or 0/8 means the ordering held on every seed.",
        "",
    ]
    (ROOT / "results" / "paired_differences.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out_csv} ({len(df)} rows)")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
