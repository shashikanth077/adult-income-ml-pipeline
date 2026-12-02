// Builds report/HW4_Report_VGTU.docx from the pipeline outputs.
// Run from the repo root after the pipeline:  node report/build_report.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType,
  AlignmentType, HeadingLevel, ShadingType, BorderStyle, PageBreak, Footer, PageNumber,
  TableOfContents, LevelFormat, PageOrientation, ExternalHyperlink, VerticalAlign, TabStopType, LeaderType,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const J = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const eda = J("outputs/metrics/eda_stats.json");
const tr = J("outputs/metrics/train_summary.json");
const te = J("outputs/metrics/test_metrics.json");
const REPO = "https://github.com/shashikanth077/adult-income-ml-pipeline";
const DATA_URL = "https://raw.githubusercontent.com/jbrownlee/Datasets/master/adult-all.csv";

// ---- minimal CSV parser (quoted fields) -----------------------------------
function parseCSV(text) {
  const rows = []; let row = [], f = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true;
    else if (c === ",") { row.push(f); f = ""; }
    else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; }
    else if (c !== "\r") f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  const [h, ...body] = rows;
  return body.filter((r) => r.length === h.length).map((r) => Object.fromEntries(h.map((k, i) => [k, r[i]])));
}
const exps = parseCSV(fs.readFileSync(path.join(ROOT, "experiments.csv"), "utf8"));

// ---- formatting helpers ----------------------------------------------------
const FONT = "Times New Roman";
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const f3 = (x) => Number(x).toFixed(3);
const f4 = (x) => Number(x).toFixed(4);
const TEXT_W = 9354; // A4 width 11906 - 30 mm (1701) - 15 mm (851) left/right margins

function runs(text, base = {}) {
  // **bold** and *italic* inline markup
  return text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/).filter(Boolean).map((t) => {
    if (t.startsWith("**")) return new TextRun({ ...base, text: t.slice(2, -2), bold: true });
    if (t.startsWith("*")) return new TextRun({ ...base, text: t.slice(1, -1), italics: true });
    return new TextRun({ ...base, text: t });
  });
}
const P = (text, opts = {}) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, ...opts, children: runs(text) });
const HEADINGS = [];
const H1 = (t) => (HEADINGS.push([1, t]), 0) || new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => (HEADINGS.push([2, t]), 0) || new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (t) => new Paragraph({ numbering: { reference: "bullets", level: 0 }, alignment: AlignmentType.JUSTIFIED, children: runs(t) });
const ref = (t) => new Paragraph({ numbering: { reference: "refs", level: 0 }, alignment: AlignmentType.LEFT, children: runs(t) });
const numbered = (t) => new Paragraph({ numbering: { reference: "numbers", level: 0 }, alignment: AlignmentType.JUSTIFIED, children: runs(t) });

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}
let figNo = 0;
function figure(file, caption, widthIn = 6.3) {
  const { w, h, data } = pngSize(path.join(ROOT, "outputs/figures", file));
  const wpx = Math.round(widthIn * 96);
  figNo++;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 0, line: 240, lineRule: "auto" },
      children: [new ImageRun({ type: "png", data, transformation: { width: wpx, height: Math.round((wpx * h) / w) },
        altText: { title: caption, description: caption, name: file } })] }),
    new Paragraph({ style: "Caption", alignment: AlignmentType.CENTER, children: runs(`**Fig. ${figNo}.** ${caption}`) }),
  ];
}
let tabNo = 0;
const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(caption, header, rows, widths, opts = {}) {
  tabNo++;
  const total = widths.reduce((a, b) => a + b, 0);
  const size = opts.size || 20;
  const cell = (t, i, isHead, shade) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    shading: isHead ? { fill: "D9E2F3", type: ShadingType.CLEAR, color: "auto" }
      : shade ? { fill: "FFF2CC", type: ShadingType.CLEAR, color: "auto" } : undefined,
    children: [new Paragraph({ spacing: { before: 0, after: 0, line: 240 },
      alignment: (opts.numCols || []).includes(i) && !isHead ? AlignmentType.CENTER : AlignmentType.LEFT,
      children: runs(String(t), { size, bold: isHead || undefined, font: FONT }) })],
  });
  return [
    new Paragraph({ style: "Caption", keepNext: true, alignment: AlignmentType.LEFT, spacing: { before: 200, after: 80 },
      children: runs(`**Table ${tabNo}.** ${caption}`) }),
    new Table({
      width: { size: total, type: WidthType.DXA }, columnWidths: widths,
      rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, i, true)) }),
        ...rows.map((r, ri) => new TableRow({ cantSplit: true,
          children: r.map((t, i) => cell(t, i, false, (opts.highlight || []).includes(ri))) }))],
    }),
    new Paragraph({ spacing: { before: 0, after: 120 }, children: [] }),
  ];
}

