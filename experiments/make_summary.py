"""Write results/summary.md: the key numbers from the experiment CSVs.

Run by run_all.py; can also be run on its own after the experiments have finished.
"""

from __future__ import annotations

import math

import pandas as pd

from common import RESULTS


def load(name: str) -> pd.DataFrame:
    """Read results/<name>.csv."""
    return pd.read_csv(RESULTS / f"{name}.csv")


def pct(x: float) -> str:
    """Format a probability as a percentage with 3 significant figures."""
    return f"{x * 100:.3g}%"


def section_exp1() -> list[str]:
    """Key numbers from experiment 1."""
    df = load("exp1_fpr_vs_bits")
    g = df.groupby(["bits_per_element", "k", "theory_fpr"]).measured_fpr.agg(["mean", "std"]).reset_index()
    lines = ["## 1. FPR vs bits per element (n = 10^6, 10^6 queries, 5 seeds)", "",
             "| m/n | k | measured FPR (mean ± sd) | theory (1-e^(-kn/m))^k | measured/theory |", "|---|---|---|---|---|"]
    for _, r in g[g.bits_per_element.isin([4, 8, 10, 12, 16, 20])].iterrows():
        lines.append(f"| {r.bits_per_element} | {r.k} | {r['mean']:.3e} ± {r['std']:.1e} | {r.theory_fpr:.3e} | {r['mean'] / r.theory_fpr:.3f} |")
    worst = (g["mean"] / g.theory_fpr - 1).abs()
    lines += ["", f"- Largest |measured/theory - 1| over m/n = 2..12: {worst[g.bits_per_element <= 12].max():.2%}; "
              f"over m/n = 13..20 (only ~70-500 false positives per run, so ±4-12% noise per seed): {worst[g.bits_per_element > 12].max():.1%}.", ""]
    return lines


def section_exp2() -> list[str]:
    """Key numbers from experiment 2."""
    df = load("exp2_fpr_vs_k")
    lines = ["## 2. FPR vs k for fixed m/n", ""]
    for ratio, part in df.groupby("bits_per_element"):
        g = part.groupby("k")[["measured_fpr", "theory_fpr", "fill_ratio"]].mean()
        k_meas, k_theory = g.measured_fpr.idxmin(), g.theory_fpr.idxmin()
        lines.append(f"- m/n = {ratio}: (m/n) ln 2 = {ratio * math.log(2):.2f}; theory minimum at k = {k_theory} "
                     f"(FPR {g.theory_fpr[k_theory]:.3e}); measured minimum at k = {k_meas} (FPR {g.measured_fpr[k_meas]:.3e}); "
                     f"fill ratio at k = {k_theory}: {g.fill_ratio[k_theory]:.3f}. "
                     f"Measured FPR at k = {k_theory} and {k_theory + 1}: {g.measured_fpr[k_theory]:.3e}, {g.measured_fpr[k_theory + 1]:.3e}.")
    return lines + [""]


def section_exp3() -> list[str]:
    """Key numbers from experiment 3."""
    df = load("exp3_small_filters")
    g = df.groupby(["m", "n"]).mean(numeric_only=True).reset_index()
    lines = ["## 3. Small filters (m/n = 4, k = 3; 10^6 queries per point per seed)", "",
             "| m | n | standard | p^k | Bose exact [6] | measured, independent | measured, double hashing |", "|---|---|---|---|---|---|---|"]
    for _, r in g.iterrows():
        lines.append(f"| {r.m:.0f} | {r.n:.0f} | {r.standard:.4f} | {r.finite_pk:.4f} | {r.bose_exact:.4f} | "
                     f"{r.measured_independent:.4f} | {r.measured_double_hashing:.4f} |")
    small = g.iloc[0]
    lines += ["", f"- At m = {small.m:.0f}: the true rate (Bose exact) is {small.bose_exact / small.standard:.2f}x the standard formula; "
              f"double hashing is {small.measured_double_hashing / small.standard:.2f}x.",
              f"- Largest |measured independent / Bose exact - 1|: {(g.measured_independent / g.bose_exact - 1).abs().max():.2%}.", ""]
    return lines


