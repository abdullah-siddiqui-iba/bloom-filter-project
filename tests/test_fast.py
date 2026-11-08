"""The vectorised helpers must agree exactly with the reference classes."""

import numpy as np

from bloomproj import BloomFilter, CountingBloomFilter, HashCodeTable, XorFilter
from bloomproj import fast
from bloomproj.workloads import int_keys, string_keys


def test_bloom_bits_and_queries_agree() -> None:
    members, queries = int_keys(3000, 5000, seed=3)
    urls, _ = string_keys("email", 500, 0, seed=3)
    keys = members + urls
    bf = BloomFilter(m=20011, k=5, seed=3)
    for key in keys:
        bf.add(key)
    h1, h2 = fast.hash_pairs(keys, 3)
    bits = fast.bloom_bits(h1, h2, bf.m, bf.k)
    assert fast.pack_bits(bits) == bf.bits
    q1, q2 = fast.hash_pairs(queries, 3)
    assert fast.bloom_query(bits, q1, q2, bf.k).tolist() == [key in bf for key in queries]


def test_counting_counters_agree() -> None:
    members, _ = int_keys(4000, 0, seed=4)
    cbf = CountingBloomFilter(m=3000, k=6, seed=4)  # overloaded so some counters saturate
    for key in members:
        cbf.add(key)
    h1, h2 = fast.hash_pairs(members, 4)
    counts = fast.counting_counters(h1, h2, cbf.m, cbf.k)
    assert counts.tolist() == [cbf.get_counter(i) for i in range(cbf.m)]
    assert int((counts == 15).sum()) == cbf.saturated_counters > 0


def test_xor_query_agrees() -> None:
    members, queries = int_keys(5000, 5000, seed=5)
    xf = XorFilter(members, seed=5)
    s0, s1, s2, fp = fast.xor_hashes(queries + members, xf.seed, xf.capacity)
    table = np.frombuffer(bytes(xf.table), dtype=np.uint8)
    assert fast.xor_query(table, s0, s1, s2, fp).tolist() == [k in xf for k in queries + members]


def test_method1_query_agrees() -> None:
    members, queries = int_keys(2000, 5000, seed=6)
    table = HashCodeTable(n_cells=2600, code_bits=6, seed=6)
    for key in members:
        table.add(key)
    start, step, code = fast.method1_hashes(queries + members, 6, table.n_cells, 6)
    accepted, bits = fast.method1_query(np.array(table.cells), start, step, code, 6)
    expected = [table.probe_cost(k) for k in queries + members]
    assert accepted.tolist() == [a for a, _ in expected]
    assert bits.tolist() == [b for _, b in expected]


def test_counting_deletions_and_unpack_agree() -> None:
    members, _ = int_keys(6000, 0, seed=7)
    cbf = CountingBloomFilter(m=4001, k=5, seed=7)  # overloaded: some counters saturate
    for key in members:
        cbf.add(key)
    deleted = np.zeros(len(members), dtype=bool)
    deleted[::3] = True
    for key, gone in zip(members, deleted):
        if gone:
            cbf.remove(key)
    h1, h2 = fast.hash_pairs(members, 7)
    expected = fast.counting_after_deletes(h1, h2, deleted, cbf.m, cbf.k)
    assert fast.unpack_counters(cbf.counters, cbf.m).tolist() == expected.tolist()
    assert expected.tolist() == [cbf.get_counter(i) for i in range(cbf.m)]