// ---- numbers used in the text ---------------------------------------------
const R = te.results;
const best = te.best_model, thr = te.threshold;
const bestKey = `${best} (thr=${thr.toFixed(2)})`;
const M = tr.models;
const bal = tr.logreg_balanced_cv_metrics;
const fair = te.fairness_by_sex;
const fair05 = fair[`${best} thr=0.50`], fairT = fair[`${best} thr=${thr.toFixed(2)}`];
const cm = te.confusion_matrices;
const maj = R["Majority class (always <=50K)"];

// ---- title page (VGTU style) -----------------------------------------------
const center = (t, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0, line: 360 }, ...o.p,
  children: [new TextRun({ text: t, font: FONT, size: o.size || 24, bold: o.bold, allCaps: o.caps })] });
const titlePage = [
  center("VILNIUS GEDIMINAS TECHNICAL UNIVERSITY", { bold: true, size: 28 }),
  center("FACULTY OF FUNDAMENTAL SCIENCES", { bold: true }),
  center("DEPARTMENT OF INFORMATION TECHNOLOGIES", { size: 24 }),
  ...Array(6).fill(0).map(() => center("")),
  center("Artificial Intelligence System Engineering (FMITM24103)", { size: 24 }),
  center(""),
  center("HOMEWORK 4", { bold: true, size: 32 }),
  center("STRUCTURING AND DELIVERING AI PROJECTS", { bold: true, size: 28 }),
  center(""),
  center("Income Prediction on the Adult / Census Income Dataset:", { size: 26 }),
  center("a Reproducible Feature-Engineering, Model-Selection and Experiment-Tracking Pipeline", { size: 26 }),
  center("Laboratory report", { size: 24, p: { spacing: { before: 240 } } }),
  ...Array(5).fill(0).map(() => center("")),
  new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { line: 360 }, children: [new TextRun({ text: "Student: [Name Surname], group [Group]", font: FONT, size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { line: 360 }, children: [new TextRun({ text: "Lecturer: [Title Name Surname]", font: FONT, size: 24 })] }),
  ...Array(5).fill(0).map(() => center("")),
  center("Vilnius, 2026", { size: 24 }),
  new Paragraph({ children: [new PageBreak()] }),
];

// ---- sections ---------------------------------------------------------------
const intro = [
  H1("1. Introduction"),
  P("This report documents an end-to-end machine-learning project on the **Adult (Census Income)** dataset from the UCI Machine Learning Repository (Becker and Kohavi, 1996). Each record describes one adult from the 1994 United States census by demographic and employment attributes. The task is binary classification: predict whether a person's annual income is **above 50,000 USD (>50K)** or not (≤50K)."),
  P("Income prediction is a common benchmark, and it also maps onto real decisions such as credit scoring, targeted marketing or eligibility screening for social programmes. Two properties make it a useful engineering exercise. First, the raw data is deliberately not clean: it has missing values coded as \"?\", mixed numerical and categorical columns, a high-cardinality country column, heavily skewed capital columns and redundant features. Second, the data contains sensitive attributes (sex, race), and historical income gaps mean that a model can reproduce **bias**. A responsible pipeline therefore has to measure more than accuracy."),
  P("The work follows the CRISP-DM process. Section 2 covers data understanding; Section 3 documents every feature transformation in a Feature Documentation Table (FDT); Section 4 justifies, trains and evaluates three models (a logistic-regression baseline, a random forest and XGBoost); Section 5 compares the results and presents the experiment log; Section 6 lists conclusions and lessons learned. All code, figures, metrics and the experiment log are in the project repository:"),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [new ExternalHyperlink({ link: REPO, children: [new TextRun({ text: REPO, style: "Hyperlink" })] })] }),
  ...table("Project facts", ["Item", "Value"], [
    ["Data source", "UCI Machine Learning Repository, Adult dataset (Becker and Kohavi, 1996)"],
    ["Copy downloaded", `${DATA_URL} (UCI train and test files merged, no header row). The UCI site was blocked from the build environment, so this mirror was used.`],
    ["Data version (SHA-256)", eda.data_version_sha256],
    ["Raw size", `${eda.rows.toLocaleString("en")} rows × ${eda.columns} columns`],
    ["Split", `Stratified 80/20, random_state=42: ${tr.train_rows.toLocaleString("en")} train / ${tr.test_rows.toLocaleString("en")} test rows (after removing ${eda.duplicate_rows} duplicates)`],
    ["Environment", "Python 3.13, pandas 3.0, scikit-learn 1.9, XGBoost 3.4 (requirements.txt)"],
  ], [2400, 6954]),
];