def section_exp4() -> list[str]:
    """Key numbers from experiment 4."""
    df = load("exp4_space")
    b = df[df.structure == "bloom"].groupby("target_fpr")[["bits_per_element", "measured_fpr", "ratio_to_lower_bound"]].mean()
    x = df[df.structure == "xor"][["bits_per_element", "measured_fpr", "ratio_to_lower_bound"]].mean()
    lines = ["## 4. Space vs the lower bound (n = 10^6)", "",
             f"- Bloom filter, ratio to log2(1/eps) (using the measured eps): {b.ratio_to_lower_bound.min():.3f} to {b.ratio_to_lower_bound.max():.3f} "
             f"(theory log2 e = {math.log2(math.e):.4f}).",
             f"- Bloom filter at eps = 1%: {b.bits_per_element[0.01]:.3f} bits/element, measured FPR {pct(b.measured_fpr[0.01])}.",
             f"- Xor filter (8-bit): {x.bits_per_element:.4f} bits/element, measured FPR {x.measured_fpr:.5f} (1/256 = {1 / 256:.5f}), "
             f"ratio to log2(1/eps) {x.ratio_to_lower_bound:.3f}.", ""]
    return lines


def section_exp5() -> list[str]:
    """Key numbers from experiment 5."""
    df = load("exp5_memory_vs_set")
    g = df.groupby(["key_kind", "n"]).mean(numeric_only=True).reset_index()
    lines = ["## 5. Bloom filter (eps = 1%) vs Python set, realistic keys", "",
             "| keys | n | mean key length | Bloom theory (bytes) | Bloom measured | set table | set + keys | (set+keys)/Bloom | Bloom FPR measured / theory |",
             "|---|---|---|---|---|---|---|---|---|"]
    for _, r in g.iterrows():
        lines.append(f"| {r.key_kind} | {r.n:,.0f} | {r.mean_key_length:.1f} | {r.bloom_theory_bytes:,.0f} | {r.bloom_measured_bytes:,.0f} | "
                     f"{r.set_table_bytes:,.0f} | {r.set_with_keys_bytes:,.0f} | {r.set_with_keys_over_bloom:.0f}x | "
                     f"{pct(r.bloom_fpr_measured)} / {pct(r.bloom_fpr_theory)} |")
    big = g[g.n == g.n.max()].mean(numeric_only=True)
    lines += ["", f"- Time per key at n = 10^6 (both key kinds): Bloom insert {big.bloom_insert_us:.2f} µs, reject {big.bloom_reject_us:.2f} µs, "
              f"confirm {big.bloom_confirm_us:.2f} µs; set insert {big.set_insert_us:.3f} µs, reject {big.set_reject_us:.3f} µs, "
              f"confirm {big.set_confirm_us:.3f} µs. The set has 0 false positives.", ""]
    return lines


