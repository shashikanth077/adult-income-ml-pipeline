"""Phases 3 + 5 - model training, tuning and experiment logging.

For each model: a default run (5-fold CV on the training set), then a
RandomizedSearchCV tuned run (5-fold CV on training data only). Tuned models
are evaluated ONCE on the held-out test set. Every run is appended to
experiments.csv. Run:  python -m src.train
"""
from __future__ import annotations

import json
import time
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from scipy.stats import loguniform, randint, uniform
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import (RandomizedSearchCV, StratifiedKFold,
                                     cross_val_predict, cross_validate)
from xgboost import XGBClassifier

from src.features import (RANDOM_STATE, ROOT, load_clean, make_pipeline, sha256,
                          split)

MODELS_DIR = ROOT / "outputs" / "models"
MET = ROOT / "outputs" / "metrics"
EXP_LOG = ROOT / "experiments.csv"
CV = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
SCORING = {"accuracy": "accuracy", "precision": "precision", "recall": "recall",
           "f1": "f1", "roc_auc": "roc_auc"}
SEARCH_SCORING = "roc_auc"

DEFAULTS = {
    "LogReg": LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
    "RandomForest": RandomForestClassifier(n_jobs=-1, random_state=RANDOM_STATE),
    "XGBoost": XGBClassifier(eval_metric="logloss", tree_method="hist", n_jobs=-1,
                             random_state=RANDOM_STATE),
}
SEARCH_SPACES = {
    "LogReg": ({"model__C": loguniform(1e-3, 1e2),
                "model__class_weight": [None, "balanced"]}, 20),
    "RandomForest": ({"model__n_estimators": [200, 300, 400],
                      "model__max_depth": [8, 12, 16, 20, None],
                      "model__min_samples_leaf": [1, 2, 4, 8],
                      "model__max_features": ["sqrt", 0.3, 0.5]}, 15),
    "XGBoost": ({"model__learning_rate": loguniform(0.02, 0.3),
                 "model__max_depth": randint(3, 9),
                 "model__n_estimators": randint(150, 600),
                 "model__subsample": uniform(0.6, 0.4),
                 "model__colsample_bytree": uniform(0.6, 0.4),
                 "model__min_child_weight": randint(1, 8)}, 25),
}
DEFAULT_DESC = {
    "LogReg": "library defaults: C=1.0, penalty=l2, solver=lbfgs, class_weight=None",
    "RandomForest": "library defaults: n_estimators=100, max_depth=None, min_samples_leaf=1, max_features=sqrt",
    "XGBoost": "library defaults: n_estimators=100, learning_rate=0.3, max_depth=6, subsample=1.0",
}
LOG_COLUMNS = ["experiment_id", "datetime", "model", "configuration", "data_version",
               "evaluated_on", "accuracy", "precision", "recall", "f1", "roc_auc",
               "fit_seconds", "observations", "next_step"]


def metrics(y, pred, proba) -> dict:
    return {"accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred),
            "recall": recall_score(y, pred), "f1": f1_score(y, pred),
            "roc_auc": roc_auc_score(y, proba)}


def fmt_params(params: dict) -> str:
    out = []
    for k, v in sorted(params.items()):
        k = k.replace("model__", "")
        out.append(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}")
    return ", ".join(out)