const edaSec = [
  H1("2. Data Understanding and EDA"),
  H2("2.1 EDA summary"),
  P(`The dataset contains **${eda.rows.toLocaleString("en")} records and ${eda.columns} columns**: 6 numerical (age, fnlwgt, education-num, capital-gain, capital-loss, hours-per-week) and 9 categorical, including the income target. Missing values are coded as "?" and appear only in workclass (${eda.missing_pct.workclass}%), occupation (${eda.missing_pct.occupation}%) and native-country (${eda.missing_pct["native-country"]}%); ${eda.rows_with_any_missing.toLocaleString("en")} rows (${(100 * eda.rows_with_any_missing / eda.rows).toFixed(1)}%) have at least one gap. The target is **imbalanced**: ${eda.positive_rate_pct}% earn >50K (Fig. 1), so always predicting ≤50K already gives about 76% accuracy. There are ${eda.duplicate_rows} exact duplicate rows. Capital-gain and capital-loss are zero for ${eda.capital_gain_zero_pct}% and ${eda.capital_loss_zero_pct}% of people, with long right tails (skewness ${eda.capital_gain_skew} and ${eda.capital_loss_skew}, Fig. 5). Native-country has ${eda.native_country_levels} levels, but ${eda.united_states_pct}% of records are United-States. Education and education-num map one-to-one, and marital-status and relationship overlap (Cramér's V = ${eda.cramers_v_marital_relationship}). Income rises with education, age and hours (Figs 2–4): high earners average ${eda.age_mean_by_income[">50K"]} years and ${eda.hours_mean_by_income[">50K"]} hours a week, against ${eda.age_mean_by_income["<=50K"]} and ${eda.hours_mean_by_income["<=50K"]}. Married-civ-spouse people earn >50K in ${eda.positive_rate_married_civ_spouse_pct}% of cases, never-married in ${eda.positive_rate_never_married_pct}%. Men earn >50K almost three times as often as women (${eda.positive_rate_by_sex_pct.Male}% vs ${eda.positive_rate_by_sex_pct.Female}%), a bias risk checked in Section 4.5.`),
  H2("2.2 Data-quality findings"),
  ...table("Data-quality findings and the response to each", ["Finding", "Evidence", "Response in the pipeline"], [
    ["Missing values coded as \"?\"", `workclass ${eda.missing_count.workclass}, occupation ${eda.missing_count.occupation}, native-country ${eda.missing_count["native-country"]}`, "Read with na_values='?'; impute the explicit category \"Unknown\""],
    ["Class imbalance", `${eda.positive_rate_pct}% >50K`, "Stratified split; report precision, recall, F1, ROC-AUC; class weights and threshold tuning"],
    ["Zero-inflated, skewed capital columns", `${eda.capital_gain_zero_pct}% zeros, skew ${eda.capital_gain_skew}`, "Binary has_gain / has_loss flag + log1p + scaling"],
    ["High cardinality", `native-country: ${eda.native_country_levels} levels`, "Group countries under 1% of training rows into \"Other\""],
    ["Redundant features", "education ↔ education-num one-to-one", "Drop education, keep the ordinal number"],
    ["Non-informative feature", "fnlwgt correlation with income −0.006", "Drop (census sampling weight, not a personal trait)"],
    ["Duplicates", `${eda.duplicate_rows} exact duplicate rows`, "Removed before the split so no row is in both train and test"],
    ["Label noise", "Original adult.test labels end with \".\" (\"<=50K.\")", "Strip the trailing dot before mapping to 0/1"],
  ], [2300, 3000, 4054]),
  H2("2.3 Figures"),
  ...figure("fig1_class_balance.png", "Income class balance. About one person in four earns more than 50K.", 3.8),
  ...figure("fig2_age_hours_by_income.png", "Age and hours-per-week distributions split by income (densities)."),
  ...figure("fig3_correlation_heatmap.png", "Correlation heatmap of the numerical features and the income label. No pair of inputs is strongly correlated (all absolute correlations are at most 0.14), so multicollinearity is not a concern; fnlwgt has no relation to income.", 4.6),
  ...figure("fig4_income_rate_by_education_marital.png", "Share of people earning >50K by education-num and by marital-status."),
  ...figure("fig5_capital_gain_skew.png", "Capital-gain is zero-inflated and long-tailed; log1p of the non-zero values is far less skewed."),
];

