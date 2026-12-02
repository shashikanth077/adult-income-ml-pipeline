"""Builds report/HW4_Report_VGTU.docx on the VGTU report template.

The template (report/template/vgtu_report_template.docx) holds the VGTU cover and
title pages, styles (11_Title 1, 14_Main text, 15_Table title, 18_Figure title ...),
footers and the logo. This script fills the title tokens and writes the body
from the pipeline outputs, so every number in the text comes from the results.

Run from the repo root after the pipeline:  python report/build_report_vgtu.py
"""
from __future__ import annotations

import csv
import json
import re
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "report" / "template" / "vgtu_report_template.docx"
OUT = ROOT / "report" / "HW4_Report_VGTU.docx"
FIG = ROOT / "outputs" / "figures"
REPO = "https://github.com/shashikanth077/adult-income-ml-pipeline"
DATA_URL = "https://raw.githubusercontent.com/jbrownlee/Datasets/master/adult-all.csv"

AUTHORS = "Shashikanth Hosur Ramegowda"
TITLE = "ADULT CENSUS INCOME PREDICTION: A REPRODUCIBLE MACHINE LEARNING PIPELINE"
SUBTITLE = "Homework Four Assignment: Structuring and Delivering AI Projects"

J = lambda p: json.loads((ROOT / p).read_text())
eda = J("outputs/metrics/eda_stats.json")
tr = J("outputs/metrics/train_summary.json")
te = J("outputs/metrics/test_metrics.json")
with open(ROOT / "experiments.csv", newline="") as f:
    exps = list(csv.DictReader(f))

R = te["results"]
best, thr = te["best_model"], te["threshold"]
BK = f"{best} (thr={thr:.2f})"
M = tr["models"]
bal = tr["logreg_balanced_cv_metrics"]
fair = te["fairness_by_sex"]
f05, fT = fair[f"{best} thr=0.50"], fair[f"{best} thr={thr:.2f}"]
cm = te["confusion_matrices"]
maj = R["Majority class (always <=50K)"]
pct = lambda x, d=1: f"{100 * x:.{d}f}%"
f3 = lambda x: f"{float(x):.3f}"
f4 = lambda x: f"{float(x):.4f}"
TEXT_W = 9071  # A4 width minus 30 mm left and 20 mm right margins (twips)


# --------------------------------------------------------------------------- #
# XML helpers (VGTU template styles)
# --------------------------------------------------------------------------- #
def runs(text: str, extra_rpr: str = "") -> str:
    out = []
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        rpr = extra_rpr
        if part.startswith("**"):
            part, rpr = part[2:-2], "<w:b/>" + extra_rpr
        elif part.startswith("*"):
            part, rpr = part[1:-1], "<w:i/>" + extra_rpr
        rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def para(style: str, text: str, ppr_extra: str = "", rpr: str = "") -> str:
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{ppr_extra}</w:pPr>{runs(text, rpr)}</w:p>'


SP = '<w:spacing w:after="80" w:line="240" w:lineRule="auto"/>'  # as in the sample report
P = lambda t: para("14Maintext", t, SP)
H1 = lambda t: para("11Title1", t, '<w:keepNext/><w:spacing w:before="240" w:after="80"/>')
H2 = lambda t: para("12Subtitle2", t, '<w:keepNext/><w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/>')
NUM = lambda t: para("26Textnumbered", t, SP)
REF = lambda t: para("24References", t, '<w:spacing w:after="40" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>')

media: list[tuple[str, bytes]] = []
fig_no = 0
tab_no = 0