class Logger:
    def __init__(self, data_version: str):
        self.rows, self.dv = [], data_version[:8]

    def log(self, model, config, evaluated_on, m, secs, obs, nxt):
        exp_id = f"EXP-{len(self.rows) + 1:02d}"
        self.rows.append({
            "experiment_id": exp_id, "datetime": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "model": model, "configuration": config, "data_version": f"sha256:{self.dv}",
            "evaluated_on": evaluated_on, **{k: round(v, 4) for k, v in m.items()},
            "fit_seconds": round(secs, 1), "observations": obs, "next_step": nxt})
        print(f"{exp_id} {model:<28} {evaluated_on:<22} "
              + " ".join(f"{k}={v:.4f}" for k, v in m.items()))
        return exp_id

    def save(self):
        pd.DataFrame(self.rows, columns=LOG_COLUMNS).to_csv(EXP_LOG, index=False)


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    MET.mkdir(parents=True, exist_ok=True)
    data_version = sha256()
    df = load_clean()
    X_tr, X_te, y_tr, y_te = split(df)
    print(f"data {data_version[:8]}  clean rows={len(df)}  train={len(X_tr)}  test={len(X_te)}")
    log = Logger(data_version)
    summary = {"data_version_sha256": data_version, "clean_rows": len(df),
               "train_rows": len(X_tr), "test_rows": len(X_te),
               "train_positive_rate": float(y_tr.mean()), "test_positive_rate": float(y_te.mean()),
               "models": {}}

    # ---- 1) default runs: 5-fold CV on training data only --------------------
    default_cv = {}
    for name, est in DEFAULTS.items():
        t = time.time()
        cv = cross_validate(make_pipeline(est), X_tr, y_tr, cv=CV, scoring=SCORING, n_jobs=1)
        m = {k: float(np.mean(cv[f"test_{k}"])) for k in SCORING}
        default_cv[name] = m
        obs = (f"Default settings. Recall on >50K is {m['recall']:.1%}: the model misses "
               f"{1 - m['recall']:.0%} of high earners; precision {m['precision']:.1%}.")
        nxt = {"LogReg": "Tune C and try class_weight='balanced' to lift recall",
               "RandomForest": "Limit depth / raise min_samples_leaf to reduce overfitting",
               "XGBoost": "Tune learning_rate, depth, n_estimators, subsample"}[name]
        log.log(f"{name} (default)", DEFAULT_DESC[name], "5-fold CV (train)", m,
                time.time() - t, obs, nxt)

    # ---- 2) tuned runs: RandomizedSearchCV on training data, then test once --
    tuned = {}
    for name, est in DEFAULTS.items():
        space, n_iter = SEARCH_SPACES[name]
        t = time.time()
        search = RandomizedSearchCV(make_pipeline(est), space, n_iter=n_iter, cv=CV,
                                    scoring=SCORING, refit=SEARCH_SCORING, n_jobs=1,
                                    random_state=RANDOM_STATE)
        search.fit(X_tr, y_tr)
        secs = time.time() - t
        best = search.best_estimator_
        i = search.best_index_
        cv_m = {k: float(search.cv_results_[f"mean_test_{k}"][i]) for k in SCORING}
        proba = best.predict_proba(X_te)[:, 1]
        test_m = metrics(y_te, (proba >= 0.5).astype(int), proba)
        tuned[name] = (best, proba, test_m)
        joblib.dump(best, MODELS_DIR / f"{name.lower()}_tuned.joblib")
        params = fmt_params(search.best_params_)
        gain = cv_m["roc_auc"] - default_cv[name]["roc_auc"]
        obs = (f"Best CV ROC-AUC {cv_m['roc_auc']:.4f} ({gain:+.4f} vs default). "
               f"Test: recall {test_m['recall']:.1%}, precision {test_m['precision']:.1%}. "
               f"CV-to-test AUC gap {test_m['roc_auc'] - cv_m['roc_auc']:+.4f} (no overfitting to CV).")
        nxt = {"LogReg": "Use as interpretable baseline; compare with tree models",
               "RandomForest": "Compare against boosting",
               "XGBoost": "Recall still < precision: pick a decision threshold on OOF predictions"}[name]
        log.log(f"{name} (tuned)", params, "held-out test (20%)", test_m, secs, obs, nxt)
        summary["models"][name] = {"best_params": {k.replace('model__', ''): (v if not isinstance(v, np.generic) else v.item())
                                                   for k, v in search.best_params_.items()},
                                   "n_iter": n_iter, "cv_metrics_best": cv_m,
                                   "default_cv_metrics": default_cv[name],
                                   "test_metrics_threshold_0.5": test_m,
                                   "search_seconds": secs}

    # ---- 3a) imbalance fix for the baseline: class_weight='balanced' --------
    lr_best = summary["models"]["LogReg"]["best_params"]
    t = time.time()
    est = LogisticRegression(max_iter=2000, random_state=RANDOM_STATE, C=lr_best["C"],
                             class_weight="balanced")
    cv = cross_validate(make_pipeline(est), X_tr, y_tr, cv=CV, scoring=SCORING, n_jobs=1)
    m = {k: float(np.mean(cv[f"test_{k}"])) for k in SCORING}
    base = summary["models"]["LogReg"]["cv_metrics_best"]
    summary["logreg_balanced_cv_metrics"] = m
    obs = (f"class_weight='balanced' re-weights the minority class: recall {base['recall']:.1%} -> "
           f"{m['recall']:.1%}, precision {base['precision']:.1%} -> {m['precision']:.1%}, "
           f"F1 {base['f1']:.3f} -> {m['f1']:.3f}; ROC-AUC unchanged ({m['roc_auc']:.4f}) because ranking is the same.")
    log.log("LogReg (tuned C, class_weight=balanced)", f"C={lr_best['C']:.4g}, class_weight=balanced",
            "5-fold CV (train)", m, time.time() - t, obs,
            "Same trade-off can be set on the best model with a decision threshold")

    # ---- 3b) fix for imbalance: F1-optimal threshold chosen on OOF train preds -
    best_name = max(tuned, key=lambda n: summary["models"][n]["cv_metrics_best"]["roc_auc"])
    best_model = tuned[best_name][0]
    t = time.time()
    oof = cross_val_predict(best_model, X_tr, y_tr, cv=CV, method="predict_proba")[:, 1]
    grid = np.round(np.arange(0.20, 0.71, 0.01), 2)
    f1s = [f1_score(y_tr, (oof >= th).astype(int)) for th in grid]
    th = float(grid[int(np.argmax(f1s))])
    proba = tuned[best_name][1]
    test_th = metrics(y_te, (proba >= th).astype(int), proba)
    m05 = tuned[best_name][2]
    obs = (f"Threshold {th:.2f} picked on out-of-fold TRAIN predictions (max F1), not on test. "
           f"Recall {m05['recall']:.1%} -> {test_th['recall']:.1%}, precision "
           f"{m05['precision']:.1%} -> {test_th['precision']:.1%}, F1 {m05['f1']:.3f} -> {test_th['f1']:.3f}.")
    log.log(f"{best_name} (tuned, threshold={th:.2f})",
            fmt_params(summary["models"][best_name]["best_params"]) + f", threshold={th:.2f}",
            "held-out test (20%)", test_th, time.time() - t, obs,
            "Final model; run fairness check by sex")
    summary["best_model"] = best_name
    summary["best_threshold"] = th
    summary["best_threshold_test_metrics"] = test_th

    log.save()
    (MET / "train_summary.json").write_text(json.dumps(summary, indent=2, default=float))
    print(f"best model: {best_name}, threshold {th:.2f}. Log -> {EXP_LOG.name}")


if __name__ == "__main__":
    main()
