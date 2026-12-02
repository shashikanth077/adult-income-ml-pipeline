"""Phase 1 - data understanding and EDA.

Writes outputs/metrics/eda_stats.json and five figures (200 dpi) to
outputs/figures/. Run:  python -m src.eda
"""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.features import COLUMNS, RAW_PATH, ROOT, TARGET, load_raw, sha256

FIG = ROOT / "outputs" / "figures"
MET = ROOT / "outputs" / "metrics"
DPI = 200
BLUE, ORANGE = "#2a6fdb", "#e8833a"
PALETTE = {"<=50K": BLUE, ">50K": ORANGE}


def cramers_v(a: pd.Series, b: pd.Series) -> float:
    tab = pd.crosstab(a, b).to_numpy().astype(float)
    n = tab.sum()
    expected = tab.sum(1, keepdims=True) * tab.sum(0, keepdims=True) / n
    chi2 = ((tab - expected) ** 2 / expected).sum()
    r, k = tab.shape
    return float(np.sqrt(chi2 / (n * (min(r, k) - 1))))


def summarise(df: pd.DataFrame) -> dict:
    label = df[TARGET].str.rstrip(".")
    num_cols = df.select_dtypes("number").columns.tolist()
    cat_cols = [c for c in df.columns if c not in num_cols and c != TARGET]
    miss = df.isna().sum()
    return {
        "data_version_sha256": sha256(RAW_PATH),
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "numerical_columns": num_cols,
        "categorical_columns": cat_cols,
        "missing_count": {c: int(v) for c, v in miss.items() if v > 0},
        "missing_pct": {c: round(100 * v / len(df), 2) for c, v in miss.items() if v > 0},
        "rows_with_any_missing": int(df.isna().any(axis=1).sum()),
        "class_counts": label.value_counts().to_dict(),
        "positive_rate_pct": round(100 * (label == ">50K").mean(), 2),
        "duplicate_rows": int(df.duplicated().sum()),
        "capital_gain_zero_pct": round(100 * (df["capital-gain"] == 0).mean(), 2),
        "capital_loss_zero_pct": round(100 * (df["capital-loss"] == 0).mean(), 2),
        "capital_gain_skew": round(float(df["capital-gain"].skew()), 2),
        "capital_loss_skew": round(float(df["capital-loss"].skew()), 2),
        "capital_gain_max": int(df["capital-gain"].max()),
        "native_country_levels": int(df["native-country"].nunique()),
        "united_states_pct": round(100 * (df["native-country"] == "United-States").mean(), 2),
        "cardinality": {c: int(df[c].nunique()) for c in cat_cols},
        "cramers_v_marital_relationship": round(cramers_v(df["marital-status"], df["relationship"]), 3),
        "education_vs_education_num_one_to_one": bool(
            df.groupby("education")["education-num"].nunique().max() == 1),
        "age_mean_by_income": label.to_frame().assign(age=df["age"]).groupby(TARGET)["age"].mean().round(1).to_dict(),
        "hours_mean_by_income": label.to_frame().assign(h=df["hours-per-week"]).groupby(TARGET)["h"].mean().round(1).to_dict(),
        "positive_rate_by_sex_pct": (label.eq(">50K").groupby(df["sex"]).mean() * 100).round(1).to_dict(),
        "positive_rate_married_civ_spouse_pct": round(
            100 * label[df["marital-status"] == "Married-civ-spouse"].eq(">50K").mean(), 1),
        "positive_rate_never_married_pct": round(
            100 * label[df["marital-status"] == "Never-married"].eq(">50K").mean(), 1),
        "numeric_correlation": df[num_cols].corr().round(3).to_dict(),
    }


def figures(df: pd.DataFrame) -> list[str]:
    sns.set_theme(style="whitegrid", font_scale=0.95)
    df = df.assign(**{TARGET: df[TARGET].str.rstrip(".")})
    saved = []

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(FIG / name, dpi=DPI)
        plt.close(fig)
        saved.append(name)

    # 1. class balance
    fig, ax = plt.subplots(figsize=(5, 3.6))
    counts = df[TARGET].value_counts().reindex(["<=50K", ">50K"])
    bars = ax.bar(counts.index, counts.values, color=[BLUE, ORANGE], width=0.55)
    for b, v in zip(bars, counts.values):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}\n({v / counts.sum():.1%})",
                ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, counts.max() * 1.18)
    ax.set_title("Fig. 1. Income class balance")
    ax.set_ylabel("Number of people")
    save(fig, "fig1_class_balance.png")

    # 2. age + hours histograms by income
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, col, bins in [(axes[0], "age", 30), (axes[1], "hours-per-week", 25)]:
        sns.histplot(df, x=col, hue=TARGET, bins=bins, stat="density", common_norm=False,
                     element="step", palette=PALETTE, ax=ax, hue_order=["<=50K", ">50K"])
        ax.set_title(f"{col} by income (density)")
    fig.suptitle("Fig. 2. Age and hours-per-week distributions split by income", y=1.0)
    save(fig, "fig2_age_hours_by_income.png")

    # 3. correlation heatmap
    num = df.select_dtypes("number").assign(**{"income (>50K)": df[TARGET].eq(">50K").astype(int)})
    fig, ax = plt.subplots(figsize=(6.6, 5.4))
    sns.heatmap(num.corr(), annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1,
                square=True, cbar_kws={"shrink": 0.8}, ax=ax, annot_kws={"size": 8})
    ax.set_title("Fig. 3. Correlation of numerical features")
    save(fig, "fig3_correlation_heatmap.png")

    # 4. income rate by education-num and marital-status
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.2, 1]})
    edu = df.groupby("education-num")[TARGET].apply(lambda s: s.eq(">50K").mean() * 100)
    axes[0].bar(edu.index, edu.values, color=BLUE)
    axes[0].set_xlabel("education-num (1 = Preschool ... 16 = Doctorate)")
    axes[0].set_ylabel("% earning >50K")
    axes[0].set_title("By education-num")
    mar = df.groupby("marital-status")[TARGET].apply(lambda s: s.eq(">50K").mean() * 100).sort_values()
    axes[1].barh(mar.index, mar.values, color=ORANGE)
    axes[1].set_xlabel("% earning >50K")
    axes[1].set_title("By marital-status")
    fig.suptitle("Fig. 4. Share of people earning >50K", y=1.0)
    save(fig, "fig4_income_rate_by_education_marital.png")

    # 5. capital-gain skew
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].hist(df["capital-gain"], bins=50, color=BLUE)
    axes[0].set_yscale("log")
    axes[0].set_title(f"Raw capital-gain ({(df['capital-gain'] == 0).mean():.1%} zeros, log y-axis)")
    axes[0].set_xlabel("capital-gain")
    nz = df.loc[df["capital-gain"] > 0, "capital-gain"]
    axes[1].hist(np.log1p(nz), bins=40, color=ORANGE)
    axes[1].set_title("log1p(capital-gain), non-zero values only")
    axes[1].set_xlabel("log1p(capital-gain)")
    fig.suptitle("Fig. 5. Capital-gain is zero-inflated and long-tailed", y=1.0)
    save(fig, "fig5_capital_gain_skew.png")
    return saved


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    MET.mkdir(parents=True, exist_ok=True)
    df = load_raw()
    assert list(df.columns) == COLUMNS
    stats = summarise(df)
    stats["figures"] = figures(df)
    (MET / "eda_stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps({k: v for k, v in stats.items() if k != "numeric_correlation"}, indent=2))


if __name__ == "__main__":
    main()
