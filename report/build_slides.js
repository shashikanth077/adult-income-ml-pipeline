// Builds report/HW4_Slides_VGTU.pptx from the pipeline outputs.
// Run from the repo root:  node report/build_slides.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const J = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const eda = J("outputs/metrics/eda_stats.json");
const tr = J("outputs/metrics/train_summary.json");
const te = J("outputs/metrics/test_metrics.json");
const FIG = (f) => path.join(ROOT, "outputs/figures", f);
const REPO = "github.com/shashikanth077/adult-income-ml-pipeline";
const R = te.results, thr = te.threshold, best = te.best_model;
const bestKey = `${best} (thr=${thr.toFixed(2)})`;
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const f3 = (x) => Number(x).toFixed(3);

const THEME = {
  name: "VGTU Census",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F2A", lt1: "FFFFFF", dk2: "1E2761", lt2: "EEF2FA",
    accent1: "1E2761", accent2: "E8833A", accent3: "2A6FDB", accent4: "2E9E5B",
    accent5: "8A94A6", accent6: "C0392B", hlink: "2A6FDB", folHlink: "6D4C9F",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Homework 4 - Structuring and Delivering AI Projects";
pres.author = "[Name Surname]";
const C = { text1: HEX.dk1, text2: HEX.dk2, background1: HEX.lt1, background2: HEX.lt2, accent2: HEX.accent2, accent3: HEX.accent3, accent6: HEX.accent6 };

const FOOT = "VILNIUS TECH  |  FMITM24103 AI System Engineering  |  Homework 4";
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.7, fontFace: "Cambria", fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.6, fontFace: "Calibri", fontSize: 18, color: C.background2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontFace: "Cambria", fontSize: 32, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: 0.6, y: 7.02, w: 9, h: 0.3, fontSize: 10, color: HEX.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.02, w: 0.5, h: 0.3, fontSize: 10, color: HEX.accent5, align: "right" },
});

function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }
// place an image inside a box, keeping aspect ratio
function img(slide, file, x, y, w, h, name) {
  const s = pngSize(FIG(file)); const r = s.w / s.h;
  let iw = w, ih = w / r; if (ih > h) { ih = h; iw = h * r; }
  slide.addImage({ path: FIG(file), x: x + (w - iw) / 2, y: y + (h - ih) / 2, w: iw, h: ih, altText: name, objectName: name });
}
function card(slide, x, y, w, h, title, body, opts = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: opts.fill || C.background2 }, line: { type: "none" }, objectName: `card ${title}` });
  slide.addText(title, { x: x + 0.2, y: y + 0.12, w: w - 0.4, h: 0.45, fontSize: 18, bold: true, color: opts.titleColor || C.text2, margin: 0, isTextBox: true, valign: "top" });
  slide.addText(body, { x: x + 0.2, y: y + 0.6, w: w - 0.4, h: h - 0.7, fontSize: opts.size || 16, color: C.text1, margin: 0, isTextBox: true, valign: "top", paraSpaceAfter: 4 });
}
function stat(slide, x, y, w, big, label, color) {
  slide.addText(big, { x, y, w, h: 0.95, fontSize: 44, bold: true, color: color || C.accent2, fontFace: "Cambria", margin: 0, isTextBox: true });
  slide.addText(label, { x, y: y + 0.95, w, h: 0.6, fontSize: 14, color: C.text1, margin: 0, isTextBox: true, valign: "top" });
}
const bullets = (items, size = 16) => items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, fontSize: size } }));

// 1. Title ------------------------------------------------------------------
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
s.addText("Predicting income >50K on the Adult census data", { placeholder: "title" });
s.addText([
  { text: "Homework 4: Structuring and Delivering AI Projects", options: { breakLine: true } },
  { text: "Artificial Intelligence System Engineering (FMITM24103), Vilnius Gediminas Technical University", options: { breakLine: true } },
  { text: "[Name Surname], group [Group]  |  Vilnius, 2026" },
], { placeholder: "body" });
s.addNotes("Introduce the project: an end-to-end, reproducible ML pipeline on the UCI Adult dataset following CRISP-DM.");