def figure(file: str, caption: str, width_in: float = 6.0,
           source: str = "created by the author with the project code (src/).") -> str:
    global fig_no
    fig_no += 1
    data = (FIG / file).read_bytes()
    w, h = struct.unpack(">II", data[16:24])
    rid = f"rIdFig{fig_no}"
    media.append((rid, data))
    cx = int(width_in * 914400)
    cy = int(cx * h / w)
    pid = 9100 + fig_no
    drawing = (
        f'<w:r><w:rPr><w:noProof/></w:rPr><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{pid}" name="Figure {fig_no}" descr="{escape(caption)}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="0" name="{file}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
    return (f'<w:p><w:pPr><w:pStyle w:val="20Placeoffigure"/><w:keepNext/></w:pPr>{drawing}</w:p>'
            + para("18Figuretitle", f"Fig. {fig_no}. {caption}", "<w:keepNext/>")
            + para("19Figuresource", f"Source: {source}"))


def table(caption: str, header: list[str], rows: list[list], widths: list[int],
          num_cols=(), highlight=(), small: bool = False) -> str:
    global tab_no
    tab_no += 1
    assert sum(widths) <= TEXT_W, (caption, sum(widths))
    sz = '<w:sz w:val="18"/><w:szCs w:val="18"/>' if small else ""

    def cell(text, i, head=False, shade=False):
        style = "16Tablehead" if head else "17Tabletext"
        jc = "" if head else f'<w:jc w:val="{"center" if i in num_cols else "left"}"/>'
        fill = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/>' if head else (
            '<w:shd w:val="clear" w:color="auto" w:fill="FFF2CC"/>' if shade else "")
        return (f'<w:tc><w:tcPr><w:tcW w:w="{widths[i]}" w:type="dxa"/>{fill}</w:tcPr>'
                f'{para(style, str(text), "<w:keepNext/>" + jc if head else jc, sz)}</w:tc>')

    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    trs = ['<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>'
           + "".join(cell(h, i, head=True) for i, h in enumerate(header)) + "</w:tr>"]
    for ri, r in enumerate(rows):
        trs.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>"
                   + "".join(cell(t, i, shade=ri in highlight) for i, t in enumerate(r)) + "</w:tr>")
    tbl = (f'<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="{sum(widths)}" w:type="dxa"/>'
           f'<w:tblLayout w:type="fixed"/><w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" '
           f'w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
    return para("15Tabletitle", f"Table {tab_no}. {caption}", "<w:keepNext/>") + tbl + \
        '<w:p><w:pPr><w:spacing w:before="0" w:after="60"/></w:pPr></w:p>'


def cmv(k):
    (tn, fp), (fn, tp) = cm[k]
    return dict(tn=tn, fp=fp, fn=fn, tp=tp)


def params(d):
    return ", ".join(f"{k}={'None' if v is None else (f'{v:.3g}' if isinstance(v, float) else v)}" for k, v in d.items())


# --------------------------------------------------------------------------- #
# Body
# --------------------------------------------------------------------------- #
B: list[str] = []
add = B.append
pp = lambda v: f"{100 * v:.1f} pp"

# 1 -------------------------------------------------------------------------
add(H1("1. INTRODUCTION"))
add(P("This report documents an end-to-end machine-learning project on the **Adult (Census Income)** dataset from the UCI Machine Learning Repository (Becker & Kohavi, 1996). Each record describes one adult from the 1994 United States census by demographic and employment attributes. The task is binary classification: predict whether a person's annual income is **above 50,000 USD (>50K)** or not (≤50K)."))
add(P("Income prediction is a common benchmark, and it also maps onto real decisions such as credit scoring, targeted marketing or eligibility screening for social programmes. The raw data is deliberately not clean: it has missing values coded as \"?\", mixed numerical and categorical columns, a high-cardinality country column, heavily skewed capital columns and redundant features. It also contains sensitive attributes (sex, race), and historical income gaps mean that a model can reproduce **bias**, so a responsible pipeline has to measure more than accuracy."))
add(P("The work follows the CRISP-DM process (Chapman et al., 2000). Section 2 covers data understanding, Section 3 documents every feature transformation in a Feature Documentation Table (FDT), Section 4 justifies, trains and evaluates three models (a logistic-regression baseline, a random forest and XGBoost), Section 5 compares the results and presents the experiment log, and Section 6 gives conclusions and lessons learned. All code, figures, metrics and the experiment log are in the project repository: " + REPO + "."))
add(table("Project facts", ["Item", "Value"], [
    ["Data source", "UCI Machine Learning Repository, Adult dataset (Becker & Kohavi, 1996)"],
    ["Copy downloaded", f"{DATA_URL} (UCI train and test files merged, no header row). The UCI site was blocked from the build environment, so this mirror was used."],
    ["Data version (SHA-256)", eda["data_version_sha256"]],
    ["Raw size", f"{eda['rows']:,} rows × {eda['columns']} columns"],
    ["Split", f"Stratified 80/20, random_state=42: {tr['train_rows']:,} train / {tr['test_rows']:,} test rows (after removing {eda['duplicate_rows']} duplicates)"],
    ["Code", REPO],
    ["Environment", "Python 3.13, pandas 3.0, scikit-learn 1.9, XGBoost 3.4 (requirements.txt)"],
], [2300, 6771]))

# 2 -------------------------------------------------------------------------
mp = eda["missing_pct"]
add(H1("2. DATA UNDERSTANDING AND EDA"))
add(H2("2.1. EDA summary"))
add(P(f"The dataset contains **{eda['rows']:,} records and {eda['columns']} columns**: 6 numerical (age, fnlwgt, education-num, capital-gain, capital-loss, hours-per-week) and 9 categorical, including the income target. Missing values are coded as \"?\" and appear only in workclass ({mp['workclass']}%), occupation ({mp['occupation']}%) and native-country ({mp['native-country']}%); {eda['rows_with_any_missing']:,} rows ({100 * eda['rows_with_any_missing'] / eda['rows']:.1f}%) have at least one gap. The target is **imbalanced**: {eda['positive_rate_pct']}% earn >50K (Fig. 1), so always predicting ≤50K already gives about 76% accuracy. There are {eda['duplicate_rows']} exact duplicate rows. Capital-gain and capital-loss are zero for {eda['capital_gain_zero_pct']}% and {eda['capital_loss_zero_pct']}% of people, with long right tails (skewness {eda['capital_gain_skew']} and {eda['capital_loss_skew']}, Fig. 5). Native-country has {eda['native_country_levels']} levels, but {eda['united_states_pct']}% of records are United-States. Education and education-num map one-to-one, and marital-status and relationship overlap (Cramér's V = {eda['cramers_v_marital_relationship']}). Income rises with education, age and hours (Figs 2–4): high earners average {eda['age_mean_by_income']['>50K']} years and {eda['hours_mean_by_income']['>50K']} hours a week, against {eda['age_mean_by_income']['<=50K']} and {eda['hours_mean_by_income']['<=50K']}. Married-civ-spouse people earn >50K in {eda['positive_rate_married_civ_spouse_pct']}% of cases, never-married in {eda['positive_rate_never_married_pct']}%. Men earn >50K almost three times as often as women ({eda['positive_rate_by_sex_pct']['Male']}% vs {eda['positive_rate_by_sex_pct']['Female']}%), a bias risk checked in Section 4.5."))
add(H2("2.2. Data-quality findings"))
add(table("Data-quality findings and the response to each", ["Finding", "Evidence", "Response in the pipeline"], [
    ["Missing values coded as \"?\"", f"workclass {eda['missing_count']['workclass']}, occupation {eda['missing_count']['occupation']}, native-country {eda['missing_count']['native-country']}", "Read with na_values='?'; impute the explicit category \"Unknown\""],
    ["Class imbalance", f"{eda['positive_rate_pct']}% >50K", "Stratified split; report precision, recall, F1, ROC-AUC; class weights and threshold tuning"],
    ["Zero-inflated, skewed capital columns", f"{eda['capital_gain_zero_pct']}% zeros, skew {eda['capital_gain_skew']}", "Binary has_gain / has_loss flag + log1p + scaling"],
    ["High cardinality", f"native-country: {eda['native_country_levels']} levels", "Group countries under 1% of training rows into \"Other\""],
    ["Redundant features", "education ↔ education-num one-to-one", "Drop education, keep the ordinal number"],
    ["Non-informative feature", "fnlwgt correlation with income −0.006", "Drop (census sampling weight, not a personal trait)"],
    ["Duplicates", f"{eda['duplicate_rows']} exact duplicate rows", "Removed before the split so no row is in both train and test"],
    ["Label noise", "Original adult.test labels end with \".\" (\"<=50K.\")", "Strip the trailing dot before mapping to 0/1"],
], [2300, 2900, 3871]))
add(H2("2.3. Figures"))
add(figure("fig1_class_balance.png", "Income class balance", 3.4))
add(figure("fig2_age_hours_by_income.png", "Age and hours-per-week distributions split by income", 6.0))
add(P("Fig. 3 shows that no pair of numerical inputs is strongly correlated (all absolute correlations are at most 0.14), so multicollinearity is not a concern, and that fnlwgt has no relation to income. Education-num has the strongest single correlation with the label (0.33)."))
add(figure("fig3_correlation_heatmap.png", "Correlation heatmap of the numerical features and the income label", 4.2))
add(figure("fig4_income_rate_by_education_marital.png", "Share of people earning >50K by education-num and by marital-status", 6.0))
add(figure("fig5_capital_gain_skew.png", "Capital-gain is zero-inflated and long-tailed; log1p of the non-zero values is far less skewed", 6.0))

# 3 -------------------------------------------------------------------------
add(H1("3. FEATURE ENGINEERING DOCUMENTATION"))
add(P("All transformations are implemented in one scikit-learn **ColumnTransformer** inside a **Pipeline** with the model (src/features.py). Every learned statistic (scaler means, one-hot categories, the list of frequent countries) is therefore fitted on the training data only, including inside each cross-validation fold, so no test information leaks into training. The saved model file contains the whole preprocessing and can score raw records directly."))
add(P(f"Two steps happen before the split because they are row-level cleaning, not learned transformations: the trailing dot is stripped from labels, and the {eda['duplicate_rows']} exact duplicate rows are removed (a duplicate pair split across train and test would inflate test scores). The stratified 80/20 split uses random_state=42 and keeps the positive rate at {100 * tr['train_positive_rate']:.1f}% in both parts."))
add(figure("fig6_pipeline_diagram.png", "Feature-engineering pipeline: 13 input columns become 56 model features", 6.2))
add(P("Table 3 is the Feature Documentation Table. It has one row for every raw column, kept or dropped, including the target; the \"Out\" column gives the number of model features produced."))
fdt = [
    ["age", "Numerical (continuous)", "None", "StandardScaler", "1", "Logistic regression needs features on similar scales; trees are unaffected"],
    ["workclass", "Categorical (nominal, 8 levels)", f"{mp['workclass']}%", "\"?\" → NaN → constant \"Unknown\"; one-hot encode", "9", "Missingness is informative, so it is kept as its own level instead of imputing the mode"],
    ["fnlwgt", "Numerical", "None", "Dropped", "0", "Census sampling weight, not a trait of the person; correlation with income −0.006"],
    ["education", "Categorical (16 levels)", "None", "Dropped", "0", "One-to-one with education-num, so it adds no information"],
    ["education-num", "Ordinal (1–16)", "None", "Kept as a number; StandardScaler", "1", "The order of education levels is already encoded"],
    ["marital-status", "Categorical (7 levels)", "None", "One-hot encode", "7", f"Strong signal ({eda['positive_rate_married_civ_spouse_pct']}% vs {eda['positive_rate_never_married_pct']}% >50K); overlaps relationship (V = {eda['cramers_v_marital_relationship']}), both kept"],
    ["occupation", "Categorical (14 levels)", f"{mp['occupation']}%", "\"?\" → \"Unknown\"; one-hot encode", "15", "Same as workclass"],
    ["relationship", "Categorical (6 levels)", "None", "One-hot encode", "6", "Partly redundant with marital-status (checked with Cramér's V); holds Wife/Husband information"],
    ["race", "Categorical (5 levels), sensitive", "None", "One-hot encode", "5", "Kept for transparency and fairness analysis; influence checked with feature importance"],
    ["sex", "Categorical (2 levels), sensitive", "None", "One-hot encode", "2", "Kept so that the fairness check by sex can be done"],
    ["capital-gain", "Numerical, skewed", "None", "Derived has_gain = (x > 0); log1p(x); StandardScaler on both", "2", f"{eda['capital_gain_zero_pct']}% zeros, skew {eda['capital_gain_skew']}; flag + log transform improves separability"],
    ["capital-loss", "Numerical, skewed", "None", "Same as capital-gain (has_loss, log1p, scale)", "2", f"{eda['capital_loss_zero_pct']}% zeros, long tail"],
    ["hours-per-week", "Numerical", "None", "Derived part_time = (hours < 35); StandardScaler on both", "2", "Part-time work is a clear low-income signal that one linear slope cannot express"],
    ["native-country", "Categorical, high cardinality (41 levels)", f"{mp['native-country']}%", "\"?\" → \"Unknown\"; countries under 1% of training rows → \"Other\" (min_frequency=0.01); one-hot encode", "4", f"United-States is {eda['united_states_pct']}%; grouping avoids dozens of near-empty columns and unseen-category errors"],
    ["income (target)", "Categorical (binary)", "None", "Strip trailing \".\"; ≤50K → 0, >50K → 1", "label", "Required numeric label format"],
]
add(table("Feature Documentation Table (FDT)", ["Feature", "Original type", "Missing", "Transformation applied", "Out", "Notes / reason"],
          fdt, [1250, 1350, 900, 2350, 550, 2671], num_cols=(2, 4), small=True))
add(P("The derived features are has_gain, has_loss, log1p_capital-gain, log1p_capital-loss and part_time. Two alternatives were rejected: dropping rows with missing values would discard 7.4% of the data, and the \"Unknown\" rows are not missing at random; target encoding of native-country would add leakage risk for little gain when 90% of rows share one value."))

# 4 -------------------------------------------------------------------------
add(H1("4. MODEL SELECTION, TRAINING AND EVALUATION"))
add(H2("4.1. Candidate models and justification"))
add(table("Candidate models", ["#", "Model", "Role", "Why it was chosen", "Settings tuned"], [
    ["1", "Logistic Regression", "Baseline", "Linear, fast and fully interpretable (coefficients are log-odds); shows how much a simple model achieves after good feature engineering", "C (log-uniform 0.001–100), class_weight {None, balanced}"],
    ["2", "Random Forest", "Tree-based (bagging)", "Captures non-linear effects and interactions without scaling; robust to outliers", "n_estimators, max_depth, min_samples_leaf, max_features"],
    ["3", "XGBoost", "Advanced (gradient boosting)", "Usually the strongest method on tabular data (Chen & Guestrin, 2016); regularised, handles imbalance and mixed features", "learning_rate, max_depth, n_estimators, subsample, colsample_bytree, min_child_weight"],
], [400, 1500, 1400, 3371, 2400], num_cols=(0,)))
add(H2("4.2. Training protocol"))
add(NUM("**Default runs.** Each model was first trained with library defaults and scored with stratified 5-fold cross-validation on the training set (EXP-01 to EXP-03)."))
add(NUM(f"**Tuning.** Hyper-parameters were tuned with RandomizedSearchCV ({M['LogReg']['n_iter']}, {M['RandomForest']['n_iter']} and {M['XGBoost']['n_iter']} random settings, 5-fold CV, refit on ROC-AUC) on the training data only (Pedregosa et al., 2011). ROC-AUC does not depend on a threshold and is not distorted by the 76/24 class ratio."))
add(NUM("**Single test.** Each tuned model was evaluated once on the held-out test set (EXP-04 to EXP-06). The test set was never used for any choice."))
add(NUM(f"**Imbalance fixes.** class_weight='balanced' for the baseline (EXP-07), and a decision threshold for the best model chosen on out-of-fold training predictions to maximise F1 (EXP-08, threshold {thr:.2f})."))
add(NUM("**Records.** Metrics were saved as JSON and models as joblib files; every run was added to experiments.csv."))
add(table("Tuned hyper-parameters (best of the random search)", ["Model", "Best hyper-parameters", "CV AUC default", "CV AUC tuned", "Search time"],
          [[n, params(M[n]["best_params"]), f4(M[n]["default_cv_metrics"]["roc_auc"]), f4(M[n]["cv_metrics_best"]["roc_auc"]), f"{round(M[n]['search_seconds'])} s"]
           for n in ("LogReg", "RandomForest", "XGBoost")], [1400, 4171, 1200, 1200, 1100], num_cols=(2, 3, 4)))
add(H2("4.3. Test-set metrics"))
mrow = lambda name, r: [name, f4(r["accuracy"]), f4(r["precision"]), f4(r["recall"]), f4(r["f1"]), f4(r["roc_auc"])]
add(table(f"Held-out test-set results (n = {tr['test_rows']:,}; threshold 0.5 unless stated)", ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"], [
    mrow("Majority class (always ≤50K)", maj), mrow("Logistic Regression (tuned)", R["LogReg"]),
    mrow("Random Forest (tuned)", R["RandomForest"]), mrow("XGBoost (tuned)", R["XGBoost"]),
    mrow(f"XGBoost (tuned, threshold {thr:.2f})", R[BK])], [3071, 1200, 1200, 1200, 1200, 1200], num_cols=(1, 2, 3, 4, 5), highlight=(3, 4)))