def section_exp6() -> list[str]:
    """Key numbers from experiment 6."""
    df = load("exp6_bloom_methods")
    g = df.groupby(["target", "method", "phi_design", "param"]).mean(numeric_only=True).reset_index()
    lines = ["## 6. Bloom's Method 1 vs Method 2 (n = 50,000)", "",
             "| P | method | phi (design) | c or d | N (bits) | S | T (bits tested) | measured error | reject µs (Python) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for _, r in g.iterrows():
        lines.append(f"| {r.target} | {r.method} | {r.phi_design} | {r.param:.0f} | {r.N_bits:,.0f} | {r.S_normalised:.3f} | "
                     f"{r.T_bits_tested:.2f} | {r.measured_error:.2e} | {r.reject_us:.2f} |")
    m2 = g[(g.method == "method2") & (g.phi_design == 0.5)]
    m1 = g[g.method == "method1"]
    lines += ["", "- Method 2 at half the bits set (phi'' = 0.5): " + "; ".join(
        f"P = {r.target}: S = {r.S_normalised:.4f}, T = {r.T_bits_tested:.2f}, N = {r.N_bits:,.0f} bits" for _, r in m2.iterrows()) + ".",
        "- Bloom's hyphenation example (P = 1/16, T = 2) says 'less than 300,000 bits' [1]; formula N = 1.44 n log2(16) = "
        f"{math.log2(math.e) * 50000 * 4:,.0f} bits.",
        "- Method 1 error vs Bloom's eq. (13): measured / (2^-(c-1)/phi') = "
        f"{(m1.measured_error / (2.0 ** -(m1.param - 1) / m1.phi_actual)).min():.2f} to {(m1.measured_error / (2.0 ** -(m1.param - 1) / m1.phi_actual)).max():.2f}; "
        "measured / (2^-(c-1) (1-phi')/phi') = "
        f"{(m1.measured_error / (2.0 ** -(m1.param - 1) * (1 - m1.phi_actual) / m1.phi_actual)).min():.2f} to "
        f"{(m1.measured_error / (2.0 ** -(m1.param - 1) * (1 - m1.phi_actual) / m1.phi_actual)).max():.2f}.", ""]
    return lines


def section_exp7() -> list[str]:
    """Key numbers from experiment 7."""
    df = load("exp7_counting")
    a = df[df.part == "a_deletions"].groupby("deleted_fraction").mean(numeric_only=True)
    b = df[df.part == "b_saturation"].groupby("load").mean(numeric_only=True)
    c = df[df.part == "c_churn"]
    last = c[c["round"] == c["round"].max()].mean(numeric_only=True)
    lines = ["## 7. Counting Bloom filter", "",
             f"- After deleting 50% of 10^6 keys: FPR {pct(a.fpr_counting[0.5])} (fresh filter of the remaining keys {pct(a.fpr_fresh_bloom[0.5])}, "
             f"theory {pct(a.fpr_theory[0.5])}). Saturated counters at this (optimal) load: {a.saturated_counters.max():.0f}.",
             f"- Counting filter and plain filter of the remaining keys gave identical FPR in every run: "
             f"{bool((df[df.part == 'a_deletions'].fpr_counting == df[df.part == 'a_deletions'].fpr_fresh_bloom).all())}.",
             "- Fraction of counters saturated vs load nk/m (measured / binomial theory): " + "; ".join(
                 f"{load:.2g}: {r.saturated_fraction:.2e} / {r.theory_fraction:.2e}" for load, r in b.iterrows()) + ".",
             f"- Churn stress test (load 6): after 20 rounds, {last.saturated_counters:.0f} saturated counters, {last.stale_saturated:.0f} of them stale; "
             f"false negatives in all rounds and seeds: {int(c.false_negatives.sum())}.",
             f"- Memory: counting filter / plain filter = {a.counting_memory_bits.iloc[0] / a.bloom_memory_bits.iloc[0]:.2f}x.", ""]
    return lines


def section_exp8() -> list[str]:
    """Key numbers from experiment 8."""
    df = load("exp8_timing")
    g = df.groupby(["structure", "n"]).mean(numeric_only=True).reset_index()
    big = g[g.n == g.n.max()]
    lines = ["## 8. Timing at n = 10^6 (µs per key, pure Python except set)", "",
             "| structure | insert (xor: build/n) | reject non-member | confirm member | memory bits/key |", "|---|---|---|---|---|"]
    for _, r in big.iterrows():
        lines.append(f"| {r.structure} | {r.insert_us:.2f} | {r.reject_us:.2f} | {r.confirm_us:.2f} | {r.memory_bits_per_key:.2f} |")
    x = g[g.structure == "xor"]
    lines += ["", "- Xor filter construction: " + ", ".join(f"n = {r.n:,.0f}: {r.build_seconds:.2f} s" for _, r in x.iterrows()) + ".", ""]
    return lines


def main(timings: dict[str, float] | None = None, total: float | None = None) -> None:
    """Assemble all sections and write results/summary.md."""
    lines = ["# Key numbers", "",
             "Generated by experiments/run_all.py from the CSV files in results/. "
             "Means over 5 seeds unless stated. Times are wall-clock on this machine and vary between runs.", ""]
    for section in (section_exp1, section_exp2, section_exp3, section_exp4, section_exp5, section_exp6, section_exp7, section_exp8):
        lines += section()
    if timings:
        lines += ["## Run time", ""] + [f"- {name}: {sec:.1f} s" for name, sec in timings.items()]
        lines += [f"- total: {total:.1f} s ({total / 60:.1f} min)", ""]
    (RESULTS / "summary.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
