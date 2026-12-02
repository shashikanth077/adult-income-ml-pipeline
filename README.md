# Adult Income Prediction: a reproducible ML pipeline

[![Python](https://img.shields.io/badge/python-3.13-blue)](requirements.txt)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9-orange)](requirements.txt)
[![XGBoost](https://img.shields.io/badge/XGBoost-3.4-green)](requirements.txt)
[![Reproducible](https://img.shields.io/badge/reproducible-seed%2042-brightgreen)](#how-to-reproduce)

Predicting whether an adult earns **more than 50K USD a year** from 1994 US census data. The project shows a complete, leak-free machine-learning workflow: messy data cleaning, documented feature engineering, three models compared with cross-validation, a single final test, a fairness check and a logged experiment history.

> Built for *Structuring and Delivering AI Projects* (Homework 4, AI System Engineering, Vilnius Gediminas Technical University).

---

## Headline results

Held-out test set (9,758 people, never used for any choice):

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Always predict ≤50K (baseline floor) | 0.761 | 0.000 | 0.000 | 0.000 | 0.500 |
| Logistic Regression (tuned) | 0.857 | 0.744 | 0.611 | 0.671 | 0.913 |
| Random Forest (tuned) | 0.871 | 0.794 | 0.625 | 0.700 | 0.924 |
| **XGBoost (tuned), best model** | **0.877** | 0.781 | 0.679 | **0.726** | **0.933** |
| XGBoost, threshold 0.38 | 0.865 | 0.700 | **0.764** | **0.730** | 0.933 |

- **Best model:** tuned XGBoost, ROC-AUC 0.933 and accuracy 87.7 %.
- **Why not just accuracy?** Always answering "≤50K" already gives 76 % accuracy, so recall and F1 are the numbers that matter here.
- **Surprising finding:** the gain over the logistic-regression baseline is small (+2 points of accuracy). Most of the predictive signal comes from feature engineering, not from model complexity.
- **Fairness check:** the model finds 57 % of high-earning women but 70 % of high-earning men at threshold 0.5. A recall gap by sex is documented and discussed rather than hidden.

<p align="center">
  <img src="outputs/figures/fig8_roc_curves.png" width="48%" alt="ROC curves of the three tuned models">
  <img src="outputs/figures/fig7_confusion_matrices.png" width="48%" alt="Confusion matrices on the test set">
</p>

---

## What is inside

| Phase | What it does | Where |
|---|---|---|
| Data understanding | Shape, missing values, class balance, skew, duplicates | `src/eda.py`, `notebooks/01_eda.ipynb` |
| Feature engineering | One `ColumnTransformer` = the Feature Documentation Table in code | `src/features.py` |
| Model selection | Default runs, `RandomizedSearchCV` tuning, imbalance fixes | `src/train.py` |
| Evaluation | Metrics, confusion matrices, ROC, importance, fairness by sex | `src/evaluate.py`, `notebooks/02_models.ipynb` |
| Experiment tracking | One row per run: config, data version, metrics, observations | `experiments.csv` |
| Report and slides | VGTU-format lab report (DOCX/PDF) and presentation (PPTX) | `report/` |

### Feature engineering highlights

- Missing `?` values become an explicit **"Unknown"** category instead of being dropped (7.4 % of rows).
- Skewed capital columns (92–95 % zeros) become `has_gain` / `has_loss` flags plus `log1p` transforms.
- Rare countries (under 1 % of training rows) are grouped into **"Other"**.
- `education` and `fnlwgt` are dropped (a duplicate and a sampling weight). `hours-per-week` gets a `part_time` flag.

### Figures

<p align="center">
  <img src="outputs/figures/fig4_income_rate_by_education_marital.png" width="90%" alt="Income rate by education and marital status">
</p>

<p align="center">
  <img src="outputs/figures/fig6_pipeline_diagram.png" width="90%" alt="Feature engineering pipeline">
</p>

---

## Project layout

```
data/raw/adult.csv              raw data (never edited)
src/
  features.py                   loading, cleaning, split, ColumnTransformer
  eda.py                        EDA statistics and figures 1–5
  pipeline_diagram.py           figure 6
  train.py                      default and tuned runs, imbalance fixes, experiments.csv
  evaluate.py                   test metrics, figures 7–11, fairness check
notebooks/                      EDA and model notebooks, executed
outputs/figures/                all figures (200 dpi)
outputs/metrics/                JSON metrics and results table
outputs/models/                 tuned pipelines (joblib)
experiments.csv                 experiment log
report/                         lab report (DOCX + PDF), slides (PPTX), builders, templates
requirements.txt                pinned dependencies
```

---

## How to reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# only if data/raw/adult.csv is missing:
curl -L https://raw.githubusercontent.com/jbrownlee/Datasets/master/adult-all.csv -o data/raw/adult.csv
sha256sum data/raw/adult.csv   # must be 21e0ea2f925a00338929a8c86c27354c72ac1c79819bcca81c7d91c3d64218c2

python -m src.eda              # EDA statistics and figures 1–5
python -m src.pipeline_diagram # figure 6
python -m src.train            # about 8 minutes on 4 CPUs; writes experiments.csv and models
python -m src.evaluate         # test metrics and figures 7–11
report/build.sh                # report (DOCX + PDF) and slides (needs LibreOffice for the PDF)
```

Everything uses `random_state=42`, so a re-run gives identical metrics. Only the timestamps in `experiments.csv` change.

**Data source:** UCI Machine Learning Repository, *Adult* dataset (Becker & Kohavi, 1996). The copy used is the jbrownlee mirror (UCI train and test merged, no header row, 48,842 rows) because the UCI site was blocked from the build environment.

---

## Leakage and reproducibility controls

- **No leakage:** the scaler, encoders and rare-country grouping are fitted on training data only, inside one scikit-learn `Pipeline`, including inside cross-validation.
- **Duplicates** are removed before the split, so no row appears in both train and test.
- **Honest evaluation:** hyper-parameters are tuned with 5-fold CV on the training set. The decision threshold is chosen on out-of-fold training predictions. The test set is used once.
- **Versioned data:** every experiment records the SHA-256 of the raw file.

---

## Lessons learned

1. **Accuracy hides poor recall** on imbalanced data (24 % positives). Report precision, recall, F1 and ROC-AUC.
2. **Feature engineering beats model complexity** here: the best model adds only about 2 points of accuracy over logistic regression.
3. **Fairness has to be measured.** The model is less likely to find high-earning women, so per-group checks belong in the evaluation.

---

## Author

**Shashikanth Hosur Ramegowda**, Vilnius Gediminas Technical University. Homework 4, *Structuring and Delivering AI Projects*.

Feedback and questions are welcome through GitHub issues.
