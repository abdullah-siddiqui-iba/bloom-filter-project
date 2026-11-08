"""Tests for CountingBloomFilter."""

import pytest

from bloomproj import BloomFilter, CountingBloomFilter
from bloomproj.workloads import int_keys


def test_counter_packing() -> None:
    cbf = CountingBloomFilter(m=11, k=1)
    assert len(cbf.counters) == 6 and cbf.memory_bits == 48
    cbf._set_counter(4, 9)
    cbf._set_counter(5, 3)
    assert cbf.counters[2] == 0x39
    assert cbf.get_counter(4) == 9 and cbf.get_counter(5) == 3


def test_no_false_negatives_and_same_bits_as_plain_filter() -> None:
    members, _ = int_keys(5000, 0, seed=1)
    cbf = CountingBloomFilter(m=50000, k=7, seed=1)
    bf = BloomFilter(m=50000, k=7, seed=1)
    for key in members:
        cbf.add(key)
        bf.add(key)
    assert all(key in cbf for key in members)
    nonzero = [cbf.get_counter(i) > 0 for i in range(cbf.m)]
    plain = [bool(bf.bits[i >> 3] & (1 << (i & 7))) for i in range(bf.m)]
    assert nonzero == plain


def test_deletion_correctness() -> None:
    members, queries = int_keys(4000, 20000, seed=2)
    cbf = CountingBloomFilter(m=40000, k=6, seed=2)
    for key in members:
        cbf.add(key)
    deleted, kept = members[:2000], members[2000:]
    for key in deleted:
        cbf.remove(key)
    assert all(key in cbf for key in kept)  # no false negatives after deletions
    fresh = CountingBloomFilter(m=40000, k=6, seed=2)
    for key in kept:
        fresh.add(key)
    assert cbf.counters == fresh.counters  # same as never inserting the deleted keys
    for key in kept:
        cbf.remove(key)
    assert not any(cbf.counters)


def test_remove_missing_key_raises() -> None:
    cbf = CountingBloomFilter(m=1000, k=3)
    with pytest.raises(KeyError):
        cbf.remove("never added")


def test_saturation_is_sticky() -> None:
    cbf = CountingBloomFilter(m=1, k=1)  # every key hits counter 0
    for i in range(20):
        cbf.add(i)
    assert cbf.get_counter(0) == 15 and cbf.saturated_counters == 1
    for i in range(20):
        cbf.remove(i)
    assert cbf.get_counter(0) == 15  # never decremented once saturated
    assert 0 in cbf