const fdtRows = [
  ["age", "Numerical (continuous)", "None", "StandardScaler", "1", "Logistic regression needs features on similar scales; trees are unaffected"],
  ["workclass", "Categorical (nominal, 8 levels)", `${eda.missing_pct.workclass}%`, "\"?\" → NaN → constant \"Unknown\"; one-hot encode", "9", "Missingness is informative (\"Unknown\" rows earn less), so it is kept as its own level rather than imputed with the mode"],
  ["fnlwgt", "Numerical", "None", "Dropped", "0", "Census sampling weight, not a trait of the person; correlation with income −0.006"],
  ["education", "Categorical (16 levels)", "None", "Dropped", "0", "One-to-one with education-num, so it adds no information"],
  ["education-num", "Ordinal (1–16)", "None", "Kept as a number; StandardScaler", "1", "The order of education levels is already encoded"],
  ["marital-status", "Categorical (7 levels)", "None", "One-hot encode", "7", "Strong signal (44.6% vs 4.5% >50K); overlaps relationship (V = 0.49) but both kept as regularisation and trees handle it"],
  ["occupation", "Categorical (14 levels)", `${eda.missing_pct.occupation}%`, "\"?\" → \"Unknown\"; one-hot encode", "15", "Same as workclass"],
  ["relationship", "Categorical (6 levels)", "None", "One-hot encode", "6", "Partly redundant with marital-status (checked with Cramér's V); contains Wife/Husband information"],
  ["race", "Categorical (5 levels), sensitive", "None", "One-hot encode", "5", "Kept for transparency and fairness analysis; influence checked with feature importance"],
  ["sex", "Categorical (2 levels), sensitive", "None", "One-hot encode", "2", "Kept so that the fairness check by sex can be done"],
  ["capital-gain", "Numerical, skewed", "None", "Derived has_gain = (x > 0); log1p(x); StandardScaler on both", "2", `${eda.capital_gain_zero_pct}% zeros and skew ${eda.capital_gain_skew}; flag + log transform improves separability and helps the linear model`],
  ["capital-loss", "Numerical, skewed", "None", "Same as capital-gain (has_loss, log1p, scale)", "2", `${eda.capital_loss_zero_pct}% zeros, long tail`],
  ["hours-per-week", "Numerical", "None", "Derived part_time = (hours < 35); StandardScaler on both", "2", "Part-time work is a clear low-income signal that a linear model cannot form from a single slope"],
  ["native-country", "Categorical, high cardinality (41 levels)", `${eda.missing_pct["native-country"]}%`, "\"?\" → \"Unknown\"; countries under 1% of training rows → \"Other\" (OneHotEncoder min_frequency=0.01); one-hot encode", "4", "Most levels are tiny (United-States 89.7%); grouping avoids dozens of near-empty columns and unseen-category errors"],
  ["income (target)", "Categorical (binary)", "None", "Strip trailing \".\"; ≤50K → 0, >50K → 1", "label", "Required numeric label format"],
];

const feSec = [
  new Paragraph({ children: [new PageBreak()] }),
  H1("3. Feature Engineering Documentation"),
  P("All transformations are implemented in one scikit-learn **ColumnTransformer** inside a **Pipeline** with the model (src/features.py). This has two consequences. First, every statistic (scaler means, one-hot categories, the list of frequent countries) is learned from the training data only, including inside each cross-validation fold, so no test information leaks into training. Second, the saved model file contains the whole preprocessing, so it can score raw records directly."),
  P("Two steps happen before the split because they are row-level cleaning, not learned transformations: the trailing dot is stripped from labels, and the 52 exact duplicate rows are removed (a duplicate pair split across train and test would inflate test scores). The stratified 80/20 split uses random_state=42 and keeps the positive rate at 23.9% in both parts."),
  ...figure("fig6_pipeline_diagram.png", "Feature-engineering pipeline. The ColumnTransformer turns 13 input columns into 56 model features."),
  P("Table 3 is the Feature Documentation Table. It has one row for every raw column, kept or dropped, including the target. The \"Out\" column gives the number of model features produced."),
  ...table("Feature Documentation Table (FDT)", ["Feature", "Original type", "Missing", "Transformation applied", "Out", "Notes / reason"],
    fdtRows, [1250, 1350, 900, 2450, 550, 2854], { size: 18, numCols: [2, 4] }),
  P("The derived features are has_gain, has_loss, log1p_capital-gain, log1p_capital-loss and part_time. Other options were considered and rejected: dropping rows with missing values would discard 7.4% of the data, and the \"Unknown\" rows are not missing at random. Target encoding of native-country would add leakage risk for little gain, given that 90% of rows share one value."),
];

const modelRow = (name) => {
  const m = M[name];
  return [name, Object.entries(m.best_params).map(([k, v]) => `${k}=${v === null ? "None" : typeof v === "number" && !Number.isInteger(v) ? Number(v).toPrecision(3) : v}`).join(", "),
    f4(m.default_cv_metrics.roc_auc), f4(m.cv_metrics_best.roc_auc), `${Math.round(m.search_seconds)} s`];
};
const metRow = (label, r, name = label) => [name, f4(r.accuracy), f4(r.precision), f4(r.recall), f4(r.f1), f4(r.roc_auc)];
const cmTxt = (k) => { const [[tn, fp], [fn, tp]] = cm[k]; return { tn, fp, fn, tp }; };

