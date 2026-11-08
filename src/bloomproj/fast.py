"""Vectorised (numpy) versions of the filters, for large experiments only.

The classes in this package process one key at a time in pure Python, which is the
clear reference implementation. Measuring false positive rates over 10^6 keys and
10^6 queries, for many settings and 5 seeds, is too slow that way, so the experiments
use these helpers instead. They compute exactly the same hash values and positions as
the classes; tests/test_fast.py checks that they agree bit for bit.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence

import numpy as np

from bloomproj.counting import COUNTER_MAX
from bloomproj.hashing import Key, key_to_bytes, seed_salt
from bloomproj.xor import block_bounds


def digests(keys: Sequence[Key], seed: int, size: int) -> np.ndarray:
    """Return a (len(keys), size) uint8 array of blake2b digests, one row per key."""
    salt = seed_salt(seed)
    raw = b"".join(
        hashlib.blake2b(key_to_bytes(key), digest_size=size, salt=salt).digest() for key in keys
    )
    return np.frombuffer(raw, dtype=np.uint8).reshape(len(keys), size)


def hash_pairs(keys: Sequence[Key], seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Return arrays (h1, h2) of uint64 hash values, as ``hashing.hash_pair`` computes them."""
    words = digests(keys, seed, 16).copy().view("<u8")
    return words[:, 0].copy(), words[:, 1].copy()


def positions(h1: np.ndarray, h2: np.ndarray, m: int, i: int) -> np.ndarray:
    """Return the i-th double-hashing position (h1 + i*h2) mod m for every key [5, Sec. 5.2]."""
    a = h1 % np.uint64(m)
    b = h2 % np.uint64(m)
    return ((a + np.uint64(i) * b) % np.uint64(m)).astype(np.int64)


def bloom_bits(h1: np.ndarray, h2: np.ndarray, m: int, k: int) -> np.ndarray:
    """Return the bit array (bool, length m) after inserting all keys with these hashes."""
    bits = np.zeros(m, dtype=bool)
    for i in range(k):
        bits[positions(h1, h2, m, i)] = True
    return bits


def bloom_query(bits: np.ndarray, h1: np.ndarray, h2: np.ndarray, k: int) -> np.ndarray:
    """Return a bool array: True where all k bits of the query are 1."""
    hit = np.ones(len(h1), dtype=bool)
    for i in range(k):
        hit &= bits[positions(h1, h2, len(bits), i)]
    return hit


def bloom_bits_tested(bits: np.ndarray, h1: np.ndarray, h2: np.ndarray, k: int) -> np.ndarray:
    """Return, per query, how many bits are read before the first 0 (k if none) [1, eq. (20)]."""
    tested = np.zeros(len(h1), dtype=np.int64)
    alive = np.ones(len(h1), dtype=bool)
    for i in range(k):
        tested += alive
        alive &= bits[positions(h1, h2, len(bits), i)]
    return tested


def pack_bits(bits: np.ndarray) -> bytearray:
    """Pack a bool bit array into the bytearray layout used by ``BloomFilter``."""
    return bytearray(np.packbits(bits, bitorder="little").tobytes())


def counting_counters(h1: np.ndarray, h2: np.ndarray, m: int, k: int) -> np.ndarray:
    """Return the 4-bit counter values after inserting all keys (no deletions).

    With inserts only, a counter saturates exactly when it is incremented 15 or more
    times, so the result is min(count, 15), the same as ``CountingBloomFilter``.
    """
    counts = np.zeros(m, dtype=np.int64)
    for i in range(k):
        counts += np.bincount(positions(h1, h2, m, i), minlength=m)
    return np.minimum(counts, COUNTER_MAX)


