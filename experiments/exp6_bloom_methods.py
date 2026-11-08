"""Experiment 6: Bloom's comparison of Method 1 and Method 2 [1].

For a fixed allowable error P, Bloom trades space against reject time: a fuller hash
area is smaller but needs more bits tested to reject a non-member. He measures time
in "bits tested" [1, "Time"] and space as S = N / (n log2(1/P)) [1, eq. (22)].

Set-up: n = 50,000 stored words (the size of Bloom's hyphenation exception list,
[1, "Analysis of Hyphenation Sample Application"]) and P = 1/16 and 1/256.
  * Method 1 (HashCodeTable): for each empty fraction phi', code length
    c = 1 + ceil(log2(1/(P phi'))), from Bloom's eq. (13)-(14), cells = n/(1-phi').
  * Method 2 (BloomFilter): for each zero fraction phi'', d = ceil(ln P / ln(1-phi''))
    hash positions [1, eq. (17)] and N = d / (1 - phi''^(1/n)) bits [1, eq. (16)].
Measured, on 10^6 non-members per seed: error rate, mean bits tested to reject
(Bloom's T), and wall-clock reject time of the Python classes (5*10^4 queries).
"""

from __future__ import annotations

import math
import time

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, N_QUERIES, SEEDS, mean_std, save, setup_style
from bloomproj import BloomFilter, HashCodeTable, fast
from bloomproj.formulas import method1_space, method1_space_limit, method2_space
from bloomproj.workloads import int_keys

NAME = "exp6_bloom_methods"
N_WORDS = 50_000
TARGETS = {"1/16": 1 / 16, "1/256": 1 / 256}
PHI_METHOD1 = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1]
PHI_METHOD2 = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2]
TIMING_QUERIES = 50_000


def reject_seconds(structure: object, queries: list[int]) -> float:
    """Average wall-clock seconds per membership query on the given keys."""
    start = time.perf_counter()
    for key in queries:
        key in structure  # noqa: B015 - timing the lookup itself
    return (time.perf_counter() - start) / len(queries)


def run() -> pd.DataFrame:
    """Build both methods for every target, fill level and seed, and measure them."""
    rows = []
    for seed in SEEDS:
        members, queries = int_keys(N_WORDS, N_QUERIES, seed)
        qh1, qh2 = fast.hash_pairs(queries, seed)
        mh1, mh2 = fast.hash_pairs(members, seed)
        q_words = fast.method1_words(queries, seed)
        timing = queries[:TIMING_QUERIES]
        for label, p in TARGETS.items():
            for phi in PHI_METHOD1:
                code_bits = 1 + math.ceil(math.log2(1 / (p * phi)))
                table = HashCodeTable(n_cells=round(N_WORDS / (1 - phi)), code_bits=code_bits, seed=seed)
                for key in members:
                    table.add(key)
                start, step, code = fast.method1_from_words(q_words, table.n_cells, code_bits)
                accepted, bits = fast.method1_query(np.array(table.cells), start, step, code, code_bits)
                rows.append({"seed": seed, "method": "method1", "target": label, "P": p, "phi_design": phi,
                             "phi_actual": table.empty_fraction, "param": code_bits, "N_bits": table.memory_bits,
                             "measured_error": accepted.mean(), "T_bits_tested": bits[~accepted].mean(),
                             "reject_us": reject_seconds(table, timing) * 1e6})
            for phi in PHI_METHOD2:
                d = math.ceil(math.log(p) / math.log(1 - phi))
                n_bits = math.ceil(d / (1 - phi ** (1 / N_WORDS)))
                bf = BloomFilter(m=n_bits, k=d, seed=seed)
                for key in members:
                    bf.add(key)
                bitarr = fast.bloom_bits(mh1, mh2, n_bits, d)
                hit = fast.bloom_query(bitarr, qh1, qh2, d)
                tested = fast.bloom_bits_tested(bitarr, qh1, qh2, d)
                rows.append({"seed": seed, "method": "method2", "target": label, "P": p, "phi_design": phi,
                             "phi_actual": 1 - bitarr.mean(), "param": d, "N_bits": n_bits,
                             "measured_error": hit.mean(), "T_bits_tested": tested[~hit].mean(),
                             "reject_us": reject_seconds(bf, timing) * 1e6})
    df = pd.DataFrame(rows)
    df["S_normalised"] = df.N_bits / (N_WORDS * np.log2(1 / df.P))
    return df