const modelSec = [
  new Paragraph({ children: [new PageBreak()] }),
  H1("4. Model Selection, Training and Evaluation"),
  H2("4.1 Candidate models and justification"),
  ...table("Candidate models", ["#", "Model", "Role", "Why it was chosen", "Settings tuned"], [
    ["1", "Logistic Regression", "Baseline", "Linear, fast and fully interpretable (coefficients are log-odds); shows how much a simple model achieves after good feature engineering", "C (log-uniform 0.001–100), class_weight {None, balanced}"],
    ["2", "Random Forest", "Tree-based (bagging)", "Captures non-linear effects and interactions (e.g. married × education) without scaling; robust to outliers", "n_estimators, max_depth, min_samples_leaf, max_features"],
    ["3", "XGBoost", "Advanced (gradient boosting)", "Usually the strongest method on tabular data; regularised, handles imbalance and mixed features well", "learning_rate, max_depth, n_estimators, subsample, colsample_bytree, min_child_weight"],
  ], [400, 1600, 1500, 3454, 2400]),
  H2("4.2 Training protocol"),
  numbered("Each model was first trained with **library defaults** and scored with stratified 5-fold cross-validation on the training set (EXP-01 to EXP-03)."),
  numbered(`Hyper-parameters were tuned with **RandomizedSearchCV** (${M.LogReg.n_iter}, ${M.RandomForest.n_iter} and ${M.XGBoost.n_iter} random settings, 5-fold CV, refit on ROC-AUC) on the **training data only**. ROC-AUC was chosen because it does not depend on a threshold and is not distorted by the 76/24 class ratio.`),
  numbered("Each tuned model was evaluated **once** on the held-out test set (EXP-04 to EXP-06). The test set was never used for any choice."),
  numbered(`Two fixes for the imbalance were tried: class_weight='balanced' for the baseline (EXP-07), and a decision threshold for the best model chosen on **out-of-fold training predictions** to maximise F1 (EXP-08, threshold ${thr.toFixed(2)}).`),
  numbered("Metrics were saved as JSON and models as joblib files; every run was added to experiments.csv."),
  ...table("Tuned hyper-parameters (best of the random search)", ["Model", "Best hyper-parameters", "CV AUC default", "CV AUC tuned", "Search time"],
    ["LogReg", "RandomForest", "XGBoost"].map(modelRow), [1400, 4254, 1200, 1200, 1300], { numCols: [2, 3, 4] }),
  H2("4.3 Test-set metrics"),
  ...table("Held-out test-set results (n = 9,758; threshold 0.5 unless stated)", ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"], [
    metRow("maj", maj, "Majority class (always ≤50K)"),
    metRow("LogReg", R.LogReg, "Logistic Regression (tuned)"),
    metRow("RF", R.RandomForest, "Random Forest (tuned)"),
    metRow("XGB", R.XGBoost, "XGBoost (tuned)"),
    metRow("XGBt", R[bestKey], `XGBoost (tuned, threshold ${thr.toFixed(2)})`),
  ], [3354, 1200, 1200, 1200, 1200, 1200], { numCols: [1, 2, 3, 4, 5], highlight: [3, 4] }),
  ...figure("fig7_confusion_matrices.png", "Confusion matrices on the held-out test set (rows: true class, columns: predicted class).", 5.2),
  H2("4.4 Confusion-matrix interpretation"),
  P(`Accuracy alone is misleading here: a model that always answers ≤50K scores ${pct(maj.accuracy)} while finding no high earner at all. The readings below therefore use recall (how many real >50K people are found) and precision (how many predicted >50K are correct).`),
  ...["LogReg", "RandomForest", "XGBoost", bestKey].map((k) => {
    const c = cmTxt(k), r = R[k];
    const name = { LogReg: "Logistic Regression", RandomForest: "Random Forest", XGBoost: "XGBoost (threshold 0.5)" }[k] || `XGBoost (threshold ${thr.toFixed(2)})`;
    return bullet(`**${name}:** of 100 people who really earn >50K, the model finds ${Math.round(100 * r.recall)} (recall ${pct(r.recall)}) and misses ${100 - Math.round(100 * r.recall)}. Of 100 people it labels >50K, ${Math.round(100 * r.precision)} are right (precision ${pct(r.precision)}). It keeps ${Math.round(100 * c.tn / (c.tn + c.fp))} of 100 ≤50K people in the right class. Counts: TP = ${c.tp}, FN = ${c.fn}, FP = ${c.fp}, TN = ${c.tn}.`);
  }),
  P(`All three models make the same kind of mistake: false negatives (high earners predicted as ≤50K) outnumber false positives, because the model sees three times more ≤50K examples. The random forest is the most "cautious" model (highest precision, ${pct(R.RandomForest.precision)}). XGBoost finds the most high earners. Lowering its threshold to ${thr.toFixed(2)} moves ${cmTxt("XGBoost").fn - cmTxt(bestKey).fn} people from FN to TP at the cost of ${cmTxt(bestKey).fp - cmTxt("XGBoost").fp} extra false positives: recall rises to ${pct(R[bestKey].recall)} and precision falls to ${pct(R[bestKey].precision)}.`),
  ...figure("fig8_roc_curves.png", "ROC curves of the three tuned models on the test set.", 4.4),
  P(`The ROC curves (Fig. 8) show that XGBoost dominates over almost the whole range, the random forest is second and logistic regression is close behind. All three are far from the chance diagonal: AUC ${f3(R.LogReg.roc_auc)}–${f3(R.XGBoost.roc_auc)}.`),
  ...figure("fig9_feature_importance.png", "Feature importance of the best model: permutation importance on the raw columns (top) and XGBoost gain importance on the encoded features (bottom).", 5.6),
  P(`Permutation importance (top) measures how much test ROC-AUC drops when one raw column is shuffled. The most important columns are ${Object.keys(te.permutation_importance_auc_drop).slice(0, 4).join(", ")}, which agrees with the EDA. Built-in gain importance (bottom) is dominated by marital-status = Married-civ-spouse (${pct(te.builtin_importance_top15["cat__marital-status_Married-civ-spouse"])} of total gain), followed by occupation = Exec-managerial, the derived **part_time** flag and **log1p(capital-gain)**. Two engineered features are in the top four, which supports the FDT decisions. Race contributes almost nothing (AUC drop ${te.permutation_importance_auc_drop.race}). Sex has a small but non-zero importance (AUC drop ${te.permutation_importance_auc_drop.sex}; sex_Male ${pct(te.builtin_importance_top15["cat__sex_Male"])} of gain), which motivates the fairness check.`),
  ...figure("fig10_logreg_coefficients.png", "Largest positive and negative logistic-regression coefficients (baseline interpretability).", 4.8),
  P(`In the baseline (Fig. 10), the largest coefficients belong to the capital features: has_gain (${te.logreg_coefficients_top.has_gain}) and log1p(capital-gain) (+${te.logreg_coefficients_top["log1p_capital-gain"]}) work as a pair. Together they give a piecewise effect: a small gain lowers the odds relative to no gain, and the odds rise steeply only for large gains. This is a non-linearity that the flag + log transform made learnable for a linear model. Being married (Married-civ-spouse, Married-AF-spouse) and higher education raise the odds; never-married, separated and sex = Female lower them.`),
  H2("4.5 Fairness check by sex (optional)"),
  ...table(`Fairness check by sex for ${best} on the test set`, ["Threshold", "Sex", "n", "Actual >50K rate", "Predicted >50K rate", "Recall", "Precision"],
    [[fair05, "0.50"], [fairT, thr.toFixed(2)]].flatMap(([f, t]) => Object.entries(f).map(([s, v]) =>
      [t, s, v.n, pct(v.actual_positive_rate), pct(v.predicted_positive_rate), pct(v.recall), pct(v.precision)])),
    [1100, 1100, 900, 1550, 1650, 1450, 1604], { numCols: [2, 3, 4, 5, 6] }),
  ...figure("fig11_fairness_by_sex.png", `Positive rate and recall by sex (${best}, threshold ${thr.toFixed(2)}).`),
  P(`At threshold 0.5 the model finds ${pct(fair05.Female.recall)} of high-earning women but ${pct(fair05.Male.recall)} of high-earning men, and it predicts >50K for women less often than the true rate (${pct(fair05.Female.predicted_positive_rate)} vs ${pct(fair05.Female.actual_positive_rate)}). This gap in true-positive rate means the model does not satisfy *equal opportunity*. It comes from the data: women are a minority of the positive class, so the model learns less about them. The lower threshold narrows the under-prediction for women (${pct(fairT.Female.predicted_positive_rate)} vs ${pct(fairT.Female.actual_positive_rate)}) but leaves a recall gap of ${Math.round(100 * (fairT.Male.recall - fairT.Female.recall))} percentage points. Before any real use, per-group thresholds, re-weighting, or removing sex and its proxies (relationship = Wife/Husband) should be evaluated.`),
];

