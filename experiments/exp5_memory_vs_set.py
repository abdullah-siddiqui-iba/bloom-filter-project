"""Experiment 5: Bloom filter vs Python's built-in set on realistic keys.

Keys are generated URL-like strings (blocked-URL lists) and email-address-like
strings (spam senders), n = 10^4, 10^5, 10^6. The Bloom filter targets eps = 1%.

Measured with tracemalloc (not sys.getsizeof):
  * the Bloom filter object vs the theoretical m/8 bytes;
  * the set's hash table alone (the key strings already exist), and the set plus
    its own copies of the key strings (what storing the set really costs).
Also: false positive rate (Bloom measured on 10^6 non-members vs theory, set = 0),
and insert / lookup time per key for both (BloomFilter class, pure Python).
"""

from __future__ import annotations

import time
import tracemalloc

import pandas as pd
import matplotlib.pyplot as plt

from common import COLORS, N_QUERIES, SEEDS, mean_std, save, setup_style
from bloomproj import BloomFilter
from bloomproj.formulas import standard_fp_rate
from bloomproj.workloads import string_keys

NAME = "exp5_memory_vs_set"
SIZES = [10_000, 100_000, 1_000_000]
KINDS = ["url", "email"]
FP_TARGET = 0.01
TIMING_SAMPLE = 100_000


def traced_bytes(build) -> tuple[object, int]:
    """Return (object built by ``build()``, bytes it allocated and still holds)."""
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    obj = build()
    after = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return obj, after - before


def run() -> pd.DataFrame:
    """Measure memory, FPR and timing for every key kind, n and seed."""
    rows = []
    for seed in SEEDS:
        for kind in KINDS:
            all_members, queries = string_keys(kind, max(SIZES), N_QUERIES, seed)
            for n in SIZES:
                members = all_members[:n]
                bf, bloom_bytes = traced_bytes(lambda: BloomFilter(n_expected=n, fp_rate=FP_TARGET, seed=seed))
                _, set_table_bytes = traced_bytes(lambda: set(members))
                # A set must keep its own strings: copy each key so the copies are counted.
                copies, list_and_copies = traced_bytes(lambda: [k.encode().decode() for k in members])
                _, list_only = traced_bytes(lambda: [None] * n)
                del copies
                key_bytes = list_and_copies - list_only

                start = time.perf_counter()
                for key in members:
                    bf.add(key)
                bloom_insert = (time.perf_counter() - start) / n
                s: set[str] = set()
                start = time.perf_counter()
                for key in members:
                    s.add(key)
                set_insert = (time.perf_counter() - start) / n

                start = time.perf_counter()
                false_pos = sum(1 for key in queries if key in bf)
                bloom_reject = (time.perf_counter() - start) / len(queries)
                sample = queries[:TIMING_SAMPLE]
                start = time.perf_counter()
                set_hits = sum(1 for key in sample if key in s)
                set_reject = (time.perf_counter() - start) / len(sample)
                member_sample = members[:TIMING_SAMPLE]
                start = time.perf_counter()
                found = sum(1 for key in member_sample if key in bf)
                bloom_confirm = (time.perf_counter() - start) / len(member_sample)
                start = time.perf_counter()
                sum(1 for key in member_sample if key in s)
                set_confirm = (time.perf_counter() - start) / len(member_sample)
                assert found == len(member_sample) and set_hits == 0

                rows.append({
                    "seed": seed, "key_kind": kind, "n": n, "m": bf.m, "k": bf.k,
                    "mean_key_length": sum(map(len, members)) / n,
                    "bloom_theory_bytes": bf.m / 8, "bloom_measured_bytes": bloom_bytes,
                    "set_table_bytes": set_table_bytes, "set_with_keys_bytes": set_table_bytes + key_bytes,
                    "bloom_fpr_measured": false_pos / len(queries),
                    "bloom_fpr_theory": standard_fp_rate(n, bf.m, bf.k), "set_fpr": set_hits / len(sample),
                    "queries": len(queries),
                    "bloom_insert_us": bloom_insert * 1e6, "set_insert_us": set_insert * 1e6,
                    "bloom_reject_us": bloom_reject * 1e6, "set_reject_us": set_reject * 1e6,
                    "bloom_confirm_us": bloom_confirm * 1e6, "set_confirm_us": set_confirm * 1e6,
                })
                del bf, s
    df = pd.DataFrame(rows)
    df["set_with_keys_over_bloom"] = df.set_with_keys_bytes / df.bloom_measured_bytes
    df["set_table_over_bloom"] = df.set_table_bytes / df.bloom_measured_bytes
    return df