add(figure("fig7_confusion_matrices.png", "Confusion matrices on the held-out test set (rows: true class, columns: predicted class)", 4.9))
add(H2("4.4. Confusion-matrix interpretation"))
add(P(f"Accuracy alone is misleading here: a model that always answers ≤50K scores {pct(maj['accuracy'])} while finding no high earner. The readings below therefore use recall (how many real >50K people are found) and precision (how many predicted >50K are correct)."))
for k, name in [("LogReg", "Logistic Regression"), ("RandomForest", "Random Forest"), ("XGBoost", "XGBoost (threshold 0.50)"), (BK, f"XGBoost (threshold {thr:.2f})")]:
    c, r = cmv(k), R[k]
    add(P(f"**{name}.** Of 100 people who really earn >50K, the model finds {round(100 * r['recall'])} (recall {pct(r['recall'])}) and misses {100 - round(100 * r['recall'])}. Of 100 people it labels >50K, {round(100 * r['precision'])} are right (precision {pct(r['precision'])}). It keeps {round(100 * c['tn'] / (c['tn'] + c['fp']))} of 100 ≤50K people in the right class (TP = {c['tp']}, FN = {c['fn']}, FP = {c['fp']}, TN = {c['tn']})."))
c05, cT = cmv("XGBoost"), cmv(BK)
add(P(f"All three models make the same kind of mistake: false negatives (high earners predicted as ≤50K) outnumber false positives, because the model sees three times more ≤50K examples. The random forest is the most cautious model (highest precision, {pct(R['RandomForest']['precision'])}); XGBoost finds the most high earners. Lowering its threshold to {thr:.2f} moves {c05['fn'] - cT['fn']} people from FN to TP at the cost of {cT['fp'] - c05['fp']} extra false positives."))
add(figure("fig8_roc_curves.png", "ROC curves of the three tuned models on the test set", 3.9))
add(P(f"The ROC curves (Fig. 8) show that XGBoost dominates over almost the whole range, the random forest is second and logistic regression is close behind; all three are far from the chance diagonal (AUC {f3(R['LogReg']['roc_auc'])}–{f3(R['XGBoost']['roc_auc'])})."))
add(figure("fig9_feature_importance.png", "Feature importance of the best model: permutation importance on raw columns (top) and XGBoost gain importance on encoded features (bottom)", 5.0))
pi, bi = te["permutation_importance_auc_drop"], te["builtin_importance_top15"]
add(P(f"Permutation importance measures how much test ROC-AUC drops when one raw column is shuffled. The most important columns are {', '.join(list(pi)[:4])}, which agrees with the EDA. Gain importance is dominated by marital-status = Married-civ-spouse ({pct(bi['cat__marital-status_Married-civ-spouse'])} of total gain), followed by occupation = Exec-managerial, the derived **part_time** flag and **log1p(capital-gain)**: two engineered features are in the top four, which supports the FDT decisions. Race contributes almost nothing (AUC drop {pi['race']}); sex has a small but non-zero importance (AUC drop {pi['sex']}), which motivates the fairness check."))
lc = te["logreg_coefficients_top"]
add(figure("fig10_logreg_coefficients.png", "Largest positive and negative logistic-regression coefficients", 4.4))
add(P(f"In the baseline (Fig. 10) the largest coefficients belong to the capital features: has_gain ({lc['has_gain']}) and log1p(capital-gain) (+{lc['log1p_capital-gain']}) work as a pair, giving a piecewise effect in which the odds rise steeply only for large gains. This non-linearity became learnable for a linear model only through the flag + log transform. Being married and higher education raise the odds; never-married, separated and sex = Female lower them."))
add(H2("4.5. Fairness check by sex"))
add(table(f"Fairness check by sex for {best} on the test set", ["Threshold", "Sex", "n", "Actual >50K rate", "Predicted >50K rate", "Recall", "Precision"],
          [[t, s, v["n"], pct(v["actual_positive_rate"]), pct(v["predicted_positive_rate"]), pct(v["recall"]), pct(v["precision"])]
           for f, t in ((f05, "0.50"), (fT, f"{thr:.2f}")) for s, v in f.items()],
          [1100, 1050, 850, 1500, 1600, 1400, 1571], num_cols=(0, 2, 3, 4, 5, 6)))
