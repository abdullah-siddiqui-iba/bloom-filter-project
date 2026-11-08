"""Xor filter with 8-bit fingerprints, following Graf and Lemire [8, Sec. 3].

For a static set S, the filter stores an array B of c = floor(1.23|S|) + 32 bytes
[8, Table 1], split into three blocks. Each key x has one slot in each block,
h0(x), h1(x), h2(x), and an 8-bit fingerprint(x). Construction makes

    B[h0(x)] xor B[h1(x)] xor B[h2(x)] == fingerprint(x)   for every x in S,

and a query checks that equation [8, Algorithm 1]. A non-member passes with
probability 2^-8 = 1/256.

Construction: peel the 3-partite hypergraph (mapping step, [8, Algorithm 3]); if
peeling fails, retry with a new seed ([8, Algorithm 2]); then assign B in reverse
peeling order ([8, Algorithm 4]).
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterable

from bloomproj.hashing import Key, digest, key_to_bytes

FINGERPRINT_BITS = 8
MAX_ATTEMPTS = 100


def xor_capacity(n: int) -> int:
    """Array size c = floor(1.23 n) + 32 [8, Table 1]."""
    return math.floor(1.23 * n) + 32


def block_bounds(c: int) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
    """The three slot ranges [0, c/3), [c/3, 2c/3), [2c/3, c), using floors [8, Table 1]."""
    a, b = c // 3, (2 * c) // 3
    return (0, a), (a, b), (b, c)


def xor_hash(key: Key, seed: int, c: int) -> tuple[int, int, int, int]:
    """Return (h0, h1, h2, fingerprint) of a key for an array of size c.

    One 16-byte blake2b digest gives three 32-bit words, mapped into the three blocks
    with the multiply-shift reduction (x * len) >> 32 that [8, Sec. 4] uses, and one
    byte for the fingerprint.
    """
    d = digest(key, seed, 16)
    slots = []
    for j, (lo, hi) in enumerate(block_bounds(c)):
        word = int.from_bytes(d[4 * j : 4 * j + 4], "little")
        slots.append(lo + ((word * (hi - lo)) >> 32))
    return slots[0], slots[1], slots[2], d[12]


def map_step(hashes: list[tuple[int, int, int, int]], c: int) -> list[tuple[int, int]] | None:
    """Peel the hypergraph; return the stack of (key index, slot) pairs or None on failure.

    Follows [8, Algorithm 3]. Each slot keeps a key count and the xor of the indices of
    its keys, the fixed-size set representation suggested in [8, Sec. 3.2]: when the
    count is 1, the xor is exactly the one remaining key.
    """
    count = [0] * c
    xor_of_keys = [0] * c
    for index, (s0, s1, s2, _) in enumerate(hashes):
        for slot in (s0, s1, s2):
            count[slot] += 1
            xor_of_keys[slot] ^= index
    queue = deque(slot for slot in range(c) if count[slot] == 1)  # FIFO, as in [8]
    stack: list[tuple[int, int]] = []
    while queue:
        slot = queue.popleft()
        if count[slot] != 1:
            continue
        index = xor_of_keys[slot]
        stack.append((index, slot))
        for other in hashes[index][:3]:
            count[other] -= 1
            xor_of_keys[other] ^= index
            if count[other] == 1:
                queue.append(other)
    return stack if len(stack) == len(hashes) else None


def assign_step(stack: list[tuple[int, int]], hashes: list[tuple[int, int, int, int]], c: int) -> bytearray:
    """Fill the fingerprint array in reverse peeling order [8, Algorithm 4]."""
    table = bytearray(c)
    for index, slot in reversed(stack):
        s0, s1, s2, fingerprint = hashes[index]
        table[slot] = 0
        table[slot] = fingerprint ^ table[s0] ^ table[s1] ^ table[s2]
    return table


class XorFilter:
    """A static xor filter over a set of keys, with 8-bit fingerprints [8].

    Attributes:
        seed: the seed that finally gave a successful peeling.
        attempts: how many seeds were tried (1 = first try succeeded).
    """

    def __init__(self, keys: Iterable[Key], seed: int = 0) -> None:
        """Build the filter; duplicate keys are ignored.

        Raises:
            RuntimeError: if peeling fails for MAX_ATTEMPTS seeds in a row.
        """
        unique: dict[bytes, Key] = {}
        for key in keys:
            unique.setdefault(key_to_bytes(key), key)
        items = list(unique.values())
        self.n: int = len(items)
        self.capacity: int = xor_capacity(self.n)
        for attempt in range(MAX_ATTEMPTS):
            trial_seed = seed + attempt
            hashes = [xor_hash(key, trial_seed, self.capacity) for key in items]
            stack = map_step(hashes, self.capacity)
            if stack is not None:
                self.seed: int = trial_seed
                self.attempts: int = attempt + 1
                self.table = assign_step(stack, hashes, self.capacity)
                return
        raise RuntimeError(f"peeling failed {MAX_ATTEMPTS} times")

    def __contains__(self, key: Key) -> bool:
        """Return True if B[h0] xor B[h1] xor B[h2] equals the key's fingerprint [8, Algorithm 1]."""
        s0, s1, s2, fingerprint = xor_hash(key, self.seed, self.capacity)
        return fingerprint == self.table[s0] ^ self.table[s1] ^ self.table[s2]

    @property
    def memory_bits(self) -> int:
        """Bits of storage: 8 per slot, c slots."""
        return len(self.table) * 8

    def __repr__(self) -> str:
        """Short description with n, capacity and attempts."""
        return f"XorFilter(n={self.n}, capacity={self.capacity}, attempts={self.attempts})"
