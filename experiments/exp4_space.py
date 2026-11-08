"""Experiment 4: bits per element for a target false positive rate.

Curves: the lower bound log2(1/eps) [4, Sec. 2.2] (the original source [2] is
missing), an optimal Bloom filter log2(e) log2(1/eps) ~ 1.44 log2(1/eps) [4, Sec. 2.2],
and the xor filter 1.23 log2(1/eps) [8, Sec. 3, Fig. 2].

Measured points: Bloom filters built with BloomFilter's parameter rule for several
targets, and the 8-bit xor filter, each with n = 10^6 and 10^6 non-member queries.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, N_MAX, SEEDS, int_hashes, mean_std, save, setup_style
from bloomproj import XorFilter, fast
from bloomproj.formulas import bloom_bits_per_element, lower_bound_bits_per_element, optimal_k, optimal_m
from bloomproj.workloads import int_keys

NAME = "exp4_space"
TARGETS = [0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001, 0.0005]


def run() -> pd.DataFrame:
    """Measure bits per element and FPR for Bloom filters at each target, and for the xor filter."""
    rows = []
    for seed in SEEDS:
        mh1, mh2, qh1, qh2 = int_hashes(seed)
        for eps in TARGETS:
            m = optimal_m(N_MAX, eps)
            k = optimal_k(m, N_MAX)
            bits = fast.bloom_bits(mh1, mh2, m, k)
            rows.append({"seed": seed, "structure": "bloom", "target_fpr": eps, "k": k,
                         "bits_per_element": m / N_MAX,
                         "measured_fpr": fast.bloom_query(bits, qh1, qh2, k).mean()})
        members, queries = int_keys(N_MAX, len(qh1), seed)
        xf = XorFilter(members, seed=seed)
        table = np.frombuffer(bytes(xf.table), dtype=np.uint8)
        hits = fast.xor_query(table, *fast.xor_hashes(queries, xf.seed, xf.capacity))
        rows.append({"seed": seed, "structure": "xor", "target_fpr": 1 / 256, "k": 3,
                     "bits_per_element": xf.memory_bits / N_MAX, "measured_fpr": hits.mean()})
    df = pd.DataFrame(rows)
    df["lower_bound_bits"] = [lower_bound_bits_per_element(e) for e in df.measured_fpr]
    df["ratio_to_lower_bound"] = df.bits_per_element / df.lower_bound_bits
    return df


def plot(df: pd.DataFrame) -> plt.Figure:
    """Bits per element vs eps, and the ratio to the lower bound."""
    s = mean_std(df, ["structure", "target_fpr", "bits_per_element"], ["measured_fpr", "ratio_to_lower_bound"])
    eps = np.logspace(-4, math.log10(0.3), 200)
    lb = np.log2(1 / eps)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10.5, 4))
    ax.plot(eps, lb, color="black", lw=1.5, label=r"lower bound $\log_2(1/\varepsilon)$ [4]")
    ax.plot(eps, [bloom_bits_per_element(e) for e in eps], color=COLORS["bloom"], label=r"Bloom $1.44\log_2(1/\varepsilon)$")
    ax.plot(eps, 1.23 * lb, color=COLORS["xor"], ls="--", label=r"xor $1.23\log_2(1/\varepsilon)$ [8]")
    b = s[s.structure == "bloom"]
    x = s[s.structure == "xor"]
    ax.errorbar(b.measured_fpr_mean, b.bits_per_element, xerr=b.measured_fpr_std, fmt="o", ms=4, capsize=2,
                color=COLORS["bloom"], label="Bloom filter, measured")
    ax.errorbar(x.measured_fpr_mean, x.bits_per_element, xerr=x.measured_fpr_std, fmt="D", ms=6, capsize=2,
                color=COLORS["xor"], label="xor filter (8-bit), measured")
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xlabel(r"false positive rate $\varepsilon$")
    ax.set_ylabel("bits per element")
    ax.set_title("Space needed for a target error  (n = $10^6$)")
    ax.legend(fontsize=7.5)
    ax2.axhline(math.log2(math.e), color=COLORS["bloom"], lw=1, label=r"$\log_2 e \approx 1.44$")
    ax2.axhline(1.23, color=COLORS["xor"], lw=1, ls="--", label="1.23")
    ax2.axhline(1.0, color="black", lw=1, label="lower bound")
    ax2.errorbar(b.measured_fpr_mean, b.ratio_to_lower_bound_mean, yerr=b.ratio_to_lower_bound_std, fmt="o", ms=4,
                 capsize=2, color=COLORS["bloom"], label="Bloom, measured")
    ax2.errorbar(x.measured_fpr_mean, x.ratio_to_lower_bound_mean, yerr=x.ratio_to_lower_bound_std, fmt="D", ms=6,
                 capsize=2, color=COLORS["xor"], label="xor, measured")
    ax2.set_xscale("log")
    ax2.invert_xaxis()
    ax2.set_ylim(0.8, 1.7)
    ax2.set_xlabel(r"measured false positive rate $\varepsilon$")
    ax2.set_ylabel(r"bits per element / $\log_2(1/\varepsilon)$")
    ax2.set_title("Overhead over the lower bound")
    ax2.legend(fontsize=7.5, loc="lower left")
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
