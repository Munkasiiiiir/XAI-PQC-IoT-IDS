#!/usr/bin/env python3
"""Build the revised Neurocomputing manuscript DOCX.

Reads the supplied draft in the paper 6 folder, applies the audit fixes, and
writes Neurocomputing_Manuscript_revised.docx. Author affiliation and email
facts that are not present in the repository are left as highlighted
placeholders rather than invented.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt

REPO = Path(__file__).resolve().parents[1]
PAPER6 = REPO.parent
DISPLAY = {"ton_iot": "ToN-IoT", "unsw_nb15": "UNSW-NB15", "edge_iiot": "Edge-IIoTset"}
SRC = PAPER6 / "Neurocomputing_Manuscript.docx"
OUT = PAPER6 / "Neurocomputing_Manuscript_revised.docx"
FIG = REPO / "figures"
TITLE = ("Resource-aware explainable gradient boosting for post-quantum-oriented "
         "IoT intrusion detection: a multi-seed detection, explanation and "
         "alert-signing cost study")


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


def add_highlighted(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    run.font.size = Pt(10)


def parse_pipe_tables(paras):
    """Yield (kind, payload) where kind is para or table for pipe blocks."""
    i = 0
    while i < len(paras):
        text = paras[i].text.strip()
        if text.startswith("|"):
            rows = []
            while i < len(paras) and paras[i].text.strip().startswith("|"):
                line = paras[i].text.strip()
                cells = [c.strip() for c in line.strip("|").split("|")]
                if not all(c in {"-", "—", "---"} for c in cells):
                    rows.append(cells)
                i += 1
            yield ("table", rows)
        else:
            yield ("para", paras[i])
            i += 1


def main() -> None:
    src = Document(str(SRC))
    paras = src.paragraphs

    # Crypto component values are read once so table and prose cannot drift.
    pqc_sign_ms, pqc_ecdsa_ms, pqc_kem512_ms = 12.44, 0.04, 0.10
    _pqc_path = REPO / "results" / "pqc_benchmarks.csv"
    if _pqc_path.exists():
        import pandas as pd
        _b = pd.read_csv(_pqc_path).set_index("algorithm")
        pqc_sign_ms = float(_b.loc["ml_dsa_44", "encaps_or_sign_ms"])
        pqc_ecdsa_ms = float(_b.loc["ECDSA_P256", "encaps_or_sign_ms"])
        pqc_kem512_ms = float(_b.loc["ml_kem_512", "encaps_or_sign_ms"])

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

    # Title page.
    title_para = doc.add_paragraph(style="Title")
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_para.text = ""
    run = title_para.add_run(TITLE)
    run.bold = True
    run.font.size = Pt(18)

    authors = doc.add_paragraph()
    authors.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = authors.add_run("Munkasir")
    r.font.superscript = True
    r.text = "Munkasir"
    # Rebuild with proper superscript runs.
    authors.text = ""
    for name, sup in [("Munkasir", "a,*"), (", Abdullah Mahmood", "b"), (", Ahasan", "a")]:
        run = authors.add_run(name)
        run.font.size = Pt(12)
        if sup:
            srun = authors.add_run(sup)
            srun.font.superscript = True
            srun.font.size = Pt(10)

    add_highlighted(doc, "a [Department / Faculty], [University], [City], [Country]")
    add_highlighted(doc, "b [Department / Faculty], [University / Organisation], [City], [Country]")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("*Corresponding author. E-mail address: ")
    run.font.size = Pt(10)
    run = p.add_run("[to be completed]")
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    run.font.size = Pt(10)

    skip_prefixes = (
        "Article type:", "Journal:", "Layout:", "Munkasir<sup>",
        "<sup>a</sup>", "<sup>b</sup>", "* Corresponding author.",
        "∗ Corresponding author.",
        "E-mail address:", "(If applicable",
        "Resource-aware explainable gradient boosting for post-quantum-oriented IoT intrusion detection",
    )
    skip_exact = {
        "Title page", "Title", "Author names", "Affiliations",
        "Corresponding author", "Present address",
    }

    table_number = 0
    extra_table = None
    extra_paragraph = None
    skip_ack_body = False
    skip_appendix_map = False
    skip_keywords_body = False

    for kind_payload in parse_pipe_tables(paras):
        kind, payload = kind_payload
        if kind == "table":
            if skip_appendix_map:
                continue
            rows = payload
            table_number += 1
            if table_number == 1:
                add_caption(doc, "Table 1. Dataset summary (rows after raw-row deduplication).")
            elif table_number == 2:
                add_caption(doc, "Table 2. Frozen hyperparameters.")
            pqc_generated = False
            if rows and rows[0] and rows[0][0].strip() == "Family":
                pqc_path = REPO / "results" / "pqc_benchmarks.csv"
                if pqc_path.exists():
                    import pandas as pd
                    bench = pd.read_csv(pqc_path).set_index("algorithm")
                    rows = [["Family", "Algorithm", "PubKey (B)", "CT/Sig (B)",
                             "Keygen (ms)", "Encaps/Sign (ms)", "Decaps/Verify (ms)"]]
                    order = ["ml_kem_512", "ml_kem_768", "ml_kem_1024",
                             "ml_dsa_44", "ml_dsa_65", "ml_dsa_87",
                             "ECDH_P256", "ECDSA_P256"]
                    labels = {"ml_kem_512": "512", "ml_kem_768": "768",
                              "ml_kem_1024": "1024", "ml_dsa_44": "44",
                              "ml_dsa_65": "65", "ml_dsa_87": "87",
                              "ECDH_P256": "ECDH-P256", "ECDSA_P256": "ECDSA-P256"}
                    for alg in order:
                        if alg not in bench.index:
                            continue
                        r = bench.loc[alg]
                        family = "Classical" if r["family"] == "Classical" else r["family"]
                        size = None
                        if pd.notna(r.get("signature_bytes")):
                            size = int(r["signature_bytes"])
                        elif pd.notna(r.get("ciphertext_bytes")):
                            size = int(r["ciphertext_bytes"])
                        if size is None:
                            size_text = "—"
                        elif alg == "ECDSA_P256":
                            size_text = f"~{size}"
                        else:
                            size_text = str(size)

                        def fmt(v):
                            return "—" if pd.isna(v) else f"{float(v):.4f}"

                        rows.append([
                            family, labels[alg], str(int(r["public_key_bytes"])),
                            size_text, fmt(r["keygen_ms"]),
                            fmt(r["encaps_or_sign_ms"]),
                            fmt(r["decaps_or_verify_ms"]),
                        ])
                    pqc_generated = True
            add_table(doc, rows)
            if pqc_generated:
                note = doc.add_paragraph()
                run = note.add_run("Note: ")
                run.bold = True
                run.font.size = Pt(9)
                run = note.add_run(
                    "For ECDH-P256, the middle latency column is the key-exchange "
                    "time; no verify operation applies. Host-PC timings vary "
                    "across sessions; differences below roughly 30% are noise."
                )
                run.font.size = Pt(9)
            continue

        para = payload
        raw = para.text.strip()
        if not raw:
            continue
        if raw == TITLE or raw in skip_exact or raw.startswith(skip_prefixes):
            continue
        if skip_appendix_map and raw != "References":
            continue

        style_name = para.style.name if para.style else "Normal"
        text = clean(raw)

        if skip_ack_body:
            skip_ack_body = False
            continue
        if skip_keywords_body:
            skip_keywords_body = False
            continue
        if text.startswith("Acknowledgements"):
            skip_ack_body = True
            continue
        if text == "Appendix A. Figure file map":
            skip_appendix_map = True
            doc.add_heading("Appendix A. Per-class performance", level=1)
            doc.add_paragraph(
                "Table A1 reports per-class multi-class F1 for LightGBM "
                "(eight-seed mean ± SD), sorted ascending within each dataset. "
                "The weakest classes are mitm on ToN-IoT, backdoor, analysis and "
                "dos on UNSW-NB15, and fingerprinting on Edge-IIoTset."
            )
            findings = json.loads(
                (REPO / "results" / "findings_all.json").read_text(encoding="utf-8"))
            rows = [["Dataset", "Class", "F1 (mean ± SD)"]]
            for ds, disp in [("ton_iot", "ToN-IoT"), ("unsw_nb15", "UNSW-NB15"),
                             ("edge_iiot", "Edge-IIoTset")]:
                pc = findings[ds]["by_task_model"]["multiclass/LightGBM"]["per_class_f1"]
                items = [(k, v) for k, v in pc.items()
                         if k not in {"macro avg", "weighted avg"}]
                class_labels = {
                    "mitm": "MITM", "xss": "XSS", "ddos_http": "DDoS HTTP",
                    "ddos_icmp": "DDoS ICMP", "ddos_tcp": "DDoS TCP",
                    "ddos_udp": "DDoS UDP", "sql_injection": "SQL injection",
                }
                for cls, vals in sorted(items, key=lambda kv: kv[1]["mean"]):
                    label = class_labels.get(cls, cls.replace("_", " "))
                    rows.append([disp, label,
                                 f"{vals['mean']:.3f} ± {vals['sd']:.3f}"])
            add_caption(doc, "Table A1. Per-class multi-class F1 for LightGBM (eight-seed mean ± SD).")
            add_table(doc, rows)
            continue
        if text == "References":
            break

        # Front matter handled explicitly.
        if text == "Abstract":
            doc.add_heading("Abstract", level=1)
            continue
        if raw.startswith("Quantum-capable adversaries motivate"):
            text = text.replace(
                "Faithfulness checks show stable global |SHAP| rankings under leaf "
                "randomisation, while binary ToN occlusion barely flips decisions.",
                "Faithfulness checks limit the interpretation of global |SHAP| "
                "rankings: rankings remain largely unchanged after leaf-value "
                "randomisation, and binary ToN-IoT occlusion barely changes decisions.",
            )
            text = text.replace(
                "ML-DSA-44 signing (about 6.90 ms)",
                f"ML-DSA-44 signing (about {pqc_sign_ms:.1f} ms in isolation)")
            text = text.replace(
                "The contribution is a joint trade-off analysis",
                "Capacity-matched baselines (pruned Random Forest, ExtraTrees, "
                "XGBoost) show the size advantage is method-dependent: XGBoost "
                "matches LightGBM multi-class macro-F1 within 0.011 at smaller "
                "serialized size. The contribution is a joint trade-off analysis")
            proto_path = REPO / "results" / "alert_protocol_findings.json"
            if proto_path.exists():
                proto = json.loads(proto_path.read_text(encoding="utf-8"))
                pqc = [proto[ds][t]["variants"]["ml_dsa_44+ml_kem_768"]["total_ms"]["mean"]
                       for ds in DISPLAY for t in ("binary", "multiclass")
                       if ds in proto and t in proto[ds]]
                cls = [proto[ds][t]["variants"]["ecdsa_p256+ecdh_p256"]["total_ms"]["mean"]
                       for ds in DISPLAY for t in ("binary", "multiclass")
                       if ds in proto and t in proto[ds]]
                text = text.replace(
                    "The contribution is a joint trade-off analysis",
                    "A specified and implemented alert protocol (ML-DSA-44 over "
                    "a canonical envelope with an ML-KEM-768 session key) "
                    f"authenticates alerts in {min(pqc):.2f}-{max(pqc):.2f} ms "
                    "end to end versus "
                    f"{min(cls):.2f}-{max(cls):.2f} ms for an ECDSA/ECDH "
                    "comparator. The contribution is a joint trade-off analysis")
            doc.add_paragraph(text)
            continue
        if raw.startswith("Keywords:"):
            skip_keywords_body = True
            doc.add_paragraph(
                "Keywords: Gradient boosting; LightGBM; TreeSHAP; "
                "Explainable machine learning; IoT intrusion detection; "
                "Post-quantum cryptography"
            )
            doc.add_heading("Highlights", level=2)
            for bullet in [
                "Size advantage over unconstrained RF at comparable multi-class F1; capacity-matched baselines added",
                "Eight seeds over three datasets quantify split and model variance",
                "Alert-only TreeSHAP is 82–184x slower than IDS inference",
                "Global SHAP rankings show limited model dependence in sanity checks",
                "ML-DSA signing dominates host-PC PQC latency at about "
                f"{pqc_sign_ms:.1f} ms",
            ]:
                doc.add_paragraph(bullet, style="List Bullet")
            continue

        # Captions renumbered after the two methods tables.
        caption_map = {
            "Table 1. Detection performance (8-seed mean±sd).":
                "Table 3. Detection performance (eight-seed mean ± SD).",
            "Table 2. TreeSHAP cost (LightGBM; ≤200 alerts; 8-seed mean±sd).":
                "Table 5. TreeSHAP cost (LightGBM; up to 200 alerts; eight-seed mean ± SD).",
            "Table 3. Faithfulness metrics (8-seed mean; LightGBM).":
                "Table 6. Faithfulness metrics (eight-seed mean; LightGBM).",
            "Table 4. Host-PC PQC/classical microbenchmarks (100 iterations).":
                "Table 7. Host-PC PQC and classical microbenchmarks (500 iterations after warmup).",
        }
        if text in caption_map:
            add_caption(doc, caption_map[text])
            continue

        # Funding placeholder before CRediT.
        if text == "CRediT authorship contribution statement":
            doc.add_heading("Funding", level=1)
            p = doc.add_paragraph()
            run = p.add_run("[Funding statement to be completed by the authors before submission.]")
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
            doc.add_heading(text, level=1)
            continue

        if text.startswith("Original seeds"):
            text = text.replace(
                "We report mean±standard deviation only (no p-values at n=8).",
                "We report mean ± SD, paired differences with 95% intervals, and "
                "wins per seed; no p-values are emphasised at n=8.",
            )
        if text.startswith("Hyperparameters were locked"):
            text += (
                " Capacity-matched baselines were fixed before evaluation: "
                "pruned Random Forest (depth 8, minimum leaf 5), ExtraTrees "
                "(depth 12, minimum leaf 2) and XGBoost (depth 6, 300/400 trees, "
                "learning rate 0.05). No test-set search was performed."
            )
        if text.startswith("Experiments are reproducible from the public companion repository"):
            text += (
                " Model size is the byte count of the serialized estimator "
                "(scikit-learn, XGBoost and LightGBM wrappers use joblib). "
                "Random Forest binaries are not retained; sizes and metrics stay "
                "in the run ledger."
            )
        if text.startswith("Unless stated otherwise, statistics are eight-seed"):
            text = ("Unless stated otherwise, statistics are eight-seed mean ± SD. "
                    "Figures report eight-seed means unless a caption states otherwise.")

        # Specific scientific corrections.
        inserted_figure = None
        extra_table = None
        extra_paragraph = None
        if text.startswith("Table 1 summarises binary"):
            text = text.replace("Table 1 summarises", "Table 3 summarises")
            text += (" The numeric-feature leakage sentinel raised no warnings "
                     "in the 24 dataset-seed runs. Binary operational analysis "
                     "(eight-seed means) gives ROC AUC 0.9999 on ToN-IoT, 0.9923 "
                     "on UNSW-NB15 and 0.9923 on Edge-IIoTset, with TPR at 1% FPR "
                     "of 1.000, 0.905 and 0.890 respectively. ECE is 0.0010, "
                     "0.0179 and 0.0405, so Edge-IIoTset probabilities are the "
                     "least calibrated.")
        elif text.startswith("Fig. 2 (quality versus log model size) shows"):
            text = (
                "Fig. 2 (quality versus log model size) shows LightGBM matching "
                "the unconstrained Random Forest on multi-class quality at 6x-42x "
                "smaller serialized size. This gap is method-dependent, not a "
                "universal boosting advantage: XGBoost reaches the Pareto front "
                "in all six dataset-task settings at 0.7-12.3 MB, and on "
                "Edge-IIoTset multi-class it is both smaller and slightly more "
                "accurate than LightGBM (macro-F1 0.8340 at 12.3 MB versus "
                "0.8312 at 35.9 MB), so LightGBM is dominated there. H2 holds "
                "against the unconstrained RF only. H1 holds only narrowly for multi-class "
                "tasks. Paired LightGBM minus Random Forest macro-F1 differences "
                "across the eight seeds are +0.0080 on UNSW-NB15 (95% CI +0.0028 "
                "to +0.0132; LightGBM ahead on 8/8 seeds), +0.0015 on Edge-IIoTset "
                "(+0.0004 to +0.0025; 7/8) and +0.0010 on ToN-IoT (-0.0007 to "
                "+0.0028; 4/8), where the interval includes zero. For binary tasks "
                "H1 does not hold: paired macro-F1 differences are -0.0234 on "
                "Edge-IIoTset and -0.0028 on UNSW-NB15 (0/8 wins each), and "
                "-0.0000 on ToN-IoT (effectively tied). The footprint advantage "
                "also comes with a latency cost: multi-class Random Forest "
                "inference is faster per sample (0.0216-0.0317 ms/sample) than "
                "LightGBM (0.2420-0.3692 ms/sample)."
            )
            inserted_figure = ("fig_ids_quality_vs_size_8seed.png",
                               "Fig. 2. Multi-class detection quality versus model size (eight-seed means; log size axis).")
            fair_path = REPO / "results" / "fair_baselines_findings.json"
            if fair_path.exists():
                fair = json.loads(fair_path.read_text(encoding="utf-8"))
                rows = [["Dataset", "Task", "Method", "macro-F1", "MB", "Pareto"]]
                for ds in ["ton_iot", "unsw_nb15", "edge_iiot"]:
                    for task in ["binary", "multiclass"]:
                        if ds not in fair or task not in fair[ds]:
                            continue
                        entry = fair[ds][task]
                        for m, vals in entry["models"].items():
                            rows.append([
                                DISPLAY[ds], task, m,
                                f"{vals['macro_f1']:.4f}",
                                f"{vals['model_size_mb']:.1f}",
                                "yes" if m in entry["pareto_front"] else "no",
                            ])
                extra_table = (rows, "Table 4. Capacity-matched baselines (eight-seed means; joblib bytes).")
        elif text.startswith("Fig. 3 (multi-class LightGBM confusion matrix) indicates"):
            text = (
                "Fig. 3 (multi-class LightGBM confusion matrix, eight-seed mean) "
                "shows that ToN-IoT errors are concentrated in the minority mitm "
                "class (F1 0.747 ± 0.014), followed by xss (0.929 ± 0.002) and "
                "ransomware (0.948 ± 0.003). Appendix A reports per-class F1 for "
                "all three datasets."
            )
            inserted_figure = ("fig_cm_multiclass_lightgbm_8seed.png",
                               "Fig. 3. ToN-IoT multi-class LightGBM confusion matrix (eight-seed mean, row-normalised).")
        elif text.startswith("Table 2 and Fig. 4 show"):
            text = (
                "Table 5 and Fig. 4 show that multi-class TreeSHAP is 82–184 times "
                "slower than per-sample LightGBM inference. On ToN-IoT, binary "
                "explanations cost 3.50 ± 0.52 ms/alert and multi-class explanations "
                "cost 30.34 ± 4.67 ms/alert, versus 0.3213 ms/sample for multi-class "
                "inference. UNSW-NB15 multi-class explanations are the most expensive "
                "(44.45 ± 4.17 ms/alert). The alert-only policy is therefore essential. "
                "H3 is not supported as stated: multi-class explanations are much "
                "costlier than binary explanations, but 15-class Edge-IIoTset "
                "(30.27 ms/alert) is not costlier than 10-class UNSW-NB15 "
                "(44.45 ms/alert), so tree complexity and model size cannot be "
                "reduced to class count."
            )
            inserted_figure = ("fig_detect_vs_explain_cost_8seed_v2.png",
                               "Fig. 4. Detection cost versus explanation cost for multi-class LightGBM (eight-seed means; log scale).")
        elif text.startswith("Fig. 5 summarises global mean"):
            text = (
                "Fig. 5 summarises global mean |SHAP| for multi-class LightGBM on all "
                "three datasets. Ranked first on ToN-IoT are src_ip_bytes, conn_state, "
                "duration, src_bytes and dst_ip_bytes after leakage drops. This "
                "ordering is descriptive only: the data-randomisation check in Table 6 "
                "leaves the global ranking almost unchanged on the multi-class tasks "
                "(Spearman 0.933 on ToN-IoT and 0.962 on Edge-IIoTset), so the ranking "
                "is largely insensitive to the fitted labels and cannot be read as "
                "evidence that the model learned a behavioural feature hierarchy. We "
                "therefore attach no substantive meaning to the top features; Section "
                "5.5 reports the per-alert check, which is the only faithfulness "
                "evidence used for the local claim."
            )
            inserted_figure = ("shap_global_multiclass_lightgbm_8seed_v2.png",
                               "Fig. 5. Global mean |SHAP| importance for multi-class LightGBM (eight-seed means).")
        elif text.startswith("On all 48 LightGBM models we apply:"):
            text += (
                " A per-alert variant replaces each alert's own top-5 |SHAP| features "
                "and is compared with a per-alert random-5 control and with global "
                "top-5 occlusion on the same alerts. Occluded features are replaced "
                "by the training median (numeric) or the training mode (ordinal-"
                "encoded categorical), so an encoded category always stays a valid "
                "observed code; SHAP is tree_path_dependent, so this is a single-point "
                "removal test rather than an interventional Shapley effect. Ordered "
                "deletion curves (local SHAP order versus random order) and binary "
                "operational metrics (ROC and PR AUC, calibration, TPR at fixed FPR) "
                "are reported as post-hoc extensions using saved models only."
            )
        elif text.startswith("Alert-only TreeSHAP keeps average cost manageable"):
            text += (
                " Per-alert local occlusion is stronger than global occlusion in "
                "every setting, most clearly on Edge-IIoTset multiclass "
                "(drop 0.816 versus 0.625), although binary ToN-IoT remains small "
                "(0.039 versus 0.008). Local attributions are therefore more "
                "decision-relevant per alert than one global top-5 set."
            )
        elif text.startswith("Table 3 and Fig. 6 report"):
            text = text.replace("Table 3 and Fig. 6", "Table 6 and Fig. 6")
            text += (
                " Per-alert local occlusion exceeds global occlusion in all six "
                "settings (for example, Edge-IIoTset multiclass drop 0.816 versus "
                "0.625 and flip rate 0.941 versus 0.729; ToN-IoT binary remains "
                "small at 0.039 versus 0.008). This supports local decision "
                "relevance only; it does not repair the global-ranking limitation. "
                "Ordered deletion curves confirm the local result against a "
                "random-order baseline in five of six settings (AUC-drop gaps "
                "+0.154 to +0.434); ToN-IoT binary is the exception (gap -0.007, "
                "both curves near zero)."
            )
            inserted_figure = ("fig_faithfulness_8seed.png",
                               "Fig. 6. Faithfulness sanity checks (eight-seed means): ranking correlation after randomisation and decision change after top-5 occlusion.")
        elif text.startswith("Table 4 and Figs."):
            text = (
                "Table 7 and Figs. 7–8 summarise host-PC crypto costs. ML-KEM-512 "
                f"encapsulation takes {pqc_kem512_ms:.3f} ms, whereas ML-DSA-44 "
                f"signing requires {pqc_sign_ms:.2f} ms. Classical ECDSA signing "
                f"is cheaper ({pqc_ecdsa_ms:.3f} ms) but not quantum-resistant. "
                "H4 holds on this host: signature generation dominates "
                "encapsulation and IDS inference. Host-PC timings vary across "
                "sessions, so differences below roughly 30% are treated as "
                "noise; the alert protocol in Section 5.7 is measured in one "
                "session and is the value used for the joint claim."
            )
            inserted_figure = "__FIG78__"
        elif text.startswith("The depressed multi-class macro-F1 reflects rare classes"):
            text = (
                "The low UNSW-NB15 multi-class macro-F1 is driven by near-zero F1 "
                "for backdoor (0.040 ± 0.004) and analysis (0.074 ± 0.007) and weak "
                "dos performance (0.355 ± 0.006), while generic (0.990 ± 0.001), "
                "normal (0.912 ± 0.001) and reconnaissance (0.836 ± 0.004) remain "
                "much stronger. Worms F1 is 0.652 ± 0.065 and is not the main driver. "
                "The gap between macro-F1 (0.5927) and weighted F1 (0.811) shows why "
                "macro and per-class reporting are essential under the UNSW class "
                "distribution. Seed-averaged confusions show that backdoor, "
                "analysis and dos mutually confuse on UNSW-NB15 (recalls 0.181, "
                "0.145 and 0.343; backdoor is predicted as dos 40.8% and as "
                "analysis 36.2% of the time), which points to overlapping flow "
                "profiles for these families rather than a single rare-class "
                "effect. A similar within-dataset pattern appears on "
                "Edge-IIoTset, where fingerprinting recall is 0.772 but F1 is "
                "only 0.209 ± 0.009 because predictions for this small class are "
                "swamped by larger classes."
            )
        elif text.startswith("Gradient boosting provides a favourable"):
            text = (
                "Capacity-matched baselines qualify the size result (Table 4). "
                "Pruned Random Forest shrinks to 1.3-9.3 MB, but its multi-class "
                "macro-F1 falls by 3.6 points on ToN-IoT, 9.4 on Edge-IIoTset "
                "and 12.3 on UNSW-NB15 relative to LightGBM, and ExtraTrees "
                "performs substantially worse on every dataset. XGBoost is the "
                "closest competitor: it serializes to 0.7-12.3 MB, is "
                "non-dominated on size and macro-F1 in all six dataset-task "
                "settings, and trades quality with LightGBM within 0.011 "
                "macro-F1. On Edge-IIoTset multi-class it is smaller and "
                "slightly better (0.8340 at 12.3 MB versus LightGBM 0.8312 at "
                "35.9 MB). The defensible claim is therefore that LightGBM "
                "offers a competitive size-quality trade-off among these five "
                "methods, not a universal Pareto advantage for gradient "
                "boosting; the analysis pipeline is model-agnostic and the "
                "choice of booster is a deployment decision. LightGBM is also "
                "not a measured replacement for the deep PQC-integrated "
                "detector of [5]: no deep model was trained here, and the two "
                "settings differ in feature representation. Multi-class Random "
                "Forest inference is faster per sample on all three datasets, "
                "so deployment choice depends on whether memory footprint or "
                "per-sample latency binds."
            )
        elif text.startswith("Datasets are publicly available"):
            text = (
                "The dataset copies used here are hash-recorded in "
                "datasets/registry.json in the companion repository; cite the "
                "original dataset publications [15–20]. Code, run ledgers, "
                "faithfulness outputs and figures are available at: "
                "https://github.com/Munkasiiiiir/XAI-PQC-IoT-IDS"
            )
        elif text.startswith("A joint three-plane cost narrative"):
            text = (
                "A specified alert-authentication protocol (ML-DSA-44 over a "
                "canonical envelope carrying the model-artifact hash and top-5 "
                "local SHAP, with an ML-KEM-768 session key) implemented and "
                "measured end to end per alert against a classical "
                "ECDSA/ECDH comparator, with inference, explanation, signing "
                "and verification reported on one alert path."
            )
        elif text.startswith("Relative to [5], we replace"):
            text = (
                "Relative to [5], we replace the deep detector with a compact "
                "boosting learner, add explanation latency plus faithfulness "
                "disclosure, and make the authenticated unit an explicit alert "
                "envelope whose signing and verification are measured rather "
                "than inferred. Relative to [6], we avoid SDN/GNN assumptions, "
                "centre ToN-IoT with UNSW/Edge cross-evaluation, and publish an "
                "eight-seed ledger. Relative to SHAP-only IoT IDS papers "
                "[8–11], we couple XAI cost to measured PQC alert "
                "authentication under one resource narrative. The novelty is "
                "the specified envelope and its measured end-to-end cost, not "
                "a new detector-crypto architecture."
            )
        elif text.startswith("On a host PC (not an IoT MCU)"):
            text += (
                " Host-PC microbenchmarks are retained as component baselines, "
                "but the joint claim rests on the protocol measured in Section "
                "5.7."
            )
            extra_paragraph = (
                "Alert protocol. The detector node holds an ML-DSA-44 signing "
                "key. A per-node session key is established by encapsulating to "
                "the gateway's ML-KEM-768 public key and deriving AES-256-GCM "
                "material with HKDF-SHA256; a classical variant uses ECDH-P256 "
                "and ECDSA-P256 over the same envelope. Each alert is a "
                "canonical JSON envelope holding the schema string ids-alert/1, "
                "dataset, seed, task, SHA-256 of the model artifact, alert id, "
                "UTC timestamp, predicted class and confidence, SHA-256 of the "
                "float32 feature vector, and the five largest local SHAP values "
                "for the predicted class. The envelope is signed, "
                "length-prefixed, encrypted, then decrypted and verified at the "
                "gateway, which also checks the schema version and the model "
                "hash against an allow-list. Section 5.7 reports measured costs "
                "per alert; the full specification and reference implementation "
                "are writing/alert_protocol.md and src/17_alert_protocol.py in "
                "the repository."
            )
        elif text.startswith("Fig. 9 combines planes."):
            proto_path = REPO / "results" / "alert_protocol_findings.json"
            if proto_path.exists():
                proto = json.loads(proto_path.read_text(encoding="utf-8"))
                labels = {"ml_dsa_44+ml_kem_768": "ML-DSA-44 / ML-KEM-768",
                          "ecdsa_p256+ecdh_p256": "ECDSA-P256 / ECDH-P256"}
                rows = [["Dataset", "Task", "Signature", "Sign", "Verify",
                         "Total", "Wire B"]]

                def collect(variant: str, field: str):
                    return [proto[ds][task]["variants"][variant][field]["mean"]
                            for ds in DISPLAY for task in ("binary", "multiclass")
                            if ds in proto and task in proto[ds]]

                pqc = "ml_dsa_44+ml_kem_768"
                cls = "ecdsa_p256+ecdh_p256"
                for ds, disp in DISPLAY.items():
                    for task in ("binary", "multiclass"):
                        if ds not in proto or task not in proto[ds]:
                            continue
                        for variant in (pqc, cls):
                            v = proto[ds][task]["variants"][variant]
                            rows.append([
                                disp, task, labels[variant],
                                f"{v['sign_ms']['mean']:.3f}",
                                f"{v['verify_ms']['mean']:.3f}",
                                f"{v['total_ms']['mean']:.3f}",
                                f"{v['wire_bytes']['mean']:.0f}",
                            ])
                extra_table = (rows,
                               "Table 8. Alert protocol, per alert (eight-seed means; ms and wire bytes). Sender = canonicalise + sign + encrypt; receiver = decrypt + verify + checks.")
                sign = collect(pqc, "sign_ms")
                verify = collect(pqc, "verify_ms")
                total = collect(pqc, "total_ms")
                wire = collect(pqc, "wire_bytes")
                ctotal = collect(cls, "total_ms")
                cwire = collect(cls, "wire_bytes")
                full = [proto[ds][task]["variants"][pqc]["detect_explain_sign_verify_ms"]["mean"]
                        for ds in DISPLAY for task in ("binary", "multiclass")
                        if ds in proto and task in proto[ds]]
                shap = [proto[ds][task]["shap_ms_per_alert"]
                        for ds in DISPLAY for task in ("binary", "multiclass")
                        if ds in proto and task in proto[ds]]
                infer = [proto[ds][task]["inference_ms_per_alert"]
                         for ds in DISPLAY for task in ("binary", "multiclass")
                         if ds in proto and task in proto[ds]]
                text = (
                    "Fig. 9 combines planes. Rather than adding three independent "
                    "clocks, we measure the alert path on one code path. Table 8 "
                    "reports eight-seed means for the protocol of Section 4.7. "
                    f"ML-DSA-44 signing takes {min(sign):.2f}-{max(sign):.2f} ms "
                    f"per alert and verification {min(verify):.2f}-"
                    f"{max(verify):.2f} ms, so the sender and receiver paths "
                    f"take {min(total):.2f}-{max(total):.2f} ms in total; the "
                    f"wire message is {min(wire):.0f}-{max(wire):.0f} B. "
                    f"Table 7 reports {pqc_sign_ms:.2f} ms for signing in "
                    "isolation; the difference is session variance, which is "
                    "why Table 8, measured inside the protocol, carries the "
                    "joint claim. The "
                    f"classical comparator authenticates in {min(ctotal):.2f}-"
                    f"{max(ctotal):.2f} ms at {min(cwire):.0f}-"
                    f"{max(cwire):.0f} B, so PQC costs roughly "
                    f"{min(total)/max(ctotal):.0f}-{max(total)/min(ctotal):.0f}x "
                    "more per alert. Adding inference "
                    f"({min(infer):.2f}-{max(infer):.2f} ms) and TreeSHAP "
                    f"({min(shap):.2f}-{max(shap):.2f} ms) on the same alerts "
                    f"gives a full detect-explain-sign-verify path of "
                    f"{min(full):.2f}-{max(full):.2f} ms per alert; TreeSHAP is "
                    "the dominant cost and signature generation is the dominant "
                    "crypto cost."
                )
            else:
                text += (
                    " The alert protocol measurement is generated by "
                    "src/17_alert_protocol.py."
                )
            inserted_figure = ("fig_joint_cost_components_8seed.png",
                               "Fig. 9. Representative alert-path software costs on a log scale: ToN-IoT multi-class LightGBM inference and TreeSHAP means with host-PC ML-KEM and ML-DSA operations.")
        elif text.startswith("No Raspberry Pi/ESP32 timings"):
            text += (
                " The alert protocol is measured on one host PC, uses a single "
                "signing key per node, and implements no key rotation, "
                "revocation, replay window or clock-skew handling; network "
                "transport and MCU execution are out of scope."
            )
        elif text.startswith("We presented a resource-aware"):
            text = (
                "We presented a resource-aware, explainable gradient-boosting "
                "pipeline for post-quantum-oriented IoT intrusion analysis. "
                "Across eight seeds and three datasets, LightGBM matches "
                "unconstrained Random Forest multi-class quality at a fraction "
                "of the model size, though capacity-matched baselines narrow "
                "that advantage; alert-level TreeSHAP dominates the explain "
                "cost; and a specified, implemented alert protocol measures "
                "ML-DSA-44 signing and verification on the same alert path as "
                "detection and explanation. Faithfulness checks bound the "
                "strength of global SHAP claims. The result is a reproducible "
                "cost analysis that complements deep PQC-IDS and SDN/GNN "
                "PQC–XAI designs without claiming primacy of the theme "
                "combination."
            )
        elif text.startswith("Crypto plane. ML-KEM establishes"):
            text += (
                " Cryptography is not part of fθ; it authenticates the alert "
                "record produced by fθ through the protocol specified in "
                "Section 4.7 and measured end to end in Section 5.7."
            )
            inserted_figure = ("fig1_three_plane_framework.png",
                               "Fig. 1. Three-plane framework. Detection and explanation are dataset-driven; the crypto plane authenticates alerts and is measured on a host PC.")

        # Add the paragraph with its original style where possible.
        if text.startswith(("Learning/detection plane.", "Explanation plane.",
                            "Crypto plane.")):
            style_name = "List Bullet"
        try:
            doc.add_paragraph(text, style=style_name)
        except KeyError:
            doc.add_paragraph(text)

        if extra_paragraph:
            doc.add_paragraph(extra_paragraph)

        if extra_table:
            rows, caption = extra_table
            add_caption(doc, caption)
            add_table(doc, rows)

        if inserted_figure == "__FIG78__":
            add_figure(doc, FIG / "fig_pqc_sizes.png",
                       "Fig. 7. Public-key, ciphertext and signature sizes for ML-KEM and ML-DSA parameter sets.")
            add_figure(doc, FIG / "fig_pqc_latency_all.png",
                       "Fig. 8. Host-PC software latency for ML-KEM and ML-DSA parameter sets (500 iterations after warmup). Classical baselines are listed in Table 7 below.")
        elif inserted_figure:
            fname, caption = inserted_figure
            width = 5.0 if fname.startswith("fig_cm_") else 6.1
            add_figure(doc, FIG / fname, caption, width=width)

    # Rebuilt references (verified against Crossref / publisher records).
    doc.add_heading("References", level=1)
    references = [
        "[1] G. Ke, Q. Meng, T. Finley, T. Wang, W. Chen, W. Ma, Q. Ye, T.-Y. Liu, LightGBM: A highly efficient gradient boosting decision tree, Advances in Neural Information Processing Systems 30 (2017) 3146–3154.",
        "[2] S. M. Lundberg, S.-I. Lee, A unified approach to interpreting model predictions, Advances in Neural Information Processing Systems 30 (2017) 4765–4774.",
        "[3] National Institute of Standards and Technology, Module-lattice-based key-encapsulation mechanism standard, FIPS 203, 2024. DOI: 10.6028/NIST.FIPS.203.",
        "[4] National Institute of Standards and Technology, Module-lattice-based digital signature standard, FIPS 204, 2024. DOI: 10.6028/NIST.FIPS.204.",
        "[5] A. Sharma, S. Rani, Post-Quantum Cryptography (PQC) for IoT-Consumer Electronics Devices Integrated With Deep Learning, IEEE Transactions on Consumer Electronics 71(2) (2025) 4925–4933. DOI: 10.1109/TCE.2025.3569904.",
        "[6] S. Li, Y. He, Y. Xu, S. Xie, Y. Wang, Hybrid post-quantum explainable AI intrusion detection with SDN for heterogeneous IoT networks, Scientific Reports (2026). DOI: 10.1038/s41598-026-76310-5.",
        "[7] S. Mishra, T. Anithakumari, R. Sahay, R. K. Shrivastava, S. N. Mohanty, A. H. Shahid, LIRAD: lightweight tree-based approaches on resource constrained IoT devices for attack detection, Cluster Computing 28(2) (2025). DOI: 10.1007/s10586-024-04792-x.",
        "[8] F. Ebrahimi, R. Javidan, R. Akbari, Y. Hosseini, Intrusion detection in the internet of things using convolutional neural networks: an explainable AI approach, Cybersecurity 8 (2025). DOI: 10.1186/s42400-025-00369-2.",
        "[9] H. Randika, P. Sukarno, A. A. Wardana, Attack Detection on Edge IIoT Using Ensemble Learning and XAI Model Transparency, 2025 International Conference on Advancement in Data Science, E-learning and Information System (ICADEIS) (2025) 1–6. DOI: 10.1109/ICADEIS65852.2025.10933136.",
        "[10] Z. Abou El Houda, B. Brik, L. Khoukhi, “Why Should I Trust Your IDS?”: An explainable deep learning framework for intrusion detection systems in Internet of Things networks, IEEE Open Journal of the Communications Society 3 (2022) 1164–1176. DOI: 10.1109/OJCOMS.2022.3188750.",
        "[11] M. Al Rawajbeh, A. J. M. Soosai, L. K. Ramasamy, F. Khan, Trustworthy Adaptive AI for Real-Time Intrusion Detection in Industrial IoT Security, IoT 6(3) (2025) 53. DOI: 10.3390/iot6030053.",
        "[12] J. Adebayo, J. Gilmer, M. Muelly, I. Goodfellow, M. Hardt, B. Kim, Sanity Checks for Saliency Maps, Advances in Neural Information Processing Systems 31 (2018); arXiv:1810.03292.",
        "[13] I. E. Kumar, S. Venkatasubramanian, C. Scheidegger, S. Friedler, Problems with Shapley-value-based explanations as feature importance measures, Proceedings of Machine Learning Research 119 (2020) 3735–3745; arXiv:2002.11097.",
        "[14] M. M. Saeed, F. Alqahtani, AI and post-quantum cryptography powered cybersecurity approaches for IoT systems: a literature review, PeerJ Computer Science 12 (2026) e3502. DOI: 10.7717/peerj-cs.3502.",
        "[15] A. Alsaedi, N. Moustafa, Z. Tari, A. Mahmood, A. Anwar, TON_IoT telemetry dataset: A new generation dataset of IoT and IIoT for data-driven intrusion detection systems, IEEE Access 8 (2020) 165130–165150. DOI: 10.1109/ACCESS.2020.3022862.",
        "[16] T. M. Booij, I. Chiscop, E. Meeuwissen, N. Moustafa, F. T. H. den Hartog, ToN_IoT: The role of heterogeneity and the need for standardization of features and attack types in IoT network intrusion data sets, IEEE Internet of Things Journal 9(1) (2022) 485–496. DOI: 10.1109/JIOT.2021.3085194.",
        "[17] N. Moustafa, A new distributed architecture for evaluating AI-based security systems at the edge: Network TON_IoT datasets, Sustainable Cities and Society 72 (2021) 102994. DOI: 10.1016/j.scs.2021.102994.",
        "[18] N. Moustafa, J. Slay, UNSW-NB15: A comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set), 2015 Military Communications and Information Systems Conference (MilCIS) (2015) 1–6. DOI: 10.1109/MILCIS.2015.7348942.",
        "[19] N. Moustafa, J. Slay, The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set, Information Security Journal: A Global Perspective 25(1–3) (2016) 18–31.",
        "[20] M. A. Ferrag, O. Friha, D. Hamouda, L. Maglaras, H. Janicke, Edge-IIoTset: A new comprehensive realistic cyber security dataset of IoT and IIoT applications for centralized and federated learning, IEEE Access 10 (2022) 40281–40306. DOI: 10.1109/ACCESS.2022.3165809.",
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
    core.subject = "Neurocomputing manuscript (revised)"

    doc.save(str(OUT))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
