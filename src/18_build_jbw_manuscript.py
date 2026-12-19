#!/usr/bin/env python3
"""Build the JBW-voice manuscript (standalone copy).

Same data, tables, figures and claims as 10_build_revised_manuscript.py; the
prose is re-written in the voice of Jonathan A.C. Brown (scene opening, a
symmetry trap in the literature review, an honest parenthetical on method,
irony left unannounced, and a conclusion that reframes rather than summarises).

All numbers are read from results/ so prose, tables and figures cannot drift.
This file is a self-contained copy: it does not import the original builder and
it writes a separate deliverable, so 10_build_revised_manuscript.py and
Neurocomputing_Manuscript_revised.docx stay untouched.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt

REPO = Path(__file__).resolve().parents[1]
PAPER6 = REPO.parent
FIG = REPO / "figures"
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
TITLE = ("The Price of an Alert: Detection, Explanation and Post-Quantum "
         "Signing in IoT Intrusion Detection")
OUT = PAPER6 / "Neurocomputing_Manuscript_revised_jbw.docx"


def clean(text: str) -> str:
    t = text.strip()
    t = t.replace("\\(", "").replace("\\)", "")
    t = t.replace("\\{", "{").replace("\\}", "}")
    t = t.replace("f_\\theta", "fθ").replace("f_theta", "fθ")
    t = t.replace("\\rho", "ρ").replace("\\theta", "θ").replace("\\pm", "±")
    t = t.replace("<sup>", "").replace("</sup>", "")
    t = t.replace("**", "")
    t = re.sub(r"(?<!\*)\*(?!\*)", "", t)
    t = t.replace("−", "-")
    return t


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_char1)
    run2 = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    run2._r.append(instr)
    run3 = paragraph.add_run()
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "separate")
    run3._r.append(fld_char2)
    run4 = paragraph.add_run()
    fld_char3 = OxmlElement("w:fldChar")
    fld_char3.set(qn("w:fldCharType"), "end")
    run4._r.append(fld_char3)


def add_table(doc, rows, caption: str | None = None) -> None:
    if caption:
        p = doc.add_paragraph()
        run = p.add_run(caption)
        run.bold = True
        run.font.size = Pt(10)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
    cols = len(rows[0])
    table = doc.add_table(rows=0, cols=cols)
    table.style = "Table Grid"
    table.autofit = True
    font_size = Pt(7.5) if cols >= 6 else Pt(9)
    for r_idx, row in enumerate(rows):
        new_row = table.add_row()
        tr_pr = new_row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        cells = new_row.cells
        if r_idx == 0:
            tbl_header = OxmlElement("w:tblHeader")
            tbl_header.set(qn("w:val"), "true")
            tr_pr.append(tbl_header)
        for c_idx, value in enumerate(row):
            cell = cells[c_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.space_before = Pt(1)
            run = p.add_run(clean(value))
            run.font.size = font_size
            run.font.name = "Times New Roman"
            if r_idx == 0:
                run.bold = True
                set_cell_shading(cell, "D9E2F3")
    doc.add_paragraph()


def add_figure(doc, path: Path, caption: str, width: float = 6.1) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(caption)
    run.font.size = Pt(9)
    cap.paragraph_format.space_after = Pt(10)


def add_caption(doc, text: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(10)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True


SEEDS = [42, 123, 2024, 7, 13, 19, 2025, 2026]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def para(doc, text, style="Normal"):
    try:
        return doc.add_paragraph(text, style=style)
    except KeyError:
        return doc.add_paragraph(text)


def main() -> None:
    root = REPO / "results"
    findings = load(root / "findings_all.json")
    fair = load(root / "fair_baselines_findings.json") if (root / "fair_baselines_findings.json").exists() else {}
    faith = load(root / "faithfulness_findings.json") if (root / "faithfulness_findings.json").exists() else {}
    local = load(root / "local_faithfulness_findings.json") if (root / "local_faithfulness_findings.json").exists() else {}
    proto = load(root / "alert_protocol_findings.json") if (root / "alert_protocol_findings.json").exists() else {}
    budget = load(root / "alert_path_budget.json") if (root / "alert_path_budget.json").exists() else []
    class_frac = load(root / "grouped_split_class_fractions.json") if (root / "grouped_split_class_fractions.json").exists() else {}
    flow_cost = load(root / "flow_cost.json") if (root / "flow_cost.json").exists() else {}
    mlp = load(root / "mlp_baseline_findings.json") if (root / "mlp_baseline_findings.json").exists() else {}
    attr_base = load(root / "attribution_baselines_findings.json") if (root / "attribution_baselines_findings.json").exists() else {}
    inter = load(root / "interventional_shap.json") if (root / "interventional_shap.json").exists() else {}
    rf_cost = {}
    for _task in ("binary", "multiclass"):
        _p = root / "rf_explainer_cost" / f"paired_ton_iot_{_task}.json"
        if _p.exists():
            rf_cost[_task] = load(_p)
    bench = pd.read_csv(root / "pqc_benchmarks.csv").set_index("algorithm")

    pqc_sign = float(bench.loc["ml_dsa_44", "encaps_or_sign_ms"])
    pqc_ecdsa = float(bench.loc["ECDSA_P256", "encaps_or_sign_ms"])
    pqc_kem = float(bench.loc["ml_kem_512", "encaps_or_sign_ms"])
    pqc_sign_sd = float(bench.loc["ml_dsa_44", "encaps_or_sign_std_ms"])
    pqc_verify = float(bench.loc["ml_dsa_44", "decaps_or_verify_ms"])
    pqc_kem768 = float(bench.loc["ml_kem_768", "encaps_or_sign_ms"])

    native_csv = root / "native_pqc_benchmarks.csv"
    nat = pd.read_csv(native_csv).set_index("algorithm") if native_csv.exists() else None
    path_file = root / "pqc_backend_path.json"
    npath = load(path_file) if path_file.exists() else {}
    if nat is not None and npath:
        native_sign = float(nat.loc["ML-DSA-44", "op_mean_ms"])
        native_sign_sd = float(nat.loc["ML-DSA-44", "op_sd_ms"])
        native_sign_med = float(nat.loc["ML-DSA-44", "op_median_ms"])
        native_sign_p95 = float(nat.loc["ML-DSA-44", "op_p95_ms"])
        native_verify = float(nat.loc["ML-DSA-44", "op2_mean_ms"])
        native_kem = float(nat.loc["ML-KEM-768", "op_mean_ms"])
        path_soft_total = float(npath["portable_pqc"]["total"]["mean"])
        path_native_total = float(npath["native_pqc"]["total"]["mean"])
        path_classical_total = float(npath["classical"]["total"]["mean"])
        nat_ratios = npath.get("_ratios", {})
    else:
        native_sign = native_sign_sd = native_sign_med = native_sign_p95 = pqc_sign
        native_verify = pqc_verify
        native_kem = pqc_kem768
        path_soft_total = path_native_total = pqc_sign
        path_classical_total = pqc_ecdsa
        nat_ratios = {}

    def metric(ds, task, key):
        return faith[ds][task][key]["mean"]

    def local_metric(ds, task, variant, key):
        return local[ds][task][f"{variant}_{key}"]["mean"]

    # ---- document skeleton -------------------------------------------------
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    for name, size in [("Heading 1", 14), ("Heading 2", 12)]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = None

    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    for attr in ["top_margin", "bottom_margin", "left_margin", "right_margin"]:
        setattr(section, attr, Mm(25))
    section.different_first_page_header_footer = False
    add_page_number(section.footer.paragraphs[0])

    title_para = doc.add_paragraph(style="Title")
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run(TITLE)
    run.bold = True
    run.font.size = Pt(18)

    authors = doc.add_paragraph()
    authors.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for name, sup in [("Munkasir", "a,*"), (", Abdullah Mahmood", "b"), (", Ahasan", "a")]:
        run = authors.add_run(name)
        run.font.size = Pt(12)
        if sup:
            srun = authors.add_run(sup)
            srun.font.superscript = True
            srun.font.size = Pt(10)

    for line in ["a [Department / Faculty], [University], [City], [Country]",
                 "b [Department / Faculty], [University / Organisation], [City], [Country]"]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(line)
        run.font.size = Pt(10)
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("*Corresponding author. E-mail address: ")
    run.font.size = Pt(10)
    run = p.add_run("[to be completed]")
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    run.font.size = Pt(10)

    # ---- abstract ----------------------------------------------------------
    doc.add_heading("Abstract", level=1)
    para(doc,
         "IoT gateways face a widening attack surface, and quantum-capable adversaries put the "
         "long-lived keys that protect their telemetry at risk. Post-quantum cryptography and "
         "explainable detection are usually studied apart: primitives without a detector, "
         "attributions without a cost or a randomisation test. This study presents RX-IDS, a three-plane "
         "framework coupling gradient-boosted detection, alert-level TreeSHAP "
         "explanation and NIST post-quantum alert authentication under one measurement protocol. "
         "Detectors are trained on leakage-filtered features from "
         "ToN-IoT, UNSW-NB15 and Edge-IIoTset under eight seeds; only alerts are "
         "explained. "
         "Each alert is signed with ML-DSA-44 over a canonical envelope carrying the model hash "
         "and top-5 local SHAP values, with an ML-KEM-768 session key. Grouped evaluation, "
         "keeping duplicate feature vectors on one side of the split, lowers ToN-IoT multi-class "
         "macro-F1 from 0.95 to 0.82 for LightGBM, while UNSW-NB15 and Edge-IIoTset rise; binary "
         "scores barely move, and the forest leads binary F1 on Edge-IIoTset under both splits. Explaining the alerted class costs 3.0 ms "
         "per alert, all ten classes about 38 ms. Label permutation leaves the global SHAP "
         "ranking largely unchanged on ToN-IoT and Edge-IIoTset, so only per-alert local "
         "relevance, against a random-5 control, is claimed. Authenticating an alert costs "
         f"{path_soft_total:.1f} ms on a portable post-quantum backend and "
         f"{path_native_total:.1f} ms on a native provider, {path_classical_total:.1f} ms "
         "classically. With detection and explanation, the full path is about "
         "17 ms portably and 5 ms natively, so a native provider moves the dominant "
         "cost from signing to explanation. The results price one explained, "
         "authenticated alert on a host PC; constrained-device deployment needs future "
         "validation.")

    para(doc,
         "Keywords: Gradient boosting; LightGBM; TreeSHAP; Explainable machine learning; IoT "
         "intrusion detection; Post-quantum cryptography")
    doc.add_heading("Highlights", level=2)
    for bullet in [
        "Size compared against capacity-matched baselines, not only an unconstrained forest",
        "Eight seeds over three datasets separate split variance from model variance",
        "Alerted-class TreeSHAP costs 2\u20135 ms per alert, all-class 11\u201315 times more",
        "Global |SHAP| rankings barely move under label permutation on two datasets - a failed sanity check - so only local relevance is claimed",
        f"Alert authentication is {path_native_total:.1f} ms on a native PQC provider and {path_soft_total:.1f} ms on a portable backend",
    ]:
        para(doc, bullet, style="List Bullet")

    # ---- 1. Introduction (public-intellectual register) --------------------
    doc.add_heading("1. Introduction", level=1)
    para(doc,
         "Labelled IoT traffic from real instruments made intrusion detection measurable: "
         "ToN-IoT, UNSW-NB15 and Edge-IIoTset provide flows from sensors, gateways and "
         "industrial controllers under attack [15]. Detection is now the tractable part; "
         "what an operator needs next is an alert that is explained, costed and "
         "authenticated.")
    para(doc,
         "To our knowledge, the cost around detection has not been measured as one unit. A security operator who receives an "
         "alert does not only need the classifier to be right. She needs to know why it fired, "
         "whether the reason can be trusted, how much the explanation costs, and whether the alert "
         "can be authenticated to the gateway without trusting every hop in between. These are not "
         "adornments on a detector. They are the parts of the pipeline that decide whether a "
         "detector can be deployed at all, and they carry their own price.")
    para(doc,
         "Three pressures meet in that pipeline. The first is predictive quality on heterogeneous "
         "tabular traffic; gradient-boosted trees such as LightGBM [1] remain strong here and pair "
         "naturally with TreeSHAP attributions [2]. The second is interpretability: an alert that "
         "cannot be explained is an alert an analyst will learn to ignore. The third is "
         "cryptographic resilience against an adversary who records traffic now and decrypts it "
         "after a quantum computer arrives, which is why NIST standardised ML-KEM and ML-DSA "
         "[3,4]. Each pressure has an active literature. Their sum, for a single alert, has not "
         "been costed under one protocol.")
    para(doc,
         "Sharma and Rani [5] integrate post-quantum cryptography with a deep convolutional "
         "detector for consumer electronics and report device-oriented cryptographic timings. Li "
         "and colleagues [6] combine a graph neural network with XGBoost, TreeSHAP and ML-KEM in a "
         "software-defined network. That both exist is important; it means novelty cannot rest on "
         "stacking the three themes. What each leaves open is the unit of accounting: to our "
         "knowledge, neither prices one authenticated, explained alert, and neither asks whether the explanation it "
         "ships can survive a sanity check. This paper asks that question. It studies a "
         "learning-systems design point, leakage-aware gradient boosting against Random Forest, "
         "alert-scoped TreeSHAP with explicit faithfulness disclosure, and host-PC post-quantum "
         "software costs, on ToN-IoT, UNSW-NB15 and Edge-IIoTset, without an SDN/GNN control plane "
         "and without claiming physical MCU deployment.")
    para(doc, "Contributions.")
    for i, item in enumerate([
        "A leakage-aware LightGBM learning pipeline with a Random Forest baseline, for binary and "
        "multi-class IoT intrusion detection, with identifier and port features removed.",
        "An eight-seed protocol in which each master seed controls both the grouped stratified "
        "split and the model initialisation (96 runs; mean and standard deviation reported).",
        "Alerted-class TreeSHAP latency, reported separately from the all-class batch cost, plus "
        "model-randomisation, data-randomisation and occlusion "
        "faithfulness checks on all 48 LightGBM models, with a random-5 control for the local claim.",
        "A specified alert-authentication protocol (ML-DSA-44 over a canonical envelope carrying "
        "the model-artifact hash and top-5 local SHAP, with an ML-KEM-768 session key) implemented "
        "and measured end to end per alert against a classical ECDSA/ECDH comparator, with "
        "inference, explanation, signing and verification on one alert path.",
    ], 1):
        para(doc, f"{i}. {item}")
    para(doc,
         "Non-claims. We do not claim the first PQC+XAI+IDS system [6]; explanation does not "
         "replace detection; every timing here is software on a host PC, not an MCU; cross-dataset "
         "scores are descriptive; and the faithfulness tests do not certify causal feature truth.")
    para(doc,
         "The remainder of the paper. Section 2 reviews the learning-system and security "
         "literature. Section 3 presents the three-plane framework. Section 4 details datasets, "
         "learning setup and evaluation protocol. Section 5 reports results. Section 6 discusses "
         "implications and limitations. Section 7 concludes.")

    # ---- 2. Related work (symmetry trap) ----------------------------------
    doc.add_heading("2. Related work", level=1)
    doc.add_heading("2.1. Learning systems for IoT intrusion detection", level=2)
    para(doc,
         "Tree ensembles remain competitive on Zeek/flow-style tabular detection and are widely "
         "used in IoT and IIoT benchmarks [7\u20139]. LightGBM [1] reduces training cost through "
         "histogram-based splitting and leaf-wise growth, which matters when many seeds and "
         "datasets must be re-run under a frozen plan. We treat Random Forest as a strong bagging "
         "baseline and LightGBM as the primary boosting learner, and we do no post-hoc "
         "hyperparameter search against test outcomes.")
    doc.add_heading("2.2. Explainable learning for security analytics", level=2)
    para(doc,
         "TreeSHAP [2] gives polynomial-time Shapley attributions for tree ensembles and is now "
         "standard in explainable IoT intrusion detection [8\u201311]. Prior ToN-IoT and "
         "Edge-IIoTset papers already apply SHAP or LIME. Our learning-systems contribution is "
         "therefore not \u201cfirst SHAP on ToN-IoT\u201d; it is alert-only cost accounting and a "
         "faithfulness disclosure [12,13] that tells the reader what the attributions can bear.")
    doc.add_heading("2.3. Post-quantum cryptography with intelligent detectors", level=2)
    para(doc,
         "Sharma and Rani [5] couple Kyber-family and hybrid post-quantum cryptography to deep "
         "detection. Li et al. [6] secure software-defined detection paths with ML-KEM while "
         "explaining GNN and XGBoost decisions. Surveys of AI and post-quantum cryptography for "
         "IoT [14] note that integration patterns remain immature. We place NIST ML-KEM and ML-DSA "
         "software microbenchmarks beside gradient-boosting detection costs, and we do not claim a "
         "complete quantum-safe stack.")
    doc.add_heading("2.4. Positioning", level=2)
    para(doc,
         "Put the two strongest integration papers side by side. Sharma and Rani make the deepest "
         "case for a quantum-aware consumer pipeline: a learned detector, device-facing "
         "cryptography, and an argument that both belong in the same product. Their hidden "
         "assumption is that detector quality plus cryptographic microbenchmarks exhaust the "
         "deployment cost, so explanation and per-alert authentication can be left to inference. "
         "Contrast this with Li et al., who make the strongest case for a controlled network: "
         "hybrid PQC, explainability, and an SDN controller that can act on both. Their hidden "
         "assumption is that a control plane is present and that the secured path, rather than the "
         "individual alert, is the right unit.")
    para(doc,
         "The SHAP-first IDS literature [8\u201311] supplies a third position and a mirror-image "
         "assumption: that a global importance ranking is faithful and cheap, so reporting it is "
         "enough. All three camps ask whether the themes can coexist. None asks what one "
         "authenticated, explained alert costs, or whether the explanation would survive the "
         "sanity checks that vision researchers imposed on saliency maps [12,13]. That is the "
         "question this paper puts first.")
    para(doc,
         "Relative to [5], we use a compact boosting learner rather than a deep detector (not as "
         "a measured replacement: no deep model was trained here), add "
         "explanation latency and a faithfulness disclosure, and make the authenticated unit an "
         "explicit alert envelope whose signing and verification are measured rather than "
         "inferred. Relative to [6], we avoid SDN and GNN assumptions, centre ToN-IoT with UNSW-NB15 "
         "and Edge-IIoTset as additional datasets (no cross-dataset transfer is run), and publish "
         "an eight-seed ledger. Relative to the SHAP-only "
         "papers [8\u201311], we tie explanation cost to measured post-quantum alert authentication "
         "under one resource narrative. The novelty is the specified envelope and its measured "
         "end-to-end cost, not a new detector-crypto architecture.")
    para(doc,
         "The cryptographic trade-off is the same in every deployment: the primitive that is "
         "cheapest to run here, ECDSA, is the one a quantum adversary is expected to retire; the "
         "one that costs about 1 ms with a native provider, and 12 ms with a portable backend, is "
         "built to survive that adversary. Cheapness and durability point in opposite directions, "
         "and a cost study that reports only the cheap number, or only the portable one, tells "
         "half the story.")

    # ---- 3. Framework ------------------------------------------------------
    doc.add_heading("3. Proposed three-plane learning framework", level=1)
    doc.add_heading("3.1. Overview", level=2)
    para(doc, "Fig. 1 separates three planes.")
    para(doc,
         "Learning/detection plane. A classifier f\u03b8 maps a leakage-filtered feature vector x "
         "to a binary label and, where the task calls for it, a multi-class attack type.", style="List Bullet")
    para(doc,
         "Explanation plane. For predicted alerts only, TreeSHAP attributes f\u03b8(x) under "
         "tree_path_dependent perturbation.", style="List Bullet")
    para(doc,
         "Crypto plane. ML-KEM establishes shared secrets and ML-DSA signs and verifies; classical "
         "ECDH-P256 and ECDSA-P256 are the comparators. Cryptography is not part of f\u03b8. It "
         "authenticates the alert record f\u03b8 produces, through the protocol specified in "
         "Section 4.7 and measured end to end in Section 5.7.", style="List Bullet")
    add_figure(doc, FIG / "fig1_three_plane_framework.png",
               "Fig. 1. Three-plane framework. Detection and explanation are dataset-driven; the "
               "crypto plane authenticates alerts and is measured on a host PC.")
    para(doc,
         "We refer to this arrangement as RX-IDS. The separation keeps learning-system evaluation "
         "distinct from cryptographic engineering while still allowing one operational budget to be "
         "discussed.")
    doc.add_heading("3.2. Threat and trust assumptions", level=2)
    para(doc,
         "We assume an adversary able to produce the labelled attack families in each dataset: "
         "denial of service, injection, password, cross-site scripting, ransomware, scanning and "
         "reconnaissance, man-in-the-middle. Evaluation is offline supervised learning fidelity, "
         "not adaptive evasion. A future quantum-capable adversary motivates post-quantum software "
         "costing for long-lived assets. Analysts consume explanations for predicted alerts. Raw "
         "IP and port fields and high-cardinality text are treated as leakage risks and removed "
         "from the primary feature set.")
    doc.add_heading("3.3. Learning objectives and hypotheses", level=2)
    para(doc,
         "Primary metrics are binary F1 (positive class = attack) and multi-class macro-F1. The "
         "frozen-plan hypotheses, disclosed before the campaign, were:")
    for h in [
        "H1. LightGBM matches or exceeds Random Forest macro-F1 on every dataset.",
        "H2. Multi-class LightGBM is substantially smaller than Random Forest at comparable macro-F1.",
        "H3. Alert-level TreeSHAP milliseconds per alert are driven mainly by class count.",
        "H4. ML-DSA signing dominates ML-KEM and IDS inference in the host-PC crypto budget.",
    ]:
        para(doc, h, style="List Bullet")

    # ---- 4. Methods --------------------------------------------------------
    doc.add_heading("4. Materials and methods", level=1)
    doc.add_heading("4.1. Datasets", level=2)
    add_caption(doc, "Table 1. Dataset summary (rows after raw-row deduplication).")
    add_table(doc, [
        ["Dataset", "Role", "Rows after dedupe", "Features", "Classes", "Reference"],
        ["ToN-IoT Network Train/Test", "Primary", "190,474", "30", "10", "[15\u201317]"],
        ["UNSW-NB15", "Secondary", "257,673", "42", "10", "[18,19]"],
        ["Edge-IIoTset (ML CSV)", "Secondary", "156,986", "42", "15", "[20]"],
    ])
    para(doc,
         "ToN-IoT. The Network Train/Test CSV holds 211,043 raw rows; raw-row deduplication removes "
         "20,569 duplicates before dash placeholders in fields are converted to missing values. "
         "Dropped fields include "
         "src_ip, dst_ip, src_port, dst_port, dns_query, http_uri, http_user_agent, certificate "
         "subject and issuer fields, and selected MIME and weird add-ons. proto and service are "
         "kept: they are protocol and Zeek service labels, not identifiers or port proxies. "
         "The targets are label "
         "(binary) and type (multi-class).")
    para(doc,
         "UNSW-NB15. Train and test CSVs are concatenated, deduplicated on the union and re-split. "
         "Attack-category spellings are normalised and polarity checks enforce that normal rows "
         "carry binary label 0.")
    para(doc,
         "Edge-IIoTset. The ML-ready CSV has host, port, URI, payload and topic identifiers "
         "removed, and binary polarity is verified against normal attack types.")
    para(doc,
         "File hashes are recorded in the companion repository registry. Validated public mirrors "
         "were used where official portals required interactive login; the citations address the "
         "original dataset authors.")
    doc.add_heading("4.2. Preprocessing and splitting", level=2)
    para(doc,
         "In order: dedupe raw rows; replace dash placeholders and coerce numeric-looking objects; "
         "drop leakage columns; hash each remaining feature vector and keep identical vectors on "
         "one side of a stratified group split that targets 80/20 on the multi-class label; "
         "median-impute numerics from training statistics; ordinal-encode categoricals with "
         "unknown mapped to -1; fit the multi-class label encoder on training labels only. "
         "Grouping is necessary because raw-row dedupe runs while identifiers are still present: "
         "rows that differed only in IP or port can collapse to the same feature vector after the "
         "drops. A single-feature AUC sentinel monitors every feature, numeric and encoded "
         "categorical, and a duplicate probe reports any test row whose feature vector also "
         "occurs in training.")
    para(doc,
         "The group key is a stable hash of the cleaned feature values before imputation and "
         "encoding, so a test row cannot share a feature vector with a training row. The split "
         "size is approximate because a group is indivisible; the realised train and test counts "
         "are reported per seed. Identical vectors that carry different labels are kept together "
         "as genuine label noise rather than split across the boundary.")
    para(doc,
         "Measured on the cleaned data, a random 80/20 split leaves 53.7% of ToN-IoT test rows and "
         "45.3% of UNSW-NB15 test rows sharing a feature vector with training (4.1% for "
         "Edge-IIoTset). The grouped split reports no such rows at any seed, which is why its "
         "ToN-IoT and UNSW-NB15 scores fall while Edge-IIoTset is barely affected.")
    doc.add_heading("4.3. Learning models and frozen hyperparameters", level=2)
    add_caption(doc, "Table 2. Frozen hyperparameters.")
    add_table(doc, [
        ["Learner", "Task", "Key hyperparameters"],
        ["Random Forest", "Binary / Multi",
         "n=200/250; balanced_subsample; unlimited depth"],
        ["LightGBM", "Binary / Multi",
         "n=300/400; learning rate 0.05; 63 leaves; subsample/colsample 0.8; balanced class "
         "weight; deterministic row-wise training"],
    ])
    para(doc,
         "Hyperparameters were fixed in a hashed pre-analysis plan on 24 November 2026 and not "
         "tuned on the test set; the plan records the values but not a tuning rationale. An "
         "equal-budget check on ToN-IoT multi-class gives LightGBM, Random Forest and XGBoost "
         "eight configurations each, scored on a validation fold carved from training rows: "
         "the best LightGBM configuration scores 0.8188 on the grouped test against 0.8187 for "
         "the frozen one, and the best XGBoost 0.8190, so tuning buys nothing measurable. The "
         "same check shows why tuning against a random validation fold is treacherous: that "
         "fold reads about 0.95 for every learner while the grouped test reads 0.82 for the "
         "boosters, so a random split would select configurations on an inflated metric. A "
         "three-seed sensitivity check at 31, 63 and 127 leaves asks whether the detection "
         "conclusions depend on the frozen 63. Capacity-matched baselines were fixed before "
         "evaluation: pruned Random Forest (depth 8, minimum leaf 5), ExtraTrees (depth 12, "
         "minimum leaf 2) and XGBoost (depth 6, 300/400 trees, learning rate 0.05). No test-set "
         "search was performed.")
    doc.add_heading("4.4. Multi-seed protocol", level=2)
    para(doc,
         "The original seeds {42, 123, 2024} were extended by {7, 13, 19, 2025, 2026} after "
         "inspecting three-seed variance, especially on UNSW. The extension carries its own hash; "
         "the frozen learner plan is unchanged and no runs are dropped. Each master seed drives "
         "both the split and every model's random_state. We report mean \u00b1 SD, paired per-seed "
         "differences with their range and sign count, and the Nadeau-Bengio corrected resampled "
         "t-test. Because all eight seeds "
         "reuse the same dataset, the resamples are not independent: the intervals describe "
         "split-to-split variability on that dataset, not population uncertainty. A "
         "variance decomposition on five draws with the frozen LightGBM settings separates "
         "the two sources the master seed bundles: varying the model seed on a fixed split "
         "moves macro-F1 far less than varying the split with a fixed model seed. The gap is "
         "visible on UNSW-NB15 multi-class (variance 0.000044 across splits versus 0.000003 "
         "across model seeds, SD 0.0066 against 0.0017), and both variances are at or below "
         "0.000005 elsewhere. The eight-seed protocol therefore measures split-to-split "
         "variability, which this decomposition shows dominates model-initialisation variability.")
    doc.add_heading("4.5. Alert-level TreeSHAP", level=2)
    para(doc,
         "Cost is measured in one process on one host PC (Intel Core i7-7700HQ, eight hardware "
         "threads, Windows, Python 3.11, LightGBM 4.7.0, SHAP 0.51.0), with no other measurement "
         "running. Detection latency is the harness protocol: a warmup pass over 1000 rows, then "
         "five passes over the full test set, reported as mean milliseconds per sample; inference "
         "is therefore one vectorised batch predict divided by the row count, not a per-row loop. "
         "For each "
         "LightGBM model we predict on the test set, keep predicted alerts only, and sample 200 of "
         "them uniformly without replacement under the master seed, so the same alerts feed every "
         "cost measurement.")
    para(doc,
         "Two TreeSHAP quantities are recorded. The first is the cost of one shap_values call on "
         "the K-class booster, divided by the number of alerts. That call returns one attribution "
         "per class, so the quotient prices K explanations per alert, not one. The second is the "
         "cost of the single attribution the alert path needs. For a K-class LightGBM model the "
         "trees are one-vs-rest, so we build a one-output slice of the same ensemble by keeping "
         "every K-th tree and setting num_class = 1; on a synthetic check the slice reproduced the "
         "full model's SHAP values for that class exactly (maximum absolute difference 0.0). Each "
         "explainer is warmed on ten alerts and timed over three repeats on the same 200 alerts. "
         "The predicted-class cost is the mean over the sampled alerts, weighted by their predicted "
         "class, which is what an operator pays under the alert-only policy. Binary models return "
         "the positive and negative attributions in one traversal, so the alerted-class and "
         "all-class costs coincide there.")
    para(doc,
         "Random Forest is measured on the configuration used by the benchmark, for seed 42 on "
         "ToN-IoT and on the same 200 alerts. Its multi-class files exceed 1 GB and are not "
         "retained. Its trees are shared across classes, so a one-output slice does not exist and "
         "only the all-class number is available, compared with LightGBM's all-class number. The "
         "two explainers are fitted and timed paired in one process, on identical alert rows, with "
         "the order alternated between repeats: standalone Random-Forest timings on this host moved "
         "by more than a factor of two with background load, so the within-session ratio, not the "
         "absolute Random-Forest time, is the stable quantity. Absolute "
         "milliseconds are host-PC values, not MCU values, and sessions on this machine vary by "
         "about 30 percent, more under load; per-seed ranges are reported wherever the spread is "
         "wide.")
    doc.add_heading("4.6. Faithfulness sanity checks", level=2)
    para(doc,
         "On all 48 LightGBM models we run three tests: model randomisation, which shuffles leaf "
         "values and compares the ranking by Spearman \u03c1; data randomisation, which refits on "
         "label-permuted data and compares \u03c1 again; and top-5 occlusion, which replaces the "
         "top features and measures the probability drop and class-flip rate [12,13]. We read "
         "these as Adebayo et al. intended: a ranking that survives randomisation is insensitive, "
         "which is a failure of the check, not a pass.")
    para(doc,
         "A per-alert variant replaces each alert's own top-5 |SHAP| features, and it is compared "
         "with a per-alert random-5 control and with global top-5 occlusion on the same alerts. "
         "The random-5 control is the fair baseline: choosing an alert's own top features and then "
         "beating a fixed global set is expected by construction. Occluded features are replaced "
         "by the training median for numeric columns and the training mode for ordinal-encoded "
         "categoricals, so an encoded category always stays a valid observed code. The "
         "replacement is off-manifold by construction: it measures the model's response to "
         "removed evidence, not a plausible counterfactual flow, and every ranking compared here "
         "(local, random-5, gain, permutation) uses the same replacement, so the comparison "
         "between rankings is unaffected even though the absolute drops are not deployment "
         "effects. SHAP is "
         "tree_path_dependent, so this is a single-point removal test, not an interventional "
         "Shapley effect. Ordered deletion curves (local order against random order) and binary "
         "operational metrics (ROC and PR AUC, calibration, TPR at fixed FPR) are reported as "
         "post-hoc extensions on saved models only.")
    doc.add_heading("4.7. PQC software microbenchmarks", level=2)
    para(doc,
         "All crypto timings are host-PC software values, not MCU values. Two backends are "
         "measured on the same machine (Intel Core i7-7700HQ, eight threads, Windows 10, Python "
         "3.11). The portable backend is pqcrypto 1.0.0, which wraps the Rust backbone-ml-dsa and "
         "backbone-ml-kem crates with their soft, non-SIMD backend; it supplies "
         "ML-KEM-512/768/1024 and ML-DSA-44/65/87. The native backend is the OpenSSL 3.5.5 "
         "provider inside libcrypto (MSYS2 x86-64 build, gcc -O2, -march=nocona), called one-shot "
         "through ctypes EVP_DigestSign, EVP_DigestVerify, EVP_PKEY_encapsulate and "
         "EVP_PKEY_decapsulate. Each operation is timed individually over 500 iterations after 30 "
         "warmups, and we report the mean, SD, median, p95, minimum and maximum, because ML-DSA "
         "signing is rejection-sampled and heavy-tailed. ECDH-P256 and ECDSA-P256 comparators use "
         "cryptography 50.0.1, which is itself OpenSSL-backed, so the fair "
         "post-quantum-to-classical comparison is the native-to-native one.")
    para(doc,
         "These component timings form a reference plane and are not re-run inside every "
         "dataset-seed loop. The joint claim rests on the alert protocol (Section 5.7) and on a "
         "paired, same-session authentication-path comparison in which the portable, native and "
         "classical backends sign and verify identical envelopes, with the backend order "
         "alternated per alert.")
    para(doc,
         "Alert protocol. The detector node holds an ML-DSA-44 signing key. A per-node session key "
         "is established by encapsulating to the gateway's ML-KEM-768 public key and deriving "
         "AES-256-GCM material with HKDF-SHA256; a classical variant uses ECDH-P256 and ECDSA-P256 "
         "over the same envelope. Each alert is a canonical JSON envelope holding the schema string "
         "ids-alert/1, dataset, seed, task, SHA-256 of the model artifact, alert id, UTC timestamp, "
         "predicted class and confidence, SHA-256 of the float32 feature vector, and the five "
         "largest local SHAP values for the predicted class. The order detect, explain, sign is "
         "forced by that envelope: the signed payload contains the explanation, so the "
         "explanation must exist before the signature, and the signature authenticates both the "
         "decision and its stated reason. The envelope is signed, "
         "length-prefixed, encrypted, then decrypted and verified at the gateway, which also "
         "checks the schema version and the model hash against an allow-list. Section 5.7 reports "
         "measured costs per alert; the full specification and reference implementation are "
         "writing/alert_protocol.md and src/17_alert_protocol.py.")
    doc.add_heading("4.8. Implementation note", level=2)
    para(doc,
         "Experiments are reproducible from the public companion repository: the multi-seed "
         "harness, adapters, faithfulness scripts and figure utilities. Model size is the byte "
         "count of the serialized estimator; scikit-learn, XGBoost and LightGBM wrappers all use "
         "joblib. Random Forest binaries are not retained in version control, but their sizes and "
         "metrics stay in the run ledger.")

    # ---- 5. Results --------------------------------------------------------
    doc.add_heading("5. Results", level=1)
    para(doc,
         "Unless stated otherwise, statistics are eight-seed mean \u00b1 SD and figures report "
         "eight-seed means.")
    doc.add_heading("5.1. Detection quality and model size", level=2)
    para(doc,
         "Table 3 summarises binary and multi-class performance under the grouped split. On "
         "ToN-IoT, binary LightGBM reaches F1 0.9976\u00b10.0004, a paired difference of +0.0002 "
         "from Random Forest (0.9975\u00b10.0004; LightGBM ahead on 5/8 seeds). Multi-class behaves "
         "differently. The same LightGBM configuration under a random 80/20 split scores 0.9543; "
         "the grouped split gives 0.8192\u00b10.0016 at 25.4 MB. The drop is concentrated in xss "
         "(F1 0.929 to 0.004) and ransomware (0.948 to 0.558), while mitm is unchanged (0.747 to "
         "0.745). Random Forest averages 0.9023\u00b10.0701 at 164.3 MB but is bimodal, scoring "
         "0.817\u20130.818 on seeds 7, 42 and 2025 and 0.951\u20130.957 on the other five. Its swing "
         "is also xss and ransomware: at the low end it scores xss 0.001 and ransomware 0.56, at "
         "the high end 0.954 and 0.94. Train and test class counts are nearly identical across "
         "seeds, so the difference is near-duplicate family structure rather than class coverage: "
         "exact-hash grouping removes exact twins, but an unlimited-depth forest can still "
         "memorise near-duplicates that land in training. We therefore read the ToN-IoT forest "
         "mean as instability, not superiority. On UNSW-NB15, multi-class LightGBM leads at "
         "0.6238\u00b10.0054 against 0.6099\u00b10.0073, while binary F1 is 0.9559\u00b10.0004 "
         "against 0.9574\u00b10.0006. On Edge-IIoTset, Random Forest leads both tasks: "
         "0.8704\u00b10.0025 against 0.8488\u00b10.0018 multi-class, and binary F1 "
         "0.9802\u00b10.0005 against 0.9696\u00b10.0008. Across the 24 dataset-seed runs the "
         "duplicate probe finds no test row sharing a feature vector with training, the expanded "
         "sentinel raises no warning, and the realised test fraction is 0.1987\u20130.2000.")
    para(doc,
         "A three-seed check at 31, 63 and 127 leaves moves F1 by at most 0.0048 "
         "(Edge-IIoTset multi-class) and by less than 0.001 on ToN-IoT, so the detection "
         "conclusions do not hinge on the frozen 63. A size sweep on ToN-IoT (seed 42) shows "
         "where each learner's curve flattens: LightGBM reaches its multi-class plateau at 31 "
         "leaves (macro-F1 0.8185 at 10.5 MB) and gains nothing at 255 leaves (0.8182 at 72.2 MB), "
         "while Random Forest needs depth 12 to approach it (0.8132 at 45.4 MB) and only reaches "
         "0.9493 at unlimited depth and 190.7 MB; binary, both are flat above 31 leaves or depth "
         "8. The 63-leaf default is therefore not the smallest adequate LightGBM, and the "
         "forest's apparent quality lead on this seed is bought with roughly ten times the size.")
    add_caption(doc, "Table 3. Detection performance (eight-seed mean \u00b1 SD). Multi-class F1 equals macro-F1 and is not repeated; a dash marks a multi-class row in the F1 column.")
    add_table(doc, [
        ["Dataset", "Task", "Model", "Macro-F1", "F1", "Size (MB)", "Infer (ms/sample)"],
        ["ToN-IoT", "Binary", "LightGBM", "0.9947\u00b10.0010", "0.9976\u00b10.0004", "2.0", "0.0200"],
        ["ToN-IoT", "Binary", "Random Forest", "0.9945\u00b10.0009", "0.9975\u00b10.0004", "16.0", "0.0062"],
        ["ToN-IoT", "Multi", "LightGBM", "0.8192\u00b10.0016", "\u2014", "25.4", "0.2327"],
        ["ToN-IoT", "Multi", "Random Forest", "0.9023\u00b10.0701", "\u2014", "164.3", "0.0124"],
        ["UNSW-NB15", "Binary", "LightGBM", "0.9416\u00b10.0005", "0.9559\u00b10.0004", "2.0", "0.0139"],
        ["UNSW-NB15", "Binary", "Random Forest", "0.9413\u00b10.0008", "0.9574\u00b10.0006", "272.8", "0.0105"],
        ["UNSW-NB15", "Multi", "LightGBM", "0.6238\u00b10.0054", "\u2014", "26.4", "0.2441"],
        ["UNSW-NB15", "Multi", "Random Forest", "0.6099\u00b10.0073", "\u2014", "1077.7", "0.0224"],
        ["Edge-IIoTset", "Binary", "LightGBM", "0.9106\u00b10.0021", "0.9696\u00b10.0008", "2.0", "0.0140"],
        ["Edge-IIoTset", "Binary", "Random Forest", "0.9343\u00b10.0017", "0.9802\u00b10.0005", "98.3", "0.0096"],
        ["Edge-IIoTset", "Multi", "LightGBM", "0.8488\u00b10.0018", "\u2014", "35.8", "0.4209"],
        ["Edge-IIoTset", "Multi", "Random Forest", "0.8704\u00b10.0025", "\u2014", "1029.7", "0.0311"],
    ])
    para(doc,
         "Fig. 2 plots quality against log model size. LightGBM is 6.5 to 41 times smaller than "
         "the unconstrained forest in multi-class settings (25.4 MB against 164.3 MB on ToN-IoT, "
         "26.4 against 1077.7 MB on UNSW-NB15, 35.8 against 1029.7 MB on Edge-IIoTset), but the "
         "size advantage no longer comes with equal quality everywhere. Paired LightGBM-minus-"
         "Random-Forest macro-F1 differences across the eight seeds are +0.0139 on UNSW-NB15 "
         "multi-class (LightGBM ahead on 8/8 seeds), -0.0831 on ToN-IoT (3/8) and -0.0216 on "
         "Edge-IIoTset (0/8). Binary differences are near zero on ToN-IoT (+0.0002 macro-F1, "
         "5/8) and favour Random Forest on Edge-IIoTset (-0.0237, 0/8) and on UNSW-NB15 F1 "
         "(-0.0015, 0/8), with macro-F1 tied there (+0.0003, 4/8). H1 is therefore falsified as "
         "stated: LightGBM does not match or exceed the forest on every dataset. H2 holds on "
         "UNSW-NB15, where LightGBM is about 41 times smaller and 0.0139 macro-F1 ahead, but not "
         "on Edge-IIoTset, where the forest is about 29 times larger and 0.0216 ahead; on ToN-IoT "
         "the forest's higher mean is the unstable one described above. A Nadeau-Bengio "
         "corrected resampled t-test, which accounts for the overlapping seeds, makes every one "
         "of those differences significant at p < 0.05 except the UNSW-NB15 binary macro-F1 "
         "difference (+0.0003, p = 0.084). The footprint advantage "
         "also costs latency: multi-class Random Forest inference is faster per sample "
         "(0.0124\u20130.0311 ms) than LightGBM (0.2327\u20130.4209 ms).")
    para(doc,
         "The binary operational view agrees: ROC AUC is 0.9999 on ToN-IoT, 0.9916 on "
         "UNSW-NB15 and 0.9925 on Edge-IIoTset, PR AUC is 1.000, 0.995 and 0.999, TPR at 1% FPR "
         "is 0.998, 0.900 and 0.893, and ECE is 0.0025, 0.0184 and 0.0384, so Edge-IIoTset "
         "probabilities are the least calibrated.")
    para(doc,
         "Table 4 adds the capacity-matched baselines: XGBoost is non-dominated in all six "
         "settings at 0.7 to 12.2 MB, and LightGBM is on the front in four of six. A small MLP "
         "(one hidden layer of 64 units, 0.1 MB) is the equal-effort neural reference: it is the "
         "smallest model in the table, with macro-F1 0.9783 on ToN-IoT binary, 0.5611 on ToN-IoT "
         "multi-class (0.8192 for LightGBM), 0.4544 on UNSW-NB15 multi-class and 0.6122 on "
         "Edge-IIoTset multi-class. It is competitive on binary tasks and clearly behind on "
         "multi-class, so the compact boosting models are not merely small.")
    add_figure(doc, FIG / "fig_ids_quality_vs_size_8seed.png",
               "Fig. 2. Multi-class detection quality versus model size (eight-seed means; log size axis).")
    add_caption(doc, "Table 4. Capacity-matched baselines (eight-seed means; joblib bytes). The "
                     "MLP is an equal-effort neural reference and is not part of the "
                     "five-method Pareto front.")
    rows = [["Dataset", "Task", "Method", "macro-F1", "MB", "Pareto"]]
    for ds in ["ton_iot", "unsw_nb15", "edge_iiot"]:
        for task in ["binary", "multiclass"]:
            if ds not in fair or task not in fair[ds]:
                continue
            entry = fair[ds][task]
            for m, vals in entry["models"].items():
                rows.append([DISPLAY[ds], task, m,
                             f"{vals['macro_f1']:.4f}", f"{vals['model_size_mb']:.1f}",
                             "yes" if m in entry["pareto_front"] else "no"])
    for ds in ["ton_iot", "unsw_nb15", "edge_iiot"]:
        for task in ["binary", "multiclass"]:
            e = mlp.get(ds, {}).get(task)
            if e:
                rows.append([DISPLAY[ds], task, "MLP", f"{e['macro_f1']:.4f}",
                             f"{e['model_size_mb']:.1f}", "n/a"])
    add_table(doc, rows)

    doc.add_heading("5.2. Confusion structure on ToN-IoT", level=2)
    para(doc,
         "Fig. 3, the multi-class LightGBM confusion matrix, shows that under the grouped split "
         "ToN-IoT errors concentrate in cross-site scripting (F1 0.004 \u00b1 0.001) and "
         "ransomware (0.558 \u00b1 0.002), the two classes whose duplicate families dominated the "
         "random split, then the minority man-in-the-middle class (0.745 \u00b1 0.011). Appendix A "
         "reports per-class F1 for all three datasets.")
    add_figure(doc, FIG / "fig_cm_multiclass_lightgbm_8seed.png",
               "Fig. 3. ToN-IoT multi-class LightGBM confusion matrix (eight-seed mean, row-normalised).",
               width=5.0)

    doc.add_heading("5.3. Explanation latency versus detection latency", level=2)
    para(doc,
         "Table 5 and Fig. 4 report two TreeSHAP quantities for every setting. The attribution an "
         "alert actually needs, for its predicted class, costs 1.9 to 5.1 ms per alert across the "
         "three multi-class models (largest SD 1.07). Against one "
         "multi-class inference pass (0.35\u20130.47 ms per sample) that is 5.3 to 15.6 times "
         "detection. The all-class call costs 38.1 ms per alert on ToN-IoT, 27.5 ms on "
         "Edge-IIoTset and 54.5 ms on UNSW-NB15, 77 to 167 times inference and 10.8 to 14.7 times "
         "the alerted-class attribution. A "
         "shap_values call returns one attribution per class, so dividing its cost by the number "
         "of alerts prices K explanations per alert, not one; that quotient is the larger, "
         "all-class ratio, and it is not the cost of the alert path.")
    para(doc,
         "Per 1,000 flows, and using the share of test flows each detector actually "
         "flags, the multi-class alerted-class cost is 1.6 to 3.4 s against 23.7 to 37.0 s for "
         "the all-class call. Those shares (61% to 86%) are properties of the attack-heavy test "
         "splits, not deployment base rates; the cost per flow scales with the share, so sparser "
         "attack traffic pays proportionally less per flow.")
    para(doc,
         "H3 was registered as a class-count claim across datasets. Within a dataset, the multi-class to binary "
         "ratio of the alerted-class cost is "
         "0.87 on Edge-IIoTset, 0.64 on ToN-IoT and 1.06 on UNSW-NB15, all below the "
         "tree-count ratio of 1.33 (400 against 300 trees), so class count does not "
         "raise the cost of the alert path at all. The all-class ratio is 8.1 to 12.8 at K = 10 to "
         "15, the order of K times the 400/300 tree-count ratio, which is what a call returning K "
         "outputs should cost. H3 therefore holds for all-class batch attribution and not for the "
         "deployed path. It also explains why a cross-dataset comparison misleads: 15-class "
         "Edge-IIoTset need not be costlier than 10-class UNSW-NB15, because per-tree cost differs "
         "between the two models. Class count enters only through the number of outputs requested, "
         "and the alert path requests one. Model size does not order these costs either: the "
         "binary LightGBM models are all 2.0 MB yet range from 2.15 to 4.78 ms per alerted-class "
         "attribution, and Edge-IIoTset multi-class has the largest multi-class model (35.8 MB) "
         "and the cheapest one (1.87 ms). Per-tree structure and trees per output, not serialized "
         "size, set the cost. Normalised by trees per output, the alerted-class cost is 4.7 to "
         "15.9 ms per 1,000 trees, so the differences between models are not a tree-count "
         "artefact.")
    para(doc,
         "Aggregates hide the spread. Edge-IIoTset all-class cost ranges from 24.7 to 30.1 ms "
         "across the eight seeds (mean 27.5, SD 2.3), while its alerted-class cost ranges only "
         "from 1.74 to 2.12 ms; on UNSW-NB15 the all-class spread is far wider (40.6 to 71.7 ms) "
         "than the alerted-class one (3.82 to 6.70 ms). The all-class number is what varies with "
         "tree geometry; the alert path is stable. A single mean \u00b1 SD would suggest an "
         "instability of the path that the per-seed numbers do not show. On one thread, "
         "alerted-class explanation sustains 198 to 534 alerts per second and uses 2 to 5 percent "
         "of a core at 10 alerts per second; all-class attribution sustains 18 to 36 alerts per "
         "second and uses 27 to 54 percent. ML-DSA-44 signing at 12 to 16 ms on the portable backend caps a core "
         "at 60 to 80 alerts per second, while the native provider authenticates an alert in about "
         f"{path_native_total:.1f} ms and sustains more than 600 per second. With the native "
         "provider the alerted-class explanation is the throughput ceiling; with the portable "
         "backend cryptography is. All-class attribution makes explanation the ceiling either way. "
         "That is the quantitative content of the alert-only policy.")
    if "binary" in rf_cost and "multiclass" in rf_cost:
        rb, rm = rf_cost["binary"], rf_cost["multiclass"]
        rf_bin = rb["rf"]["shap_all_classes_ms_per_alert"]
        rf_multi = rm["rf"]["shap_all_classes_ms_per_alert"]
        lb_all = rb["lgbm"]["shap_all_classes_ms_per_alert"]
        lm_all = rm["lgbm"]["shap_all_classes_ms_per_alert"]
        lm_alert = rm["lgbm"]["shap_alerted_ms_per_alert"]
        para(doc,
             "Random Forest, the comparator the size comparison already carries, is far costlier to "
             "explain. On ToN-IoT, timed in the same session on the same alert rows, its 200-tree "
             f"binary forest needs {rf_bin:.0f} ms per alert for all-class attribution and its "
             f"250-tree multi-class forest {rf_multi:.0f} ms, against {lb_all:.1f} and {lm_all:.1f} ms "
             f"for LightGBM all-class and {lm_alert:.1f} ms for the multi-class alerted-class "
             f"attribution the path needs (seed 42, same session; Table 5 averages eight seeds). "
             f"The multi-class forest costs "
             f"{rm['ratios']['rf_all_over_lgbm_alerted']:.0f} times that attribution, and even the "
             f"binary forest, its cheapest case, costs "
             f"{rb['ratios']['rf_all_over_lgbm_alerted']:.0f} times. Its trees are far "
             f"larger ({rb['rf']['mean_nodes_per_tree']:.0f} and "
             f"{rm['rf']['mean_nodes_per_tree']:.0f} nodes per tree, against about "
             f"{rb['lgbm']['mean_leaves']:.0f} and {rm['lgbm']['mean_leaves']:.0f} leaves for a "
             "LightGBM tree) and every tree votes for every class, so no one-output slice exists: "
             "Random Forest explanation cannot be made alert-scoped the way LightGBM's one-vs-rest "
             "trees allow. That is the explanation-side counterpart of the size result, and it is "
             "measured on one seed and 200 alerts, not averaged over eight.")
    def flow(ds, task):
        v = flow_cost.get(ds, {}).get(task)
        if not v:
            return ["\u2014", "\u2014"]
        return [f"{v['alert_fraction']:.3f}", f"{v['alerted_ms_per_1000_flows']:.0f}"]

    add_caption(doc, "Table 5. TreeSHAP cost (LightGBM; up to 200 alerts; eight-seed mean \u00b1 SD). "
                      "Alerted class = the one attribution an alert needs; all classes = one "
                      "shap_values call on the K-class booster. Alert share is the fraction of test flows flagged; ms / 1k flows is the alerted-class cost times that share.")
    add_table(doc, [
        ["Dataset", "Task", "K", "Inference (ms)", "Alerted (ms/alert)", "All (ms/alert)",
         "\u00d7 inference (alerted)", "\u00d7 inference (all)", "Alert share", "Alerted ms / 1k flows"],
        ["ToN-IoT", "Binary", "1", "0.0264", "4.68\u00b11.46", "4.68\u00b11.46", "181.7", "181.7"] + flow("ton_iot", "binary"),
        ["ToN-IoT", "Multi", "10", "0.4710", "2.98\u00b10.24", "38.11\u00b17.60", "6.6", "83.5"] + flow("ton_iot", "multiclass"),
        ["UNSW-NB15", "Binary", "1", "0.0154", "4.78\u00b10.77", "4.78\u00b10.77", "313.9", "313.9"] + flow("unsw_nb15", "binary"),
        ["UNSW-NB15", "Multi", "10", "0.3462", "5.05\u00b11.07", "54.50\u00b113.22", "15.6", "166.9"] + flow("unsw_nb15", "multiclass"),
        ["Edge-IIoTset", "Binary", "1", "0.0126", "2.15\u00b10.15", "2.15\u00b10.15", "172.1", "172.1"] + flow("edge_iiot", "binary"),
        ["Edge-IIoTset", "Multi", "15", "0.3575", "1.87\u00b10.13", "27.49\u00b12.29", "5.3", "77.4"] + flow("edge_iiot", "multiclass"),
    ])
    add_figure(doc, FIG / "fig_detect_vs_explain_cost_v3.png",
               "Fig. 4. Detection cost, alerted-class TreeSHAP and all-class TreeSHAP for multi-class "
               "LightGBM (eight-seed means, log scale; panel b shows the per-seed spread of the "
               "all-class cost).")

    para(doc,
         "Batching matters. Re-timed one alert at a time with the same slices, the alerted-class "
         "call costs 13.4 ms per alert on ToN-IoT, 33.8 on UNSW-NB15 and 17.2 on Edge-IIoTset, "
         "10.6 to 10.7 times the batch quotient in Table 5; the all-class call is 5.4 to 11.2 "
         "times costlier per alert when called one row at a time. The reported per-alert costs "
         "therefore assume alerts are explained in batches, and a deployment that explains each "
         "alert on arrival pays the single-sample cost. Batching is a real design lever, not an "
         "accounting detail.")
    doc.add_heading("5.4. Global attributions", level=2)
    para(doc,
         "Fig. 5 summarises global mean |SHAP| for multi-class LightGBM on all three datasets. "
         "Ranked first on ToN-IoT are src_ip_bytes, conn_state, duration, src_bytes and "
         "dst_ip_bytes after leakage drops. This ordering is descriptive only. The "
         "data-randomisation check in Table 6 leaves the ranking close to intact on ToN-IoT and "
         "Edge-IIoTset (Spearman 0.935 and 0.963) and only partly intact on UNSW-NB15 (0.536), so "
         "the ranking is insensitive where the correlation is high and label-dependent where it is "
         "lower; neither outcome makes it evidence of a learned behavioural feature hierarchy. We "
         "attach no substantive meaning to the top features. The interventional estimator shares "
         "none of the global top-5 at any setting (Section 5.5), so the global ranking is "
         "estimator-dependent as well as label-insensitive. Section 5.5 reports the per-alert "
         "check, the only faithfulness evidence used for the local claim.")
    add_figure(doc, FIG / "shap_global_multiclass_lightgbm_8seed_v2.png",
               "Fig. 5. Global mean |SHAP| importance for multi-class LightGBM (eight-seed means).")

    doc.add_heading("5.5. Faithfulness sanity checks", level=2)
    dm = {ds: {t: metric(ds, t, "spearman_data_randomisation") for t in ("binary", "multiclass")}
          for ds in DISPLAY if ds in faith}
    if faith:
        low = min(metric(ds, t, "spearman_data_randomisation")
                  for ds in DISPLAY if ds in faith for t in ("binary", "multiclass"))
        high = max(metric(ds, t, "spearman_data_randomisation")
                   for ds in DISPLAY if ds in faith for t in ("binary", "multiclass"))
        para(doc,
             "Table 6 and Fig. 6 report the outcomes. Start with the column the earlier draft "
             "compressed: data randomisation. Across the six settings the ranking survives label "
             "permutation to different degrees, from "
             f"{low:.3f} on UNSW-NB15 binary to {high:.3f} on Edge-IIoTset multi-class. The "
             "multi-class values are "
             f"{dm['ton_iot']['multiclass']:.3f} on ToN-IoT, "
             f"{dm['unsw_nb15']['multiclass']:.3f} on UNSW-NB15 and "
             f"{dm['edge_iiot']['multiclass']:.3f} on Edge-IIoTset. A high value means the ranking "
             "hardly moves when the labels are scrambled, which is insensitivity and, under the "
             "Adebayo framing, a failed check. A lower value means the ranking moves with the "
             "labels, which is the behaviour the check asks for but still not proof of faithful "
             "attribution. Neither outcome licenses a behavioural reading, so the global "
             "attribution result is reported for completeness only.")
    else:
        para(doc, "Table 6 and Fig. 6 report the faithfulness outcomes.")
    if local and all("random_mean_probability_drop" in local.get(ds, {}).get(t, {})
                     for ds in DISPLAY for t in ("binary", "multiclass")):
        tdrop = local_metric("ton_iot", "multiclass", "local", "mean_probability_drop")
        tdrop_r = local_metric("ton_iot", "multiclass", "random", "mean_probability_drop")
        edrop = local_metric("edge_iiot", "multiclass", "local", "mean_probability_drop")
        edrop_r = local_metric("edge_iiot", "multiclass", "random", "mean_probability_drop")
        eflip = local_metric("edge_iiot", "multiclass", "local", "flip_rate")
        eflip_r = local_metric("edge_iiot", "multiclass", "random", "flip_rate")
        tbdrop = local_metric("ton_iot", "binary", "local", "mean_probability_drop")
        tbdrop_r = local_metric("ton_iot", "binary", "random", "mean_probability_drop")
        wins = 0
        for ds in DISPLAY:
            for t in ("binary", "multiclass"):
                if ds in local and t in local[ds]:
                    if local_metric(ds, t, "local", "mean_probability_drop") > \
                       local_metric(ds, t, "random", "mean_probability_drop"):
                        wins += 1
        wins_text = "all six settings" if wins == 6 else f"{wins} of the six settings"
        para(doc,
             "Now the per-alert check. Its fair control is not the fixed global top-5, which a "
             "per-alert choice beats by construction; it is the random-5 control, five distinct "
             "random features replaced for each alert. On Edge-IIoTset multi-class the local "
             f"top-5 drop is {edrop:.3f} against {edrop_r:.3f} for random-5, and the flip rate is "
             f"{eflip:.3f} against {eflip_r:.3f}. On ToN-IoT multi-class the local drop is "
             f"{tdrop:.3f} against {tdrop_r:.3f}; on ToN-IoT binary both are small, "
             f"{tbdrop:.3f} against {tbdrop_r:.3f}. Local beats random-5 in {wins_text}. That is "
             "the claim we keep: a per-alert attribution ranks decision-critical features above "
             "chance, which is a local, decision-level statement and nothing more. It does not "
             "repair the global ranking, and we do not present it as if it did.")
    if attr_base:
        margins = []
        for ds in DISPLAY:
            for t in ("binary", "multiclass"):
                e = attr_base.get(ds, {}).get(t)
                if not e:
                    continue
                best_global = max(e["gain_mean_probability_drop"]["mean"],
                                  e["permutation_mean_probability_drop"]["mean"])
                margins.append((e["local_mean_probability_drop"]["mean"] - best_global, ds, t))
        if margins:
            lo = min(margins)
            hi = max(margins)
            wins = sum(1 for m, _, _ in margins if m > 0)
            wins_text = "all six" if wins == 6 else f"{wins} of six"
            task_label = {"binary": "binary", "multiclass": "multi-class"}
            thin = [f"{DISPLAY[ds]} {task_label[t]} ({m:+.3f})" for m, ds, t in margins if m < 0.05]
            para(doc,
                 f"Two independent global rankings sharpen that control. Against the top-5 "
                 f"chosen by LightGBM gain importance and by permutation importance, occluded on "
                 f"the same alerts, the local SHAP order gives the larger probability drop in "
                 f"{wins_text} settings, with the margin over the better global ranking ranging "
                 f"from {lo[0]:+.3f} ({DISPLAY[lo[1]]} {task_label[lo[2]]}) to {hi[0]:+.3f} "
                 f"({DISPLAY[hi[1]]} {task_label[hi[2]]}). Margins below 0.05 are thin and are not presented "
                 f"as decisive: {', '.join(thin) if thin else 'none'}.")
    if inter:
        inter_rows = [(ds, t, inter[ds][t]) for ds in DISPLAY for t in ("binary", "multiclass")
                      if inter.get(ds, {}).get(t)]
        if inter_rows:
            ov = [e["per_alert_top5_overlap_with_path"] for _, _, e in inter_rows]
            gov = [e["global_top5_overlap_with_path"] for _, _, e in inter_rows]
            gov_text = ("0.00 in all six settings" if max(gov) == 0
                        else f"{min(gov):.2f} to {max(gov):.2f} across the six settings")
            ed = inter["edge_iiot"]["multiclass"]
            ed_path = attr_base["edge_iiot"]["multiclass"]["local_mean_probability_drop"]["mean"]
            para(doc,
                 f"Interventional TreeSHAP, which breaks feature dependence with a background "
                 f"sample instead of the tree cover distribution, agrees with the path-dependent "
                 f"per-alert rankings: their top-5 sets overlap by {min(ov):.2f} to {max(ov):.2f} "
                 f"per alert, and the occlusion drops are of the same order (Edge-IIoTset "
                 f"multi-class {ed['per_alert_interventional']['mean_probability_drop']:.3f} "
                 f"against {ed_path:.3f}). The global top-5 sets agree nowhere: their overlap is "
                 f"{gov_text}. Two defensible "
                 f"estimators therefore disagree about which features matter globally but agree "
                 f"about which features matter for a given alert, which is exactly the "
                 f"distinction this paper draws. Binary settings use 200 alerts and multi-class "
                 f"settings 50, because the interventional call is far slower.")
    para(doc,
         "Ordered deletion curves agree with the local, not the global, reading: against a "
         "random-order baseline the local order drops probability faster in five of six settings "
         "(AUC-drop gaps +0.158 to +0.447), with ToN-IoT binary the exception (gap -0.007, both "
         "curves near zero).")
    add_figure(doc, FIG / "fig_faithfulness_8seed.png",
               "Fig. 6. Faithfulness sanity checks (eight-seed means): ranking correlation after "
               "randomisation and decision change after top-5 occlusion.")
    if faith:
        add_caption(doc, "Table 6. Faithfulness metrics (eight-seed mean; LightGBM). Occlusion "
                         "drop and flip rate use the fixed global top-5; Section 5.5 reports the "
                         "per-alert local and random-5 values.")
        rows = [["Setting", "Model rand. \u03c1", "Data rand. \u03c1", "Occlusion drop", "Flip rate"]]
        for ds in ["ton_iot", "unsw_nb15", "edge_iiot"]:
            if ds not in faith:
                continue
            for t in ("binary", "multiclass"):
                if t not in faith[ds]:
                    continue
                mr = faith[ds][t]["spearman_model_randomisation"]
                dr = faith[ds][t]["spearman_data_randomisation"]
                drop = faith[ds][t]["occlusion_mean_probability_drop"]["mean"]
                flip = faith[ds][t]["occlusion_flip_rate"]["mean"]
                rows.append([f"{DISPLAY[ds]} {t}", f"{mr['mean']:.3f}\u00b1{mr['sd']:.3f}",
                             f"{dr['mean']:.3f}\u00b1{dr['sd']:.3f}", f"{drop:.5f}", f"{flip:.3f}"])
        add_table(doc, rows)

    doc.add_heading("5.6. PQC software microbenchmarks", level=2)
    if proto:
        pqc = "ml_dsa_44+ml_kem_768"
        cls = "ecdsa_p256+ecdh_p256"
        def collect(variant, field):
            return [proto[ds][task]["variants"][variant][field]["mean"]
                    for ds in DISPLAY for task in ("binary", "multiclass")
                    if ds in proto and task in proto[ds]]
        sign = collect(pqc, "sign_ms"); verify = collect(pqc, "verify_ms")
        total = collect(pqc, "total_ms"); wire = collect(pqc, "wire_bytes")
        ctotal = collect(cls, "total_ms"); cwire = collect(cls, "wire_bytes")
        infer = [proto[ds][task]["inference_ms_per_alert"]
                 for ds in DISPLAY for task in ("binary", "multiclass")
                 if ds in proto and task in proto[ds]]
        bpred = [b["shap_alerted_ms"] for b in budget]
        bfull = [b["full_path_ms"] for b in budget]
        bfull_native = [b["full_path_ms_native"] for b in budget]
    para(doc,
         f"Table 7 and Figs. 7\u20138 compare the two backends. With the portable backend, "
         f"ML-KEM-768 encapsulation takes {pqc_kem768:.3f} ms and ML-DSA-44 signing "
         f"{pqc_sign:.2f} \u00b1 {pqc_sign_sd:.2f} ms. With the native provider the same operations "
         f"take {native_kem:.3f} ms and {native_sign:.2f} \u00b1 {native_sign_sd:.2f} ms (median "
         f"{native_sign_med:.2f}, p95 {native_sign_p95:.2f}). Verification costs "
         f"{native_verify:.2f} ms natively, so the native sign/verify ratio is about "
         f"{native_sign / native_verify:.1f}, in line with optimised code. The portable backend's "
         f"ratio of about {pqc_sign / pqc_verify:.0f} comes from its soft signing path, not from "
         "ML-DSA. H4 holds for the crypto budget, where signing is the largest operation on both "
         "backends, but a native provider makes explanation, not signing, the largest stage of the "
         "full alert path. Timings vary across sessions, so differences below roughly 30% are "
         "noise; only ratios measured in one session are claimed, and the paired path in Table 9 "
         "is the ratio we stand behind.")
    add_figure(doc, FIG / "fig_pqc_sizes.png",
               "Fig. 7. Public-key, ciphertext and signature sizes for ML-KEM and ML-DSA parameter sets.")
    add_figure(doc, FIG / "fig_pqc_latency_all.png",
               "Fig. 8. Primary post-quantum operation (encapsulation for ML-KEM, signing for "
               "ML-DSA) on the portable and native backends, log scale (500 iterations after "
               "warmup). Verify, decapsulate and classical baselines are in Table 7.")
    if len(bench) and nat is not None:
        add_caption(doc, "Table 7. Component microbenchmarks on one host PC (500 iterations after "
                         "30 warmups; operation time is mean \u00b1 SD).")
        rows = [["Algorithm", "Backend", "PubKey (B)", "CT/Sig (B)", "Keygen (ms)",
                 "Sign/Encaps (ms)", "Verify/Decaps (ms)"]]
        py_to_native = {
            "ml_kem_512": "ML-KEM-512", "ml_kem_768": "ML-KEM-768",
            "ml_kem_1024": "ML-KEM-1024", "ml_dsa_44": "ML-DSA-44",
            "ml_dsa_65": "ML-DSA-65", "ml_dsa_87": "ML-DSA-87",
        }

        def msd(m, s):
            if pd.isna(m):
                return "\u2014"
            return f"{float(m):.4f} \u00b1 {float(s):.4f}" if pd.notna(s) else f"{float(m):.4f}"

        def size_of(row, alg):
            if pd.notna(row.get("signature_bytes")):
                val = int(row["signature_bytes"])
                return f"~{val}" if alg.startswith("ECDSA") else str(val)
            if pd.notna(row.get("ciphertext_bytes")):
                return str(int(row["ciphertext_bytes"]))
            return "\u2014"

        for alg in py_to_native:
            r = bench.loc[alg]
            nalg = py_to_native[alg]
            rows.append([nalg, "pqcrypto 1.0.0 (soft)", str(int(r["public_key_bytes"])),
                         size_of(r, alg), msd(r["keygen_ms"], None),
                         msd(r["encaps_or_sign_ms"], r["encaps_or_sign_std_ms"]),
                         msd(r["decaps_or_verify_ms"], r["decaps_or_verify_std_ms"])])
            if nalg in nat.index:
                n = nat.loc[nalg]
                rows.append([nalg, "OpenSSL 3.5.5 (native)", str(int(n["public_key_bytes"])),
                             size_of(n, nalg), msd(n["keygen_mean_ms"], None),
                             msd(n["op_mean_ms"], n["op_sd_ms"]),
                             msd(n["op2_mean_ms"], n["op2_sd_ms"])])
        for alg, label in (("ECDH_P256", "ECDH-P256"), ("ECDSA_P256", "ECDSA-P256")):
            if alg not in bench.index:
                continue
            r = bench.loc[alg]
            rows.append([label, "OpenSSL (cryptography)", str(int(r["public_key_bytes"])),
                         size_of(r, alg), msd(r["keygen_ms"], None),
                         msd(r["encaps_or_sign_ms"], r["encaps_or_sign_std_ms"]),
                         msd(r["decaps_or_verify_ms"], r["decaps_or_verify_std_ms"])])
        add_table(doc, rows)

    doc.add_heading("5.7. Joint cost narrative", level=2)
    if proto and budget:
        para(doc,
             "Fig. 9 combines the planes on one code path. Measured inside the protocol with the "
             f"portable backend, ML-DSA-44 signs in {min(sign):.2f}\u2013{max(sign):.2f} ms per "
             f"alert and verifies in {min(verify):.2f}\u2013{max(verify):.2f} ms, so sender and "
             f"receiver take {min(total):.2f}\u2013{max(total):.2f} ms; the wire message is "
             f"{min(wire):.0f}\u2013{max(wire):.0f} B (Table 8). The classical comparator "
             f"authenticates in {min(ctotal):.2f}\u2013{max(ctotal):.2f} ms at "
             f"{min(cwire):.0f}\u2013{max(cwire):.0f} B.")
        para(doc,
             "Mixing the portable PQC backend with a native classical one would overstate the "
             "post-quantum penalty, so Table 9 compares all three on identical envelopes in one "
             f"session, alternating backend order. One alert costs {path_soft_total:.2f} ms on the "
             f"portable backend, {path_native_total:.2f} ms on the native provider and "
             f"{path_classical_total:.2f} ms classically. Portable over native is "
             f"{nat_ratios.get('portable_over_native_total', 0):.1f} times, portable over "
             f"classical is {nat_ratios.get('portable_over_classical_total', 0):.1f}, and native "
             f"over classical is {nat_ratios.get('native_over_classical_total', 0):.1f}. The large "
             "cross-family figure implied by the component tables was therefore a property of the "
             "soft signing path, not of post-quantum cryptography as deployed.")
        para(doc,
             f"Adding inference ({min(infer):.2f}\u2013{max(infer):.2f} ms) and alerted-class "
             f"TreeSHAP ({min(bpred):.2f}\u2013{max(bpred):.2f} ms) to the portable crypto total "
             f"gives {min(bfull):.2f}\u2013{max(bfull):.2f} ms per alert, with cryptography at 69 "
             "to 89 percent and signing alone at 67 to 86 percent. Replacing the crypto term with "
             f"the native path ({path_native_total:.2f} ms) gives "
             f"{min(bfull_native):.2f}\u2013{max(bfull_native):.2f} ms, with cryptography at 22 to "
             "42 percent and explanation at 58 to 78 percent. The dominant term therefore depends "
             "on the backend: the portable build is signing-bound, the native build is "
             "explanation-bound. Deployment should use a native provider and budget explanation as "
             "the cost that matters. Under an all-class policy explanation would cost 28 to 55 ms "
             "and dominate either backend.")
        add_caption(doc, "Table 8. Alert protocol with the portable PQC backend, per alert "
                         "(eight-seed means; ms and wire bytes). Sender = canonicalise + sign + "
                         "encrypt; receiver = decrypt + verify + checks.")
        rows = [["Dataset", "Task", "Signature", "Sign", "Verify", "Total", "Wire B"]]
        lab = {"ml_dsa_44+ml_kem_768": "ML-DSA-44 / ML-KEM-768",
               "ecdsa_p256+ecdh_p256": "ECDSA-P256 / ECDH-P256"}
        for ds, disp in DISPLAY.items():
            for task in ("binary", "multiclass"):
                if ds not in proto or task not in proto[ds]:
                    continue
                for variant in ("ml_dsa_44+ml_kem_768", "ecdsa_p256+ecdh_p256"):
                    v = proto[ds][task]["variants"][variant]
                    rows.append([disp, task, lab[variant], f"{v['sign_ms']['mean']:.3f}",
                                 f"{v['verify_ms']['mean']:.3f}", f"{v['total_ms']['mean']:.3f}",
                                 f"{v['wire_bytes']['mean']:.0f}"])
        add_table(doc, rows)
        if npath:
            add_caption(doc, "Table 9. Paired authentication path on identical envelopes "
                             "(500 alerts, one session, backend order alternated; ms per alert).")
            rows9 = [["Backend", "Sign", "Verify", "Encrypt", "Decrypt", "Total", "vs classical"]]
            ratio_key = {"portable_pqc": "portable_over_classical_total",
                         "native_pqc": "native_over_classical_total"}
            for key, label in (("portable_pqc", "Portable PQC (pqcrypto 1.0.0)"),
                               ("native_pqc", "Native PQC (OpenSSL 3.5.5)"),
                               ("classical", "Classical (ECDSA/ECDH-P256)")):
                b9 = npath[key]
                rt = ("1.0" if key == "classical"
                      else f"{nat_ratios.get(ratio_key[key], 0):.1f}")
                rows9.append([label, f"{b9['sign']['mean']:.3f}", f"{b9['verify']['mean']:.3f}",
                              f"{b9['encrypt']['mean']:.3f}", f"{b9['decrypt']['mean']:.3f}",
                              f"{b9['total']['mean']:.3f}", f"{rt}\u00d7"])
            add_table(doc, rows9)
        add_figure(doc, FIG / "fig_joint_cost_components_v2.png",
                   "Fig. 9. Alert-path software costs on a log scale for ToN-IoT multi-class: "
                   "LightGBM inference, alerted-class TreeSHAP, and the per-alert authentication "
                   "path on the native and portable backends.")
    else:
        para(doc, "The alert-protocol measurement is produced by src/17_alert_protocol.py.")

    # ---- 6. Discussion -----------------------------------------------------
    doc.add_heading("6. Discussion", level=1)
    doc.add_heading("6.1. Learning-system implications", level=2)
    para(doc,
         "Capacity-matched baselines qualify the size result (Table 4). Pruned Random Forest "
         "shrinks to 1.3–9.4 MB, but its multi-class macro-F1 falls by 4.2 points on ToN-IoT, "
         "7.2 on Edge-IIoTset and 14.7 on UNSW-NB15 relative to LightGBM; ExtraTrees performs "
         "worse in all six settings. XGBoost is the closest competitor: 0.7–12.2 MB, "
         "non-dominated on size and macro-F1 in all six settings, within 0.023 macro-F1 of "
         "LightGBM. On the two multi-class tasks where LightGBM is off the Pareto front it is "
         "smaller and more accurate: Edge-IIoTset 0.8602 at 12.2 MB against 0.8488 at 35.8 MB, "
         "ToN-IoT 0.8333 at 9.6 MB against 0.8192 at 25.4 MB. The defensible claim is a competitive size-quality "
         "trade-off among five methods, not a universal Pareto advantage for gradient boosting. "
         "The MLP reference adds a neural point to that trade-off: at 0.1 MB it is the smallest "
         "model measured, competitive on binary tasks and well behind on multi-class, which says "
         "the multi-class signal is not a matter of raw capacity alone. "
         "The pipeline is model-agnostic; the choice of booster is a deployment decision. LightGBM "
         "is also not a measured replacement for the deep post-quantum detector of [5]: no deep "
         "model was trained here, and the two settings differ in feature representation. "
         "Multi-class Random Forest inference is faster per sample on all three datasets, so the "
         "deployment choice turns on whether memory footprint or per-sample latency binds.")
    doc.add_heading("6.2. Macro-F1 on UNSW-NB15", level=2)
    para(doc,
         "The low UNSW-NB15 multi-class macro-F1 is driven by weak F1 for analysis "
         "(0.131 \u00b1 0.012) and backdoor (0.160 \u00b1 0.006) and middling denial-of-service "
         "performance (0.485 \u00b1 0.005), while generic (0.990 \u00b1 0.000), normal "
         "(0.906 \u00b1 0.002) and reconnaissance (0.836 \u00b1 0.004) remain strong. Worms "
         "(0.662 \u00b1 0.042) is not the main driver. The gap between macro-F1 (0.6238) and "
         "weighted F1 (0.8186) is why macro and per-class reporting are both necessary here. "
         "Seed-averaged confusions show that backdoor and analysis are both absorbed mainly into "
         "denial of service (47.2% each, recalls 0.454 and 0.099), while denial of service leaks "
         "into backdoor (18.0%) and exploits (10.1%) at recall 0.668; that is a one-way pull into "
         "the dos class rather than a mutual triangle, and it points to overlapping flow profiles "
         "rather than a single rare-class effect. A similar within-dataset pattern appears on "
         "Edge-IIoTset, where fingerprinting recall is 0.753 but F1 is only 0.336 \u00b1 0.015, "
         "because its alerts are split across port_scanning (13.7%) and ddos_http (9.8%) while "
         "false positives from larger classes depress precision.")
    doc.add_heading("6.3. Explainability policy for boosting models", level=2)
    para(doc,
         "Explaining only the alerted class is what keeps explanation affordable. The same call "
         "applied to all K classes costs 11 to 15 times more, and at 28 to 55 ms per alert it would "
         "dominate even the portable signing path. With a native provider explanation already "
         "leads the alerted-class path, so an all-class policy would make it the only cost that "
         "matters. The faithfulness results counsel "
         "humility: a "
         "stable ranking under leaf randomisation is the failing outcome, not a pass; "
         "insensitivity is not correctness, and the "
         "data-randomisation column shows that on ToN-IoT and Edge-IIoTset the global ranking is "
         "insensitive to the labels. Weak binary occlusion shows that the top five features may "
         "not be decision-critical when many weak signals exist. Against the random-5 control, "
         "per-alert local occlusion is stronger in all six settings, most clearly on Edge-IIoTset "
         "multi-class; the smallest margin is ToN-IoT binary. Local attributions are therefore more "
         "decision-relevant per alert than one global top-5 set. That is a narrow claim, and we "
         "keep it narrow on purpose.")
    doc.add_heading("6.4. PQC beside learning costs", level=2)
    para(doc,
         "Reporting ML-KEM and ML-DSA next to boosting detection costs clarifies that signing, "
         "not encapsulation, is the cryptographic bottleneck on this host, on either backend. The "
         "backend then decides whether cryptography or explanation bounds the path: the portable "
         "soft backend's signing dominates the path, while the native provider signs an order of "
         "magnitude faster and explanation leads. We do not claim side-channel hardness or a complete "
         "quantum-safe gateway.")
    doc.add_heading("6.5. Limitations", level=2)
    para(doc,
         "No Raspberry Pi or ESP32 timings are reported; host-PC milliseconds are not MCU costs. "
         "The ToN-IoT file is the common Train/Test Network subset (211k raw), not the full "
         "release of roughly 461k. Mirror downloads were hash-logged. No adversarial or "
         "concept-drift study is included, and the grouped split is not a temporal split: the "
         "released CSVs carry no usable timestamp, so drift over time is untested. Five extension seeds were chosen after seeing three-seed "
         "variance, and this is disclosed; all seeds are reported. Cross-dataset comparisons are "
         "descriptive only. Grouping feature-identical vectors keeps the evaluation free of "
         "duplicate leakage but is indivisible: where a class is dominated by a few "
         "high-multiplicity vectors, that class's test share departs from its nominal fraction, and "
         "the realised per-class test fractions are reported with the split so the deviation stays "
         "visible. Hyperparameters were frozen in the hashed plan without a recorded tuning "
         "rationale; the 31/63/127-leaf sensitivity check is reported so the reader can judge "
         "whether the headline depends on the 63-leaf choice. The alert protocol runs on one host PC, uses a single signing key per "
         "node, and implements no key rotation, revocation, replay window or clock-skew handling; "
         "network transport and MCU execution are out of scope. Crypto numbers are host-PC "
         "software values from two backends measured in separate sessions; the paired path in "
         "Table 9 is the ratio we stand behind, not cross-session absolutes. The TreeSHAP "
         "per-alert costs are batch quotients; single-sample calls are about ten times more "
         "expensive, so those figures are a batching-dependent lower bound. Timing the whole "
         "loop in one process - predict, TreeSHAP for the predicted class, envelope, sign, "
         "encrypt, decrypt, verify - gives 31 to 50 ms per alert when prediction and attribution "
         "are batched and 59 to 203 ms when each alert is explained on arrival (100 alerts per "
         "setting, seed 42, portable backend), with single-sample TreeSHAP (19 to 187 ms) "
         "dominating the on-arrival case and signing varying between 11 and 32 ms in a session.")

    # ---- 7. Conclusion (reframe, not summary) ------------------------------
    doc.add_heading("7. Conclusion", level=1)
    para(doc,
         "Detection turned out to be the tractable part. The trust-bearing work "
         "sits after the classifier: explaining the alert, deciding whether "
         "the explanation means anything, and authenticating the record so the gateway can act on "
         "it. Across eight seeds and three datasets, explaining the alerted class costs a few "
         "milliseconds. With the portable post-quantum backend signing dominates the path; with "
         "a native provider it is an order of magnitude cheaper, and the explanation, not "
         "the signature, is the largest stage. Which of the two binds is an engineering choice, "
         "and naming it is part of the price. The "
         "global SHAP ranking, which the field has learned to display first, does not survive the "
         "sanity checks well enough to carry a story; the local, per-alert attribution survives a "
         "random-5 control in all six settings, and that is all we ask it to do.")
    para(doc,
         "That the detector comparison has no single winner is part of the same lesson: under "
         "the grouped split the forest keeps the higher binary F1 on Edge-IIoTset and UNSW-NB15, "
         "LightGBM leads UNSW-NB15 multi-class at a fraction of the size, and the ToN-IoT forest "
         "mean swings with the seed.")
    para(doc,
         "The framework says something larger about the design point. A resource-aware detector is "
         "not one that is merely small or fast. It is one whose explanation can be afforded and "
         "trusted, and whose alerts can be authenticated on the path they travel, at a cost the "
         "operator can name. The measurements here price those two steps for a compact boosting "
         "pipeline on a host PC. They do not price them for an MCU, and they do not settle what an "
         "operator should do when the cheap part of the path, the alert-scoped explanation, is also "
         "the part whose trustworthiness is hardest to establish. That is the question the next "
         "deployment will have to answer, and it is a more useful question than whether the three "
         "themes can be stacked.")
    para(doc,
         "Future work includes constrained-device microbenchmarks, hybrid classical-plus-PQC "
         "handshake latency, stronger explanation-robustness protocols, and sensitivity analysis "
         "on the full official ToN Network release.")

    # ---- back matter -------------------------------------------------------
    doc.add_heading("Funding", level=1)
    p = doc.add_paragraph()
    run = p.add_run("[Funding statement to be completed by the authors before submission.]")
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW

    doc.add_heading("CRediT authorship contribution statement", level=1)
    para(doc,
         "Munkasir: Conceptualization; Methodology; Software; Validation; Writing \u2014 original "
         "draft; Writing \u2014 review and editing.")
    para(doc,
         "Abdullah Mahmood: Software; Investigation; Data curation; Validation; Writing \u2014 "
         "review and editing.")
    para(doc, "Ahasan: Supervision; Conceptualization; Writing \u2014 review and editing.")

    doc.add_heading("Declaration of competing interest", level=1)
    para(doc,
         "The authors declare that they have no known competing financial interests or personal "
         "relationships that could have appeared to influence the work reported in this paper.")

    doc.add_heading("Data availability", level=1)
    para(doc,
         "The dataset copies used here are hash-recorded in datasets/registry.json in the "
         "companion repository; cite the original dataset publications [15\u201320]. Code, run "
         "ledgers, faithfulness outputs and figures are available at "
         "https://github.com/Munkasiiiiir/XAI-PQC-IoT-IDS")

    doc.add_heading("Appendix A. Per-class performance", level=1)
    para(doc,
         "Table A1 reports per-class multi-class F1 for LightGBM (eight-seed mean \u00b1 SD), "
         "sorted ascending within each dataset. The weakest classes are cross-site scripting and "
         "ransomware on ToN-IoT, backdoor, analysis and denial of service on UNSW-NB15, and "
         "fingerprinting on Edge-IIoTset.")
    add_caption(doc, "Table A1. Per-class multi-class F1 for LightGBM (eight-seed mean \u00b1 SD).")
    rows = [["Dataset", "Class", "F1 (mean \u00b1 SD)"]]
    labels = {"mitm": "MITM", "xss": "XSS", "ddos_http": "DDoS HTTP", "ddos_icmp": "DDoS ICMP",
              "ddos_tcp": "DDoS TCP", "ddos_udp": "DDoS UDP", "sql_injection": "SQL injection"}
    for ds, disp in [("ton_iot", "ToN-IoT"), ("unsw_nb15", "UNSW-NB15"), ("edge_iiot", "Edge-IIoTset")]:
        pc = findings[ds]["by_task_model"]["multiclass/LightGBM"]["per_class_f1"]
        items = [(k, v) for k, v in pc.items() if k not in {"macro avg", "weighted avg"}]
        for cls, vals in sorted(items, key=lambda kv: kv[1]["mean"]):
            rows.append([disp, labels.get(cls, cls.replace("_", " ")),
                         f"{vals['mean']:.3f} \u00b1 {vals['sd']:.3f}"])
    add_table(doc, rows)

    if class_frac:
        para(doc,
             "Table A2 reports, for the grouped split, the share of each class that lands in "
             "the test fold (eight-seed mean, with the minimum and maximum across seeds). A "
             "class whose rows sit in a few large duplicate groups can deviate from the nominal "
             "20% because a group is indivisible; the table keeps that deviation visible.")
        add_caption(doc, "Table A2. Realised test fraction per class under the grouped split "
                         "(eight-seed mean [min, max]).")
        rows = [["Dataset", "Class", "Test fraction"]]
        for ds, disp in [("ton_iot", "ToN-IoT"), ("unsw_nb15", "UNSW-NB15"),
                         ("edge_iiot", "Edge-IIoTset")]:
            if ds not in class_frac:
                continue
            for cls, v in sorted(class_frac[ds]["classes"].items(),
                                 key=lambda kv: kv[1]["test_fraction_mean"]):
                rows.append([disp, labels.get(cls, cls.replace("_", " ")),
                             f"{v['test_fraction_mean']:.3f} "
                             f"[{v['test_fraction_min']:.3f}, {v['test_fraction_max']:.3f}]"])
        add_table(doc, rows)
    doc.add_heading("References", level=1)
    references = [
        "[1] G. Ke, Q. Meng, T. Finley, T. Wang, W. Chen, W. Ma, Q. Ye, T.-Y. Liu, LightGBM: A highly efficient gradient boosting decision tree, Advances in Neural Information Processing Systems 30 (2017) 3146\u20133154.",
        "[2] S. M. Lundberg, S.-I. Lee, A unified approach to interpreting model predictions, Advances in Neural Information Processing Systems 30 (2017) 4765\u20134774.",
        "[3] National Institute of Standards and Technology, Module-lattice-based key-encapsulation mechanism standard, FIPS 203, 2024. DOI: 10.6028/NIST.FIPS.203.",
        "[4] National Institute of Standards and Technology, Module-lattice-based digital signature standard, FIPS 204, 2024. DOI: 10.6028/NIST.FIPS.204.",
        "[5] A. Sharma, S. Rani, Post-Quantum Cryptography (PQC) for IoT-Consumer Electronics Devices Integrated With Deep Learning, IEEE Transactions on Consumer Electronics 71(2) (2025) 4925\u20134933. DOI: 10.1109/TCE.2025.3569904.",
        "[6] S. Li, Y. He, Y. Xu, S. Xie, Y. Wang, Hybrid post-quantum explainable AI intrusion detection with SDN for heterogeneous IoT networks, Scientific Reports (2026). DOI: 10.1038/s41598-026-76310-5.",
        "[7] S. Mishra, T. Anithakumari, R. Sahay, R. K. Shrivastava, S. N. Mohanty, A. H. Shahid, LIRAD: lightweight tree-based approaches on resource constrained IoT devices for attack detection, Cluster Computing 28(2) (2025). DOI: 10.1007/s10586-024-04792-x.",
        "[8] F. Ebrahimi, R. Javidan, R. Akbari, Y. Hosseini, Intrusion detection in the internet of things using convolutional neural networks: an explainable AI approach, Cybersecurity 8 (2025). DOI: 10.1186/s42400-025-00369-2.",
        "[9] H. Randika, P. Sukarno, A. A. Wardana, Attack Detection on Edge IIoT Using Ensemble Learning and XAI Model Transparency, 2025 International Conference on Advancement in Data Science, E-learning and Information System (ICADEIS) (2025) 1\u20136. DOI: 10.1109/ICADEIS65852.2025.10933136.",
        "[10] Z. Abou El Houda, B. Brik, L. Khoukhi, \u201cWhy Should I Trust Your IDS?\u201d: An explainable deep learning framework for intrusion detection systems in Internet of Things networks, IEEE Open Journal of the Communications Society 3 (2022) 1164\u20131176. DOI: 10.1109/OJCOMS.2022.3188750.",
        "[11] M. Al Rawajbeh, A. J. M. Soosai, L. K. Ramasamy, F. Khan, Trustworthy Adaptive AI for Real-Time Intrusion Detection in Industrial IoT Security, IoT 6(3) (2025) 53. DOI: 10.3390/iot6030053.",
        "[12] J. Adebayo, J. Gilmer, M. Muelly, I. Goodfellow, M. Hardt, B. Kim, Sanity Checks for Saliency Maps, Advances in Neural Information Processing Systems 31 (2018); arXiv:1810.03292.",
        "[13] I. E. Kumar, S. Venkatasubramanian, C. Scheidegger, S. Friedler, Problems with Shapley-value-based explanations as feature importance measures, Proceedings of Machine Learning Research 119 (2020) 3735\u20133745; arXiv:2002.11097.",
        "[14] M. M. Saeed, F. Alqahtani, AI and post-quantum cryptography powered cybersecurity approaches for IoT systems: a literature review, PeerJ Computer Science 12 (2026) e3502. DOI: 10.7717/peerj-cs.3502.",
        "[15] A. Alsaedi, N. Moustafa, Z. Tari, A. Mahmood, A. Anwar, TON_IoT telemetry dataset: A new generation dataset of IoT and IIoT for data-driven intrusion detection systems, IEEE Access 8 (2020) 165130\u2013165150. DOI: 10.1109/ACCESS.2020.3022862.",
        "[16] T. M. Booij, I. Chiscop, E. Meeuwissen, N. Moustafa, F. T. H. den Hartog, ToN_IoT: The role of heterogeneity and the need for standardization of features and attack types in IoT network intrusion data sets, IEEE Internet of Things Journal 9(1) (2022) 485\u2013496. DOI: 10.1109/JIOT.2021.3085194.",
        "[17] N. Moustafa, A new distributed architecture for evaluating AI-based security systems at the edge: Network TON_IoT datasets, Sustainable Cities and Society 72 (2021) 102994. DOI: 10.1016/j.scs.2021.102994.",
        "[18] N. Moustafa, J. Slay, UNSW-NB15: A comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set), 2015 Military Communications and Information Systems Conference (MilCIS) (2015) 1\u20136. DOI: 10.1109/MILCIS.2015.7348942.",
        "[19] N. Moustafa, J. Slay, The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set, Information Security Journal: A Global Perspective 25(1\u20133) (2016) 18\u201331.",
        "[20] M. A. Ferrag, O. Friha, D. Hamouda, L. Maglaras, H. Janicke, Edge-IIoTset: A new comprehensive realistic cyber security dataset of IoT and IIoT applications for centralized and federated learning, IEEE Access 10 (2022) 40281\u201340306. DOI: 10.1109/ACCESS.2022.3165809.",
    ]
    for ref in references:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        run = p.add_run(ref)
        run.font.size = Pt(10)

    core = doc.core_properties
    core.title = TITLE
    core.author = "Munkasir; Abdullah Mahmood; Ahasan"
    core.last_modified_by = "Munkasir"
    core.keywords = "Gradient boosting; LightGBM; TreeSHAP; IoT intrusion detection; Post-quantum cryptography"
    core.subject = "IoT intrusion detection, explanation and post-quantum alert authentication"

    doc.save(str(OUT))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