// 2. Problem & dataset -------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
s.addText("The task: who earns more than 50K a year?", { placeholder: "title" });
stat(s, 0.6, 1.5, 3.6, eda.rows.toLocaleString("en"), "census records (1994), 15 columns");
stat(s, 4.6, 1.5, 3.6, `${eda.positive_rate_pct}%`, "earn >50K: an imbalanced target");
stat(s, 8.6, 1.5, 3.9, "3", "models compared: baseline, bagging, boosting");
s.addText(bullets([
  "Binary classification: income >50K (1) vs ≤50K (0)",
  "Source: UCI Machine Learning Repository (Becker & Kohavi, 1996); mirror copy, SHA-256 " + eda.data_version_sha256.slice(0, 8),
  "Why it matters: income models feed credit, marketing and eligibility decisions, and the data has sex and race, so bias is a real risk",
  "Process: CRISP-DM, from data understanding to an evaluated, logged and reproducible model",
], 18), { x: 0.6, y: 3.8, w: 12.1, h: 2.9, color: C.text1, margin: 0, isTextBox: true, paraSpaceAfter: 8, valign: "top" });

// 3. Data quality ------------------------------------------------------------
pres.addSection({ title: "Data understanding" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data understanding" });
s.addText("The raw data is deliberately messy", { placeholder: "title" });
const cw = 3.85, cy = 1.45;
card(s, 0.6, cy, cw, 2.5, "Missing values", `"?" in workclass (${eda.missing_pct.workclass}%), occupation (${eda.missing_pct.occupation}%) and native-country (${eda.missing_pct["native-country"]}%); ${(100 * eda.rows_with_any_missing / eda.rows).toFixed(1)}% of rows affected`);
card(s, 0.6 + cw + 0.275, cy, cw, 2.5, "Skewed capital", `capital-gain is 0 for ${eda.capital_gain_zero_pct}% of people, max ${eda.capital_gain_max.toLocaleString("en")} (skew ${eda.capital_gain_skew})`);
card(s, 0.6 + 2 * (cw + 0.275), cy, cw, 2.5, "High cardinality", `native-country has ${eda.native_country_levels} levels; ${eda.united_states_pct}% are United-States`);
card(s, 0.6, cy + 2.75, cw, 2.5, "Redundancy", `education = education-num (one-to-one); marital-status ~ relationship (Cramér's V ${eda.cramers_v_marital_relationship})`);
card(s, 0.6 + cw + 0.275, cy + 2.75, cw, 2.5, "Noise", `fnlwgt (a sampling weight) has r = −0.006 with income; ${eda.duplicate_rows} duplicate rows; labels "<=50K." with a dot`);
card(s, 0.6 + 2 * (cw + 0.275), cy + 2.75, cw, 2.5, "Bias risk", `Men earn >50K in ${eda.positive_rate_by_sex_pct.Male}% of cases, women in ${eda.positive_rate_by_sex_pct.Female}%`, { fill: "FDEBDD", titleColor: C.accent6 });

// 4. EDA patterns ------------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data understanding" });
s.addText("Education, marriage and age drive income", { placeholder: "title" });
img(s, "fig4_income_rate_by_education_marital.png", 0.6, 1.4, 8.3, 3.2, "Income rate by education and marital status");
img(s, "fig2_age_hours_by_income.png", 0.6, 4.65, 8.3, 2.25, "Age and hours by income");
s.addText(bullets([
  `>50K rate climbs from ~5% (no high school) to over 70% (Masters and up)`,
  `Married-civ-spouse: ${eda.positive_rate_married_civ_spouse_pct}% earn >50K; never-married: ${eda.positive_rate_never_married_pct}%`,
  `High earners are older (${eda.age_mean_by_income[">50K"]} vs ${eda.age_mean_by_income["<=50K"]} years) and work longer (${eda.hours_mean_by_income[">50K"]} vs ${eda.hours_mean_by_income["<=50K"]} h)`,
  `Accuracy trap: always predicting ≤50K gives ${pct(R["Majority class (always <=50K)"].accuracy)}`,
], 15), { x: 9.2, y: 1.5, w: 3.5, h: 5.3, color: C.text1, margin: 0, isTextBox: true, paraSpaceAfter: 10, valign: "top" });

// 5. Pipeline ----------------------------------------------------------------
pres.addSection({ title: "Feature engineering" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Feature engineering" });
s.addText("One leak-free pipeline: 13 raw columns → 56 features", { placeholder: "title" });
img(s, "fig6_pipeline_diagram.png", 0.6, 1.3, 12.1, 4.75, "Feature engineering pipeline diagram");
s.addText("All transformations live in one scikit-learn ColumnTransformer + model Pipeline, so they are fitted on training folds only. Duplicates are removed before the stratified 80/20 split (seed 42).",
  { x: 0.6, y: 6.15, w: 12.1, h: 0.75, fontSize: 15, color: C.text1, margin: 0, isTextBox: true, italic: true });

// 6. FDT ---------------------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Feature engineering" });
s.addText("Feature Documentation Table (summary)", { placeholder: "title" });
const H = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 } } });
const fdt = [
  ["age, education-num", "Numerical / ordinal", "Standard scale", "Linear model needs similar scales; order already encoded"],
  ["workclass, occupation", "Categorical, ~5.7% missing", "\"?\" → \"Unknown\", one-hot", "Missingness carries information"],
  ["native-country", "Categorical, 41 levels", "<1% → \"Other\", one-hot", "89.7% United-States; avoids sparse columns"],
  ["capital-gain, capital-loss", "Skewed numerical", "has_ flag + log1p + scale", "92–95% zeros, long tail"],
  ["hours-per-week", "Numerical", "Scale + part_time flag (<35 h)", "Part-time is a non-linear signal"],
  ["marital-status, relationship, race, sex", "Categorical", "One-hot", "race / sex kept for the fairness check"],
  ["education, fnlwgt", "Categorical / numerical", "Dropped", "Duplicate of education-num; sampling weight"],
  ["income (target)", "Categorical", "Strip \".\"; ≤50K → 0, >50K → 1", "Numeric label"],
];
s.addTable([[H("Feature"), H("Type"), H("Transformation"), H("Reason")], ...fdt.map((r, i) => r.map((t) => ({ text: t, options: { fill: { color: i % 2 ? HEX.lt1 : HEX.lt2 } } })))],
  { x: 0.6, y: 1.4, w: 12.1, colW: [3.0, 2.6, 3.2, 3.3], fontSize: 14, color: HEX.dk1, border: { type: "solid", pt: 0.5, color: "C9D1E0" }, rowH: 0.6, valign: "middle", margin: [0.04, 0.08, 0.04, 0.08], objectName: "FDT table" });

