"""Experiment 2: false positive rate vs k for fixed m/n.

For m/n = 8 and 16, vary k and show that the minimum is at k ~ (m/n) ln 2, where
about half the bits are 1 [1, p. 426; 4, Sec. 2.1].
"""

from __future__ import annotations

import math

import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, N_MAX, SEEDS, int_hashes, mean_std, save, setup_style
from bloomproj import fast
from bloomproj.formulas import standard_fp_rate

NAME = "exp2_fpr_vs_k"
RATIOS = [8, 16]
K_VALUES = list(range(1, 21))


def run() -> pd.DataFrame:
    """Measure FPR and fill ratio for each m/n, k and seed."""
    rows = []
    for seed in SEEDS:
        mh1, mh2, qh1, qh2 = int_hashes(seed)
        for ratio in RATIOS:
            m = ratio * N_MAX
            for k in K_VALUES:
                if k > 2 * ratio:
                    continue
                bits = fast.bloom_bits(mh1, mh2, m, k)
                rows.append(
                    {"seed": seed, "bits_per_element": ratio, "k": k, "m": m, "n": N_MAX,
                     "measured_fpr": fast.bloom_query(bits, qh1, qh2, k).mean(),
                     "theory_fpr": standard_fp_rate(N_MAX, m, k),
                     "fill_ratio": bits.mean(), "theory_fill": 1 - math.exp(-k / ratio)}
                )
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> plt.Figure:
    """Two panels: FPR vs k and fill ratio vs k, one line per m/n."""
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    styles = {8: ("o", COLORS["measured"]), 16: ("s", COLORS["alt"])}
    for ratio in RATIOS:
        part = df[df.bits_per_element == ratio]
        s = mean_std(part, ["k", "theory_fpr", "theory_fill"], ["measured_fpr", "fill_ratio"])
        marker, color = styles[ratio]
        k_opt = ratio * math.log(2)
        ax.plot(s.k, s.theory_fpr, color=color, lw=1, alpha=0.7)
        ax.errorbar(s.k, s.measured_fpr_mean, yerr=s.measured_fpr_std, fmt=marker, ms=4, color=color,
                    capsize=2, label=f"m/n = {ratio}: measured (line = theory)")
        ax.axvline(k_opt, color=color, ls="--", lw=1)
        best = s.loc[s.measured_fpr_mean.idxmin()]
        ax.annotate(f"measured min at k={int(best.k)}\n(m/n)ln2 = {k_opt:.2f}", (best.k, best.measured_fpr_mean),
                    xytext=(12, -32) if ratio == 8 else (8, 28), textcoords="offset points", fontsize=8, color=color,
                    arrowprops={"arrowstyle": "->", "color": color})
        ax2.plot(s.k, s.theory_fill, color=color, lw=1, alpha=0.7)
        ax2.errorbar(s.k, s.fill_ratio_mean, yerr=s.fill_ratio_std, fmt=marker, ms=4, color=color,
                     capsize=2, label=f"m/n = {ratio}")
        ax2.axvline(k_opt, color=color, ls="--", lw=1)
    ax.set_yscale("log")
    ax.set_xlabel("number of hash functions k")
    ax.set_ylabel("false positive rate")
    ax.set_title("FPR vs k  (n = $10^6$, $10^6$ queries)")
    ax.legend(loc="upper right")
    ax2.axhline(0.5, color=COLORS["theory"], lw=1, ls=":", label="half the bits set")
    ax2.set_xlabel("number of hash functions k")
    ax2.set_ylabel("fraction of bits that are 1")
    ax2.set_title(r"Fill ratio (line: $1-e^{-kn/m}$); dashed = $(m/n)\ln 2$")
    ax2.legend(loc="lower right")
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
