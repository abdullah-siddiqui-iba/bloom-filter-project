"""Experiment 8: wall-clock timing for every structure (pure Python implementations).

Structures, all sized for about 1% false positives at n keys:
  * BloomFilter, n_expected = n, eps = 1%;
  * CountingBloomFilter with the same m and k;
  * XorFilter, 8-bit fingerprints (eps = 1/256);
  * Bloom's Method 1 (HashCodeTable), 2n cells (phi' ~ 0.5), 8-bit codes, giving
    about 2^-7 = 0.8% error (see report/notes.md on eq. (13));
  * Python's built-in set, as a reference (exact, implemented in C).
Measured per key: insert time (for the xor filter: construction time / n), time to
reject a non-member (Bloom's key measure [1]), time to confirm a member; and the xor
filter's total construction time. Lookups use a sample of 10^5 keys.
"""

from __future__ import annotations

import time

import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, SEEDS, mean_std, save, setup_style
from bloomproj import BloomFilter, CountingBloomFilter, HashCodeTable, XorFilter
from bloomproj.workloads import int_keys

NAME = "exp8_timing"
SIZES = [10_000, 100_000, 1_000_000]
SAMPLE = 100_000
LABELS = {"bloom": "Bloom filter", "counting": "counting Bloom filter", "xor": "xor filter",
          "method1": "Bloom's Method 1", "set": "Python set (C, exact)"}


def lookup_us(structure: object, keys: list[int]) -> float:
    """Microseconds per membership test over ``keys``."""
    start = time.perf_counter()
    for key in keys:
        key in structure  # noqa: B015 - timing the lookup itself
    return (time.perf_counter() - start) / len(keys) * 1e6


def build(kind: str, members: list[int], seed: int) -> tuple[object, float]:
    """Build one structure from ``members``; return it and the build time in seconds."""
    n = len(members)
    start = time.perf_counter()
    if kind == "xor":
        structure: object = XorFilter(members, seed=seed)
    else:
        if kind == "bloom":
            structure = BloomFilter(n_expected=n, fp_rate=0.01, seed=seed)
        elif kind == "counting":
            ref = BloomFilter(n_expected=n, fp_rate=0.01)
            structure = CountingBloomFilter(ref.m, ref.k, seed=seed)
        elif kind == "method1":
            structure = HashCodeTable(n_cells=2 * n, code_bits=8, seed=seed)
        else:
            structure = set()
        for key in members:
            structure.add(key)  # type: ignore[attr-defined]
    return structure, time.perf_counter() - start


def run() -> pd.DataFrame:
    """Time every structure for every n and seed."""
    rows = []
    for seed in SEEDS:
        all_members, queries = int_keys(max(SIZES), SAMPLE, seed)
        for n in SIZES:
            members = all_members[:n]
            confirm = members[:SAMPLE]
            for kind in LABELS:
                structure, seconds = build(kind, members, seed)
                rows.append({"seed": seed, "n": n, "structure": kind, "build_seconds": seconds,
                             "insert_us": seconds / n * 1e6, "reject_us": lookup_us(structure, queries),
                             "confirm_us": lookup_us(structure, confirm),
                             "memory_bits_per_key": getattr(structure, "memory_bits", float("nan")) / n})
                del structure
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> plt.Figure:
    """Insert, reject and confirm time per key vs n, plus xor construction time."""
    s = mean_std(df, ["structure", "n"], ["insert_us", "reject_us", "confirm_us", "build_seconds"])
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.2))
    titles = {"insert_us": "Insert (xor: build time / n)", "reject_us": "Reject a non-member",
              "confirm_us": "Confirm a member"}
    for ax, (col, title) in zip(axes, titles.items()):
        for kind, label in LABELS.items():
            p = s[s.structure == kind]
            ax.errorbar(p.n, p[f"{col}_mean"], yerr=p[f"{col}_std"], marker="o", ms=4, capsize=2,
                        color=COLORS[kind], ls="--" if kind == "set" else "-", label=label)
        ax.set(xscale="log", yscale="log", xlabel="number of keys n", ylabel="µs per key", title=title)
    axes[0].legend(fontsize=7.5)
    x = s[s.structure == "xor"]
    axes[3].errorbar(x.n, x.build_seconds_mean, yerr=x.build_seconds_std, marker="D", color=COLORS["xor"], capsize=2)
    for _, r in x.iterrows():
        axes[3].annotate(f"{r.build_seconds_mean:.2f} s", (r.n, r.build_seconds_mean), xytext=(6, -12),
                         textcoords="offset points", ha="left", fontsize=8)
    axes[3].set(xscale="log", yscale="log", xlabel="number of keys n", ylabel="seconds",
                title="Xor filter construction time")
    fig.suptitle("Wall-clock time, pure-Python structures (mean ± sd over 5 seeds; set is CPython's C code)", y=1.02)
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
