"""Experiment 7: counting Bloom filter with 4-bit saturating counters [3; 4, Sec. 2.5].

(a) Deletions: insert n = 10^6 keys (m, k chosen for eps = 1%), delete a growing
    fraction, and measure the FPR (10^6 non-members) against the formula for the keys
    that remain, and against a plain Bloom filter built from the remaining keys only.
(b) Saturation: fraction of counters that reach 15 as the load nk/m grows, against
    the binomial tail P(Bin(nk, 1/m) >= 15) and the bound of [4, Sec. 2.5].
(c) Churn with the CountingBloomFilter class, overloaded (load nk/m = 6) so that
    saturation happens: repeated delete/insert rounds, tracking saturated counters,
    false negatives, and the FPR compared with a freshly built filter.
(d) Memory: 4 bits per counter vs 1 bit per position, i.e. 4x a plain Bloom filter.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, N_MAX, SEEDS, int_hashes, mean_std, save, setup_style
from bloomproj import BloomFilter, CountingBloomFilter, fast
from bloomproj.formulas import counter_overflow_bound, optimal_k, optimal_m, standard_fp_rate
from bloomproj.workloads import int_keys

NAME = "exp7_counting"
DELETE_FRACTIONS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
SAT_M = 131_072
SAT_K = 4
LOADS = [math.log(2), 1, 2, 3, 4, 5, 6, 8, 10, 12]
CHURN_M, CHURN_K, CHURN_LIVE, CHURN_STEP, CHURN_ROUNDS = 20_000, 4, 30_000, 3_000, 20


def binomial_tail(trials: int, p: float, at_least: int) -> float:
    """P(Bin(trials, p) >= at_least), summing the upper-tail terms directly (no cancellation)."""
    total = 0.0
    for j in range(at_least, trials + 1):
        term = math.exp(math.lgamma(trials + 1) - math.lgamma(j + 1) - math.lgamma(trials - j + 1)
                        + j * math.log(p) + (trials - j) * math.log1p(-p))
        total += term
        if j > trials * p and term < total * 1e-17:
            break
    return total


def part_deletions(seed: int) -> list[dict]:
    """(a) FPR after deleting a fraction of the keys."""
    mh1, mh2, qh1, qh2 = int_hashes(seed)
    m = optimal_m(N_MAX, 0.01)
    k = optimal_k(m, N_MAX)
    rng = np.random.default_rng(seed)
    order = rng.permutation(N_MAX)
    rows = []
    for frac in DELETE_FRACTIONS:
        deleted = np.zeros(N_MAX, dtype=bool)
        deleted[order[: int(frac * N_MAX)]] = True
        counters = fast.counting_after_deletes(mh1, mh2, deleted, m, k)
        fresh = fast.bloom_bits(mh1[~deleted], mh2[~deleted], m, k)
        remaining = int((~deleted).sum())
        rows.append({"part": "a_deletions", "seed": seed, "deleted_fraction": frac, "n_remaining": remaining,
                     "m": m, "k": k,
                     "fpr_counting": fast.bloom_query(counters > 0, qh1, qh2, k).mean(),
                     "fpr_fresh_bloom": fast.bloom_query(fresh, qh1, qh2, k).mean(),
                     "fpr_theory": standard_fp_rate(remaining, m, k) if remaining else 0.0,
                     "saturated_counters": int((counters == 15).sum()),
                     "counting_memory_bits": CountingBloomFilter(m, k).memory_bits,
                     "bloom_memory_bits": BloomFilter(m=m, k=k).memory_bits})
    return rows


def part_saturation(seed: int) -> list[dict]:
    """(b) Fraction of saturated counters vs load."""
    mh1, mh2, _, _ = int_hashes(seed)
    rows = []
    for load in LOADS:
        n = round(load * SAT_M / SAT_K)
        counters = fast.counting_counters(mh1[:n], mh2[:n], SAT_M, SAT_K)
        rows.append({"part": "b_saturation", "seed": seed, "load": load, "n": n, "m": SAT_M, "k": SAT_K,
                     "saturated_fraction": (counters == 15).mean(),
                     "theory_fraction": binomial_tail(n * SAT_K, 1 / SAT_M, 15)})
    return rows


def part_churn(seed: int) -> list[dict]:
    """(c) Delete/insert rounds on an overloaded CountingBloomFilter."""
    _, _, qh1, qh2 = int_hashes(seed)
    keys, _ = int_keys(CHURN_LIVE + CHURN_STEP * CHURN_ROUNDS, 0, seed)
    cbf = CountingBloomFilter(CHURN_M, CHURN_K, seed=seed)
    live = list(keys[:CHURN_LIVE])
    for key in live:
        cbf.add(key)
    next_new = CHURN_LIVE
    rows = []
    for rnd in range(CHURN_ROUNDS + 1):
        if rnd:
            for key in live[:CHURN_STEP]:
                cbf.remove(key)
            new = keys[next_new: next_new + CHURN_STEP]
            next_new += CHURN_STEP
            for key in new:
                cbf.add(key)
            live = live[CHURN_STEP:] + new
        counters = fast.unpack_counters(cbf.counters, CHURN_M)
        lh1, lh2 = fast.hash_pairs(live, seed)
        fresh = fast.counting_counters(lh1, lh2, CHURN_M, CHURN_K)
        rows.append({"part": "c_churn", "seed": seed, "round": rnd, "m": CHURN_M, "k": CHURN_K,
                     "n_live": len(live), "saturated_counters": cbf.saturated_counters,
                     "false_negatives": sum(1 for key in live if key not in cbf),
                     "stale_saturated": int(((counters == 15) & (fresh < 15)).sum()),
                     "phantom_nonzero": int(((counters > 0) & (fresh == 0)).sum()),
                     "fpr_counting": fast.bloom_query(counters > 0, qh1, qh2, CHURN_K).mean(),
                     "fpr_fresh": fast.bloom_query(fresh > 0, qh1, qh2, CHURN_K).mean()})
    return rows


def run() -> pd.DataFrame:
    """Run parts (a)-(c) for every seed."""
    rows = []
    for seed in SEEDS:
        rows += part_deletions(seed) + part_saturation(seed) + part_churn(seed)
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> plt.Figure:
    """Four panels, one per part."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    (ax1, ax2), (ax3, ax4) = axes
    a = mean_std(df[df.part == "a_deletions"], ["deleted_fraction", "fpr_theory"], ["fpr_counting", "fpr_fresh_bloom"])
    ax1.plot(a.deleted_fraction, a.fpr_theory * 100, color=COLORS["theory"], label="theory for the remaining keys")
    ax1.errorbar(a.deleted_fraction, a.fpr_counting_mean * 100, yerr=a.fpr_counting_std * 100, fmt="o",
                 color=COLORS["counting"], capsize=2, label="counting filter after deletions")
    ax1.plot(a.deleted_fraction, a.fpr_fresh_bloom_mean * 100, "x", color=COLORS["bloom"], ms=8,
             label="plain Bloom filter of remaining keys")
    ax1.set(xlabel="fraction of the $10^6$ keys deleted", ylabel="false positive rate (%)", yscale="log",
            title="(a) FPR after deletions (m, k set for 1% at n = $10^6$)")
    ax1.legend(fontsize=8)

    b = mean_std(df[df.part == "b_saturation"], ["load", "theory_fraction"], ["saturated_fraction"])
    loads = np.linspace(0.3, 12.5, 200)
    ax2.plot(loads, [binomial_tail(round(x * SAT_M), 1 / SAT_M, 15) for x in loads], color=COLORS["theory"],
             label=r"$P(\mathrm{Bin}(nk, 1/m) \geq 15)$")
    ax2.errorbar(b.load, b.saturated_fraction_mean.replace(0, np.nan), yerr=b.saturated_fraction_std, fmt="o",
                 color=COLORS["counting"], capsize=2, label="measured fraction at 15 (none seen for load ≤ 3)")
    bound = counter_overflow_bound(1)
    ax2.plot([math.log(2)], [bound], "v", color="black", ms=7, label=f"bound at k = (m/n) ln 2: {bound:.2g} per counter [4]")
    ax2.axvline(math.log(2), color=COLORS["grey"], ls="--", lw=0.8)
    ax2.set(yscale="log", ylim=(1e-17, 1), xlabel="load nk/m (average counter value)", ylabel="fraction of counters saturated",
            title=f"(b) Saturation vs load (m = {SAT_M:,}, k = {SAT_K})")
    ax2.set_xlim(0, 12.5)
    ax2.legend(fontsize=7.5, loc="lower right")

    churn = df[df.part == "c_churn"]
    c = mean_std(churn, ["round"], ["saturated_counters", "stale_saturated", "phantom_nonzero", "fpr_counting", "fpr_fresh"])
    for col, color, label in (("saturated_counters", COLORS["counting"], "counters saturated at 15 (sticky)"),
                              ("stale_saturated", COLORS["theory"], "saturated, but true count now < 15"),
                              ("phantom_nonzero", COLORS["method1"], "non-zero only because stuck (true count 0)")):
        ax3.errorbar(c["round"], c[f"{col}_mean"], yerr=c[f"{col}_std"], marker="o", ms=3, capsize=2,
                     color=color, label=label)
    last = c.iloc[-1]
    fn = int(churn.false_negatives.sum())
    ax3.text(0.02, 0.97,
             f"false negatives, all rounds and seeds: {fn}\n"
             f"FPR after {CHURN_ROUNDS} rounds: {last.fpr_counting_mean:.2%} (counting) vs "
             f"{last.fpr_fresh_mean:.2%} (fresh)\n(load nk/m = {CHURN_LIVE * CHURN_K / CHURN_M:.0f}: saturation needs an overloaded filter)",
             transform=ax3.transAxes, fontsize=7.5, va="top")
    ax3.set(xlabel=f"churn round (delete {CHURN_STEP:,} oldest, insert {CHURN_STEP:,} new)", ylabel="number of counters",
            title=f"(c) Churn stress test: m = {CHURN_M:,}, k = {CHURN_K}, {CHURN_LIVE:,} live keys")
    ax3.set_ylim(0, c.saturated_counters_mean.max() * 1.8)
    ax3.legend(fontsize=7.5, loc="upper left", bbox_to_anchor=(0, 0.84))

    first = df[(df.part == "a_deletions")].iloc[0]
    vals = [first.bloom_memory_bits / 8 / 2**20, first.counting_memory_bits / 8 / 2**20]
    ax4.bar(["Bloom filter\n(1 bit per position)", "counting filter\n(4-bit counters)"], vals,
            color=[COLORS["bloom"], COLORS["counting"]])
    for i, v in enumerate(vals):
        ax4.text(i, v, f"{v:.2f} MiB", ha="center", va="bottom")
    ax4.set(ylabel="memory (MiB)", title=f"(d) Memory for n = $10^6$, ε = 1%: ratio {vals[1] / vals[0]:.2f}x")
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
