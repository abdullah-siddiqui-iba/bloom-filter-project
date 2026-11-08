"""Experiment 3: small filters, where the standard formula underestimates.

Bose et al. [6, Theorem 1] give the exact rate when all k(n+1) hash values are
independent and uniform, and prove (1 - (1 - 1/m)^(kn))^k is a strict lower bound
for k >= 2 [6, Theorem 3]. We fix m/n = 4, k = 3 and vary m from 8 to 512.

Measured rates average over fresh random filters (the probability in [6] is over the
hash functions), so each seed uses 10^4 filters x 100 queries = 10^6 queries.
Two hashing models are measured:
  * independent: k independent uniform positions per key (the model of [6]);
  * double hashing: (h1 + i*h2) mod m with h1, h2 uniform on [m] (the scheme of [5],
    used by BloomFilter).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, SEEDS, mean_std, save, setup_style
from bloomproj.formulas import bose_exact_fp_rate, finite_fp_rate, standard_fp_rate

NAME = "exp3_small_filters"
SIZES = [8, 16, 32, 64, 128, 256, 512]
BITS_PER_ELEMENT = 4
K = 3
N_FILTERS = 10_000
QUERIES_PER_FILTER = 100


def positions(rng: np.random.Generator, model: str, shape: tuple[int, int], m: int) -> np.ndarray:
    """Return random positions of shape (filters, items, K) for the given hashing model."""
    if model == "independent":
        return rng.integers(0, m, size=(*shape, K))
    h1 = rng.integers(0, m, size=(*shape, 1))
    h2 = rng.integers(0, m, size=(*shape, 1))
    return (h1 + np.arange(K) * h2) % m


def measure(m: int, model: str, rng: np.random.Generator) -> float:
    """Fraction of false positives over N_FILTERS fresh filters x QUERIES_PER_FILTER queries."""
    n = m // BITS_PER_ELEMENT
    bits = np.zeros((N_FILTERS, m), dtype=bool)
    stored = positions(rng, model, (N_FILTERS, n), m).reshape(N_FILTERS, -1)
    np.put_along_axis(bits, stored, True, axis=1)
    query = positions(rng, model, (N_FILTERS, QUERIES_PER_FILTER), m).reshape(N_FILTERS, -1)
    hit = np.take_along_axis(bits, query, axis=1).reshape(N_FILTERS, QUERIES_PER_FILTER, K)
    return float(hit.all(axis=2).mean())


def run() -> pd.DataFrame:
    """Measure both hashing models for every size and seed, with the three formulas."""
    rows = []
    for seed in SEEDS:
        rng = np.random.default_rng(1000 + seed)
        for m in SIZES:
            n = m // BITS_PER_ELEMENT
            row = {"seed": seed, "m": m, "n": n, "k": K, "queries": N_FILTERS * QUERIES_PER_FILTER,
                   "standard": standard_fp_rate(n, m, K), "finite_pk": finite_fp_rate(n, m, K),
                   "bose_exact": float(bose_exact_fp_rate(n, m, K))}
            for model in ("independent", "double_hashing"):
                row[f"measured_{model}"] = measure(m, model, rng)
            rows.append(row)
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> plt.Figure:
    """FPR vs m, and every series divided by the standard formula."""
    cols = ["measured_independent", "measured_double_hashing"]
    s = mean_std(df, ["m", "n", "standard", "finite_pk", "bose_exact"], cols)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10.5, 4))
    for axis, scale in ((ax, None), (ax2, s.standard)):
        div = 1 if scale is None else scale
        axis.plot(s.m, s.standard / div, color=COLORS["grey"], ls=":", marker="", label=r"standard $(1-e^{-kn/m})^k$")
        axis.plot(s.m, s.finite_pk / div, color=COLORS["grey"], ls="--", label=r"$p^k=(1-(1-1/m)^{kn})^k$")
        axis.plot(s.m, s.bose_exact / div, color=COLORS["theory"], lw=1.5, label="Bose et al. exact [6, Thm 1]")
        axis.errorbar(s.m, s.measured_independent_mean / div, yerr=s.measured_independent_std / div, fmt="o", ms=4,
                      capsize=3, color=COLORS["measured"], label="measured, independent hashes")
        axis.errorbar(s.m, s.measured_double_hashing_mean / div, yerr=s.measured_double_hashing_std / div, fmt="s",
                      ms=4, capsize=3, color=COLORS["counting"], label="measured, double hashing [5]")
        axis.set_xscale("log", base=2)
        axis.set_xlabel("filter size m (bits),  n = m/4,  k = 3")
    ax.set_ylabel("false positive rate")
    ax.set_title("Small filters  ($10^6$ queries per point per seed)")
    ax.legend(fontsize=7.5)
    ax2.axhline(1, color=COLORS["grey"], lw=0.8)
    ax2.set_ylabel("rate / standard formula")
    ax2.set_title("How much the standard formula underestimates")
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
