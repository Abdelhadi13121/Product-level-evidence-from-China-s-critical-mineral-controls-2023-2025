"""Figures (greyscale, 600 dpi, PNG and TIFF), written to results/figures/.
raw_volumes: export volumes of the fully listed lines and the 28 comparison products (three-month moving average,
      index months -12..-3 = 100).
event_study: event-study coefficients with pointwise randomization bands (from 12_event_study.py).
importer_origins: the six importers' imports of the clean lines by origin (from 17_importer_origins.py).
placebo_dates: estimates at placebo control dates and at the actual date (from 09_placebo_dates.py)."""
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import EFF, FIG, TAB, load_units
U = load_units(); OUT = str(FIG) + "/"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 8, "axes.linewidth": 0.6})
LAB = {"W1": "Gallium and germanium (Aug 2023)", "W2": "Graphite (Dec 2023)", "W3": "Antimony (Sep 2024)",
       "W4": "Tungsten carbide and APT (Feb 2025)", "W5": "Rare earths, mainly yttrium (Apr 2025)"}
L = "abcde"

def tag(a, k, txt): a.text(0.02, 0.97, f"({L[k]}) {txt}", transform=a.transAxes, va="top", fontsize=7.5, bbox=dict(facecolor="white", edgecolor="none", pad=1.0))

# raw volumes
fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.6), sharey=True); ax = ax.ravel()
co = U[U.legal_status == "outside_control"].groupby("t").kg.sum()
for k, (w, e) in enumerate(EFF.items()):
    e = pd.Period(e, freq="M"); tr = U[(U.wave == w) & (U.legal_status == "full")].groupby("t").kg.sum()
    for s, ls, lab in [(tr, "-", "Fully listed lines"), (co, "--", "28 comparison products")]:
        s = s.sort_index().rolling(3, min_periods=1).mean(); s.index = [(i - e).n for i in s.index]
        s = s[(s.index >= -24) & (s.index <= 18)]; base = s[(s.index >= -12) & (s.index <= -3)].mean()
        ax[k].plot(s.index, np.maximum(100 * s / base, 1), ls, color="black", lw=1, label=lab)
    ax[k].axvline(-0.5, color="0.5", lw=0.6, ls=":"); ax[k].set_yscale("log"); ax[k].set_ylim(1, 600)
    ax[k].set_yticks([1, 10, 50, 100, 200]); ax[k].set_yticklabels(["1", "10", "50", "100", "200"])
    tag(ax[k], k, LAB[w]); ax[k].set_xlabel("Months since control took effect")
    if k % 3 == 0: ax[k].set_ylabel("Index, months \u221212 to \u22123 = 100 (log scale)")
ax[5].axis("off"); h, l = ax[0].get_legend_handles_labels(); ax[5].legend(h, l, loc="center", frameon=False)
fig.tight_layout(); fig.savefig(OUT + "raw_volumes.png", dpi=600); fig.savefig(OUT + "raw_volumes.tif", dpi=600, pil_kwargs={"compression": "tiff_lzw"}); plt.close()

# event study
E = pd.read_csv(TAB / "event_study_bins.csv")
fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.6)); ax = ax.ravel()
for k, w in enumerate(EFF):
    d = E[E.wave == w].sort_values("bin"); x = d.month_start + 1
    ax[k].fill_between(x, d.ri_lo, d.ri_hi, color="0.85", lw=0, label="95% randomization band")
    c = d.coef.clip(lower=-5)
    ax[k].plot(x, c, "o-", color="black", ms=3, lw=0.9, label="Estimate")
    for xi, ci, raw in zip(x, c, d.coef):
        if raw < -5: ax[k].annotate(f"{raw:.1f}", (xi, -5), xytext=(2, 4), textcoords="offset points", fontsize=6)
    ax[k].axhline(0, color="0.4", lw=0.5); ax[k].axvline(-0.5, color="0.5", lw=0.6, ls=":")
    ax[k].set_ylim(-5.4, 2.2); tag(ax[k], k, LAB[w]); ax[k].set_xlabel("Months since control (bin midpoint)")
    if k % 3 == 0: ax[k].set_ylabel("PPML coefficient (log points)")
ax[5].axis("off"); h, l = ax[0].get_legend_handles_labels(); ax[5].legend(h, l, loc="center", frameon=False)
fig.tight_layout(); fig.savefig(OUT + "event_study.png", dpi=600); fig.savefig(OUT + "event_study.tif", dpi=600, pil_kwargs={"compression": "tiff_lzw"}); plt.close()

# placebo dates
P = pd.read_csv(TAB / "placebo_dates_summary.csv")
P = P[P.group == "full"].set_index("wave")
fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.4)); ax = ax.ravel()
for k, w in enumerate(EFF):
    d = pd.read_csv(TAB / f"placebo_dates_full_{w}.csv"); b = 100 * (np.exp(d.beta) - 1)
    act = P.loc[w, "pct_actual"]
    ax[k].hist(b, bins=np.arange(-100, 101, 10), color="0.75", edgecolor="0.35", lw=0.3, label="Placebo dates")
    ax[k].axvline(act, color="black", lw=1.4, label="Actual date")
    ax[k].set_xlim(-100, 100); ax[k].set_ylim(0, ax[k].get_ylim()[1] * 1.3); ax[k].yaxis.get_major_locator().set_params(integer=True); tag(ax[k], k, LAB[w]); ax[k].set_xlabel("Estimated effect, %")
    if k % 3 == 0: ax[k].set_ylabel("Number of placebo dates")
ax[5].axis("off"); h, l = ax[0].get_legend_handles_labels(); ax[5].legend(h, l, loc="center", frameon=False)
fig.tight_layout(); fig.savefig(OUT + "placebo_dates.png", dpi=600); fig.savefig(OUT + "placebo_dates.tif", dpi=600, pil_kwargs={"compression": "tiff_lzw"}); plt.close()

# importer origins
O3 = pd.read_csv(TAB / "importer_origin_totals.csv")
G = [("Natural graphite (HS 250410), control Dec 2023", "graphite"),
     ("Antimony (HS 282580, 811010), control Sep 2024", "antimony"),
     ("Bismuth (HS 810610), control Feb 2025", "bismuth")]
fig, ax = plt.subplots(1, 3, figsize=(7.2, 3.0)); labs = ["12 months\nbefore", "First year\nunder control", "Second year\nunder control"]
for k, (lab, key) in enumerate(G):
    o = O3[O3["product"] == key].set_index("window").loc[["pre12", "year1", "year2"]]
    vals = list(zip(o.china_t_per_year, o.other_t_per_year, o.months))
    a = ax[k]; cn = [v[0] for v in vals]; ot = [v[1] for v in vals]
    a.bar(labs, cn, color="0.2", label="From China")
    a.bar(labs, ot, bottom=cn, color="0.8", hatch="///", edgecolor="0.35", lw=0.3, label="From other origins")
    for i, v in enumerate(vals):
        if v[2] < 12: a.text(i, (v[0] + v[1]) * 1.02, f"{v[2]} months,\nannualized", ha="center", fontsize=6)
    a.set_ylim(0, max(np.add(cn, ot)) * 1.25); tag(a, k, lab.split(", control")[0]); a.tick_params(labelsize=7)
ax[0].set_ylabel("Imports of six economies, tonnes per year")
fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(OUT + "importer_origins.png", dpi=600); fig.savefig(OUT + "importer_origins.tif", dpi=600, pil_kwargs={"compression": "tiff_lzw"}); plt.close()