const logRows = exps.map((e) => [e.experiment_id, e.datetime, `${e.model}; ${e.configuration}`, e.data_version.replace("sha256:", ""), e.evaluated_on,
  f3(e.accuracy), f3(e.precision), f3(e.recall), f3(e.f1), f3(e.roc_auc), e.observations, e.next_step]);

const cmpSec = [
  new Paragraph({ children: [new PageBreak()] }),
  H1("5. Comparison of Results and Discussion"),
  ...table("Summary comparison (test set, threshold 0.5)", ["Model", "Accuracy", "F1", "ROC-AUC", "Gain in accuracy over majority", "Gain in F1 over baseline"], [
    ["Logistic Regression", pct(R.LogReg.accuracy), f3(R.LogReg.f1), f3(R.LogReg.roc_auc), `+${(100 * (R.LogReg.accuracy - maj.accuracy)).toFixed(1)} pp`, "—"],
    ["Random Forest", pct(R.RandomForest.accuracy), f3(R.RandomForest.f1), f3(R.RandomForest.roc_auc), `+${(100 * (R.RandomForest.accuracy - maj.accuracy)).toFixed(1)} pp`, `+${f3(R.RandomForest.f1 - R.LogReg.f1)}`],
    ["XGBoost", pct(R.XGBoost.accuracy), f3(R.XGBoost.f1), f3(R.XGBoost.roc_auc), `+${(100 * (R.XGBoost.accuracy - maj.accuracy)).toFixed(1)} pp`, `+${f3(R.XGBoost.f1 - R.LogReg.f1)}`],
  ], [2354, 1300, 1200, 1300, 1800, 1400], { numCols: [1, 2, 3, 4, 5], highlight: [2] }),
  P(`**Best model: XGBoost.** It has the best score on every metric except precision, where the random forest is slightly higher (${pct(R.RandomForest.precision)} vs ${pct(R.XGBoost.precision)}). It also had the best cross-validated ROC-AUC (${f4(M.XGBoost.cv_metrics_best.roc_auc)}), so it was chosen before the test set was used. Its test AUC (${f4(R.XGBoost.roc_auc)}) is only ${f4(R.XGBoost.roc_auc - M.XGBoost.cv_metrics_best.roc_auc)} above the CV estimate, which shows the result generalises and was not over-tuned.`),
  P(`**How large is the gain?** Against the trivial majority rule the gain is large: +${(100 * (R.XGBoost.accuracy - maj.accuracy)).toFixed(1)} percentage points of accuracy, and from 0 to ${pct(R.XGBoost.recall)} recall. Against the logistic-regression baseline the gain is **small**: +${(100 * (R.XGBoost.accuracy - R.LogReg.accuracy)).toFixed(1)} pp accuracy, +${f3(R.XGBoost.roc_auc - R.LogReg.roc_auc)} AUC and +${f3(R.XGBoost.f1 - R.LogReg.f1)} F1. Most of the predictive power comes from the feature engineering, not from model complexity. Where interpretability or audit is required, the baseline is a reasonable choice. XGBoost is preferred when the extra ${Math.round(R.XGBoost.recall * 2336 - R.LogReg.recall * 2336)} correctly found high earners per ~10,000 people matter.`),
  P(`**Effect of tuning.** Tuning helped the random forest most (CV AUC +${f4(M.RandomForest.cv_metrics_best.roc_auc - M.RandomForest.default_cv_metrics.roc_auc)}), because the default forest grows unlimited-depth trees that overfit; limiting depth to ${M.RandomForest.best_params.max_depth} and requiring ${M.RandomForest.best_params.min_samples_leaf} samples per leaf fixed this. XGBoost (+${f4(M.XGBoost.cv_metrics_best.roc_auc - M.XGBoost.default_cv_metrics.roc_auc)}) and logistic regression (+${f4(M.LogReg.cv_metrics_best.roc_auc - M.LogReg.default_cv_metrics.roc_auc)}) gained very little: their defaults were already close to optimal.`),
  P(`**Handling imbalance.** class_weight='balanced' lifted the baseline's CV recall from ${pct(M.LogReg.cv_metrics_best.recall)} to ${pct(bal.recall)} but lowered precision from ${pct(M.LogReg.cv_metrics_best.precision)} to ${pct(bal.precision)} (EXP-07). The threshold of ${thr.toFixed(2)} on XGBoost gave the best F1 of all runs (${f3(R[bestKey].f1)}). Which threshold to deploy is a business decision: 0.5 if false positives are costly (e.g. offering credit), ${thr.toFixed(2)} if missing a high earner is costly (e.g. a marketing campaign).`),
  H2("5.1 Experiment log"),
  P(`Every run was recorded in experiments.csv with its ID, time, configuration, data version (first 8 characters of the SHA-256 of the raw file), metrics, observations and next step. The log is reproduced in Table 9 (Appendix A, landscape page). Code: ${REPO}.`),
];

