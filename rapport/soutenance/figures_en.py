"""English figures for the defense deck (rapport/soutenance_EN.pptx).

Run from the project root, with the project's environment (needs the prepared dataset):

    python rapport/soutenance/figures_en.py      # -> rapport/soutenance/figures/en_*.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "figures"
sys.path.insert(0, str(REPO))
from malware_family import figures as F  # noqa: E402
from malware_family.dataset import find_dataset  # noqa: E402

DATA = find_dataset()
R = REPO / "results"
plt.rcParams.update(F.STYLE)
plt.rcParams.update({"font.size": 15, "axes.titlesize": 16, "axes.labelsize": 15,
                     "xtick.labelsize": 14, "ytick.labelsize": 14, "legend.fontsize": 13,
                     "savefig.dpi": 160, "figure.facecolor": "#FAFAF7", "axes.facecolor": "#FAFAF7",
                     "savefig.facecolor": "#FAFAF7"})
families = [l.strip() for l in (DATA / "families.txt").read_text().splitlines() if l.strip()]
colors = F.family_colors(families)
WIDE = (11, 5.76)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


# 1. Train vs test counts
f1 = pd.read_csv(R / "f1_par_famille.csv").set_index("famille").loc[families]
fig, ax = plt.subplots(figsize=WIDE)
y = np.arange(len(families))
ax.barh(y - 0.2, f1.n_train, 0.4, color=F.GREY_LIGHT, label="train")
ax.barh(y + 0.2, f1.n_test, 0.4, color=F.VIOLET, label="test")
for i, n in enumerate(f1.n_test):
    ax.text(n * 1.15, i + 0.2, f"{n:,}", va="center", fontsize=13, color=F.CHARCOAL)
ax.set_xscale("log"); ax.set_xlim(5, 40000)
ax.set_yticks(y, families); ax.invert_yaxis()
ax.set_xlabel("Files (log scale)"); ax.legend(loc="lower right", frameon=False)
ax.grid(axis="y", visible=False)
save(fig, "en_counts")

# 2. Label confidence (train)
train = pd.read_csv(DATA / "meta_train.csv", usecols=["family", "family_confidence"])
fig, ax = plt.subplots(figsize=WIDE)
data = [train.loc[train.family == f, "family_confidence"].values for f in families]
bp = ax.boxplot(data, orientation="horizontal", tick_labels=families, showfliers=False, patch_artist=True,
                widths=0.6)
for patch, f in zip(bp["boxes"], families):
    patch.set_facecolor(F.VIOLET if f != "wacatac" else F.GOLD); patch.set_alpha(0.85)
ax.axvline(0.5, color=F.CHARCOAL, ls="--", lw=1.5)
ax.text(0.51, -0.1, "0.5 threshold", fontsize=13, color=F.CHARCOAL, va="bottom")
ax.invert_yaxis(); ax.set_xlabel("ClarAVy label confidence (train)"); ax.set_xlim(0, 1)
ax.grid(axis="y", visible=False)
save(fig, "en_confidence")

# 3. Normalized confusion matrix
pred = pd.read_csv(R / "predictions_test.csv")
cm = pd.crosstab(pred.famille_reelle, pred.famille_predite).reindex(index=families, columns=families,
                                                                     fill_value=0)
norm = cm.div(cm.sum(axis=1), axis=0)
fig, ax = plt.subplots(figsize=(8.4, 7.4))
ax.imshow(norm.values, cmap="projet_seq", vmin=0, vmax=1)
for i in range(len(families)):
    for j in range(len(families)):
        v = norm.values[i, j]
        if v >= 0.005:
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=11,
                    color=F.text_color_on(plt.get_cmap("projet_seq"), v))
ax.set_xticks(range(10), families, rotation=60, ha="right"); ax.set_yticks(range(10), families)
ax.set_xlabel("Predicted family"); ax.set_ylabel("True family"); ax.grid(False)
save(fig, "en_confusion")
print(sorted(p.name for p in OUT.glob("*.png")))
