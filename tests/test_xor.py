"""Tests for XorFilter."""

import math

from bloomproj import XorFilter
from bloomproj.xor import block_bounds, xor_capacity, xor_hash
from bloomproj.workloads import int_keys, string_keys


def test_capacity_and_blocks() -> None:
    assert xor_capacity(1000) == 1262
    assert block_bounds(12) == ((0, 4), (4, 8), (8, 12))
    c = xor_capacity(500)
    for key in range(200):
        s0, s1, s2, fp = xor_hash(key, 0, c)
        assert 0 <= s0 < c // 3 <= s1 < 2 * c // 3 <= s2 < c and 0 <= fp < 256


def test_no_false_negatives_mixed_keys() -> None:
    urls, _ = string_keys("url", 3000, 0, seed=4)
    keys = urls + list(range(3000)) + [b"raw", "dup", "dup"]
    xf = XorFilter(keys, seed=4)
    assert xf.n == len(keys) - 1
    assert all(key in xf for key in keys)
    assert xf.memory_bits == 8 * xor_capacity(xf.n)


def test_construction_succeeds_on_large_set() -> None:
    members, _ = int_keys(300000, 0, seed=8)
    xf = XorFilter(members, seed=8)
    assert xf.attempts <= 3
    assert all(key in xf for key in members[::97])


def test_small_sets_and_empty_set() -> None:
    for n in range(0, 40):
        xf = XorFilter(range(n), seed=n)
        assert all(i in xf for i in range(n))


def test_fp_rate_close_to_one_in_256() -> None:
    members, queries = int_keys(50000, 300000, seed=6)
    xf = XorFilter(members, seed=6)
    rate = sum(key in xf for key in queries) / len(queries)
    sigma = math.sqrt((1 / 256) * (255 / 256) / len(queries))
    assert abs(rate - 1 / 256) < 4 * sigma