// 7. Models ------------------------------------------------------------------
pres.addSection({ title: "Models and results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Models and results" });
s.addText("Three models, tuned with 5-fold CV on training data only", { placeholder: "title" });
const M = tr.models;
const pfmt = (o) => Object.entries(o).map(([k, v]) => `${k} = ${v === null ? "None" : typeof v === "number" && !Number.isInteger(v) ? Number(v).toPrecision(3) : v}`).join("\n");
[["Logistic Regression", "Baseline: linear, interpretable", "LogReg"], ["Random Forest", "Tree bagging: non-linear, robust", "RandomForest"], ["XGBoost", "Advanced boosting: strongest on tabular data", "XGBoost"]].forEach(([t, why, k], i) => {
  const x = 0.6 + i * 4.125;
  card(s, x, 1.45, 3.85, 5.2, t, `${why}\n\nRandomizedSearchCV, ${M[k].n_iter} settings, refit on ROC-AUC\n\nBest:\n${pfmt(M[k].best_params)}\n\nCV ROC-AUC ${f3(M[k].default_cv_metrics.roc_auc)} → ${f3(M[k].cv_metrics_best.roc_auc)}`, { fill: k === best ? "FDEBDD" : undefined, size: 15 });
});

// 8. Results chart -----------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Models and results" });
s.addText(`${best} wins on test, but the gain over the baseline is small`, { placeholder: "title" });
const labels = ["Logistic Regression", "Random Forest", "XGBoost", `XGBoost, thr ${thr.toFixed(2)}`];
const keys = ["LogReg", "RandomForest", "XGBoost", bestKey];
s.addChart(pres.charts.BAR, ["recall", "f1", "roc_auc"].map((m) => ({ name: { recall: "Recall", f1: "F1", roc_auc: "ROC-AUC" }[m], labels, values: keys.map((k) => +R[k][m].toFixed(3)) })), {
  x: 0.6, y: 1.35, w: 7.6, h: 5.5, barDir: "col", barGrouping: "clustered",
  chartColors: [HEX.accent3, HEX.accent2, HEX.dk2], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 10, dataLabelFormatCode: "0.00",
  dataLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0", catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelColor: "555555", valAxisLabelColor: "555555", valGridLine: { color: "E3E7EF", size: 0.5 }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "b", legendFontSize: 12, showTitle: false, objectName: "Test metrics chart",
});
const maj = R["Majority class (always <=50K)"];
stat(s, 8.6, 1.45, 4.1, f3(R.XGBoost.roc_auc), `XGBoost test ROC-AUC (CV estimate ${f3(M.XGBoost.cv_metrics_best.roc_auc)}): no over-tuning`);
stat(s, 8.6, 3.2, 4.1, `+${(100 * (R.XGBoost.accuracy - maj.accuracy)).toFixed(1)} pp`, `accuracy over always-≤50K (${pct(R.XGBoost.accuracy)} vs ${pct(maj.accuracy)})`, C.accent3);
stat(s, 8.6, 4.95, 4.1, `+${(100 * (R.XGBoost.accuracy - R.LogReg.accuracy)).toFixed(1)} pp`, "accuracy over logistic regression: feature engineering did most of the work", C.text2);

