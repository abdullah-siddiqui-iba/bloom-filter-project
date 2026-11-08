"""Experiment 1: false positive rate vs bits per element at the optimal k.

For m/n = 2..20 and k = round((m/n) ln 2), insert n = 10^6 random keys and query
10^6 non-members. Compare with the standard formula (1 - e^(-kn/m))^k [4, Sec. 2.1].
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, N_MAX, SEEDS, int_hashes, mean_std, save, setup_style
from bloomproj import fast
from bloomproj.formulas import optimal_k, standard_fp_rate

NAME = "exp1_fpr_vs_bits"
BITS_PER_ELEMENT = list(range(2, 21))


def run() -> pd.DataFrame:
    """Measure the false positive rate for every m/n and seed."""
    rows = []
    for seed in SEEDS:
        mh1, mh2, qh1, qh2 = int_hashes(seed)
        for bpe in BITS_PER_ELEMENT:
            m = bpe * N_MAX
            k = optimal_k(m, N_MAX)
            bits = fast.bloom_bits(mh1, mh2, m, k)
            fp = fast.bloom_query(bits, qh1, qh2, k).mean()
            rows.append(
                {"seed": seed, "bits_per_element": bpe, "m": m, "n": N_MAX, "k": k,
                 "queries": len(qh1), "measured_fpr": fp,
                 "theory_fpr": standard_fp_rate(N_MAX, m, k), "fill_ratio": bits.mean()}
            )
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> plt.Figure:
    """FPR vs m/n (log scale), and measured / theory ratio."""
    s = mean_std(df, ["bits_per_element", "k", "theory_fpr"], ["measured_fpr"])
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    grid = np.linspace(2, 20, 200)
    ax.plot(grid, 0.6185**grid, color=COLORS["grey"], ls=":", label=r"$(0.6185)^{m/n}$ (real-valued $k$)")
    ax.plot(s.bits_per_element, s.theory_fpr, color=COLORS["theory"], marker="", label=r"theory $(1-e^{-kn/m})^k$, integer $k$")
    ax.errorbar(s.bits_per_element, s.measured_fpr_mean, yerr=s.measured_fpr_std, fmt="o", ms=4,
                color=COLORS["measured"], capsize=3, label="measured (mean ± sd, 5 seeds)")
    ax.set_yscale("log")
    ax.set_xlabel("bits per element  m/n")
    ax.set_ylabel("false positive rate")
    ax.set_title(f"FPR at optimal k  (n = $10^6$, $10^6$ queries)")
    ax.set_xticks(range(2, 21, 2))
    ax.legend()
    ratio = df.assign(r=df.measured_fpr / df.theory_fpr)
    rs = mean_std(ratio, ["bits_per_element"], ["r"])
    ax2.axhline(1, color=COLORS["theory"], lw=1)
    ax2.errorbar(rs.bits_per_element, rs.r_mean, yerr=rs.r_std, fmt="o", ms=4, color=COLORS["measured"], capsize=3)
    for _, row in s.iterrows():
        ax2.text(row.bits_per_element, 1.0, f"{int(row.k)}", transform=ax2.get_xaxis_transform(),
                 ha="center", va="bottom", fontsize=7, color=COLORS["grey"])
    ax2.text(1.0, 1.0, "k ", transform=ax2.get_xaxis_transform(), ha="right", va="bottom", fontsize=7,
             color=COLORS["grey"])
    ax2.set_xlabel("bits per element  m/n")
    ax2.set_ylabel("measured / theory")
    ax2.set_title("Ratio to the standard formula", pad=14)
    ax2.set_xticks(range(2, 21, 2))
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
