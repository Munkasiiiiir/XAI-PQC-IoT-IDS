#!/usr/bin/env python3
"""Research-strengthening analyses from existing models and ledgers.

No retraining. Three post-hoc analyses, recorded in
writing/research_strengthening_plan.json:
  R2 binary operational analysis: ROC AUC, PR AUC, ECE, TPR at fixed FPR,
     for saved binary LightGBM models on their test splits.
  R3 confusion analysis: seed-averaged row-normalised confusion matrices
     from results/*/seed_*/seed_metrics.json; top confusions for weak classes.
  R4 alert-path budget: inference + TreeSHAP + ML-DSA sign totals per dataset.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
WEAK = {
    "ton_iot": ["mitm", "xss", "ransomware"],
    "unsw_nb15": ["backdoor", "analysis", "dos", "worms"],
    "edge_iiot": ["fingerprinting", "uploading", "ddos_http", "sql_injection"],
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "research_strengthening_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "reason": "User-directed research strengthening after the first manuscript build. No retraining; saved models and ledgers only.",
        "analyses": [
            "R2 binary operational: AUC, PR AUC, ECE, TPR at FPR 0.1% and 1%",
            "R3 confusion: seed-averaged row-normalised matrices, top confusions for weak classes",
            "R4 alert-path budget: inference + TreeSHAP + ML-DSA-44 sign per dataset/task",
        ],
        "selective_reporting": "none; all datasets and seeds reported",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def ece(y_true: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (p >= lo) & (p < hi) if hi < 1 else (p >= lo) & (p <= hi)
        if mask.sum() == 0:
            continue
        total += abs(p[mask].mean() - y_true[mask].mean()) * mask.sum() / len(y_true)
    return float(total)


def tpr_at_fpr(y_true, p, target_fpr: float) -> float:
    fpr, tpr, _ = roc_curve(y_true, p)
    ok = fpr <= target_fpr
    return float(tpr[ok].max()) if ok.any() else 0.0


def summarize(values: list[float]) -> dict:
    arr = np.array(values, dtype=float)
    return {
        "mean": round(float(arr.mean()), 6),
        "sd": round(float(arr.std(ddof=1)) if len(arr) > 1 else 0.0, 6),
        "min": round(float(arr.min()), 6),
        "max": round(float(arr.max()), 6),
    }


def main() -> None:
    ensure_plan()
    root = H.ROOT
    findings_json = json.loads((root / "results" / "findings_all.json").read_text(encoding="utf-8"))
    pqc = pd.read_csv(root / "results" / "pqc_benchmarks.csv").set_index("algorithm")
    sign_ms = float(pqc.loc["ml_dsa_44", "encaps_or_sign_ms"])
    verify_ms = float(pqc.loc["ml_dsa_44", "decaps_or_verify_ms"])

    out: dict = {"binary_operational": {}, "confusions": {}, "alert_path_budget": {}}

    # R2: binary operational analysis on saved LightGBM models.
    for ds, disp in DISPLAY.items():
        adapter = get_adapter(ds)
        rows = []
        for seed in SEEDS:
            data = H.prepare_split(adapter, seed)
            model = joblib.load(root / "artifacts" / "models" / ds / f"seed_{seed}" / "binary_lgbm.joblib")
            p = model.predict_proba(data["X_test"])[:, 1]
            y = np.asarray(data["y_bin_test"]).astype(int)
            rows.append({
                "seed": seed,
                "roc_auc": float(roc_auc_score(y, p)),
                "pr_auc": float(average_precision_score(y, p)),
                "ece": ece(y, p),
                "tpr_at_fpr_0.1pct": tpr_at_fpr(y, p, 0.001),
                "tpr_at_fpr_1pct": tpr_at_fpr(y, p, 0.01),
            })
            print(f"R2 {disp} seed {seed} done", flush=True)
        out["binary_operational"][ds] = {
            metric: summarize([r[metric] for r in rows])
            for metric in ["roc_auc", "pr_auc", "ece", "tpr_at_fpr_0.1pct", "tpr_at_fpr_1pct"]
        }

    # R3: confusion analysis from seed-averaged row-normalised matrices.
    for ds, disp in DISPLAY.items():
        mats = []
        class_names = None
        for seed in SEEDS:
            p = root / "results" / ds / f"seed_{seed}" / "seed_metrics.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            cm = np.array(d["models"]["multiclass"]["LightGBM"]["confusion_matrix"], dtype=float)
            class_names = d["class_names"]
            row_sums = cm.sum(axis=1, keepdims=True)
            mats.append(np.divide(cm, row_sums, out=np.zeros_like(cm), where=row_sums > 0))
        avg = np.mean(mats, axis=0)
        entry = {}
        for cls in WEAK[ds]:
            if cls not in class_names:
                continue
            i = class_names.index(cls)
            order = np.argsort(avg[i])[::-1]
            entry[cls] = {
                "recall": round(float(avg[i, i]), 6),
                "top_confusions": [
                    {"predicted": class_names[j], "rate": round(float(avg[i, j]), 6)}
                    for j in order if j != i
                ][:3],
            }
        out["confusions"][ds] = entry

    # R4: alert-path budget (detect -> explain -> sign), 8-seed means.
    for ds, disp in DISPLAY.items():
        out["alert_path_budget"][ds] = {}
        for task in ["binary", "multiclass"]:
            e = findings_json[ds]["by_task_model"][f"{task}/LightGBM"]
            infer = e["infer_ms_per_sample"]["mean"]
            shap = e["ms_per_alert"]["mean"]
            total = infer + shap + sign_ms
            out["alert_path_budget"][ds][task] = {
                "inference_ms": round(infer, 6),
                "shap_ms": round(shap, 6),
                "sign_ms": round(sign_ms, 6),
                "verify_ms": round(verify_ms, 6),
                "total_detect_explain_sign_ms": round(total, 6),
                "shap_share_percent": round(100 * shap / total, 2),
                "sign_share_percent": round(100 * sign_ms / total, 2),
            }

    (root / "results" / "research_strengthening_findings.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")

    lines = [
        "# Research strengthening summary",
        "",
        "Post-hoc analyses on saved models and ledgers (no retraining).",
        "",
        "## R2 Binary operational analysis (LightGBM, 8-seed mean ± SD)",
        "",
        "| Dataset | ROC AUC | PR AUC | ECE | TPR@FPR0.1% | TPR@FPR1% |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for ds, disp in DISPLAY.items():
        b = out["binary_operational"][ds]
        lines.append(
            f"| {disp} | {b['roc_auc']['mean']:.4f} ± {b['roc_auc']['sd']:.4f} | "
            f"{b['pr_auc']['mean']:.4f} ± {b['pr_auc']['sd']:.4f} | "
            f"{b['ece']['mean']:.4f} ± {b['ece']['sd']:.4f} | "
            f"{b['tpr_at_fpr_0.1pct']['mean']:.3f} ± {b['tpr_at_fpr_0.1pct']['sd']:.3f} | "
            f"{b['tpr_at_fpr_1pct']['mean']:.3f} ± {b['tpr_at_fpr_1pct']['sd']:.3f} |"
        )
    lines += ["", "## R3 Top confusions for weak classes (row-normalised, seed-averaged)", ""]
    for ds, disp in DISPLAY.items():
        lines.append(f"### {disp}")
        for cls, info in out["confusions"][ds].items():
            conf = ", ".join(f"{c['predicted']} {c['rate']:.3f}" for c in info["top_confusions"])
            lines.append(f"- {cls}: recall {info['recall']:.3f}; predicted as: {conf}")
        lines.append("")
    lines += [
        "## R4 Alert-path budget, detect -> explain -> sign (ms, 8-seed means)",
        "",
        "| Dataset | Task | Inference | TreeSHAP | ML-DSA sign | Total | SHAP share |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for ds, disp in DISPLAY.items():
        for task in ["binary", "multiclass"]:
            b = out["alert_path_budget"][ds][task]
            lines.append(
                f"| {disp} | {task} | {b['inference_ms']:.3f} | {b['shap_ms']:.2f} | "
                f"{b['sign_ms']:.2f} | {b['total_detect_explain_sign_ms']:.2f} | "
                f"{b['shap_share_percent']:.1f}% |"
            )
    lines.append("")
    (root / "results" / "research_strengthening_summary.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
