"""Phase 4 - evaluation of the saved tuned models on the held-out test set.

Produces confusion matrices, ROC curves, feature importance, a fairness check
by sex, outputs/metrics/test_metrics.json and outputs/metrics/results_table.csv.
Run:  python -m src.evaluate   (after python -m src.train)
"""
from __future__ import annotations

import json

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (ConfusionMatrixDisplay, confusion_matrix, roc_curve)

from src.features import RANDOM_STATE, ROOT, feature_names, load_clean, split
from src.train import metrics

FIG = ROOT / "outputs" / "figures"
MET = ROOT / "outputs" / "metrics"
MODELS = ROOT / "outputs" / "models"
NAMES = ["LogReg", "RandomForest", "XGBoost"]
COLORS = {"LogReg": "#2a6fdb", "RandomForest": "#2e9e5b", "XGBoost": "#e8833a"}
DPI = 200


def read_cm(name: str, cm: np.ndarray) -> str:
    tn, fp, fn, tp = cm.ravel()
    rec, prec = tp / (tp + fn), tp / (tp + fp)
    spec = tn / (tn + fp)
    return (f"{name}: of 100 people who really earn >50K the model finds {100 * rec:.0f} "
            f"(recall) and misses {100 * (1 - rec):.0f}. Of 100 people it labels >50K, "
            f"{100 * prec:.0f} are right (precision). It correctly keeps {100 * spec:.0f} of "
            f"100 <=50K people in the <=50K class. Counts: TP={tp}, FN={fn}, FP={fp}, TN={tn}.")