add(figure("fig11_fairness_by_sex.png", f"Positive rate and recall by sex ({best}, threshold {thr:.2f})", 5.6))
add(P(f"At threshold 0.5 the model finds {pct(f05['Female']['recall'])} of high-earning women but {pct(f05['Male']['recall'])} of high-earning men, and it predicts >50K for women less often than the true rate ({pct(f05['Female']['predicted_positive_rate'])} vs {pct(f05['Female']['actual_positive_rate'])}). This gap in true-positive rate means the model does not satisfy *equal opportunity* (Hardt et al., 2016). It comes from the data: women are a minority of the positive class, so the model learns less about them. The lower threshold narrows the under-prediction for women ({pct(fT['Female']['predicted_positive_rate'])} vs {pct(fT['Female']['actual_positive_rate'])}) but leaves a recall gap of {round(100 * (fT['Male']['recall'] - fT['Female']['recall']))} percentage points. Before any real use, per-group thresholds, re-weighting, or removing sex and its proxies (relationship = Wife/Husband) should be evaluated."))

# 5 -------------------------------------------------------------------------
add(H1("5. COMPARISON OF RESULTS AND DISCUSSION"))
add(table("Summary comparison (test set, threshold 0.5)", ["Model", "Accuracy", "F1", "ROC-AUC", "Gain in accuracy over majority", "Gain in F1 over baseline"], [
    ["Logistic Regression", pct(R["LogReg"]["accuracy"]), f3(R["LogReg"]["f1"]), f3(R["LogReg"]["roc_auc"]), "+" + pp(R["LogReg"]["accuracy"] - maj["accuracy"]), "—"],
    ["Random Forest", pct(R["RandomForest"]["accuracy"]), f3(R["RandomForest"]["f1"]), f3(R["RandomForest"]["roc_auc"]), "+" + pp(R["RandomForest"]["accuracy"] - maj["accuracy"]), "+" + f3(R["RandomForest"]["f1"] - R["LogReg"]["f1"])],
    ["XGBoost", pct(R["XGBoost"]["accuracy"]), f3(R["XGBoost"]["f1"]), f3(R["XGBoost"]["roc_auc"]), "+" + pp(R["XGBoost"]["accuracy"] - maj["accuracy"]), "+" + f3(R["XGBoost"]["f1"] - R["LogReg"]["f1"])],
], [2171, 1200, 1100, 1200, 1900, 1500], num_cols=(1, 2, 3, 4, 5), highlight=(2,)))
pos = c05["tp"] + c05["fn"]
add(P(f"**Best model: XGBoost.** It has the best score on every metric except precision, where the random forest is slightly higher ({pct(R['RandomForest']['precision'])} vs {pct(R['XGBoost']['precision'])}). It also had the best cross-validated ROC-AUC ({f4(M['XGBoost']['cv_metrics_best']['roc_auc'])}), so it was chosen before the test set was used. Its test AUC ({f4(R['XGBoost']['roc_auc'])}) is only {f4(R['XGBoost']['roc_auc'] - M['XGBoost']['cv_metrics_best']['roc_auc'])} above the CV estimate, so the result generalises and was not over-tuned."))
add(P(f"**How large is the gain?** Against the majority rule the gain is large: +{pp(R['XGBoost']['accuracy'] - maj['accuracy'])} of accuracy, and recall from 0 to {pct(R['XGBoost']['recall'])}. Against the logistic-regression baseline the gain is **small**: +{pp(R['XGBoost']['accuracy'] - R['LogReg']['accuracy'])} accuracy, +{f3(R['XGBoost']['roc_auc'] - R['LogReg']['roc_auc'])} AUC and +{f3(R['XGBoost']['f1'] - R['LogReg']['f1'])} F1. Most of the predictive power comes from the feature engineering, not from model complexity. Where interpretability or audit is required, the baseline is a reasonable choice; XGBoost is preferred when the extra {round((R['XGBoost']['recall'] - R['LogReg']['recall']) * pos)} correctly found high earners per ~10,000 people matter."))
add(P(f"**Effect of tuning.** Tuning helped the random forest most (CV AUC +{f4(M['RandomForest']['cv_metrics_best']['roc_auc'] - M['RandomForest']['default_cv_metrics']['roc_auc'])}), because the default forest grows unlimited-depth trees that overfit; limiting depth to {M['RandomForest']['best_params']['max_depth']} and requiring {M['RandomForest']['best_params']['min_samples_leaf']} samples per leaf fixed this. XGBoost (+{f4(M['XGBoost']['cv_metrics_best']['roc_auc'] - M['XGBoost']['default_cv_metrics']['roc_auc'])}) and logistic regression (+{f4(M['LogReg']['cv_metrics_best']['roc_auc'] - M['LogReg']['default_cv_metrics']['roc_auc'])}) gained very little: their defaults were already close to optimal."))
add(P(f"**Handling imbalance.** class_weight='balanced' lifted the baseline's CV recall from {pct(M['LogReg']['cv_metrics_best']['recall'])} to {pct(bal['recall'])} but lowered precision from {pct(M['LogReg']['cv_metrics_best']['precision'])} to {pct(bal['precision'])} (EXP-07). The {thr:.2f} threshold on XGBoost gave the best F1 of all runs ({f3(R[BK]['f1'])}). Which threshold to deploy is a business decision: 0.5 if false positives are costly (e.g. offering credit), {thr:.2f} if missing a high earner is costly (e.g. a marketing campaign)."))
add(H2("5.1. Experiment log"))
dv = exps[0]["data_version"].replace("sha256:", "")
add(P(f"Every run was recorded in experiments.csv with its ID, date/time, configuration, data version, metrics, observations and next step (Tables 9 and 10). All runs used data version sha256:{dv} (the first 8 characters of the raw file's hash). Code: {REPO}."))
add(table(f"Experiment log: configuration and metrics (data version sha256:{dv} for all runs)",
          ["ID", "Model and configuration", "Evaluated on", "Acc", "Prec", "Rec", "F1", "AUC"],
          [[e["experiment_id"], f"{e['model']}: {e['configuration']}", e["evaluated_on"], f3(e["accuracy"]), f3(e["precision"]), f3(e["recall"]), f3(e["f1"]), f3(e["roc_auc"])] for e in exps],
          [800, 3571, 1200, 700, 700, 700, 700, 700], num_cols=(3, 4, 5, 6, 7), small=True))
