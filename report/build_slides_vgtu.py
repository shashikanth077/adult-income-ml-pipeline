"""Builds report/HW4_Slides_VGTU.pptx on the VGTU slide template (4:3).

Layouts from report/template/vgtu_slides_template.pptx: '1_Titulinis' (blue title
slide) and '1_Tekstas' (white content slide with the VILNIUS TECH logo).
Numbers come from the pipeline outputs.  Run:  python report/build_slides_vgtu.py
"""
from __future__ import annotations

import csv
import json
import struct
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "report" / "template" / "vgtu_slides_template.pptx"
OUT = ROOT / "report" / "HW4_Slides_VGTU.pptx"
FIG = ROOT / "outputs" / "figures"
REPO = "github.com/shashikanth077/adult-income-ml-pipeline"
AUTHORS = "Shashikanth Hosur Ramegowda"

J = lambda p: json.loads((ROOT / p).read_text())
eda, tr, te = J("outputs/metrics/eda_stats.json"), J("outputs/metrics/train_summary.json"), J("outputs/metrics/test_metrics.json")
with open(ROOT / "experiments.csv", newline="") as f:
    exps = list(csv.DictReader(f))
R, best, thr = te["results"], te["best_model"], te["threshold"]
BK = f"{best} (thr={thr:.2f})"
M = tr["models"]
maj = R["Majority class (always <=50K)"]
pct = lambda x, d=1: f"{100 * x:.{d}f}%"
f3 = lambda x: f"{float(x):.3f}"

# VGTU palette (as in the sample deck)
BLUE, LBLUE = "0B4DC7", "E6EEFB"
ORANGE, LORANGE, DORANGE = "F68B28", "FEF0E4", "B8441B"
RED, GREY, LGREY, SRC, BLACK, WHITE = "B42318", "8A8F9C", "EEF2FB", "595959", "000000", "FFFFFF"
rgb = RGBColor.from_string

prs = Presentation(TEMPLATE)
L_TITLE = next(l for l in prs.slide_layouts if l.name == "1_Titulinis")
L_TEXT = next(l for l in prs.slide_layouts if l.name == "1_Tekstas")
X0, W0 = 0.47, 9.06  # content left edge and width (inches)


# --------------------------------------------------------------------------- #
def new_slide(layout, title, keep=(0,)):
    s = prs.slides.add_slide(layout)
    for ph in list(s.placeholders):
        if ph.placeholder_format.idx not in keep:
            ph._element.getparent().remove(ph._element)
    if title is not None:
        t = s.shapes.title
        t.text = title
        if layout is L_TEXT:  # as in the sample deck: 28 pt, clear of the logo
            t.left, t.top, t.width, t.height = Inches(0.47), Inches(0.35), Inches(7.55), Inches(1.3)
            for p in t.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(28)
    return s


