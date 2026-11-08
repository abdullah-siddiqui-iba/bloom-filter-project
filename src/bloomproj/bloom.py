"""Standard Bloom filter (Bloom's Method 2 [1]) with double hashing [5]."""

from __future__ import annotations

from bloomproj.formulas import optimal_k, optimal_m
from bloomproj.hashing import Key, double_hash_positions, hash_pair


class BloomFilter:
    """A Bloom filter: m bits in a bytearray, k positions per key.

    Build it in one of two ways:

        BloomFilter(m=8000, k=6)                     # explicit size
        BloomFilter(n_expected=1000, fp_rate=0.01)   # optimal m and k

    In the second form, m = -n ln(eps) / (ln 2)^2 and k = (m/n) ln 2 (rounded).
    Positions are g_i(x) = h1(x) + i*h2(x) mod m for i = 0..k-1 [5, Sec. 5.2], where
    h1 and h2 come from one blake2b digest (see ``bloomproj.hashing``).
    """

    def __init__(
        self,
        m: int | None = None,
        k: int | None = None,
        *,
        n_expected: int | None = None,
        fp_rate: float | None = None,
        seed: int = 0,
    ) -> None:
        """Create an empty filter from (m, k) or from (n_expected, fp_rate).

        Raises:
            ValueError: if neither or both forms are given, or values are out of range.
        """
        by_size = m is not None or k is not None
        by_target = n_expected is not None or fp_rate is not None
        if by_size == by_target:
            raise ValueError("give either m and k, or n_expected and fp_rate")
        if by_target:
            if n_expected is None or fp_rate is None:
                raise ValueError("give both n_expected and fp_rate")
            m = optimal_m(n_expected, fp_rate)
            k = optimal_k(m, n_expected)
        if m is None or k is None:
            raise ValueError("give both m and k")
        if m <= 0 or k <= 0:
            raise ValueError("m and k must be positive")
        self.m: int = m
        self.k: int = k
        self.seed: int = seed
        self.n_added: int = 0
        self.bits = bytearray((m + 7) // 8)

    def positions(self, key: Key) -> list[int]:
        """Return the k bit positions of a key."""
        h1, h2 = hash_pair(key, self.seed)
        return double_hash_positions(h1, h2, self.m, self.k)

    def add(self, key: Key) -> None:
        """Insert a key by setting its k bits to 1."""
        for pos in self.positions(key):
            self.bits[pos >> 3] |= 1 << (pos & 7)
        self.n_added += 1

    def __contains__(self, key: Key) -> bool:
        """Return False if the key is definitely absent, True if it is probably present.

        Stops at the first 0 bit, so rejecting a non-member usually reads few bits.
        """
        for pos in self.positions(key):
            if not self.bits[pos >> 3] & (1 << (pos & 7)):
                return False
        return True

    @property
    def memory_bits(self) -> int:
        """Bits of storage used by the bit array (m rounded up to whole bytes)."""
        return len(self.bits) * 8

    @property
    def fill_ratio(self) -> float:
        """Fraction of the m bits that are 1."""
        return int.from_bytes(self.bits, "little").bit_count() / self.m

    def estimated_fp_rate(self) -> float:
        """Estimate the false positive rate from the current fill: fill_ratio ** k.

        A non-member is a false positive when all k of its bits are 1; treating the k
        positions as independent gives (fraction of 1 bits)^k [4, Sec. 2.1].
        """
        return self.fill_ratio**self.k

    def __repr__(self) -> str:
        """Short description with m, k and the number of keys added."""
        return f"BloomFilter(m={self.m}, k={self.k}, n_added={self.n_added})"