// 9. Confusion matrices ------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Models and results" });
s.addText("Most errors are missed high earners, not false alarms", { placeholder: "title" });
img(s, "fig7_confusion_matrices.png", 0.6, 1.3, 5.9, 5.6, "Confusion matrices");
const cmk = te.confusion_matrices;
const fnOf = (k) => cmk[k][1][0], fpOf = (k) => cmk[k][0][1];
card(s, 6.8, 1.4, 5.9, 2.6, "XGBoost at threshold 0.50", `Of 100 real high earners it finds ${Math.round(100 * R.XGBoost.recall)}. Of 100 people it flags as >50K, ${Math.round(100 * R.XGBoost.precision)} are right. Errors are mostly false negatives (${fnOf("XGBoost")} FN vs ${fpOf("XGBoost")} FP).`);
card(s, 6.8, 4.25, 5.9, 2.6, `XGBoost at threshold ${thr.toFixed(2)} (from OOF train)`, `Finds ${Math.round(100 * R[bestKey].recall)} of 100 high earners; ${Math.round(100 * R[bestKey].precision)} of 100 flags are right. ${fnOf("XGBoost") - fnOf(bestKey)} fewer misses for ${fpOf(bestKey) - fpOf("XGBoost")} more false alarms; best F1 (${f3(R[bestKey].f1)}).`, { fill: "FDEBDD" });

// 10. ROC + importance -------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Models and results" });
s.addText("XGBoost leads on ROC; marriage and capital matter most", { placeholder: "title" });
img(s, "fig8_roc_curves.png", 0.6, 1.35, 5.6, 5.5, "ROC curves");
img(s, "fig9_feature_importance.png", 6.5, 1.3, 6.2, 5.6, "Feature importance");