def text(s, x, y, w, h, parts, size=12, color=BLACK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=0):
    """parts: str or list of paragraphs; a paragraph is str or list of (text, {opts})."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paras = parts if isinstance(parts, list) else [parts]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if space:
            p.space_after = Pt(space)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.color.rgb = rgb(o.get("color", color))
    return tb


def rect(s, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, dash=False):
    r = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    r.fill.solid()
    r.fill.fore_color.rgb = rgb(fill)
    if line:
        r.line.color.rgb = rgb(line)
        r.line.width = Pt(1)
        if dash:
            from pptx.enum.dml import MSO_LINE
            r.line.dash_style = MSO_LINE.DASH
    else:
        r.line.fill.background()
    r.shadow.inherit = False
    return r


def source(s, t):
    text(s, X0, 7.0, W0, 0.33, t, size=9, color=SRC)


def image(s, file, x, y, w, h):
    data = (FIG / file).read_bytes()
    iw, ih = struct.unpack(">II", data[16:24])
    r = iw / ih
    ww, hh = (w, w / r) if w / r <= h else (h * r, h)
    s.shapes.add_picture(str(FIG / file), Inches(x + (w - ww) / 2), Inches(y + (h - hh) / 2), Inches(ww), Inches(hh))


def tile(s, x, y, w, h, big, label, fill=LBLUE, color=BLUE, big_size=20):
    rect(s, x, y, w, h, fill)
    text(s, x, y + 0.12, w, 0.5, [[(big, {"bold": True, "size": big_size, "color": color})]], align=PP_ALIGN.CENTER)
    text(s, x + 0.05, y + 0.62, w - 0.1, h - 0.68, label, size=10, color=BLACK, align=PP_ALIGN.CENTER)


def row(s, y, label, body, accent=BLUE, h=0.52):
    rect(s, X0, y, W0, h, LGREY)
    rect(s, X0, y, 0.06, h, accent)
    text(s, X0 + 0.15, y, 2.3, h, [[(label, {"bold": True, "color": accent})]], size=11, anchor=MSO_ANCHOR.MIDDLE)
    text(s, X0 + 2.5, y, W0 - 2.6, h, body, size=11, anchor=MSO_ANCHOR.MIDDLE)


def card(s, x, y, w, h, title, body, head=BLUE, fill=LBLUE, size=12):
    rect(s, x, y, w, h, fill)
    rect(s, x, y, w, 0.48, head)
    text(s, x + 0.1, y, w - 0.2, 0.48, [[(title, {"bold": True, "color": WHITE})]], size=13, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.1, y + 0.55, w - 0.2, h - 0.6, body, size=size, space=4)


def key_box(s, y, title, body, h=0.75, accent=ORANGE):
    rect(s, X0, y, W0, h, LGREY)
    rect(s, X0, y, 0.06, h, accent)
    text(s, X0 + 0.15, y + 0.05, W0 - 0.3, h - 0.1, [[(title, {"bold": True, "color": DORANGE if accent == ORANGE else accent})], body], size=12, anchor=MSO_ANCHOR.MIDDLE)


def table(s, x, y, w, col_w, header, rows, size=10, row_h=0.3):
    shp = s.shapes.add_table(len(rows) + 1, len(header), Inches(x), Inches(y), Inches(w), Inches(row_h * (len(rows) + 1)))
    t = shp.table
    for i, cw in enumerate(col_w):
        t.columns[i].width = Inches(cw)
    for r_i, r in enumerate([header] + rows):
        t.rows[r_i].height = Inches(row_h)
        for c_i, v in enumerate(r):
            c = t.cell(r_i, c_i)
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(BLUE if r_i == 0 else (LBLUE if r_i % 2 else WHITE))
            c.margin_left = c.margin_right = Inches(0.05)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = str(v)
            for run in p.runs:
                run.font.size = Pt(size)
                run.font.bold = r_i == 0
                run.font.color.rgb = rgb(WHITE if r_i == 0 else BLACK)
    return t


# --------------------------------------------------------------------------- #
# 1. Title
s = new_slide(L_TITLE, "Adult census income prediction", keep=(0, 10))
s.placeholders[10].text = "VILNIUS TECH · Homework 4"
text(s, 0.34, 2.55, 9.2, 0.9, [[("A reproducible ML pipeline for income prediction", {"bold": True, "size": 20})],
                                [("Homework Four Assignment · Structuring and delivering AI projects", {"size": 16})]], color=WHITE)
text(s, 0.34, 6.95, 9.3, 0.4, AUTHORS, size=12, color=WHITE)
s.notes_slide.notes_text_frame.text = "Introduce the project: an end-to-end, reproducible ML pipeline on the UCI Adult dataset, following CRISP-DM."

# 2. Task
s = new_slide(L_TEXT, "The task: who earns more than 50K a year?")
for i, (big, lab, fill, col) in enumerate([
    (f"{eda['rows']:,}", "census records (1994)", LBLUE, BLUE),
    (f"{eda['positive_rate_pct']:.1f}%", "earn >50K: an imbalanced target", LORANGE, DORANGE),
    ("15 → 56", "raw columns → model features", LBLUE, BLUE),
    ("3", "models: baseline, bagging, boosting", LORANGE, DORANGE)]):
    tile(s, X0 + i * 2.315, 1.85, 2.115, 1.35, big, lab, fill, col)
row(s, 3.45, "Problem", "Binary classification: income >50K (1) vs ≤50K (0) from demographic and job attributes")
row(s, 4.07, "Data", f"UCI Adult dataset; mirror copy, version sha256:{eda['data_version_sha256'][:8]}; stratified 80/20 split, seed 42")
row(s, 4.69, "Why it matters", "Income models feed credit, marketing and eligibility decisions; sex and race make bias a real risk", ORANGE)
row(s, 5.31, "Process", "CRISP-DM: data understanding → features (FDT) → 3 models → evaluation → experiment log")
key_box(s, 6.05, "Key question", "How good can a documented, leak-free pipeline get, and does a complex model add much?", h=0.8)
source(s, "Source: Becker & Kohavi (1996), UCI Machine Learning Repository.")

# 3. Messy data
s = new_slide(L_TEXT, "The raw data is deliberately messy")
mp = eda["missing_pct"]
cards = [
    ("Missing values", f"\"?\" in workclass ({mp['workclass']}%), occupation ({mp['occupation']}%) and native-country ({mp['native-country']}%); {100 * eda['rows_with_any_missing'] / eda['rows']:.1f}% of rows affected", BLUE, LBLUE),
    ("Skewed capital", f"capital-gain is 0 for {eda['capital_gain_zero_pct']}% of people; max {eda['capital_gain_max']:,} (skew {eda['capital_gain_skew']})", BLUE, LBLUE),
    ("High cardinality", f"native-country has {eda['native_country_levels']} levels; {eda['united_states_pct']}% are United-States", BLUE, LBLUE),
    ("Redundancy", f"education = education-num (one-to-one); marital-status ~ relationship (Cramér's V {eda['cramers_v_marital_relationship']})", ORANGE, LORANGE),
    ("Noise", f"fnlwgt (a sampling weight) has r = −0.006 with income; {eda['duplicate_rows']} duplicate rows; labels \"<=50K.\" with a dot", ORANGE, LORANGE),
    ("Bias risk", f"Men earn >50K in {eda['positive_rate_by_sex_pct']['Male']}% of cases, women in {eda['positive_rate_by_sex_pct']['Female']}%", RED, "FBE9E7"),
]
for i, (t, b, h, f) in enumerate(cards):
    card(s, X0 + (i % 2) * 4.6, 1.85 + (i // 2) * 1.7, 4.46, 1.55, t, b, h, f)
source(s, f"Source: EDA of the raw file ({eda['rows']:,} rows), outputs/metrics/eda_stats.json.")

# 4. EDA
s = new_slide(L_TEXT, "Education, marriage and age drive income")
image(s, "fig4_income_rate_by_education_marital.png", X0, 1.8, W0, 3.3)
tile(s, X0, 5.3, 2.9, 1.5, "5% → 70%+", ">50K rate from no high school to Masters and above")
tile(s, X0 + 3.08, 5.3, 2.9, 1.5, f"{eda['positive_rate_married_civ_spouse_pct']}% vs {eda['positive_rate_never_married_pct']}%", "married-civ-spouse vs never-married earning >50K", LORANGE, DORANGE)
tile(s, X0 + 6.16, 5.3, 2.9, 1.5, f"{pct(maj['accuracy'])}", "accuracy of always predicting ≤50K: the accuracy trap")
source(s, "Source: created by the author from the Adult data (Figs 2–4 of the report).")

# 5. Pipeline
s = new_slide(L_TEXT, "One leak-free pipeline: 13 columns, 56 features")
image(s, "fig6_pipeline_diagram.png", X0, 1.75, W0, 4.2)
key_box(s, 6.05, "Key point", "Every transform sits in one ColumnTransformer + model Pipeline, so it is fitted on training folds only.", h=0.8)
source(s, "Source: created by the author (src/features.py).")

# 6. FDT
s = new_slide(L_TEXT, "Feature Documentation Table (summary)")
fdt = [
    ["age, education-num", "Numerical / ordinal", "Standard scale", "Similar scales for the linear model"],
    ["workclass, occupation", "Categorical, ~5.7% missing", "\"?\" → \"Unknown\", one-hot", "Missingness carries information"],
    ["native-country", "Categorical, 41 levels", "<1% → \"Other\", one-hot", "89.7% United-States"],
    ["capital-gain, -loss", "Skewed numerical", "has_ flag + log1p + scale", "92–95% zeros, long tail"],
    ["hours-per-week", "Numerical", "Scale + part_time (<35 h)", "Part-time is a non-linear signal"],
    ["marital-status, relationship, race, sex", "Categorical", "One-hot", "race / sex kept for the fairness check"],
    ["education, fnlwgt", "Categ. / numerical", "Dropped", "Duplicate; sampling weight"],
    ["income (target)", "Categorical", "Strip \".\"; ≤50K → 0, >50K → 1", "Numeric label"],
]
table(s, X0, 1.85, W0, [2.35, 1.95, 2.45, 2.31], ["Feature", "Type", "Transformation", "Reason"], fdt, size=10, row_h=0.52)
source(s, "Full FDT with all 15 columns: Table 3 of the report.")

# 7. Models
s = new_slide(L_TEXT, "Three models, tuned on training data only")


def pfmt(d):
    return "\n".join(f"{k} = {'None' if v is None else (f'{v:.3g}' if isinstance(v, float) else v)}" for k, v in d.items())


for i, (name, why, k, head, fill) in enumerate([
    ("Logistic Regression", "Baseline: linear, interpretable", "LogReg", BLUE, LBLUE),
    ("Random Forest", "Bagging: non-linear, robust", "RandomForest", BLUE, LBLUE),
    ("XGBoost", "Boosting: strongest on tabular data", "XGBoost", ORANGE, LORANGE)]):
    card(s, X0 + i * 3.06, 1.85, 2.94, 4.9, name,
         [[(why, {"bold": True})], f"RandomizedSearchCV, {M[k]['n_iter']} settings, 5-fold CV, refit on ROC-AUC",
          [("Best settings:", {"bold": True})], pfmt(M[k]["best_params"]),
          [(f"CV ROC-AUC {f3(M[k]['default_cv_metrics']['roc_auc'])} → {f3(M[k]['cv_metrics_best']['roc_auc'])}", {"bold": True, "color": DORANGE if k == best else BLUE})]],
         head, fill, size=11)
source(s, "Source: outputs/metrics/train_summary.json; experiments EXP-01 to EXP-06.")

# 8. Results chart
s = new_slide(L_TEXT, "XGBoost wins, but the gain over the baseline is small")
cd = CategoryChartData()
cd.categories = ["Log. Regression", "Random Forest", "XGBoost", f"XGBoost thr {thr:.2f}"]
keys = ["LogReg", "RandomForest", "XGBoost", BK]
for m, lab in [("recall", "Recall"), ("f1", "F1"), ("roc_auc", "ROC-AUC")]:
    cd.add_series(lab, [round(R[k][m], 3) for k in keys])
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(X0), Inches(1.8), Inches(5.7), Inches(5.0), cd).chart
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.BOTTOM
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(10)
ch.value_axis.maximum_scale, ch.value_axis.minimum_scale = 1.0, 0.0
ch.value_axis.has_major_gridlines = True
ch.value_axis.major_gridlines.format.line.color.rgb = rgb("D9D9D9")
ch.value_axis.tick_labels.font.size = Pt(9)
ch.value_axis.tick_labels.number_format = "0.0"
ch.value_axis.tick_labels.number_format_is_linked = False
ch.category_axis.tick_labels.font.size = Pt(9)
for ser, col in zip(ch.plots[0].series, [BLUE, ORANGE, "1B2A4A"]):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = rgb(col)
pl = ch.plots[0]
pl.has_data_labels = True
pl.data_labels.number_format = "0.00"
pl.data_labels.number_format_is_linked = False
pl.data_labels.font.size = Pt(8)
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.gap_width = 80
tile(s, 6.4, 1.85, 3.13, 1.5, f3(R["XGBoost"]["roc_auc"]), f"XGBoost test ROC-AUC (CV {f3(M['XGBoost']['cv_metrics_best']['roc_auc'])}): no over-tuning", LORANGE, DORANGE, 24)
tile(s, 6.4, 3.5, 3.13, 1.5, f"+{100 * (R['XGBoost']['accuracy'] - maj['accuracy']):.1f} pp", f"accuracy over always-≤50K ({pct(R['XGBoost']['accuracy'])} vs {pct(maj['accuracy'])})", LBLUE, BLUE, 24)
tile(s, 6.4, 5.15, 3.13, 1.65, f"+{100 * (R['XGBoost']['accuracy'] - R['LogReg']['accuracy']):.1f} pp", "accuracy over logistic regression: features did most of the work", LBLUE, BLUE, 24)
source(s, f"Source: held-out test set, n = {tr['test_rows']:,} (Table 6 of the report).")

# 9. Confusion matrices
s = new_slide(L_TEXT, "Most errors are missed high earners")
image(s, "fig7_confusion_matrices.png", X0, 1.75, 4.6, 5.1)
cmk = te["confusion_matrices"]
fn = lambda k: cmk[k][1][0]
fp = lambda k: cmk[k][0][1]
card(s, 5.2, 1.85, 4.33, 2.4, "XGBoost, threshold 0.50",
     [f"Of 100 real high earners it finds {round(100 * R['XGBoost']['recall'])}.",
      f"Of 100 people it flags as >50K, {round(100 * R['XGBoost']['precision'])} are right.",
      f"Errors are mostly false negatives: {fn('XGBoost')} FN vs {fp('XGBoost')} FP."])
card(s, 5.2, 4.4, 4.33, 2.4, f"XGBoost, threshold {thr:.2f}",
     [f"Finds {round(100 * R[BK]['recall'])} of 100 high earners; {round(100 * R[BK]['precision'])} of 100 flags are right.",
      f"{fn('XGBoost') - fn(BK)} fewer misses for {fp(BK) - fp('XGBoost')} more false alarms.",
      f"Best F1 of all runs ({f3(R[BK]['f1'])}); threshold chosen on training folds."], ORANGE, LORANGE)
source(s, "Source: held-out test set; threshold chosen on out-of-fold training predictions (EXP-08).")

# 10. ROC + importance
s = new_slide(L_TEXT, "XGBoost leads on ROC; marriage and capital matter most")
image(s, "fig8_roc_curves.png", X0, 1.8, 4.3, 4.3)
image(s, "fig9_feature_importance.png", 4.9, 1.75, 4.63, 4.4)
pi = list(te["permutation_importance_auc_drop"])
key_box(s, 6.2, "Top columns", f"{', '.join(pi[:4])}. Race adds almost nothing; sex a little, so fairness is checked next.", h=0.7)
source(s, "Source: test set; permutation importance (5 shuffles) and XGBoost gain importance.")

# 11. Fairness
s = new_slide(L_TEXT, "Fairness check: high-earning women are found less often")
image(s, "fig11_fairness_by_sex.png", X0, 1.75, W0, 2.9)
fa = te["fairness_by_sex"]
f05, fT = fa[f"{best} thr=0.50"], fa[f"{best} thr={thr:.2f}"]
for i, (v, lab, fill, col) in enumerate([
    (f05["Female"]["recall"], "recall, women (thr 0.50)", "FBE9E7", RED), (f05["Male"]["recall"], "recall, men (thr 0.50)", LBLUE, BLUE),
    (fT["Female"]["recall"], f"recall, women (thr {thr:.2f})", "FBE9E7", RED), (fT["Male"]["recall"], f"recall, men (thr {thr:.2f})", LBLUE, BLUE)]):
    tile(s, X0 + i * 2.315, 4.8, 2.115, 1.2, pct(v, 0), lab, fill, col, 22)
key_box(s, 6.15, "Equal-opportunity gap", "Women are a small part of the >50K class. Before use: per-group thresholds, re-weighting, or removing sex and its proxies.", h=0.75, accent=RED)
source(s, "Source: held-out test set (Table 7 of the report); Hardt et al. (2016).")

# 12. Experiment log
s = new_slide(L_TEXT, "Every run is logged and reproducible")
table(s, X0, 1.85, 6.0, [0.75, 2.95, 0.75, 0.75, 0.8],
      ["ID", "Run", "Recall", "F1", "ROC-AUC"],
      [[e["experiment_id"], e["model"], f3(e["recall"]), f3(e["f1"]), f3(e["roc_auc"])] for e in exps], size=10, row_h=0.47)
card(s, 6.65, 1.85, 2.88, 4.25, "Reproducibility kit",
     [f"Data version sha256:{eda['data_version_sha256'][:8]}", "Seed 42 everywhere", "Pinned requirements.txt",
      "Scripts: eda → train → evaluate", "experiments.csv, JSON metrics, joblib models", "Re-run from scratch: identical metrics"], size=11)
source(s, f"Code: {REPO}. EXP-01–03 and EXP-07 are 5-fold CV on train; the rest are the test set.")

# 13. Lessons
s = new_slide(L_TEXT, "Final reflection: lessons learned")
for i, (t, b, col, fill) in enumerate([
    ("No leakage", "Fit every transform on training folds only; choose the threshold on out-of-fold predictions, never on test.", BLUE, LBLUE),
    ("Imbalance", f"With {eda['positive_rate_pct']:.1f}% positives, accuracy hides poor recall: report precision, recall, F1, ROC-AUC.", ORANGE, LORANGE),
    ("Features first", "Good features did most of the work: XGBoost adds only ~2 pp accuracy over the baseline.", BLUE, LBLUE)]):
    x = X0 + i * 3.06
    rect(s, x, 1.85, 2.94, 2.3, fill)
    rect(s, x, 1.85, 2.94, 0.06, col)
    text(s, x + 0.1, 2.0, 2.74, 0.45, [[(t, {"bold": True, "color": col if col == BLUE else DORANGE})]], size=15)
    text(s, x + 0.1, 2.5, 2.74, 1.6, b, size=13)
key_box(s, 4.45, "Reproducibility and fairness are part of engineering quality",
        "A data hash, a seed, pinned versions and an experiment log make results repeatable. The recall gap by sex must be fixed before real use.", h=1.2)
source(s, "Source: conclusions of this project (Section 6 of the report).")

# 14. References
s = new_slide(L_TEXT, "References")
refs = [
    "Becker, B., & Kohavi, R. (1996). Adult [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5XW20",
    "Brownlee, J. (n.d.). Datasets: adult-all.csv [Mirror of the UCI Adult data]. GitHub.",
    "Chapman, P., et al. (2000). CRISP-DM 1.0: Step-by-step data mining guide. SPSS Inc.",
    "Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proc. 22nd ACM SIGKDD, 785–794.",
    "Hardt, M., Price, E., & Srebro, N. (2016). Equality of opportunity in supervised learning. NeurIPS 29.",
    "Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. JMLR, 12, 2825–2830.",
    f"Project code and experiment log: {REPO}",
]
text(s, X0, 1.9, W0, 4.8, refs, size=10, space=6)

prs.core_properties.title = "Adult census income prediction - Homework 4"
prs.core_properties.author = AUTHORS
prs.save(OUT)
print("wrote", OUT, len(prs.slides), "slides")
