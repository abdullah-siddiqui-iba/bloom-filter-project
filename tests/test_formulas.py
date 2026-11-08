"""Tests for the closed-form results, including an exhaustive check of Bose et al. [6]."""

import itertools
import math
from fractions import Fraction

import pytest

from bloomproj.formulas import (
    bose_exact_fp_rate,
    counter_overflow_bound,
    finite_fp_rate,
    method2_space,
    stirling2_row,
)


def brute_force_fp_rate(n: int, m: int, k: int) -> Fraction:
    """Enumerate every assignment of the k(n+1) independent uniform hash values."""
    hits = 0
    for values in itertools.product(range(m), repeat=k * (n + 1)):
        stored, query = set(values[: k * n]), values[k * n :]
        hits += all(v in stored for v in query)
    return Fraction(hits, m ** (k * (n + 1)))


@pytest.mark.parametrize("n,m,k", [(1, 2, 2), (1, 3, 2), (2, 3, 2), (1, 4, 3), (2, 4, 2), (3, 3, 1)])
def test_bose_formula_matches_enumeration(n: int, m: int, k: int) -> None:
    assert bose_exact_fp_rate(n, m, k) == brute_force_fp_rate(n, m, k)


def test_bose_counterexample_and_lower_bound() -> None:
    assert bose_exact_fp_rate(1, 2, 2) == Fraction(5, 8)  # [6, Sec. 1]
    assert finite_fp_rate(1, 2, 2) == pytest.approx(9 / 16)
    for n, m, k in [(5, 40, 3), (10, 64, 4), (20, 128, 5)]:
        assert float(bose_exact_fp_rate(n, m, k)) > finite_fp_rate(n, m, k)  # [6, Theorem 3]


def test_stirling_numbers() -> None:
    assert stirling2_row(4, 4) == [0, 1, 7, 6, 1]


def test_bloom_space_minimum_and_overflow_bound() -> None:
    assert method2_space(2.0) == pytest.approx(math.log2(math.e))
    assert method2_space(2.0) < min(method2_space(1.5), method2_space(3.0))
    assert counter_overflow_bound(1) == pytest.approx(1.37e-15, rel=0.01)
