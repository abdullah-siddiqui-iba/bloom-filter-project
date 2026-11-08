"""Shared settings and helpers for the experiment scripts.

Every experiment writes results/<name>.csv and results/figures/<name>.png.
Seeds are fixed (SEEDS) so every run gives the same numbers, apart from wall-clock times.
"""

from __future__ import annotations

import functools
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from bloomproj import fast  # noqa: E402
from bloomproj.workloads import int_keys  # noqa: E402

SEEDS: list[int] = [0, 1, 2, 3, 4]
N_MAX: int = 1_000_000
N_QUERIES: int = 1_000_000
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"

COLORS = {
    "measured": "#1f5aa6",
    "theory": "#c0392b",
    "alt": "#2e8b57",
    "grey": "#7f7f7f",
    "bloom": "#1f5aa6",
    "counting": "#e67e22",
    "xor": "#2e8b57",
    "method1": "#8e44ad",
    "set": "#7f7f7f",
}


def setup_style() -> None:
    """Apply one consistent, readable plot style to every figure."""
    plt.rcParams.update(
        {
            "figure.dpi": 110,
            "savefig.dpi": 200,
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.labelsize": 10,
            "legend.fontsize": 8.5,
            "axes.grid": True,
            "grid.alpha": 0.3,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def save(fig: plt.Figure, df: pd.DataFrame, name: str) -> None:
    """Write the figure as PNG and the data as CSV under results/."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    df.to_csv(RESULTS / f"{name}.csv", index=False)
    fig.savefig(FIGURES / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


def mean_std(df: pd.DataFrame, by: list[str], cols: list[str]) -> pd.DataFrame:
    """Group by ``by`` (over seeds) and return mean and std columns for ``cols``."""
    grouped = df.groupby(by, sort=True)[cols].agg(["mean", "std"])
    grouped.columns = [f"{c}_{stat}" for c, stat in grouped.columns]
    return grouped.reset_index()


@functools.lru_cache(maxsize=8)
def int_hashes(seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return (member h1, member h2, query h1, query h2) for N_MAX members and N_QUERIES queries.

    Members and queries are disjoint random integers; hashing uses the same seed.
    Cached so that experiments run in one process share the work.
    """
    members, queries = int_keys(N_MAX, N_QUERIES, seed)
    mh1, mh2 = fast.hash_pairs(members, seed)
    qh1, qh2 = fast.hash_pairs(queries, seed)
    return mh1, mh2, qh1, qh2


def per_op_seconds(fn: Callable[[], object], count: int) -> float:
    """Run ``fn`` once and return its wall-clock time divided by ``count`` (time.perf_counter)."""
    start = time.perf_counter()
    fn()
    return (time.perf_counter() - start) / count