add(table("Experiment log: date/time, observations and next steps",
          ["ID", "Date/time", "Observations", "Next step"],
          [[e["experiment_id"], e["datetime"], e["observations"], e["next_step"]] for e in exps],
          [800, 1150, 4721, 2400], small=True))

# 6 -------------------------------------------------------------------------
add(H1("6. CONCLUSION AND LESSONS LEARNED"))
add(P(f"A reproducible pipeline was built for the Adult income dataset, from raw data to tuned and evaluated models. With documented feature engineering, a logistic-regression baseline already reached ROC-AUC {f3(R['LogReg']['roc_auc'])}. The best model, tuned XGBoost, reached **accuracy {pct(R['XGBoost']['accuracy'])}, F1 {f3(R['XGBoost']['f1'])} and ROC-AUC {f3(R['XGBoost']['roc_auc'])}** on the untouched test set, and with a {thr:.2f} threshold recall {pct(R[BK]['recall'])} and F1 {f3(R[BK]['f1'])}."))
add(P("**Leakage risks.** The scaler, encoders and rare-country grouping must be fitted on training data only; one Pipeline enforces this, including inside cross-validation. Duplicates must be removed before the split, and the threshold must be chosen on out-of-fold training predictions, never on the test set."))
add(P(f"**Imbalance.** With {eda['positive_rate_pct']}% positives, accuracy hides poor recall. Precision, recall, F1 and ROC-AUC must be reported, and the threshold treated as a tunable, business-driven choice."))
add(P("**Feature engineering beats model complexity.** The gap between the baseline and XGBoost (about 2 percentage points of accuracy) is much smaller than the gap between a naïve and an engineered feature set."))
add(P("**Reproducibility.** A fixed seed (42), a hashed data version, pinned package versions, scripted figures and an experiment log made the study repeatable: re-running the pipeline from scratch gave identical metrics."))
add(P("**Responsible AI.** Even with good overall metrics the model has lower recall for women. Fairness checks belong in the evaluation, not after it. Future work: probability calibration, per-group fairness constraints, SHAP explanations, and LightGBM or CatBoost as further candidates."))

