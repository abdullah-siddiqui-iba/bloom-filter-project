"""Counting Bloom filter with 4-bit counters [3, Sec. 4.3; 4, Sec. 2.5].

Each of the m bits is replaced by a 4-bit counter, two counters per byte. Adding a key
increments its k counters and removing it decrements them, so deletions are possible.

Overflow rule (as specified for this project): a counter that reaches 15 saturates.
It stays at 15 and is never decremented again. This can only make the filter answer
"present" more often, so it can never cause a false negative. Note that the survey
[4, Sec. 2.5] describes a different variant (leave the counter at its maximum but keep
decrementing it), which can cause false negatives; see report/notes.md.
"""

from __future__ import annotations

from bloomproj.hashing import Key, double_hash_positions, hash_pair

COUNTER_MAX = 15


class CountingBloomFilter:
    """A counting Bloom filter with m saturating 4-bit counters and k positions per key.

    Positions use the same double hashing as ``BloomFilter`` [5, Sec. 5.2], so a
    counting filter and a plain filter with the same (m, k, seed) have the same 1 bits
    when no counter has saturated.
    """

    def __init__(self, m: int, k: int, seed: int = 0) -> None:
        """Create a filter with all counters at 0.

        Raises:
            ValueError: if m or k is not positive.
        """
        if m <= 0 or k <= 0:
            raise ValueError("m and k must be positive")
        self.m: int = m
        self.k: int = k
        self.seed: int = seed
        self.counters = bytearray((m + 1) // 2)
        self.saturated_counters: int = 0
        self.n_items: int = 0

    def positions(self, key: Key) -> list[int]:
        """Return the k counter positions of a key."""
        h1, h2 = hash_pair(key, self.seed)
        return double_hash_positions(h1, h2, self.m, self.k)

    def get_counter(self, pos: int) -> int:
        """Return counter ``pos`` (even positions use the low 4 bits of a byte)."""
        byte = self.counters[pos >> 1]
        return (byte >> 4) if pos & 1 else (byte & 0x0F)

    def _set_counter(self, pos: int, value: int) -> None:
        """Store a value 0..15 in counter ``pos``."""
        i = pos >> 1
        if pos & 1:
            self.counters[i] = (self.counters[i] & 0x0F) | (value << 4)
        else:
            self.counters[i] = (self.counters[i] & 0xF0) | value

    def add(self, key: Key) -> None:
        """Insert a key: increment its k counters, saturating at 15."""
        for pos in self.positions(key):
            value = self.get_counter(pos)
            if value < COUNTER_MAX:
                self._set_counter(pos, value + 1)
                if value + 1 == COUNTER_MAX:
                    self.saturated_counters += 1
        self.n_items += 1

    def remove(self, key: Key) -> None:
        """Delete a key that was previously added: decrement its k counters.

        Saturated counters (value 15) are left unchanged. Only remove keys that were
        added; removing a false positive could clear counters other keys rely on.

        Raises:
            KeyError: if the key is definitely not in the filter.
        """
        if key not in self:
            raise KeyError(key)
        for pos in self.positions(key):
            value = self.get_counter(pos)
            if 0 < value < COUNTER_MAX:
                self._set_counter(pos, value - 1)
        self.n_items -= 1

    def __contains__(self, key: Key) -> bool:
        """Return True if all k counters of the key are non-zero."""
        return all(self.get_counter(pos) > 0 for pos in self.positions(key))

    @property
    def memory_bits(self) -> int:
        """Bits of storage: 4 per counter, rounded up to whole bytes."""
        return len(self.counters) * 8

    @property
    def fill_ratio(self) -> float:
        """Fraction of counters that are non-zero."""
        return sum(1 for pos in range(self.m) if self.get_counter(pos) > 0) / self.m

    def __repr__(self) -> str:
        """Short description with m, k, item count and saturated counters."""
        return (
            f"CountingBloomFilter(m={self.m}, k={self.k}, n_items={self.n_items}, "
            f"saturated_counters={self.saturated_counters})"
        )
