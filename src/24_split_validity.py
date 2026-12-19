#!/usr/bin/env python3
"""Split-validity diagnosis for reviewer blocker 6.

The adapters dedupe RAW rows (identifier columns still present). After the
leakage columns are dropped, rows that differed only in IP/port can collapse to
the same feature vector and, under a random split, land on both sides of the
train/test boundary. This script measures that directly:

  * post-drop duplicate groups and their label consistency;
  * for every seed, the fraction of test rows whose feature vector also occurs
    in training (the straddle rate);
  * what a post-drop dedupe would do to size and to the straddle rate;
  * an expanded leakage sentinel over numeric AND categorical features.

It changes no existing result. Outputs:
  results/split_validity.json
  results/split_validity.md
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as H  # noqa: E402
from adapters import edge_iiot, ton_iot, unsw_nb15  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
ADAPTERS = [ton_iot, unsw_nb15, edge_iiot]


def coerce_like_harness(X: pd.DataFrame) -> pd.DataFrame:
    X = X.copy()
    for c in X.columns:
        if X[c].dtype == bool:
            X[c] = X[c].astype(int)
        elif X[c].dtype == object:
            conv = pd.to_numeric(X[c], errors="coerce")
            non_null = int(X[c].notna().sum())
            if non_null and int(conv.notna().sum()) >= 0.9 * non_null:
                X[c] = conv
    return X


def row_keys(X: pd.DataFrame) -> pd.Series:
    """Stable per-row key over the cleaned feature values, NaNs preserved."""
    norm = X.copy()
    for c in norm.columns:
        if pd.api.types.is_numeric_dtype(norm[c]):
            norm[c] = norm[c].round(10).astype("Float64")
        else:
            norm[c] = norm[c].where(norm[c].notna(), "\x00NA").astype(str)
    hashed = pd.util.hash_pandas_object(norm, index=False).astype("uint64")
    return hashed.astype(str)


def single_feature_auc(X_train: pd.DataFrame, y_train: np.ndarray) -> list[dict]:
    rows = []
    for c in X_train.columns:
        col = X_train[c]
        if not pd.api.types.is_numeric_dtype(col):
            col = col.astype("category").cat.codes
        v = pd.to_numeric(col, errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(v)
        if m.sum() < 10 or np.nanstd(v[m]) == 0:
            continue
        try:
            auc = float(roc_auc_score(y_train[m], v[m]))
        except Exception:
            continue
        auc = max(auc, 1.0 - auc)  # magnitude of separation, either direction
        rows.append({"feature": c, "auc": round(auc, 5)})
    rows.sort(key=lambda r: r["auc"], reverse=True)
    return rows


def analyse(adapter) -> dict:
    df = adapter.build_frame()
    y_bin = df.pop("_y_bin").astype(int).to_numpy()
    y_multi = df.pop("_y_multi").astype(str).reset_index(drop=True)
    X = coerce_like_harness(df)

    keys = row_keys(X)
    key_series = pd.Series(keys.to_numpy(), name="k")
    group_sizes = key_series.value_counts()
    n = len(X)
    n_rows_in_dup = int((key_series.map(group_sizes) > 1).sum())
    n_groups = int(len(group_sizes))
    n_dup_groups = int((group_sizes > 1).sum())
    largest = int(group_sizes.max()) if len(group_sizes) else 0

    frame = pd.DataFrame({"k": key_series.to_numpy(), "yb": y_bin,
                          "ym": y_multi.to_numpy()})
    g = frame.groupby("k", sort=False)
    conflict_multi = int((g["ym"].nunique() > 1).sum())
    conflict_bin = int((g["yb"].nunique() > 1).sum())

    # Straddle rate under the current split (raw dedupe, before split).
    straddle = []
    for seed in SEEDS:
        idx = np.arange(n)
        tr, te = train_test_split(idx, test_size=H.TEST_SIZE, random_state=seed,
                                  stratify=y_multi)
        train_keys = set(key_series.to_numpy()[tr])
        test_keys = key_series.to_numpy()[te]
        frac = float(np.mean([k in train_keys for k in test_keys])) if len(te) else 0.0
        straddle.append({"seed": seed, "test_rows": int(len(te)),
                         "straddle_rows": int(round(frac * len(te))),
                         "straddle_fraction": round(frac, 6)})

    # Expanded sentinel on the seed-42 training split (numeric + categorical).
    idx = np.arange(n)
    tr, _ = train_test_split(idx, test_size=H.TEST_SIZE, random_state=42,
                             stratify=y_multi)
    Xtr = X.iloc[tr].copy()
    num_cols = [c for c in Xtr.columns if pd.api.types.is_numeric_dtype(Xtr[c])]

    # What a post-drop dedupe would change (one row per feature vector).
    dedup_mask = ~pd.Series(keys.to_numpy()).duplicated().to_numpy()
    n_after_dedup = int(dedup_mask.sum())

    return {
        "dataset": adapter.NAME,
        "display": adapter.DISPLAY,
        "rows_after_adapter_dedupe": n,
        "raw_rows": int(getattr(adapter, "LAST_RAW_ROWS", n)),
        "post_drop_duplicate_groups": n_dup_groups,
        "post_drop_rows_in_duplicate_groups": n_rows_in_dup,
        "post_drop_duplicate_row_fraction": round(n_rows_in_dup / n, 6),
        "largest_duplicate_group": largest,
        "duplicate_groups_with_conflicting_binary_label": conflict_bin,
        "duplicate_groups_with_conflicting_multiclass_label": conflict_multi,
        "rows_if_dedupe_after_drop": n_after_dedup,
        "rows_removed_by_post_drop_dedupe": int(n - n_after_dedup),
        "straddle": straddle,
        "mean_straddle_fraction": round(float(np.mean([s["straddle_fraction"] for s in straddle])), 6),
        "leakage_sentinel_train_seed42": single_feature_auc(Xtr, y_bin[tr])[:8],
    }


def main() -> None:
    out = [analyse(a) for a in ADAPTERS]
    (ROOT / "results" / "split_validity.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")

    lines = ["# Split-validity diagnosis", "",
             "Feature vectors hashed after leakage-column drops and harness coercion, "
             "before imputation/encoding. Straddle = a test row whose feature vector also "
             "appears in training under the listed seed.", ""]
    for r in out:
        lines += [
            f"## {r['display']}",
            "",
            f"- rows after adapter dedupe: {r['rows_after_adapter_dedupe']:,}",
            f"- post-drop duplicate groups: {r['post_drop_duplicate_groups']:,} "
            f"({r['post_drop_duplicate_row_fraction']*100:.2f}% of rows in a group; "
            f"largest group {r['largest_duplicate_group']:,})",
            f"- duplicate groups with conflicting binary label: "
            f"{r['duplicate_groups_with_conflicting_binary_label']:,}",
            f"- duplicate groups with conflicting multi-class label: "
            f"{r['duplicate_groups_with_conflicting_multiclass_label']:,}",
            f"- rows if dedupe moved after the drops: {r['rows_if_dedupe_after_drop']:,} "
            f"(removes {r['rows_removed_by_post_drop_dedupe']:,})",
            f"- mean test-row straddle fraction over 8 seeds: "
            f"{r['mean_straddle_fraction']*100:.3f}%",
            "",
            "| seed | test rows | straddle rows | straddle % |",
            "|---:|---:|---:|---:|",
        ]
        for s in r["straddle"]:
            lines.append(f"| {s['seed']} | {s['test_rows']:,} | {s['straddle_rows']:,} | "
                         f"{s['straddle_fraction']*100:.3f} |")
        lines += ["", "Top single-feature separations (seed-42 train, |AUC|):", ""]
        for f in r["leakage_sentinel_train_seed42"]:
            lines.append(f"- {f['feature']}: {f['auc']}")
        lines.append("")
    (ROOT / "results" / "split_validity.md").write_text("\n".join(lines), encoding="utf-8")
    print((ROOT / "results" / "split_validity.md"))


if __name__ == "__main__":
    main()
