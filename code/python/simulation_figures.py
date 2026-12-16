#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Methodological-appendix simulation figure: why DD and heterogeneity are
hard to tell apart, and why this method can separate them.

Three survival plots of 10,000 simulated spells each, under three scenarios:

    constant hazard         a single exponential
    heterogeneity           a mixture of two exponentials (fast + slow types)
    duration dependence     a Weibull with decreasing hazard

Each panel also shows the single exponential fitted to that panel's data by
least squares, which is the point of the figure: the heterogeneity and
duration-dependence samples both pull away from their own fitted exponential
in much the same way, so the raw survival curve cannot distinguish them.

Writes, to output/figures/
    simulation2.eps   PAPER figure in the Methodological Appendix
                      (\\label{fig:simulations}), the format the paper's
                      \\includegraphics pulls in
    simulation2.png   the same figure at dpi=300, matching every other
                      figure in the package

Needs no data of any kind -- not the MCVL, not the SIAB, not the aggregate
series -- so it runs on a bare machine. Originally cells 1-4 of
`Example Plots.ipynb`, which the package no longer ships; that notebook was
removed in 2685aef.

The draws are seeded (SEED below), which the notebook's were not: the figure
in the published paper was drawn from an unseeded run and so cannot be
reproduced exactly. Regenerating here gives the same qualitative picture from
a fixed, reproducible sample.

Run from the repository root.
"""

import os

import matplotlib
matplotlib.use("Agg")  # headless backend
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sn
from scipy.optimize import least_squares
from scipy.stats import expon
from scipy.stats import weibull_min as weibull

SEED = 42
np.random.seed(SEED)  # governs both .rvs() calls below

sn.set_style("whitegrid")

OUT_DIR = "./output/figures/"
# run_all.py creates this folder, but the script must also work on its own.
os.makedirs(OUT_DIR, exist_ok=True)

T = 12 * 5  # months plotted

# Scenario parameters, as scipy scale = 1 / lambda.
FAST_LBDA = 1 / 0.3     # fast-exiting type
MED_LBDA = 1 / 0.05     # duration-dependence scenario
SLOW_LBDA = 1 / 0.03    # slow-exiting type
K = 0.44                # Weibull shape; < 1 gives a decreasing hazard


def expo_cdf(x, max_dur=95, start=1):
    """CDF of an exponential with hazard x, evaluated on integer months."""
    return 1 - 1 / np.exp(x * np.arange(start, max_dur))


def ssr_cdf(x, other_cdf, start):
    """Residuals between an empirical CDF and the exponential with hazard x."""
    return other_cdf - expo_cdf(x, max_dur=other_cdf.size + start, start=start)


def fit_exponential(empirical_cdf, start=1, x0=0.04):
    """Least-squares hazard of the exponential closest to empirical_cdf."""
    return least_squares(ssr_cdf, x0, args=(empirical_cdf, start)).x[0]


def empirical_survival(sample):
    """Month bins and the survival curve of a sample of durations."""
    counts, bins = np.histogram(sample, bins=np.arange(0, T, 1))
    density = counts / np.sum(counts)
    return bins, density


def main():
    # Heterogeneity: a 50/50 mixture of a fast and a slow exponential type.
    sample_fast = expon.rvs(scale=FAST_LBDA, size=5000)
    sample_slow = expon.rvs(scale=SLOW_LBDA, size=5000)
    sample = np.hstack((sample_fast, sample_slow))

    # Duration dependence: a Weibull with decreasing hazard.
    sample_dd = weibull.rvs(c=K, scale=MED_LBDA, size=10000)

    fig = plt.figure(figsize=(14, 5))

    # --- panel 1: constant hazard -----------------------------------------
    # The fitted exponential for the mixture is reused as the constant-hazard
    # benchmark, and panel 2 plots the mixture against this same curve.
    bins, density = empirical_survival(sample)
    lbda_hat = fit_exponential(np.cumsum(density))

    plt.subplot(131)
    plt.title("Constant hazard rate", fontsize=14)
    plt.plot(np.hstack((1, 1 - expo_cdf(lbda_hat, max_dur=T))), c="k", alpha=1,
             label=r"$\lambda$={:,.4f}".format(lbda_hat))
    plt.legend(fontsize=14)
    plt.xlabel("months", fontsize=12)
    plt.xlim(0, T)
    plt.ylim(0, 1)

    # --- panel 2: heterogeneity -------------------------------------------
    plt.subplot(132)
    plt.title("Heterogeneous hazard rates", fontsize=14)
    plt.plot(bins, np.hstack((1, 1 - np.cumsum(density))), c="purple",
             label=r"$\lambda_i$ = 0.3 $\lambda_j$ = 0.03")
    plt.plot(np.hstack((1, 1 - expo_cdf(lbda_hat, max_dur=T))), ls="--", c="k",
             alpha=1, label=r"$\lambda$={:,.4f}".format(lbda_hat))
    plt.legend(fontsize=14)
    plt.xlabel("months", fontsize=12)
    plt.xlim(0, T)
    plt.ylim(0, 1)

    # --- panel 3: duration dependence -------------------------------------
    bins_dd, density_dd = empirical_survival(sample_dd)
    lbda_hat_dd = fit_exponential(np.cumsum(density_dd))

    plt.subplot(133)
    plt.title("Decreasing hazard rate (duration dependence)", fontsize=14)
    plt.plot(bins_dd, np.hstack((1, 1 - np.cumsum(density_dd))), c="mediumpurple",
             label=r"$\lambda$ = 0.05, $k$ = {:,.2f}".format(K))
    plt.plot(np.hstack((1, 1 - expo_cdf(lbda_hat_dd, max_dur=T))), ls="--", c="k",
             alpha=1, label=r"$\lambda$={:,.4f}".format(lbda_hat_dd))
    plt.legend(fontsize=14)
    plt.xlabel("months", fontsize=12)
    plt.xlim(0, T)
    plt.ylim(0, 1)

    plt.tight_layout()

    # PAPER: Methodological Appendix, \label{fig:simulations}
    fig.savefig(OUT_DIR + "simulation2.eps", format="eps", bbox_inches="tight")
    fig.savefig(OUT_DIR + "simulation2.png", format="png", bbox_inches="tight",
                dpi=300)
    plt.close(fig)

    print("Saved simulation2.eps and simulation2.png to", OUT_DIR)


if __name__ == "__main__":
    main()
