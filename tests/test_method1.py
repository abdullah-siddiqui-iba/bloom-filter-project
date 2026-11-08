"""Tests for Bloom's Method 1 (HashCodeTable)."""

import pytest

from bloomproj import HashCodeTable
from bloomproj.method1 import next_prime
from bloomproj.workloads import int_keys


def test_prime_cells_and_memory() -> None:
    table = HashCodeTable(n_cells=100, code_bits=6)
    assert table.n_cells == next_prime(100) == 101
    assert table.memory_bits == 101 * 6


def test_no_false_negatives_and_overflow() -> None:
    members, _ = int_keys(3000, 0, seed=5)
    table = HashCodeTable(n_cells=4000, code_bits=8, seed=5)
    for key in members:
        table.add(key)
    assert all(key in table for key in members)
    small = HashCodeTable(n_cells=3, code_bits=16)
    with pytest.raises(OverflowError):
        for i in range(10):
            small.add(i)


def test_error_rate_matches_occupied_probe_count() -> None:
    """Measured error ~ 2^-(c-1) * (1 - phi)/phi; Bloom's eq. (13) uses 1/phi instead."""
    n, q, c = 10000, 200000, 8
    members, queries = int_keys(n, q, seed=7)
    table = HashCodeTable(n_cells=2 * n, code_bits=c, seed=7)
    for key in members:
        table.add(key)
    phi = table.empty_fraction
    measured = sum(key in table for key in queries) / q
    expected = 2 ** -(c - 1) * (1 - phi) / phi
    assert abs(measured - expected) < 0.2 * expected
    assert measured < 2 ** -(c - 1) / phi  # Bloom's eq. (13) is an over-estimate


def test_probe_cost_matches_bloom_time_formula() -> None:
    """Average bits tested to reject ~ 3/phi - 2 [1, eq. (11)] for long codes."""
    n = 10000
    members, queries = int_keys(n, 20000, seed=9)
    table = HashCodeTable(n_cells=2 * n, code_bits=24, seed=9)
    for key in members:
        table.add(key)
    costs = [table.probe_cost(key)[1] for key in queries]
    phi = table.empty_fraction
    assert abs(sum(costs) / len(costs) - (3 / phi - 2)) < 0.1
