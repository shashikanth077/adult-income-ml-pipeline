# Adult / Census Income: reproducible ML pipeline (Homework 4)

Artificial Intelligence System Engineering (FMITM24103), Homework 4: *Structuring and Delivering AI Projects*.

The task is binary classification: predict whether a person earns more than 50K USD a year from 1994 US census attributes. The project follows CRISP-DM: data understanding → feature engineering (documented in a Feature Documentation Table) → three models (baseline, tree-based, advanced) → evaluation → experiment log.

## Data

| Item | Value |
|---|---|
| Source | UCI Machine Learning Repository, *Adult* (Becker & Kohavi, 1996) |
| Copy used | `https://raw.githubusercontent.com/jbrownlee/Datasets/master/adult-all.csv` (UCI train + test merged, no header, 48,842 rows). UCI itself was blocked from the build environment. |
| Data version (SHA-256) | `21e0ea2f925a00338929a8c86c27354c72ac1c79819bcca81c7d91c3d64218c2` |
| Location | `data/raw/adult.csv`. Never edited. |

## Layout

```
data/raw/adult.csv          raw data (read-only)
notebooks/01_eda.ipynb      EDA, executed with outputs
notebooks/02_models.ipynb   training results, evaluation and fairness, executed
src/features.py             loading, cleaning, split, ColumnTransformer (the FDT in code)
src/eda.py                  EDA statistics + Figs 1-5
src/pipeline_diagram.py     Fig 6
src/train.py                default + tuned runs, threshold fix, experiments.csv
src/evaluate.py             test metrics, confusion matrices, ROC, importance, fairness (Figs 7-11)
outputs/figures/            all figures (200 dpi)
outputs/metrics/            eda_stats.json, train_summary.json, test_metrics.json, results_table.csv
outputs/models/             tuned pipelines (joblib)
experiments.csv             experiment log (one row per run)
report/                     VGTU-format lab report (DOCX + PDF) and slides (PPTX)
report/template/            VGTU report and slide templates used by the builders
report/build_report_vgtu.py builds the report from outputs/ and experiments.csv
report/build_slides_vgtu.py builds the slides from the same outputs
```

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# only if data/raw/adult.csv is missing:
curl -L https://raw.githubusercontent.com/jbrownlee/Datasets/master/adult-all.csv -o data/raw/adult.csv
sha256sum data/raw/adult.csv            # must match the hash above
python -m src.eda                       # Figs 1-5 + eda_stats.json
python -m src.pipeline_diagram          # Fig 6
python -m src.train                     # about 10 min on 4 CPUs; writes experiments.csv + models
python -m src.evaluate                  # Figs 7-11 + test_metrics.json
report/build.sh                         # report DOCX/PDF + slides (needs LibreOffice for the PDF)
```

Everything uses `random_state=42`, so a re-run gives the same numbers (only the dates in `experiments.csv` change).

## Leakage controls

- One scikit-learn `Pipeline` (ColumnTransformer + model) is fitted on the training fold only, including inside cross-validation.
- Exact duplicate rows are removed **before** the split, so no row is in both train and test.
- Hyper-parameters are tuned with 5-fold CV on the training set. The decision threshold is chosen on out-of-fold **training** predictions. The 20 % test set is used once, for the final evaluation.