def plot(df: pd.DataFrame) -> plt.Figure:
    """Four panels: memory, memory ratio, FPR, and time per operation."""
    cols = ["bloom_theory_bytes", "bloom_measured_bytes", "set_table_bytes", "set_with_keys_bytes",
            "set_with_keys_over_bloom", "set_table_over_bloom", "bloom_fpr_measured", "bloom_fpr_theory",
            "bloom_insert_us", "set_insert_us", "bloom_reject_us", "set_reject_us", "bloom_confirm_us", "set_confirm_us"]
    s = mean_std(df, ["key_kind", "n"], cols)
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    (ax1, ax2), (ax3, ax4) = axes
    marks = {"url": "o", "email": "s"}
    for kind in KINDS:
        p = s[s.key_kind == kind]
        mk = marks[kind]
        ax1.errorbar(p.n, p.set_with_keys_bytes_mean / 2**20, yerr=p.set_with_keys_bytes_std / 2**20, marker=mk,
                     color=COLORS["set"], capsize=2, label=f"set + key strings ({kind})")
        ax1.errorbar(p.n, p.set_table_bytes_mean / 2**20, yerr=p.set_table_bytes_std / 2**20, marker=mk, ls="--",
                     color=COLORS["set"], alpha=0.6, capsize=2, label=f"set table only ({kind})")
        ax1.plot(p.n, p.bloom_measured_bytes_mean / 2**20, marker=mk, color=COLORS["bloom"], label=f"Bloom, measured ({kind})")
        ax2.errorbar(p.n, p.set_with_keys_over_bloom_mean, yerr=p.set_with_keys_over_bloom_std, marker=mk,
                     color=COLORS["set"], capsize=2, label=f"(set + keys) / Bloom, {kind}")
        ax2.errorbar(p.n, p.set_table_over_bloom_mean, yerr=p.set_table_over_bloom_std, marker=mk, ls="--",
                     color=COLORS["set"], alpha=0.6, capsize=2, label=f"set table / Bloom, {kind}")
        ax3.errorbar(p.n, p.bloom_fpr_measured_mean * 100, yerr=p.bloom_fpr_measured_std * 100, marker=mk,
                     color=COLORS["bloom"], capsize=3, ls="none", label=f"Bloom measured ({kind})")
    first = s[s.key_kind == "url"]
    ax1.plot(first.n, first.bloom_theory_bytes_mean / 2**20, color=COLORS["theory"], ls=":", lw=2, label="Bloom theory m/8 bytes")
    ax1.set(xscale="log", yscale="log", xlabel="number of keys n", ylabel="memory (MiB, tracemalloc)",
            title="Memory: Bloom filter (ε = 1%) vs Python set")
    ax1.legend(fontsize=7)
    ax2.set(xscale="log", xlabel="number of keys n", ylabel="memory ratio (set / Bloom)", title="How many times larger the set is")
    ax2.legend(fontsize=7)
    ax3.plot(first.n, first.bloom_fpr_theory_mean * 100, color=COLORS["theory"], marker="_", ms=14, ls="none",
             label=r"Bloom theory $(1-e^{-kn/m})^k$")
    ax3.plot(first.n, [0] * len(first), color=COLORS["set"], marker="x", ls="none", label="set (always 0)")
    ax3.set(xscale="log", xlabel="number of keys n", ylabel="false positive rate (%)",
            title=r"False positives on $10^6$ non-member keys", ylim=(-0.1, 1.3))
    ax3.legend(fontsize=7.5)
    labels, bloom_vals, set_vals = [], [], []
    for op in ("insert", "reject", "confirm"):
        labels.append(op)
        big = s[s.n == max(SIZES)]
        bloom_vals.append(big[f"bloom_{op}_us_mean"].mean())
        set_vals.append(big[f"set_{op}_us_mean"].mean())
    x = range(len(labels))
    ax4.bar([i - 0.2 for i in x], bloom_vals, width=0.4, color=COLORS["bloom"], label="BloomFilter (pure Python)")
    ax4.bar([i + 0.2 for i in x], set_vals, width=0.4, color=COLORS["set"], label="built-in set (C)")
    for i, (b, t) in enumerate(zip(bloom_vals, set_vals)):
        ax4.text(i - 0.2, b, f"{b:.2f}", ha="center", va="bottom", fontsize=8)
        ax4.text(i + 0.2, t, f"{t:.2f}", ha="center", va="bottom", fontsize=8)
    ax4.set_xticks(list(x), ["insert", "reject non-member", "confirm member"])
    ax4.set(ylabel="µs per operation", title=r"Time per operation, n = $10^6$ (mean of keys kinds, 5 seeds)")
    ax4.legend(fontsize=8)
    fig.tight_layout()
    return fig


def main() -> None:
    """Run the experiment and save CSV + figure."""
    setup_style()
    df = run()
    save(plot(df), df, NAME)


if __name__ == "__main__":
    main()