def plot(df: pd.DataFrame) -> plt.Figure:
    """Per target P: S vs T (Bloom's Fig. 1 redrawn), wall-clock reject time, and error rate."""
    s = mean_std(df, ["method", "target", "P", "phi_design", "param"],
                 ["S_normalised", "T_bits_tested", "measured_error", "reject_us"])
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 8))
    style = {"method1": ("s", COLORS["method1"], "Method 1 (hash codes)"),
             "method2": ("o", COLORS["bloom"], "Method 2 (Bloom filter)")}
    for row, (label, p) in enumerate(TARGETS.items()):
        ax, ax_t, ax_e = axes[row]
        t1 = np.linspace(1.05, 30, 400)
        t2 = np.linspace(1.05, 12, 400)
        ax.plot(t1, [method1_space(t, p) for t in t1], color=COLORS["method1"], lw=1, label="Method 1 theory, eq. (23)")
        ax.plot(t1, [method1_space_limit(t) for t in t1], color=COLORS["method1"], lw=1, ls=":", label="Method 1 limit P→0, eq. (25)")
        ax.plot(t2, [method2_space(t) for t in t2], color=COLORS["bloom"], lw=1, label="Method 2 theory, eq. (24)")
        for method, (mk, color, name) in style.items():
            part = s[(s.method == method) & (s.target == label)]
            ax.errorbar(part.T_bits_tested_mean, part.S_normalised_mean, xerr=part.T_bits_tested_std, fmt=mk,
                        color=color, ms=5, capsize=2, label=f"{name}, measured")
            ax_t.errorbar(part.S_normalised_mean, part.reject_us_mean, yerr=part.reject_us_std, fmt=mk,
                          color=color, capsize=2, label=name)
            ax_e.errorbar(part.S_normalised_mean, part.measured_error_mean, yerr=part.measured_error_std, fmt=mk,
                          color=color, capsize=2, label=name)
        ax.axvline(2, color=COLORS["grey"], lw=0.8, ls="--")
        ax.set(xscale="log", yscale="log", xlabel="T = mean bits tested to reject a non-member",
               ylabel=r"S = N / (n log$_2$(1/P))", title=f"Space vs reject time, P = {label}")
        ax.set_xticks([1.1, 1.5, 2, 3, 5, 10, 20], ["1.1", "1.5", "2", "3", "5", "10", "20"])
        ax.set_yticks([1, 1.44, 2, 3, 5, 10], ["1", "1.44", "2", "3", "5", "10"])
        ax.legend(fontsize=6.5)
        ax_t.set(xscale="log", xlabel="normalised space S", ylabel="µs per rejected query (Python)",
                 title=f"Wall-clock reject time, P = {label}")
        ax_t.legend(fontsize=7.5)
        ax_e.axhline(p, color=COLORS["theory"], ls="--", lw=1, label=f"allowable error P = {label}")
        ax_e.set(xscale="log", yscale="log", xlabel="normalised space S", ylabel="measured error rate",
                 title=r"Measured error ($10^6$ non-members)")
        ax_e.legend(fontsize=7.5)
        for axis in (ax_t, ax_e):
            axis.set_xticks([1.5, 2, 3, 5, 10, 15], ["1.5", "2", "3", "5", "10", "15"])
            axis.xaxis.set_minor_formatter(plt.NullFormatter())
    fig.suptitle("Bloom's Method 1 vs Method 2, n = 50,000 (Bloom's hyphenation example)", y=1.0)
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