def main():
    summary = json.loads((MET / "train_summary.json").read_text())
    best, th = summary["best_model"], summary["best_threshold"]
    df = load_clean()
    X_tr, X_te, y_tr, y_te = split(df)
    models = {n: joblib.load(MODELS / f"{n.lower()}_tuned.joblib") for n in NAMES}
    probas = {n: m.predict_proba(X_te)[:, 1] for n, m in models.items()}

    results, readings, cms = {}, {}, {}
    variants = [(n, n, 0.5) for n in NAMES] + [(f"{best} (thr={th:.2f})", best, th)]
    for label, n, t in variants:
        pred = (probas[n] >= t).astype(int)
        results[label] = metrics(y_te, pred, probas[n])
        cms[label] = confusion_matrix(y_te, pred)
        readings[label] = read_cm(label, cms[label])
    majority = {"accuracy": float((y_te == 0).mean()), "precision": 0.0, "recall": 0.0,
                "f1": 0.0, "roc_auc": 0.5}
    results = {"Majority class (always <=50K)": majority, **results}

    # --- confusion matrices --------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(9, 8))
    for ax, (label, cm) in zip(axes.ravel(), cms.items()):
        ConfusionMatrixDisplay(cm, display_labels=["<=50K", ">50K"]).plot(
            ax=ax, cmap="Blues", colorbar=False, values_format="d")
        ax.set_title(label)
    fig.suptitle("Fig. 7. Confusion matrices on the held-out test set", y=1.0)
    fig.tight_layout()
    fig.savefig(FIG / "fig7_confusion_matrices.png", dpi=DPI)
    plt.close(fig)

    # --- ROC curves ----------------------------------------------------------
    fig, ax = plt.subplots(figsize=(5.6, 5))
    for n in NAMES:
        fpr, tpr, _ = roc_curve(y_te, probas[n])
        ax.plot(fpr, tpr, color=COLORS[n], lw=2, label=f"{n} (AUC={results[n]['roc_auc']:.3f})")
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1, label="Chance (AUC=0.5)")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate (recall)")
    ax.set_title("Fig. 8. ROC curves, held-out test set")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "fig8_roc_curves.png", dpi=DPI)
    plt.close(fig)

    # --- feature importance of the best model (permutation, model-agnostic) ---
    imp = permutation_importance(models[best], X_te, y_te, scoring="roc_auc",
                                 n_repeats=5, random_state=RANDOM_STATE, n_jobs=1)
    perm = pd.Series(imp.importances_mean, index=X_te.columns).sort_values()
    # built-in gain importance on the transformed features
    est = models[best].named_steps["model"]
    names = feature_names(models[best])
    if hasattr(est, "feature_importances_"):
        builtin = pd.Series(est.feature_importances_, index=names)
    else:
        builtin = pd.Series(np.abs(est.coef_[0]), index=names)
    builtin = builtin.sort_values().tail(15)
    fig, axes = plt.subplots(2, 1, figsize=(9, 10))
    axes[0].barh(perm.index, perm.values, color=COLORS[best])
    axes[0].set_title("Permutation importance (drop in test ROC-AUC)")
    axes[0].set_xlabel("Mean drop in ROC-AUC over 5 shuffles")
    axes[1].barh([n.split("__", 1)[1] for n in builtin.index], builtin.values, color="#7a7a7a")
    axes[1].set_title(f"{best} built-in importance, top 15 encoded features")
    axes[1].set_xlabel("Importance (gain share)")
    fig.suptitle(f"Fig. 9. Feature importance of the best model ({best})", y=1.0)
    fig.tight_layout()
    fig.savefig(FIG / "fig9_feature_importance.png", dpi=DPI)
    plt.close(fig)

    # --- logistic-regression coefficients (interpretability of the baseline) --
    lr = models["LogReg"]
    coef = pd.Series(lr.named_steps["model"].coef_[0], index=feature_names(lr))
    coef.index = [n.split("__", 1)[1] for n in coef.index]
    top = pd.concat([coef.sort_values().head(8), coef.sort_values().tail(8)])
    fig, ax = plt.subplots(figsize=(7, 5.4))
    ax.barh(top.index, top.values, color=["#2a6fdb" if v < 0 else "#e8833a" for v in top.values])
    ax.axvline(0, color="black", lw=0.8)
    ax.set_title("Fig. 10. Logistic regression: largest coefficients")
    ax.set_xlabel("Coefficient (log-odds of >50K, standardised inputs)")
    fig.tight_layout()
    fig.savefig(FIG / "fig10_logreg_coefficients.png", dpi=DPI)
    plt.close(fig)

    # --- fairness check by sex (best model, both thresholds) ------------------
    fair = {}
    for label, t in [(f"{best} thr=0.50", 0.5), (f"{best} thr={th:.2f}", th)]:
        pred = pd.Series((probas[best] >= t).astype(int), index=X_te.index)
        rows = {}
        for sex, idx in X_te.groupby("sex").groups.items():
            yt, yp = y_te.loc[idx], pred.loc[idx]
            rows[sex] = {"n": int(len(idx)), "actual_positive_rate": float(yt.mean()),
                         "predicted_positive_rate": float(yp.mean()),
                         "recall": float(((yp == 1) & (yt == 1)).sum() / (yt == 1).sum()),
                         "precision": float(((yp == 1) & (yt == 1)).sum() / max((yp == 1).sum(), 1))}
        fair[label] = rows
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    lab = f"{best} thr={th:.2f}"
    sexes = list(fair[lab])
    x = np.arange(len(sexes))
    axes[0].bar(x - 0.2, [fair[lab][s]["actual_positive_rate"] * 100 for s in sexes], 0.4,
                label="Actual >50K rate", color="#9bb8ea")
    axes[0].bar(x + 0.2, [fair[lab][s]["predicted_positive_rate"] * 100 for s in sexes], 0.4,
                label="Predicted >50K rate", color="#2a6fdb")
    axes[0].set_xticks(x, sexes)
    axes[0].set_ylabel("%")
    axes[0].set_title("Positive rate by sex")
    axes[0].legend()
    axes[1].bar(x, [fair[lab][s]["recall"] * 100 for s in sexes], 0.5, color="#e8833a")
    for i, s in enumerate(sexes):
        axes[1].text(i, fair[lab][s]["recall"] * 100 + 1, f"{fair[lab][s]['recall']:.1%}", ha="center")
    axes[1].set_xticks(x, sexes)
    axes[1].set_ylim(0, 100)
    axes[1].set_title("Recall on >50K by sex")
    fig.suptitle(f"Fig. 11. Fairness check by sex ({lab})", y=1.0)
    fig.tight_layout()
    fig.savefig(FIG / "fig11_fairness_by_sex.png", dpi=DPI)
    plt.close(fig)

    table = pd.DataFrame(results).T.round(4)
    table.index.name = "model"
    table.to_csv(MET / "results_table.csv")
    out = {"results": results, "confusion_matrices": {k: v.tolist() for k, v in cms.items()},
           "confusion_matrix_readings": readings, "fairness_by_sex": fair,
           "permutation_importance_auc_drop": perm.sort_values(ascending=False).round(4).to_dict(),
           "builtin_importance_top15": builtin.sort_values(ascending=False).round(4).to_dict(),
           "logreg_coefficients_top": top.round(3).to_dict(),
           "best_model": best, "threshold": th}
    (MET / "test_metrics.json").write_text(json.dumps(out, indent=2, default=float))
    print(table.to_string())
    print("\n".join(readings.values()))
    print(json.dumps(fair, indent=1))


if __name__ == "__main__":
    main()