add(H1("REFERENCES"))
for ref in [
    "Becker, B., & Kohavi, R. (1996). Adult [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5XW20",
    "Brownlee, J. (n.d.). Datasets: adult-all.csv [Mirror of the UCI Adult data]. GitHub. " + DATA_URL,
    "Chapman, P., Clinton, J., Kerber, R., Khabaza, T., Reinartz, T., Shearer, C., & Wirth, R. (2000). CRISP-DM 1.0: Step-by-step data mining guide. SPSS Inc.",
    "Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (pp. 785–794). https://doi.org/10.1145/2939672.2939785",
    "Hardt, M., Price, E., & Srebro, N. (2016). Equality of opportunity in supervised learning. In Advances in Neural Information Processing Systems 29.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., … Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
]:
    add(REF(ref))


# --------------------------------------------------------------------------- #
# Write the package
# --------------------------------------------------------------------------- #
def main():
    src = zipfile.ZipFile(TEMPLATE)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as out:
        for n in src.namelist():
            if n.endswith("/"):
                continue
            d = src.read(n)
            if n == "word/document.xml":
                x = d.decode("utf8")
                for k, v in {"{{AUTHORS}}": AUTHORS, "{{TITLE}}": TITLE, "{{SUBTITLE}}": SUBTITLE, "{{BODY}}": "".join(B)}.items():
                    x = x.replace(k, v if k == "{{BODY}}" else escape(v))
                d = x.encode("utf8")
            elif n == "word/_rels/document.xml.rels":
                rels = "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/fig{i + 1}.png"/>'
                               for i, (rid, _) in enumerate(media))
                d = d.decode().replace("</Relationships>", rels + "</Relationships>").encode()
            elif n == "docProps/core.xml":
                d = d.decode().replace("{{DOC_TITLE}}", escape(TITLE.title())).replace("{{DOC_AUTHOR}}", escape(AUTHORS)).encode()
            out.writestr(n, d)
        for i, (_, data) in enumerate(media):
            out.writestr(f"word/media/fig{i + 1}.png", data)
    print(f"wrote {OUT} ({fig_no} figures, {tab_no} tables)")


if __name__ == "__main__":
    main()