const conclSec = [
  H1("6. Conclusion and Lessons Learned"),
  P(`A reproducible pipeline was built for the Adult income dataset, from raw data to tuned and evaluated models. With documented feature engineering, a logistic-regression baseline already reached ROC-AUC ${f3(R.LogReg.roc_auc)}. The best model, tuned XGBoost, reached **accuracy ${pct(R.XGBoost.accuracy)}, F1 ${f3(R.XGBoost.f1)} and ROC-AUC ${f3(R.XGBoost.roc_auc)}** on the untouched test set. With a ${thr.toFixed(2)} threshold it reached recall ${pct(R[bestKey].recall)} and F1 ${f3(R[bestKey].f1)}.`),
  P("**Lessons learned:**"),
  bullet("**Leakage risks.** The scaler, encoders and rare-country grouping must be fitted on training data only. Putting them in one Pipeline enforces this, including inside cross-validation. Duplicates must be removed before the split, and the threshold must be chosen on out-of-fold training predictions, never on the test set."),
  bullet(`**Imbalance.** With ${eda.positive_rate_pct}% positives, accuracy hides poor recall. Precision, recall, F1 and ROC-AUC must be reported, and the threshold treated as a tunable, business-driven choice.`),
  bullet("**Feature engineering beats model complexity.** The gap between the baseline and XGBoost (about 2 pp accuracy) is much smaller than the gap between a naïve and an engineered feature set."),
  bullet("**Reproducibility.** A fixed seed (42), a hashed data version, pinned package versions, scripted figures and an experiment log made the whole study repeatable. Re-running the pipeline from scratch gave identical metrics."),
  bullet("**Responsible AI.** Even with good overall metrics the model has lower recall for women. Fairness checks belong in the evaluation, not as an afterthought."),
  P("**Future work:** probability calibration, per-group fairness constraints, SHAP explanations, and LightGBM/CatBoost (native categorical handling) as further candidates."),
  H1("References"),
  ref("Becker, B., and Kohavi, R. (1996). *Adult* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5XW20"),
  ref("Brownlee, J. Datasets repository, adult-all.csv (mirror of the UCI Adult data). " + DATA_URL),
  ref("Chen, T., and Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *Proc. 22nd ACM SIGKDD*, 785–794."),
  ref("Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830."),
  ref("Chapman, P. et al. (2000). *CRISP-DM 1.0: Step-by-step data mining guide*. SPSS Inc."),
  ref("Hardt, M., Price, E., and Srebro, N. (2016). Equality of opportunity in supervised learning. *NeurIPS 29*."),
];

