"""One-session alert-loop timing: predict -> TreeSHAP -> envelope -> sign -> encrypt -> decrypt -> verify.

Fixes T-002/T-009: the manuscript previously summed inference and TreeSHAP
(Table 5) with crypto (Table 8) measured in different sessions. Here every
step of one alert path is timed in one process, in order, for the same alerts,
single-sample and batched.

Writes results/alert_loop_timing.json.
"""
import hashlib
import importlib.util
import json
import os
import struct
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import shap
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
from adapters import get_adapter  # noqa: E402

ROOT = H.ROOT
OUT = ROOT / "results" / "alert_loop_timing.json"
DATASETS = ["ton_iot", "unsw_nb15", "edge_iiot"]
SEED = 42
N_ALERTS = 100
AAD = b"ids-alert/1"

_spec = importlib.util.spec_from_file_location("alert_protocol", Path(__file__).resolve().parent / "17_alert_protocol.py")
proto = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(proto)


def stats(values):
    a = np.asarray(values, dtype=float)
    return {
        "mean": round(float(a.mean()), 4),
        "sd": round(float(a.std(ddof=1)) if len(a) > 1 else 0.0, 4),
        "median": round(float(np.median(a)), 4),
        "p95": round(float(np.percentile(a, 95)), 4),
    }


def slice_values(explainer, row, pred, n_classes, binary):
    sv = explainer.shap_values(row)
    if isinstance(sv, list):
        return np.asarray(sv[pred]).reshape(-1)
    sv = np.asarray(sv)
    if sv.ndim == 3:  # (rows, features, classes)
        return sv[0, :, pred] if not binary else sv[0, :, 0]
    return sv.reshape(-1)


def run_one(dataset, task, adapter):
    data = H.prepare_split(adapter, SEED)
    models = sorted((ROOT / "artifacts" / "models" / adapter.NAME / f"seed_{SEED}").glob(f"{task}_lgbm*.joblib"))
    if not models:
        return {"error": f"no model for {dataset} {task}"}
    model_path = models[0]
    model = joblib.load(model_path)
    model_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()

    X_test = data["X_test"]
    feature_names = list(X_test.columns)
    explainer = shap.TreeExplainer(model)
    binary = task == "binary"
    rng = np.random.default_rng(7)
    idx = rng.choice(len(X_test), size=min(N_ALERTS, len(X_test)), replace=False)
    Xa = X_test.iloc[idx]

    try:
        raw = model.predict_proba(Xa.iloc[:5])
        n_classes = 1 if np.asarray(raw).ndim == 1 or np.asarray(raw).shape[1] == 2 else np.asarray(raw).shape[1]
    except Exception:
        n_classes = 2
    class_names = data.get("class_names") or [str(c) for c in range(max(n_classes, 2))]

    state = proto.make_pqc_state()
    aes = AESGCM(state["key"])
    session_ms = state["session_ms"]

    stages = {k: [] for k in ("predict", "shap", "envelope", "sign", "encrypt", "decrypt", "verify")}
    rows = []
    for i in range(len(Xa)):
        row = Xa.iloc[[i]]
        t0 = time.perf_counter_ns()
        proba = np.asarray(model.predict_proba(row))[0]
        pred = int(np.argmax(proba))
        t1 = time.perf_counter_ns()
        vals = slice_values(explainer, row, pred, n_classes, binary)
        t2 = time.perf_counter_ns()
        top = sorted(zip(feature_names, vals), key=lambda fv: -abs(float(fv[1])))[:5]
        digest = hashlib.sha256(row.to_numpy().tobytes()).hexdigest()
        env = proto.build_envelope(dataset, SEED, task, model_sha, int(idx[i]), pred,
                                   str(class_names[pred]) if pred < len(class_names) else str(pred),
                                   float(proba[pred]), digest, top)
        payload = proto.canonical_bytes(env)
        t3 = time.perf_counter_ns()
        sig = state["sign"](payload)
        t4 = time.perf_counter_ns()
        msg = struct.pack(">I", len(payload)) + payload + sig
        nonce = os.urandom(12)
        wire = nonce + aes.encrypt(nonce, msg, AAD)
        t5 = time.perf_counter_ns()
        plain = aes.decrypt(wire[:12], wire[12:], AAD)
        t6 = time.perf_counter_ns()
        (plen,) = struct.unpack(">I", plain[:4])
        state["verify"](plain[4:4 + plen], plain[4 + plen:])
        t7 = time.perf_counter_ns()
        deltas = [t1 - t0, t2 - t1, t3 - t2, t4 - t3, t5 - t4, t6 - t5, t7 - t6]
        for k, d in zip(stages, deltas):
            stages[k].append(d / 1e6)
        rows.append(sum(deltas) / 1e6)

    out = {"n_alerts": len(Xa), "n_classes": n_classes, "session_ms": round(session_ms, 4)}
    for k, v in stages.items():
        out[k] = stats(v)
    out["total_single_ms"] = stats(rows)

    # Batched alternative: vectorised predict and one SHAP call over the sample,
    # then the same per-alert envelope and crypto.
    t0 = time.perf_counter_ns()
    proba_all = np.asarray(model.predict_proba(Xa))
    t1 = time.perf_counter_ns()
    sv_all = explainer.shap_values(Xa)
    t2 = time.perf_counter_ns()
    batch_predict = (t1 - t0) / 1e6 / len(Xa)
    batch_shap = (t2 - t1) / 1e6 / len(Xa)
    out["batched_predict_ms_per_alert"] = round(batch_predict, 4)
    out["batched_shap_ms_per_alert"] = round(batch_shap, 4)
    out["batched_total_ms_per_alert"] = round(
        batch_predict + batch_shap + out["envelope"]["mean"] + out["sign"]["mean"]
        + out["encrypt"]["mean"] + out["decrypt"]["mean"] + out["verify"]["mean"], 4)
    return out


def main() -> int:
    result = {"plan": {"seed": SEED, "n_alerts": N_ALERTS,
                       "backend": "portable_pqc",
                       "alerts": "random sample of test rows, rng 7",
                       "session": "KEM session established once, excluded from per-alert totals"}}
    for ds in DATASETS:
        adapter = get_adapter(ds)
        for task in ("binary", "multiclass"):
            r = run_one(ds, task, adapter)
            result.setdefault(ds, {})[task] = r
            if "error" not in r:
                print(f"{ds} {task}: single {r['total_single_ms']['mean']:.2f} ms  "
                      f"batched {r['batched_total_ms_per_alert']:.2f} ms  "
                      f"(predict {r['predict']['mean']:.3f} shap {r['shap']['mean']:.3f} "
                      f"sign {r['sign']['mean']:.2f})")
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