def xor_hashes(keys: Sequence[Key], seed: int, c: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return arrays (h0, h1, h2, fingerprint) as ``xor.xor_hash`` computes them."""
    d = digests(keys, seed, 16)
    words = d[:, :12].copy().view("<u4").astype(np.uint64)
    slots = []
    for j, (lo, hi) in enumerate(block_bounds(c)):
        slots.append((np.uint64(lo) + ((words[:, j] * np.uint64(hi - lo)) >> np.uint64(32))).astype(np.int64))
    return slots[0], slots[1], slots[2], d[:, 12].copy()


def xor_query(table: np.ndarray, s0: np.ndarray, s1: np.ndarray, s2: np.ndarray, fp: np.ndarray) -> np.ndarray:
    """Return a bool array: True where B[h0] ^ B[h1] ^ B[h2] == fingerprint [8, Algorithm 1]."""
    return (table[s0] ^ table[s1] ^ table[s2]) == fp


def method1_words(keys: Sequence[Key], seed: int) -> np.ndarray:
    """Return the (len(keys), 3) uint64 words of the 24-byte digests used by ``HashCodeTable``."""
    return digests(keys, seed, 24).copy().view("<u8")


def method1_from_words(words: np.ndarray, n_cells: int, code_bits: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return arrays (start, step, code) for a table with ``n_cells`` cells of ``code_bits`` bits."""
    start = (words[:, 0] % np.uint64(n_cells)).astype(np.int64)
    step = (np.uint64(1) + words[:, 1] % np.uint64(n_cells - 1)).astype(np.int64)
    flag = 1 << (code_bits - 1)
    code = (np.uint64(flag) | (words[:, 2] & np.uint64(flag - 1))).astype(np.int64)
    return start, step, code


def method1_hashes(keys: Sequence[Key], seed: int, n_cells: int, code_bits: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return arrays (start, step, code) as ``HashCodeTable._hash`` computes them."""
    return method1_from_words(method1_words(keys, seed), n_cells, code_bits)


def method1_query(
    cells: np.ndarray, start: np.ndarray, step: np.ndarray, code: np.ndarray, code_bits: int
) -> tuple[np.ndarray, np.ndarray]:
    """Return (accepted, bits tested) per query, matching ``HashCodeTable.probe_cost``."""
    n_cells = len(cells)
    accepted = np.zeros(len(code), dtype=bool)
    bits = np.zeros(len(code), dtype=np.int64)
    active = np.arange(len(code))
    j = 0
    while active.size and j < n_cells:
        stored = cells[(start[active] + j * step[active]) % n_cells]
        empty = stored == 0
        match = stored == code[active]
        other = ~(empty | match)
        bits[active[empty]] += 1
        bits[active[match]] += code_bits
        accepted[active[match]] = True
        diff = stored[other] ^ code[active][other]
        highest = np.floor(np.log2(diff.astype(np.float64))).astype(np.int64)
        bits[active[other]] += code_bits - highest
        active = active[other]
        j += 1
    return accepted, bits


def counting_after_deletes(h1: np.ndarray, h2: np.ndarray, deleted: np.ndarray, m: int, k: int) -> np.ndarray:
    """Counter values after inserting all keys and then removing those where ``deleted`` is True.

    Matches ``CountingBloomFilter`` when every insertion happens before every deletion:
    a counter saturates (and then stays at 15) exactly when its insert count reaches 15.
    """
    inserted = np.zeros(m, dtype=np.int64)
    removed = np.zeros(m, dtype=np.int64)
    for i in range(k):
        pos = positions(h1, h2, m, i)
        inserted += np.bincount(pos, minlength=m)
        removed += np.bincount(pos[deleted], minlength=m)
    return np.where(inserted >= COUNTER_MAX, COUNTER_MAX, inserted - removed)


def unpack_counters(counters: bytearray, m: int) -> np.ndarray:
    """Unpack a ``CountingBloomFilter`` byte array into m counter values (low nibble first)."""
    raw = np.frombuffer(bytes(counters), dtype=np.uint8)
    values = np.empty(2 * len(raw), dtype=np.int64)
    values[0::2] = raw & 0x0F
    values[1::2] = raw >> 4
    return values[:m]
