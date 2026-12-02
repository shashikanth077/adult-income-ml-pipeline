"""Draws Fig. 6, the feature-engineering pipeline diagram. Run: python -m src.pipeline_diagram"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from src.features import ROOT

BRANCHES = [
    ("age, education-num", "StandardScaler", "2"),
    ("capital-gain, capital-loss", "has_gain/has_loss flag + log1p\n-> StandardScaler", "4"),
    ("hours-per-week", "+ part_time flag (<35 h)\n-> StandardScaler", "2"),
    ("workclass, occupation", "'?' -> 'Unknown'\n-> One-hot", "24"),
    ("marital-status, relationship,\nrace, sex", "One-hot", "20"),
    ("native-country", "'?' -> 'Unknown', <1% -> 'Other'\n-> One-hot (4 cols)", "4"),
    ("education, fnlwgt", "Dropped", "0"),
]


def box(ax, x, y, w, h, text, fc, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec="#333333", lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal")


def main():
    fig, ax = plt.subplots(figsize=(13, 6.4))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 8.2)
    ax.axis("off")
    box(ax, 0.1, 3.4, 1.9, 1.4, "Raw adult.csv\n48,842 x 15\nna_values='?'", "#e9eef7", bold=True)
    box(ax, 2.4, 3.4, 1.9, 1.4, "Clean\nstrip '.' in labels\ntarget 0/1\ndrop 52 duplicates", "#e9eef7")
    box(ax, 4.7, 3.4, 1.6, 1.4, "Stratified\n80/20 split\nseed 42", "#fff2cc", bold=True)
    for x0, x1 in [(2.0, 2.4), (4.3, 4.7)]:
        ax.annotate("", (x1, 4.1), (x0, 4.1), arrowprops=dict(arrowstyle="->", lw=1.3))
    ax.text(5.5, 3.05, "fit on TRAIN only", ha="center", fontsize=8, style="italic", color="#a33")
    ys = [7.2 - i * 1.05 for i in range(len(BRANCHES))]
    for (cols, tr, n), y in zip(BRANCHES, ys):
        fc = "#f4cccc" if tr == "Dropped" else "#d9ead3"
        box(ax, 6.8, y - 0.38, 2.0, 0.76, cols, "#ffffff", fs=7.8)
        box(ax, 9.0, y - 0.38, 2.3, 0.76, tr, fc, fs=7.6)
        ax.annotate("", (6.8, y), (6.3, 4.1), arrowprops=dict(arrowstyle="->", lw=0.8, color="#555"))
        ax.annotate("", (9.0, y), (8.8, y), arrowprops=dict(arrowstyle="->", lw=0.8))
        if tr != "Dropped":
            ax.annotate("", (11.6, 4.1), (11.3, y), arrowprops=dict(arrowstyle="->", lw=0.8, color="#555"))
    box(ax, 11.6, 3.2, 1.3, 1.8, "Column\nTransformer\noutput\n->\nModel\n(LR / RF /\nXGBoost)", "#fff2cc", bold=True, fs=8)
    ax.text(6.5, 8.0, "Fig. 6. Feature-engineering pipeline (one scikit-learn Pipeline: ColumnTransformer + model)",
            ha="center", fontsize=11, fontweight="bold")
    fig.savefig(ROOT / "outputs" / "figures" / "fig6_pipeline_diagram.png", dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    main()