// 11. Fairness ---------------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Models and results" });
s.addText("Fairness check: high-earning women are found less often", { placeholder: "title" });
img(s, "fig11_fairness_by_sex.png", 0.6, 1.4, 7.6, 3.4, "Fairness by sex");
const f05 = te.fairness_by_sex[`${best} thr=0.50`], fT = te.fairness_by_sex[`${best} thr=${thr.toFixed(2)}`];
stat(s, 8.6, 1.45, 2.0, pct(f05.Female.recall, 0), "recall, women (thr 0.50)", C.accent6);
stat(s, 10.7, 1.45, 2.0, pct(f05.Male.recall, 0), "recall, men (thr 0.50)", C.text2);
stat(s, 8.6, 3.2, 2.0, pct(fT.Female.recall, 0), `recall, women (thr ${thr.toFixed(2)})`, C.accent6);
stat(s, 10.7, 3.2, 2.0, pct(fT.Male.recall, 0), `recall, men (thr ${thr.toFixed(2)})`, C.text2);
s.addText(bullets([
  "The equal-opportunity gap comes from the data: women are a small part of the >50K class",
  "A lower threshold narrows under-prediction for women but a recall gap remains",
  "Before real use: per-group thresholds, re-weighting, or removing sex and its proxies",
], 15), { x: 0.6, y: 5.0, w: 12.1, h: 1.85, color: C.text1, margin: 0, isTextBox: true, paraSpaceAfter: 6, valign: "top" });

// 12. Experiment tracking ----------------------------------------------------
pres.addSection({ title: "Wrap-up" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Wrap-up" });
s.addText("Every run is logged and reproducible", { placeholder: "title" });
const exps = fs.readFileSync(path.join(ROOT, "experiments.csv"), "utf8").trim().split("\n").slice(1).map((l) => l.match(/("([^"]|"")*"|[^,]*)(,|$)/g).map((x) => x.replace(/,$/, "").replace(/^"|"$/g, "")));
s.addTable([[H("ID"), H("Model"), H("Evaluated on"), H("Recall"), H("F1"), H("ROC-AUC")],
  ...exps.map((e, i) => [e[0], e[2], e[5], (+e[8]).toFixed(3), (+e[9]).toFixed(3), (+e[10]).toFixed(3)].map((t) => ({ text: t, options: { fill: { color: i % 2 ? HEX.lt1 : HEX.lt2 } } })))],
  { x: 0.6, y: 1.4, w: 7.9, colW: [0.9, 3.4, 1.6, 0.65, 0.65, 0.7], fontSize: 12, color: HEX.dk1, border: { type: "solid", pt: 0.5, color: "C9D1E0" }, rowH: 0.46, valign: "middle", margin: [0.03, 0.06, 0.03, 0.06], objectName: "Experiment log table" });
card(s, 8.8, 1.4, 3.9, 5.4, "Reproducibility kit", `Data version: SHA-256 ${eda.data_version_sha256.slice(0, 8)}…\nSeed 42 everywhere\nPinned requirements.txt\nScripts: eda → train → evaluate\nexperiments.csv + JSON metrics + joblib models\nRe-run from scratch gave identical metrics\n\nCode: ${REPO}`);

// 13. Conclusions ------------------------------------------------------------
s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Wrap-up" });
s.addText("Lessons learned", { x: 0.8, y: 0.8, w: 11.7, h: 1.0, fontFace: "Cambria", fontSize: 40, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
s.addText(bullets([
  "Leakage: fit every transform on training folds only; choose thresholds on out-of-fold predictions",
  `Imbalance: accuracy hides poor recall, so report precision, recall, F1 and ROC-AUC`,
  "Feature engineering beats model complexity: about +2 pp from XGBoost over the baseline",
  "Reproducibility needs a data hash, a seed, pinned versions and an experiment log",
  "Fairness checks belong in evaluation: the recall gap by sex must be addressed before use",
], 20), { x: 0.8, y: 2.1, w: 11.7, h: 4.6, color: HEX.lt1, margin: 0, isTextBox: true, paraSpaceAfter: 14, valign: "top" });

(async () => {
  const out = path.join(__dirname, "HW4_Slides_VGTU.pptx");
  await pres.writeFile({ fileName: out });
  console.log("wrote", out);
})();
