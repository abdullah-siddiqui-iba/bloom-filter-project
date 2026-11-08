"""Tests for BloomFilter, the parameter formulas, and the measured false positive rate."""

import math

import pytest

from bloomproj import BloomFilter
from bloomproj.formulas import optimal_k, optimal_m, standard_fp_rate
from bloomproj.hashing import double_hash_positions, hash_pair, key_to_bytes
from bloomproj.workloads import int_keys, string_keys


def test_optimal_parameters_match_formulas() -> None:
    n, eps = 1000, 0.01
    m = optimal_m(n, eps)
    assert m == math.ceil(-n * math.log(eps) / math.log(2) ** 2) == 9586
    assert optimal_k(m, n) == round(m / n * math.log(2)) == 7


def test_constructor_forms() -> None:
    by_target = BloomFilter(n_expected=1000, fp_rate=0.01)
    assert (by_target.m, by_target.k) == (9586, 7)
    by_size = BloomFilter(m=100, k=3)
    assert (by_size.m, by_size.k) == (100, 3)
    assert by_size.memory_bits == 104  # 100 bits rounded up to 13 bytes
    for bad in ({}, {"m": 10}, {"n_expected": 10}, {"m": 10, "k": 2, "fp_rate": 0.1}):
        with pytest.raises(ValueError):
            BloomFilter(**bad)


def test_keys_of_all_types_and_tags() -> None:
    bf = BloomFilter(m=4096, k=4)
    for key in ("apple", b"apple", 42, -7, ""):
        bf.add(key)
        assert key in bf
    assert len({key_to_bytes(x) for x in ("1", b"1", 1)}) == 3
    with pytest.raises(TypeError):
        bf.add(1.5)  # type: ignore[arg-type]


def test_positions_are_double_hashing() -> None:
    bf = BloomFilter(m=1009, k=5, seed=3)
    h1, h2 = hash_pair("x", 3)
    assert bf.positions("x") == [(h1 + i * h2) % 1009 for i in range(5)]
    assert double_hash_positions(h1, h2, 1009, 5) == bf.positions("x")


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_no_false_negatives(seed: int) -> None:
    members, _ = int_keys(20000, 0, seed)
    urls, _ = string_keys("url", 5000, 0, seed)
    bf = BloomFilter(n_expected=25000, fp_rate=0.02, seed=seed)
    for key in members + urls:
        bf.add(key)
    assert all(key in bf for key in members + urls)


def test_empty_filter_rejects_everything() -> None:
    bf = BloomFilter(m=64, k=3)
    assert not any(i in bf for i in range(1000))
    assert bf.fill_ratio == 0.0 and bf.estimated_fp_rate() == 0.0


@pytest.mark.parametrize("bits_per_key,k", [(8, 6), (10, 7), (12, 4)])
def test_measured_fp_rate_close_to_theory(bits_per_key: int, k: int) -> None:
    n, q = 20000, 200000
    members, queries = int_keys(n, q, seed=11)
    bf = BloomFilter(m=bits_per_key * n, k=k, seed=11)
    for key in members:
        bf.add(key)
    measured = sum(key in bf for key in queries) / q
    theory = standard_fp_rate(n, bf.m, k)
    # Binomial standard error on q queries; allow 4 sigma plus 5% model error.
    sigma = math.sqrt(theory * (1 - theory) / q)
    assert abs(measured - theory) < 4 * sigma + 0.05 * theory
    assert abs(bf.estimated_fp_rate() - theory) < 0.1 * theory
