#!/usr/bin/env python3
"""Alert-authentication protocol: sign, encapsulate, encrypt, verify.

Extension recorded in writing/alert_protocol_plan.json. This turns the
"joint" cost claim into a specified protocol:

  node -> gateway session: ML-KEM-768 encapsulate to the gateway key,
    HKDF-SHA256 derives an AES-256-GCM key.
  per alert: canonical JSON envelope (schema, dataset, seed, task,
    model artifact SHA-256, alert id, UTC-ms timestamp, predicted class,
    confidence, feature-vector SHA-256, top-5 local SHAP values) is signed
    with ML-DSA-44, length-prefixed, encrypted with AES-256-GCM, and sent.
  gateway: decrypt, verify the signature, check the schema and the model
    artifact hash against an allow-list.

A classical variant (ECDH-P256 + HKDF + AES-256-GCM, ECDSA-P256 signature)
runs the same envelope so the PQC overhead is measured, not asserted.
All timings are host-PC software timings. No hardware claims.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import struct
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ec import ECDH
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import get_adapter  # noqa: E402
import harness as H  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "local12", Path(__file__).resolve().parent / "12_local_faithfulness.py")
local12 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(local12)

SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
N_ALERTS = 100
K = 5
SCHEMA = "ids-alert/1"
AAD = SCHEMA.encode("ascii")
VARIANTS = ("ml_dsa_44+ml_kem_768", "ecdsa_p256+ecdh_p256")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_plan() -> Path:
    path = H.ROOT / "writing" / "alert_protocol_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    plan = {
        "created_utc": utc_now(),
        "added_after_frozen_plan": True,
        "frozen_plan": "writing/preanalysis.json",
        "reason": "Reviewer: the joint contribution summed three unrelated clocks and specified no signed payload. Replace arithmetic with an implemented, measured protocol.",
        "protocol": {
            "schema": SCHEMA,
            "session": "ML-KEM-768 encapsulate to gateway public key; HKDF-SHA256(salt=ids-alert/1) -> AES-256-GCM key",
            "alert_envelope_fields": [
                "schema", "dataset", "seed", "task", "model_sha256",
                "alert_id", "timestamp_ms", "class_id", "class_name",
                "confidence", "feature_digest_sha256", "top_k_shap",
            ],
            "signature": "ML-DSA-44 over canonical UTF-8 JSON bytes (sorted keys, no whitespace)",
            "transport": "length-prefixed (payload||signature), AES-256-GCM with a random 96-bit nonce and aad=schema",
            "receiver_checks": ["AEAD tag", "ML-DSA signature", "schema match", "model_sha256 in allow-list"],
            "classical_comparator": "ECDH-P256 + HKDF-SHA256 + AES-256-GCM, ECDSA-P256 signature, same envelope",
        },
        "alerts_per_model": N_ALERTS,
        "k_shap": K,
        "models": "saved LightGBM binaries, eight seeds, three datasets, binary and multi-class",
        "interpretation": "Descriptive. Reports measured sender/receiver latency and wire bytes per alert, plus inference and TreeSHAP on the same alerts so the end-to-end budget is measured on one code path.",
        "selective_reporting": "none; all datasets, seeds, tasks and both variants are reported",
    }
    text = json.dumps(plan, indent=2, sort_keys=True)
    plan["plan_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    path.write_text(json.dumps(plan, indent=2, sort_keys=True), encoding="utf-8")
    return path


def write_spec_doc() -> None:
    lines = [
        "# Alert protocol specification (ids-alert/1)",
        "",
        "Implemented in `src/17_alert_protocol.py`; measured in `results/alert_protocol_findings.json`.",
        "",
        "## Roles",
        "",
        "- **Detector node** holds an ML-DSA-44 signing keypair and the gateway ML-KEM-768 public key.",
        "- **Gateway** holds the ML-DSA-44 verification key, an ML-KEM-768 keypair, and an allow-list of model artifact hashes.",
        "",
        "## Session setup (once per node)",
        "",
        "1. Node calls `ML-KEM-768.encaps(gateway_pk)` and obtains `(ciphertext, shared_secret)`.",
        "2. Gateway calls `ML-KEM-768.decaps(gateway_sk, ciphertext)` to recover the same secret.",
        "3. Both sides run `HKDF-SHA256(salt=b\"ids-alert/1\", info=b\"ids-alert-session\")` to derive a 32-byte AES-256-GCM key.",
        "4. The ciphertext travels with the first alert; no long-term symmetric secret is stored.",
        "",
        "## Per-alert envelope",
        "",
        "Canonical UTF-8 JSON, keys sorted, separators `,` and `:`, no whitespace:",
        "",
        "| Field | Type | Meaning |",
        "|---|---|---|",
        "| `schema` | string | `ids-alert/1` |",
        "| `dataset`, `seed`, `task` | string/int/string | provenance of the model and split |",
        "| `model_sha256` | hex | SHA-256 of the serialized LightGBM artifact |",
        "| `alert_id` | int | row index in the test split |",
        "| `timestamp_ms` | int | UTC milliseconds at envelope creation |",
        "| `class_id`, `class_name` | int/string | predicted class |",
        "| `confidence` | float | predicted-class probability, 6 decimals |",
        "| `feature_digest_sha256` | hex | SHA-256 of the float32 feature vector bytes |",
        "| `top_k_shap` | array | five `{feature, value}` pairs, locally highest absolute SHAP for the predicted class |",
        "",
        "## Send path",
        "",
        "1. Serialize the envelope to canonical bytes `P`.",
        "2. `S = ML-DSA-44.sign(node_sk, P)`.",
        "3. `M = uint32be(len(P)) || P || S`.",
        "4. `N = random(12)`, `C = AES-256-GCM.encrypt(key, N, M, aad=b\"ids-alert/1\")`.",
        "5. Wire message is `N || C`.",
        "",
        "## Receive path",
        "",
        "1. Split nonce, decrypt; a tag failure rejects the alert.",
        "2. Read the length prefix, split payload and signature.",
        "3. `ML-DSA-44.verify(gateway_pk, P, S)`; a failure rejects the alert.",
        "4. Parse JSON; require `schema == ids-alert/1` and `model_sha256` in the allow-list.",
        "",
        "## What is deliberately not claimed",
        "",
        "- Cryptography is not part of the detector `f_theta`; it authenticates the alert record.",
        "- Timings are host-PC software timings, not MCU measurements.",
        "- The classical comparator uses the same envelope and transport, so only the asymmetric primitives differ.",
        "",
    ]
    (H.ROOT / "writing" / "alert_protocol.md").write_text("\n".join(lines), encoding="utf-8")


# ----------------------------------------------------------------------------
# Envelope construction

def signed_scores(sv, n: int, n_feat: int, n_class: int, pred: np.ndarray, binary: bool):
    if isinstance(sv, list):
        arr = np.stack([np.asarray(x) for x in sv], axis=2)
    else:
        arr = np.asarray(sv)
        if arr.ndim == 2:
            return arr
        if arr.ndim == 3 and arr.shape[0] == n_class and arr.shape[1] == n:
            arr = arr.transpose(1, 2, 0)
    if arr.ndim != 3 or arr.shape[0] != n or arr.shape[1] != n_feat:
        raise ValueError(f"Unexpected SHAP shape {arr.shape}")
    if binary:
        return arr[:, :, arr.shape[2] - 1]
    return arr[np.arange(n), :, pred]


def canonical_bytes(envelope: dict) -> bytes:
    return json.dumps(envelope, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def build_envelope(dataset: str, seed: int, task: str, model_sha: str,
                   alert_id: int, class_id: int, class_name: str,
                   confidence: float, feature_digest: str,
                   top: list[tuple[str, float]]) -> dict:
    return {
        "schema": SCHEMA,
        "dataset": dataset,
        "seed": seed,
        "task": task,
        "model_sha256": model_sha,
        "alert_id": int(alert_id),
        "timestamp_ms": int(time.time() * 1000),
        "class_id": int(class_id),
        "class_name": class_name,
        "confidence": round(float(confidence), 6),
        "feature_digest_sha256": feature_digest,
        "top_k_shap": [{"feature": f, "value": round(float(v), 6)} for f, v in top],
    }


# ----------------------------------------------------------------------------
# Variant key material and crypto

def make_pqc_state():
    from pqcrypto.kem import ml_kem_768
    from pqcrypto.sign import ml_dsa_44

    node_pk, node_sk = ml_dsa_44.keygen()
    gw_kem_pk, gw_kem_sk = ml_kem_768.keygen()
    t0 = time.perf_counter_ns()
    ct, ss_node = ml_kem_768.encaps(gw_kem_pk)
    ss_gw = ml_kem_768.decaps(gw_kem_sk, ct)
    t1 = time.perf_counter_ns()
    assert ss_node == ss_gw
    key = HKDF(algorithm=hashes.SHA256(), length=32,
               salt=b"ids-alert/1", info=b"ids-alert-session").derive(ss_node)
    return {
        "node_pk": node_pk, "node_sk": node_sk,
        "session_ms": (t1 - t0) / 1e6,
        "key": key,
        "sign": lambda payload: ml_dsa_44.sign(node_sk, payload),
        "verify": lambda payload, sig: ml_dsa_44.verify(node_pk, payload, sig),
        "sig_bytes": 2420,
        "kem_ct_bytes": len(ct),
    }


def make_classical_state():
    node_sk = ec.generate_private_key(ec.SECP256R1())
    node_pk = node_sk.public_key()
    gw_sk = ec.generate_private_key(ec.SECP256R1())
    gw_pk = gw_sk.public_key()
    t0 = time.perf_counter_ns()
    ss_node = node_sk.exchange(ECDH(), gw_pk)
    ss_gw = gw_sk.exchange(ECDH(), node_pk)
    t1 = time.perf_counter_ns()
    assert ss_node == ss_gw
    key = HKDF(algorithm=hashes.SHA256(), length=32,
               salt=b"ids-alert/1", info=b"ids-alert-session").derive(ss_node)
    return {
        "node_pk": node_pk, "node_sk": node_sk,
        "session_ms": (t1 - t0) / 1e6,
        "key": key,
        "sign": lambda payload: node_sk.sign(payload, ec.ECDSA(hashes.SHA256())),
        "verify": lambda payload, sig: node_pk.verify(sig, payload, ec.ECDSA(hashes.SHA256())),
        "sig_bytes": None,
        "kem_ct_bytes": 65,
    }


def run_variant(state, envelopes: list[dict]) -> dict:
    aes = AESGCM(state["key"])
    send_canon, send_sign, send_enc = [], [], []
    recv_dec, recv_verify = [], []
    wire_sizes, sig_sizes = [], []
    allow = set()

    for env in envelopes:
        if not allow:
            allow.add(env["model_sha256"])

        t0 = time.perf_counter_ns()
        payload = canonical_bytes(env)
        t1 = time.perf_counter_ns()

        sig = state["sign"](payload)
        t2 = time.perf_counter_ns()

        msg = struct.pack(">I", len(payload)) + payload + sig
        nonce = os.urandom(12)
        wire = nonce + aes.encrypt(nonce, msg, AAD)
        t3 = time.perf_counter_ns()

        t4 = time.perf_counter_ns()
        plain = aes.decrypt(wire[:12], wire[12:], AAD)
        t5 = time.perf_counter_ns()

        (plen,) = struct.unpack(">I", plain[:4])
        payload_rx = plain[4:4 + plen]
        sig_rx = plain[4 + plen:]
        state["verify"](payload_rx, sig_rx)
        t6 = time.perf_counter_ns()

        parsed = json.loads(payload_rx.decode("utf-8"))
        assert parsed["schema"] == SCHEMA
        assert parsed["model_sha256"] in allow

        send_canon.append((t1 - t0) / 1e6)
        send_sign.append((t2 - t1) / 1e6)
        send_enc.append((t3 - t2) / 1e6)
        recv_dec.append((t5 - t4) / 1e6)
        recv_verify.append((t6 - t5) / 1e6)
        wire_sizes.append(len(wire))
        sig_sizes.append(len(sig))

    def stats(v):
        arr = np.asarray(v, dtype=float)
        return {
            "mean": round(float(arr.mean()), 4),
            "sd": round(float(arr.std(ddof=1)), 4),
            "p50": round(float(np.percentile(arr, 50)), 4),
            "p95": round(float(np.percentile(arr, 95)), 4),
            "max": round(float(arr.max()), 4),
        }

    sender = np.asarray(send_canon) + np.asarray(send_sign) + np.asarray(send_enc)
    receiver = np.asarray(recv_dec) + np.asarray(recv_verify)
    total = sender + receiver
    return {
        "session_ms": round(float(state["session_ms"]), 4),
        "canonicalize_ms": stats(send_canon),
        "sign_ms": stats(send_sign),
        "encrypt_ms": stats(send_enc),
        "decrypt_ms": stats(recv_dec),
        "verify_ms": stats(recv_verify),
        "sender_ms": stats(sender.tolist()),
        "receiver_ms": stats(receiver.tolist()),
        "total_ms": stats(total.tolist()),
        "wire_bytes": stats(wire_sizes),
        "signature_bytes": stats(sig_sizes),
    }


# ----------------------------------------------------------------------------

def run_one(dataset: str, seed: int, task: str) -> dict:
    import shap

    adapter = get_adapter(dataset)
    data = H.prepare_split(adapter, seed)
    model_path = (H.ROOT / "artifacts" / "models" / dataset
                  / f"seed_{seed}" / f"{task}_lgbm.joblib")
    model = joblib.load(model_path)
    model_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()

    X_test = data["X_test"]
    feature_names = data["feature_names"]
    class_names = data["class_names"]
    binary = task == "binary"

    y_pred = np.asarray(model.predict(X_test)).astype(int)
    if binary:
        alert_idx = np.where(y_pred == 1)[0]
    else:
        normal_id = list(class_names).index("normal")
        alert_idx = np.where(y_pred != normal_id)[0]

    rng = np.random.default_rng(seed)
    n = min(N_ALERTS, len(alert_idx))
    chosen = rng.choice(alert_idx, size=n, replace=False)
    X_alerts = X_test.iloc[chosen]
    pred = np.asarray(model.predict(X_alerts)).astype(int)

    t0 = time.perf_counter_ns()
    proba = model.predict_proba(X_alerts)
    t1 = time.perf_counter_ns()
    infer_ms = (t1 - t0) / 1e6 / n

    explainer = shap.TreeExplainer(model, feature_perturbation="tree_path_dependent")
    _ = explainer.shap_values(X_alerts.iloc[: min(10, n)])
    t2 = time.perf_counter_ns()
    sv = explainer.shap_values(X_alerts)
    t3 = time.perf_counter_ns()
    shap_ms = (t3 - t2) / 1e6 / n

    raw = signed_scores(sv, n, len(feature_names), len(class_names), pred, binary)

    envelopes = []
    for i in range(n):
        row = X_alerts.iloc[i].to_numpy(dtype=float)
        digest = hashlib.sha256(np.asarray(row, dtype=np.float32).tobytes()).hexdigest()
        top_idx = np.argsort(np.abs(raw[i]))[::-1][:K]
        top = [(feature_names[j], float(raw[i, j])) for j in top_idx]
        cid = int(pred[i])
        envelopes.append(build_envelope(
            dataset, seed, task, model_sha,
            int(X_alerts.index[i]), cid,
            class_names[cid] if not binary else ("attack" if cid == 1 else "normal"),
            float(proba[i, cid]), digest, top))

    result = {
        "dataset": dataset, "seed": seed, "task": task,
        "n_alerts": int(n), "schema": SCHEMA, "k_shap": K,
        "model_sha256": model_sha,
        "envelope_bytes": {
            "mean": round(float(np.mean([len(canonical_bytes(e)) for e in envelopes])), 2),
            "max": int(max(len(canonical_bytes(e)) for e in envelopes)),
        },
        "inference_ms_per_alert": round(infer_ms, 4),
        "shap_ms_per_alert": round(shap_ms, 4),
        "variants": {},
    }
    for name in VARIANTS:
        state = make_pqc_state() if name.startswith("ml_") else make_classical_state()
        result["variants"][name] = run_variant(state, envelopes)
    result["variants"]["ml_dsa_44+ml_kem_768"]["sig_bytes_nominal"] = 2420
    result["variants"]["ml_dsa_44+ml_kem_768"]["kem_ct_bytes"] = 1088
    result["variants"]["ecdsa_p256+ecdh_p256"]["sig_bytes_nominal"] = "DER (variable)"
    result["variants"]["ecdsa_p256+ecdh_p256"]["kem_ct_bytes"] = 65
    return result


def aggregate() -> None:
    base = H.ROOT / "results" / "alert_protocol"
    findings = {}
    md = [
        "# Alert protocol: measured sign/verify and end-to-end cost (8 seeds)",
        "",
        "Envelope `ids-alert/1`: canonical JSON with model artifact hash and "
        "top-5 local SHAP; signed, then AES-256-GCM over the length-prefixed "
        "payload. Session key from ML-KEM-768 (or ECDH-P256) + HKDF-SHA256. "
        "All times in ms per alert, mean of per-alert measurements.",
        "",
        "| Dataset / task | Variant | Sign | Verify | Sender | Receiver | Total | Wire B |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    summary_rows = []
    for ds, disp in DISPLAY.items():
        findings[ds] = {}
        for task in ("binary", "multiclass"):
            paths = sorted((base / ds).glob(f"seed_*/{task}.json"))
            if not paths:
                continue
            rows = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            entry = {"n_seeds": len(rows), "variants": {}}

            def ms(field, variant):
                vals = [r["variants"][variant][field]["mean"] for r in rows]
                return float(np.mean(vals)), float(np.std(vals, ddof=1))

            infer = float(np.mean([r["inference_ms_per_alert"] for r in rows]))
            shap_ms = float(np.mean([r["shap_ms_per_alert"] for r in rows]))
            entry["inference_ms_per_alert"] = round(infer, 4)
            entry["shap_ms_per_alert"] = round(shap_ms, 4)
            entry["envelope_bytes_mean"] = round(
                float(np.mean([r["envelope_bytes"]["mean"] for r in rows])), 2)

            for variant in VARIANTS:
                v = {}
                for field in ("sign_ms", "verify_ms", "sender_ms", "receiver_ms",
                              "total_ms", "wire_bytes"):
                    m, s = ms(field, variant)
                    v[field] = {"mean": round(m, 4), "sd": round(s, 4)}
                sess = [r["variants"][variant]["session_ms"] for r in rows]
                v["session_ms"] = {"mean": round(float(np.mean(sess)), 4),
                                   "sd": round(float(np.std(sess, ddof=1)), 4)}
                v["detect_explain_sign_verify_ms"] = {
                    "mean": round(infer + shap_ms + v["sender_ms"]["mean"]
                                  + v["receiver_ms"]["mean"], 4)
                }
                entry["variants"][variant] = v
                md.append(
                    f"| {disp} / {task} | {variant} | "
                    f"{v['sign_ms']['mean']:.3f} | {v['verify_ms']['mean']:.3f} | "
                    f"{v['sender_ms']['mean']:.3f} | {v['receiver_ms']['mean']:.3f} | "
                    f"{v['total_ms']['mean']:.3f} | "
                    f"{v['wire_bytes']['mean']:.0f} |"
                )
                summary_rows.append((ds, task, variant, v))
            findings[ds][task] = entry

    md += [
        "",
        "Sender = canonicalisation + signature + AEAD encrypt. Receiver = AEAD "
        "decrypt + signature verify + schema/allow-list checks. Total is the "
        "per-alert authentication path only; add inference and TreeSHAP for the "
        "full detect-to-verify budget.",
        "",
    ]
    (H.ROOT / "results" / "alert_protocol_findings.json").write_text(
        json.dumps(findings, indent=2), encoding="utf-8")
    (H.ROOT / "results" / "alert_protocol_summary.md").write_text(
        "\n".join(md), encoding="utf-8")
    print("\n".join(md))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--task", choices=["binary", "multiclass"])
    ap.add_argument("--aggregate", action="store_true")
    args = ap.parse_args()

    ensure_plan()
    write_spec_doc()

    if args.aggregate:
        aggregate()
        return 0
    if not (args.dataset and args.seed is not None and args.task):
        ap.error("--dataset, --seed and --task are required (or use --aggregate)")

    result = run_one(args.dataset, args.seed, args.task)
    out_dir = H.ROOT / "results" / "alert_protocol" / args.dataset / f"seed_{args.seed}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{args.task}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"dataset": args.dataset, "seed": args.seed, "task": args.task,
                      "variants": {k: {"total": v["total_ms"]["mean"],
                                       "wire": v["wire_bytes"]["mean"]}
                                   for k, v in result["variants"].items()}}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