const appendix = [
  H1("Appendix A. Experiment log"),
  ...table("Experiment log (experiments.csv); data version = first 8 characters of the SHA-256 hash", ["ID", "Date/time", "Model and configuration", "Data ver.", "Evaluated on", "Acc", "Prec", "Rec", "F1", "AUC", "Observations", "Next step"],
    logRows, [640, 900, 2700, 850, 1000, 560, 560, 560, 560, 560, 3300, 1500], { size: 15, numCols: [5, 6, 7, 8, 9] }),
];

// ---- static table of contents (page numbers from report/toc_pages.json, written by report/toc_pages.py) --
function tocEntries() {
  const f = path.join(__dirname, "toc_pages.json");
  const pages = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")) : {};
  const all = [...intro, ...edaSec, ...feSec, ...modelSec, ...cmpSec, ...conclSec, ...appendix];
  const heads = HEADINGS;
  return heads.map(([lvl, t]) => new Paragraph({
    tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W, leader: LeaderType.DOT }],
    indent: { left: lvl === 2 ? 400 : 0 }, spacing: { before: 0, after: 60 },
    children: [new TextRun({ text: t, bold: lvl === 1 }), new TextRun({ text: `\t${pages[t] || ""}` })],
  }));
}

// ---- document ---------------------------------------------------------------
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] });
const A4 = { width: 11906, height: 16838 };
const margin = { top: 1134, bottom: 1134, left: 1701, right: 851 };

const doc = new Document({
  creator: "[Name Surname]",
  title: "Homework 4 – Structuring and Delivering AI Projects",
  styles: {
    default: { document: { run: { font: FONT, size: 24 }, paragraph: { spacing: { line: 360, after: 120 } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, allCaps: true }, paragraph: { spacing: { before: 360, after: 200 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Caption", name: "Caption", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 20 }, paragraph: { spacing: { before: 60, after: 200, line: 240 } } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 283 } } } }] },
    { reference: "refs", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "[%1]", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 567 } } } }] },
    { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 340 } } } }] },
  ] },
  features: { updateFields: true },
  sections: [
    { properties: { page: { size: A4, margin } }, children: titlePage },
    { properties: { page: { size: A4, margin } }, footers: { default: footer }, children: [
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new TextRun({ text: "CONTENTS", bold: true, font: FONT, size: 28 })] }),
      ...tocEntries(),
      new Paragraph({ children: [new PageBreak()] }),
      ...intro, ...edaSec, ...feSec, ...modelSec, ...cmpSec, ...conclSec] },
    { properties: { page: { size: { ...A4, orientation: PageOrientation.LANDSCAPE }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
      footers: { default: footer }, children: appendix },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, "HW4_Report_VGTU.docx");
  fs.writeFileSync(out, buf);
  console.log("wrote", out);
});
