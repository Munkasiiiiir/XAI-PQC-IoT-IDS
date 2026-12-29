"""Shared, deterministic harness for the multi-seed XAI+PQC-IDS runs.

A master seed drives both the stratified 80/20 split and every model's
random_state, so each seed captures data-partition + model-init variance.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import LabelEncoder, OrdinalEncoder

ROOT = Path(__file__).resolve().parents[1]

THREADS = 8
TEST_SIZE = 0.20
N_FOLDS = 5
GROUP_MAX_CARD = 32
GROUP_QUANTILE_BINS = 20
SPLIT_MODE = "grouped_coarse_hash_stratified"
N_ALERTS = 200
SEEDS = [42, 123, 2024]

LGBM_COMMON = dict(
    learning_rate=0.05,
    num_leaves=63,
    subsample=0.8,
    colsample_bytree=0.8,
    class_weight="balanced",
    verbosity=-1,
    deterministic=True,
    force_row_wise=True,
)

RUN_COLUMNS = [
    "run_id", "dataset", "seed", "task", "model",
    "accuracy", "precision", "recall", "f1", "macro_f1", "weighted_f1",
    "train_seconds", "infer_ms_per_sample", "model_size_mb",
    "n_train", "n_test", "config_hash", "git_commit", "timestamp",
]


# ---------------------------------------------------------------- utilities
def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def versions() -> dict:
    import sklearn

    return {
        "python": sys.version.split()[0],
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "scikit_learn": sklearn.__version__,
        "lightgbm": lgb.__version__,
    }


def canonical_config(adapter, seed: int) -> dict:
    return {
        "dataset": adapter.NAME,
        "seed": seed,
        "test_size": TEST_SIZE,
        "split_mode": SPLIT_MODE,
        "split_params": {
            "group_max_card": GROUP_MAX_CARD,
            "quantile_bins": GROUP_QUANTILE_BINS,
            "n_folds": N_FOLDS,
        },
        "threads": THREADS,
        "n_alerts": N_ALERTS,
        "lgbm_common": LGBM_COMMON,
        "rf": {"class_weight": "balanced_subsample", "max_depth": None},
        "estimators": {"rf_binary": 200, "rf_multi": 250, "lgbm_binary": 300, "lgbm_multi": 400},
        "targets": [adapter.TARGET_BINARY, adapter.TARGET_MULTI],
        "versions": versions(),
    }


# ---------------------------------------------------------------- data
def feature_group_keys(X: pd.DataFrame) -> pd.Series:
    """Stable per-row key over the leakage-filtered feature values.

    Rows with the same key are the same feature vector and must not straddle
    the split. NaNs are kept distinct from real values but equal to each other.
    """
    norm = X.copy()
    for c in norm.columns:
        if pd.api.types.is_numeric_dtype(norm[c]):
            norm[c] = norm[c].round(10).astype("Float64")
        else:
            norm[c] = norm[c].where(norm[c].notna(), "\x00NA").astype(str)
    return pd.util.hash_pandas_object(norm, index=False).astype("uint64").astype(str)


def coarse_group_keys(
    X: pd.DataFrame,
    max_card: int = GROUP_MAX_CARD,
    n_bins: int = GROUP_QUANTILE_BINS,
) -> pd.Series:
    """Stable per-row key over coarse-quantised feature values (T-024).

    Low-cardinality numeric columns (<= max_card distinct values) keep their
    exact value; higher-cardinality numeric columns are mapped to quantile
    bins (at most n_bins, duplicate edges dropped) over the full column with
    missing values filled at the median. Strings are kept exact with missing
    values distinct from real values. Rows with the same key are one
    indivisible group. The key uses no label information.
    """
    q = pd.DataFrame(index=X.index)
    for c in X.columns:
        s = X[c]
        if pd.api.types.is_numeric_dtype(s):
            nu = int(s.nunique(dropna=True))
            med = float(s.median()) if s.notna().any() else 0.0
            if nu <= max_card:
                q[c] = s.fillna(med).astype(float).round(10)
            else:
                v = s.fillna(med)
                try:
                    b = pd.qcut(v, q=n_bins, labels=False, duplicates="drop")
                except Exception:
                    b = pd.Series(0, index=X.index)
                q[c] = b.fillna(-1).astype(int)
        else:
            q[c] = s.where(s.notna(), "\x00NA").astype(str)
    return pd.util.hash_pandas_object(q, index=False).astype("uint64").astype(str)


def grouped_folds(y_multi, keys, seed: int, n_splits: int = N_FOLDS) -> tuple:
    """Class-stratified whole-group K-fold assignment (T-025).

    Every row of a group (one coarse feature-vector hash) goes to the same
    fold, so no group can straddle the split. Groups are visited largest
    first in a seeded permuted order and placed in the fold that minimises the
    sum over classes of the squared deviation from the equal-share target,
    weighted by inverse squared class total. The test fold is the fold whose
    per-class inclusion fractions are closest to 1/n_splits among folds
    holding 15-25% of rows (tie-break: closeness to 20%). The procedure is
    deterministic and uses no label-performance signal.
    """
    codes, classes = pd.factorize(pd.Series(y_multi), sort=False)
    gcodes, guniq = pd.factorize(pd.Series(keys), sort=False)
    n = len(codes)
    ng = len(guniq)
    nc = len(classes)
    sizes = np.bincount(gcodes, minlength=ng).astype(np.int64)
    per_group_class = np.bincount(
        gcodes * nc + codes, minlength=ng * nc
    ).reshape(ng, nc).astype(np.float64)
    totals = per_group_class.sum(axis=0)
    target = totals / n_splits
    w2 = 1.0 / np.maximum(totals, 1.0) ** 2
    rng = np.random.default_rng(seed)
    perm = rng.permutation(ng)
    order = perm[np.argsort(-sizes[perm], kind="stable")]

    fold_class = np.zeros((n_splits, nc), dtype=np.float64)
    gf = np.full(ng, -1, dtype=np.int64)
    for gi in order:
        g = per_group_class[gi]
        inc = 2.0 * g[None, :] * (fold_class - target[None, :]) + (g * g)[None, :]
        costs = (inc * w2[None, :]).sum(axis=1)
        f = int(np.argmin(costs))
        gf[gi] = f
        fold_class[f] += g

    fold_rows = fold_class.sum(axis=1)
    devs = np.max(np.abs(fold_class / totals[None, :] - 1.0 / n_splits), axis=1)
    candidates = [
        f for f in range(n_splits) if 0.15 <= float(fold_rows[f]) / n <= 0.25
    ] or list(range(n_splits))
    test_fold = min(
        candidates,
        key=lambda f: (
            round(float(devs[f]), 9),
            abs(float(fold_rows[f]) / n - TEST_SIZE),
        ),
    )
    gf_row = gf[gcodes]
    te_idx = np.where(gf_row == test_fold)[0]
    tr_idx = np.where(gf_row != test_fold)[0]
    test_frac = float(fold_rows[test_fold]) / n
    return tr_idx, te_idx, test_fold, test_frac, ng


def clean_frame(adapter) -> tuple[pd.DataFrame, np.ndarray, pd.Series]:
    """Return (X, y_bin, y_multi) after adapter dedupe and numeric coercion.

    This is the exact feature frame the split and the coarse group key see,
    before imputation and ordinal encoding.
    """
    df = adapter.build_frame()
    y_bin = df.pop("_y_bin").astype(int).to_numpy()
    y_multi = df.pop("_y_multi").astype(str).reset_index(drop=True)
    X = df
    for c in X.columns:
        if X[c].dtype == bool:
            X[c] = X[c].astype(int)
        elif X[c].dtype == object:
            conv = pd.to_numeric(X[c], errors="coerce")
            non_null = int(X[c].notna().sum())
            if non_null and int(conv.notna().sum()) >= 0.9 * non_null:
                X[c] = conv
    return X, y_bin, y_multi


def prepare_split(adapter, seed: int) -> dict:
    # The adapter dedupes RAW rows (placeholders intact) before cleaning and
    # before any columns are dropped. Do NOT dedupe again here: dropping IDs
    # and sparse text after cleaning would merge distinct flows and inflate
    # the duplicate count (the original ToN-IoT policy removes 20,569, not
    # 117,367).
    X, y_bin, y_multi = clean_frame(adapter)
    raw_rows = int(getattr(adapter, "LAST_RAW_ROWS", len(X)))
    dedup_rows = int(getattr(adapter, "LAST_DEDUP_ROWS", len(X)))

    # Group-aware split (reviewer blocker 6; T-024/T-025 revision). Features
    # are coarsely quantised before hashing so near-duplicates share a group,
    # and whole groups are placed by class-stratified K-fold assignment.
    keys = coarse_group_keys(X)
    tr_idx, te_idx, test_fold, test_frac, n_groups = grouped_folds(
        y_multi, keys, seed
    )
    Xtr = X.iloc[tr_idx].copy()
    Xte = X.iloc[te_idx].copy()
    ybtr = y_bin[tr_idx]
    ybte = y_bin[te_idx]
    ymtr = y_multi.iloc[tr_idx].reset_index(drop=True)
    ymte = y_multi.iloc[te_idx].reset_index(drop=True)
    train_keys = set(keys.iloc[tr_idx].to_numpy())
    test_keys = keys.iloc[te_idx].to_numpy()
    twin_rows = int(sum(k in train_keys for k in test_keys))
    twin_fraction = twin_rows / len(test_keys) if len(test_keys) else 0.0

    num_cols = [c for c in Xtr.columns if pd.api.types.is_numeric_dtype(Xtr[c])]
    cat_cols = [c for c in Xtr.columns if c not in num_cols]

    if num_cols:
        med = Xtr[num_cols].median().fillna(0)
        Xtr[num_cols] = Xtr[num_cols].fillna(med)
        Xte[num_cols] = Xte[num_cols].fillna(med)

    encoder = None
    if cat_cols:
        for c in cat_cols:
            Xtr[c] = Xtr[c].where(Xtr[c].notna(), "missing").astype(str)
            Xte[c] = Xte[c].where(Xte[c].notna(), "missing").astype(str)
        encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
        Xtr[cat_cols] = encoder.fit_transform(Xtr[cat_cols])
        Xte[cat_cols] = encoder.transform(Xte[cat_cols])

    le = LabelEncoder().fit(ymtr)

    return {
        "X_train": Xtr.astype(np.float64),
        "X_test": Xte.astype(np.float64),
        "y_bin_train": ybtr,
        "y_bin_test": ybte,
        "y_multi_train": le.transform(ymtr),
        "y_multi_test": le.transform(ymte),
        "class_names": le.classes_.tolist(),
        "feature_names": Xtr.columns.tolist(),
        "cat_cols": cat_cols,
        "num_cols": num_cols,
        "n_train": int(len(Xtr)),
        "n_test": int(len(Xte)),
        "split_mode": SPLIT_MODE,
        "split_params": {
            "group_max_card": GROUP_MAX_CARD,
            "quantile_bins": GROUP_QUANTILE_BINS,
            "n_folds": N_FOLDS,
        },
        "n_groups": n_groups,
        "test_fold": test_fold,
        "realized_test_fraction": round(test_frac, 6),
        "test_train_twin_rows": twin_rows,
        "test_train_twin_fraction": round(twin_fraction, 8),
        "raw_rows": raw_rows,
        "dedup_rows": dedup_rows,
        "encoder": encoder,
        "label_encoder": le,
    }


def occlusion_replacement(data: dict) -> np.ndarray:
    """Per-feature central value used by the occlusion experiments.

    Numeric features use the training median. Ordinal-encoded categorical
    features use the training mode, which is always an observed category code;
    the median of ordinal codes is not guaranteed to be a valid category.
    """
    names = data["feature_names"]
    Xtr = data["X_train"]
    num = set(data["num_cols"])
    out = []
    for c in names:
        col = Xtr[c]
        if c in num:
            out.append(float(col.median()))
        else:
            mode = col.mode()
            out.append(float(mode.iloc[0]) if len(mode) else float(col.median()))
    return np.asarray(out, dtype=float)


def ensure_occlusion_revision_plan() -> Path:
    """Record the occlusion revision (categorical mode + random-5 control)."""
    path = ROOT / "writing" / "xai_occlusion_revision_plan.json"
    if path.exists():
        return path
    plan = {
        "created_utc": "2026-12-10T00:00:00Z",
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "supersedes": [
            "writing/xai_faithfulness_plan.json",
            "writing/xai_local_faithfulness_plan.json",
        ],
        "reason": "The local-versus-global occlusion contrast is confounded because each alert's top-5 is chosen on that alert, and median replacement of ordinal-encoded categoricals is not a valid category counterfactual under tree_path_dependent SHAP.",
        "changes": [
            "occlusion replacement is numeric median and categorical training mode",
            "a per-alert random-5 occlusion control is added to the local comparison",
            "data-randomisation results are reported next to model randomisation",
        ],
        "tests": [
            "per_alert_top5_occlusion",
            "per_alert_random5_occlusion",
            "global_top5_occlusion",
            "ordered_deletion_local_vs_random",
        ],
        "replacement": "numeric training median; categorical training mode",
        "k_occlusion": 5,
        "alerts_per_model": N_ALERTS,
        "interpretation": "Descriptive. The fair control for local relevance is the random-5 occlusion, not the fixed global top-5. Report local, random-5 and global as measured.",
        "selective_reporting": "none",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def leakage_sentinel(data: dict, top_n: int = 10) -> list[dict]:
    """Flag any feature whose single-feature AUC vs binary label is ~1.

    Runs over every feature, not only numeric ones: categoricals arrive here
    already ordinal-encoded, so a categorical leak is caught too. A duplicate
    probe is prepended when test rows still share a feature vector with train.
    """
    y = np.asarray(data["y_bin_train"])
    X = data["X_train"]
    flags = []
    for c in X.columns:
        col = pd.to_numeric(X[c], errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(col)
        if m.sum() < 10 or np.nanstd(col[m]) == 0:
            continue
        try:
            auc = float(roc_auc_score(y[m], col[m]))
        except Exception:
            continue
        sep = max(auc, 1.0 - auc)
        if sep > 0.995:
            flags.append({"feature": str(c), "auc_vs_binary": round(auc, 4),
                          "separation": round(sep, 4)})
    flags.sort(key=lambda d: d["separation"], reverse=True)
    twin = float(data.get("test_train_twin_fraction", 0.0))
    if twin > 0.005:
        flags.insert(0, {"feature": "[test/train duplicate probe]",
                         "auc_vs_binary": round(twin, 4), "separation": round(twin, 4)})
    return flags[:top_n]


# ---------------------------------------------------------------- models
def build_model(kind: str, task: str, seed: int):
    if kind == "rf":
        n = 200 if task == "binary" else 250
        return RandomForestClassifier(
            n_estimators=n, max_depth=None, class_weight="balanced_subsample",
            random_state=seed, n_jobs=THREADS,
        )
    n = 300 if task == "binary" else 400
    return lgb.LGBMClassifier(
        n_estimators=n, random_state=seed, n_jobs=THREADS, **LGBM_COMMON
    )


def timed_predict(model, X, repeats: int = 5):
    _ = model.predict(X[: min(1000, len(X))])
    times = []
    pred = None
    for _ in range(repeats):
        t0 = time.perf_counter()
        pred = model.predict(X)
        times.append(time.perf_counter() - t0)
    return pred, float(np.mean(times)), float(np.std(times))


def evaluate(y_true, y_pred, binary: bool) -> dict:
    avg = "binary" if binary else "macro"
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, average=avg, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, average=avg, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, average=avg, zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }


def train_one(kind: str, task: str, data: dict, seed: int, model_dir: Path):
    model = build_model(kind, task, seed)
    if task == "binary":
        Xtr, Xte = data["X_train"], data["X_test"]
        ytr, yte = data["y_bin_train"], data["y_bin_test"]
        class_names = ["normal", "attack"]
    else:
        Xtr, Xte = data["X_train"], data["X_test"]
        ytr, yte = data["y_multi_train"], data["y_multi_test"]
        class_names = data["class_names"]

    t0 = time.perf_counter()
    model.fit(Xtr, ytr)
    train_sec = time.perf_counter() - t0

    y_pred, infer_mean, infer_std = timed_predict(model, Xte)
    metrics = evaluate(yte, y_pred, binary=(task == "binary"))
    per_class = classification_report(
        yte, y_pred, target_names=class_names, digits=4, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(yte, y_pred).tolist()

    model_name = "RandomForest" if kind == "rf" else "LightGBM"
    path = model_dir / f"{task}_{kind}.joblib"
    joblib.dump(model, path)
    size_mb = path.stat().st_size / (1024 * 1024)
    if kind == "rf":
        # The size is recorded in the ledger, but the file itself is derived
        # data and can reach over 1 GB per seed. Keep LightGBM binaries only.
        path.unlink()

    row = {
        "run_id": f"{data['dataset']}_s{seed}_{task}_{model_name}",
        "dataset": data["dataset"],
        "seed": seed,
        "task": task,
        "model": model_name,
        "accuracy": round(metrics["accuracy"], 4),
        "precision": round(metrics["precision"], 4),
        "recall": round(metrics["recall"], 4),
        "f1": round(metrics["f1"], 4),
        "macro_f1": round(metrics["macro_f1"], 4),
        "weighted_f1": round(metrics["weighted_f1"], 4),
        "train_seconds": round(train_sec, 3),
        "infer_ms_per_sample": round(infer_mean / len(Xte) * 1000, 4),
        "model_size_mb": round(size_mb, 3),
        "n_train": data["n_train"],
        "n_test": data["n_test"],
        "config_hash": data["config_hash"],
        "git_commit": data["git_commit"],
        "timestamp": data["timestamp"],
    }
    detail = {
        "metrics": metrics,
        "per_class": per_class,
        "confusion_matrix": cm,
        "train_seconds": train_sec,
        "infer_seconds_mean": infer_mean,
        "infer_seconds_std": infer_std,
        "model_size_mb": size_mb,
    }
    return model, row, detail


# ---------------------------------------------------------------- XAI
def _global_importance(shap_values, feature_names, class_names=None):
    if isinstance(shap_values, list):
        mats = [np.abs(sv).mean(axis=0) for sv in shap_values]
        mean_abs = np.mean(np.vstack(mats), axis=0)
        per_class = {
            (class_names[i] if class_names else str(i)): mats[i].tolist()
            for i in range(len(mats))
        }
    else:
        arr = np.array(shap_values)
        if arr.ndim == 2:
            mean_abs = np.abs(arr).mean(axis=0)
            per_class = None
        elif arr.ndim == 3:
            if arr.shape[1] == len(feature_names):
                mean_abs = np.abs(arr).mean(axis=(0, 2))
                per_class = {
                    (class_names[i] if class_names else str(i)): np.abs(arr[:, :, i]).mean(axis=0).tolist()
                    for i in range(arr.shape[2])
                }
            else:
                mean_abs = np.abs(arr).mean(axis=(0, 1))
                per_class = {
                    (class_names[i] if class_names else str(i)): np.abs(arr[i]).mean(axis=0).tolist()
                    for i in range(arr.shape[0])
                }
        else:
            raise ValueError(f"Unexpected SHAP shape: {arr.shape}")

    order = np.argsort(mean_abs)[::-1]
    table = pd.DataFrame({
        "feature": [feature_names[i] for i in order],
        "mean_abs_shap": mean_abs[order],
    })
    return table, per_class


def shap_explain(model, data: dict, seed: int, task: str, out_dir: Path):
    import shap

    X_test = data["X_test"]
    feature_names = data["feature_names"]
    class_names = data["class_names"]

    if task == "binary":
        y_pred = model.predict(X_test)
        alert_idx = np.where(y_pred == 1)[0]
    else:
        y_pred = model.predict(X_test)
        normal_id = list(class_names).index("normal")
        alert_idx = np.where(y_pred != normal_id)[0]

    if len(alert_idx) == 0:
        return {"task": task, "error": "no alerts predicted"}

    rng = np.random.default_rng(seed)
    n = min(N_ALERTS, len(alert_idx))
    chosen = rng.choice(alert_idx, size=n, replace=False)
    X_alerts = X_test.iloc[chosen]

    explainer = shap.TreeExplainer(model, feature_perturbation="tree_path_dependent")
    _ = explainer.shap_values(X_alerts.iloc[: min(10, len(X_alerts))])
    times = []
    sv = None
    for _ in range(3):
        t0 = time.perf_counter()
        sv = explainer.shap_values(X_alerts)
        times.append(time.perf_counter() - t0)

    mean_t = float(np.mean(times))
    std_t = float(np.std(times))
    table, per_class = _global_importance(sv, feature_names, None if task == "binary" else class_names)
    table_path = out_dir / f"xai_global_importance_{task}.csv"
    table.to_csv(table_path, index=False)

    per_class_top5 = None
    if per_class is not None:
        per_class_top5 = {}
        for cls, vals in per_class.items():
            order = np.argsort(vals)[::-1][:5]
            per_class_top5[cls] = [
                {"feature": feature_names[i], "mean_abs_shap": float(vals[i])} for i in order
            ]

    return {
        "task": task,
        "n_alerts_available": int(len(alert_idx)),
        "n_alerts_explained": int(n),
        "shap_seconds_mean": mean_t,
        "shap_seconds_std": std_t,
        "ms_per_alert": mean_t / n * 1000.0,
        "feature_perturbation": "tree_path_dependent",
        "top_features": table.head(10).to_dict(orient="records"),
        "top_features_file": str(table_path),
        "per_class_top5": per_class_top5,
    }


# ---------------------------------------------------------------- ledgers
def append_run_rows(rows: list[dict]) -> Path:
    path = ROOT / "results" / "runs.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame(rows, columns=RUN_COLUMNS)
    if path.exists():
        old = pd.read_csv(path)
        if not old.empty:
            old = old[~old["run_id"].isin(new["run_id"])]
            out = pd.concat([old, new], ignore_index=True)
        else:
            out = new
    else:
        out = new
    out.to_csv(path, index=False)
    return path


def ensure_preanalysis() -> Path:
    path = ROOT / "writing" / "preanalysis.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "seeds": SEEDS,
        "seed_semantics": "Each master seed drives BOTH the stratified 80/20 split and every model random_state.",
        "test_size": TEST_SIZE,
        "primary_metric": {"multiclass": "macro_f1", "binary": "f1 (positive class = attack)"},
        "hypotheses": [
            "H1: LightGBM matches or exceeds RandomForest macro-F1 on every dataset.",
            "H2: LightGBM's multi-class model size is much smaller than RandomForest at comparable macro-F1.",
            "H3: Alert-level TreeSHAP cost is driven by class count, not dataset size.",
            "H4: ML-DSA signing dominates the per-alert crypto budget versus ML-KEM and IDS inference.",
        ],
        "falsifiers": [
            "H1 falsified if LightGBM macro-F1 is lower than RF by more than 1 sd on 2+ datasets.",
            "H2 falsified if LightGBM multi-class model is not smaller at equal macro-F1.",
            "H3 falsified if ms/alert does not scale with class count.",
            "H4 falsified if ML-KEM or IDS inference exceeds ML-DSA signing cost.",
        ],
        "comparison_family": "model (RandomForest vs LightGBM) within each dataset and task",
        "multiple_comparison_correction": "none at n=3 seeds; report mean +/- sd and range only, no p-values",
        "frozen_hyperparameters": True,
        "threads": THREADS,
        "n_alerts": N_ALERTS,
        "lgbm_common": LGBM_COMMON,
        "estimators": {"rf_binary": 200, "rf_multi": 250, "lgbm_binary": 300, "lgbm_multi": 400},
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = sha256_text(text)
    path.write_text(json.dumps(plan, indent=2, sort_keys=True))
    return path


def update_registry(adapter, meta: dict) -> Path:
    path = ROOT / "datasets" / "registry.json"
    if path.exists():
        registry = json.loads(path.read_text())
    else:
        registry = {}
    files = []
    for p in adapter.RAW_FILES:
        if p.exists():
            files.append({
                "path": str(p.relative_to(ROOT)),
                "bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            })
    registry[adapter.NAME] = {
        "display": adapter.DISPLAY,
        "source_url": adapter.SOURCE_URL,
        "license": adapter.LICENSE,
        "targets": {"binary": adapter.TARGET_BINARY, "multi": adapter.TARGET_MULTI},
        "files": files,
        "rows_raw": meta.get("raw_rows"),
        "rows_after_dedup": meta.get("rows_after_dedup"),
        "n_features": meta.get("n_features"),
        "class_names": meta.get("class_names"),
        "dropped_columns": meta.get("dropped_columns"),
        "updated_utc": utc_now(),
    }
    path.write_text(json.dumps(registry, indent=2, sort_keys=True))
    return path
