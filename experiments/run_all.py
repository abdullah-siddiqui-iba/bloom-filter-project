"""Run every experiment, copy the figures to report/figures/, and write results/summary.md.

Usage (from the project root):  .venv/bin/python experiments/run_all.py
"""

from __future__ import annotations

import shutil
import time

import common
import exp1_fpr_vs_bits
import exp2_fpr_vs_k
import exp3_small_filters
import exp4_space
import exp5_memory_vs_set
import exp6_bloom_methods
import exp7_counting
import exp8_timing
import make_summary

EXPERIMENTS = [exp1_fpr_vs_bits, exp2_fpr_vs_k, exp3_small_filters, exp4_space,
               exp5_memory_vs_set, exp6_bloom_methods, exp7_counting, exp8_timing]


def main() -> None:
    """Run all experiments in order and report the time each took."""
    total_start = time.perf_counter()
    timings = {}
    for module in EXPERIMENTS:
        start = time.perf_counter()
        print(f"running {module.NAME} ...", flush=True)
        module.main()
        timings[module.NAME] = time.perf_counter() - start
        print(f"  done in {timings[module.NAME]:.1f} s", flush=True)
    report_figures = common.ROOT / "report" / "figures"
    report_figures.mkdir(parents=True, exist_ok=True)
    for png in sorted(common.FIGURES.glob("exp*.png")):
        shutil.copy2(png, report_figures / png.name)
    total = time.perf_counter() - total_start
    make_summary.main(timings, total)
    print(f"all experiments finished in {total:.1f} s ({total / 60:.1f} min)")


if __name__ == "__main__":
    main()
