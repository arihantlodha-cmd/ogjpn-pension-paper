"""Figure 1: pension bill and debt along the transition, baseline vs each reform (from saved runs).
Run: PYTHONPATH=~/OG-JPN conda run -n ogcore-dev python code/m2_figures.py"""
import os
import pickle
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUNS = os.path.join(ROOT, "output", "runs")
H = 50


def load(d):
    with open(os.path.join(RUNS, d, "TPI", "TPI_vars.pkl"), "rb") as f:
        return pickle.load(f)


def agg(t, k):
    x = np.asarray(t[k], dtype=float)
    return (x.reshape(x.shape[0], -1).sum(axis=1) if x.ndim > 1 else x)[: H + 1]


pairs = [("ogjpn_ra_tpi_65", "ogjpn_ra_tpi_70_gf", "Pension age 70", "-"),
         ("ogjpn_ct_tpi_base", "ogjpn_ct_tpi_12", "Consumption tax 12%", "--"),
         ("ogjpn_rr_tpi_100", "ogjpn_rr_tpi_90", "Replacement rate x0.9", ":")]
years = np.arange(2025, 2025 + H + 1)
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
b = load("ogjpn_ra_tpi_65")
ax[0].plot(years, 100 * agg(b, "agg_pension_outlays") / agg(b, "Y"), color="0.55", lw=2, label="Baseline")
ax[1].plot(years, agg(b, "D") / agg(b, "Y"), color="0.55", lw=2, label="Baseline")
for bd, rd, lab, ls in pairs:
    r = load(rd)
    ax[0].plot(years, 100 * agg(r, "agg_pension_outlays") / agg(r, "Y"), color="k", ls=ls, lw=1.6, label=lab)
    ax[1].plot(years, agg(r, "D") / agg(r, "Y"), color="k", ls=ls, lw=1.6, label=lab)
ax[0].set_title("Public pension outlays (% of GDP)", fontsize=10)
ax[1].set_title("Government debt (times GDP)", fontsize=10)
for a in ax:
    a.axvline(2045, color="0.8", lw=1)
    a.spines[["top", "right"]].set_visible(False)
    a.tick_params(labelsize=8)
ax[1].legend(fontsize=7.5, frameon=False)
fig.tight_layout()
out = os.path.join(ROOT, "paper", "generated", "fig_paths.pdf")
fig.savefig(out)
print("wrote", out)
