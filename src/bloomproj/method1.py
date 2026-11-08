"""Bloom's Method 1: a hash table of short hash codes [1, "Two Hash-Coding Methods"].

The hash area is split into cells of c bits. Each stored message is reduced to a
c-bit code whose first bit is always 1, so an all-zero cell means "empty". Codes are
stored with open addressing, as in the conventional method Bloom reviews [1,
"A Conventional Hash-Coding Method"]: a message is rejected as soon as its probe
sequence reaches an empty cell, and accepted if a cell holds its code. Because codes
are not unique, a non-member whose code matches a stored code is falsely accepted.
"""

from __future__ import annotations

from bloomproj.hashing import Key, digest


def next_prime(n: int) -> int:
    """Return the smallest prime >= n (n >= 2)."""
    candidate = max(2, n)
    while True:
        if all(candidate % d for d in range(2, int(candidate**0.5) + 1)):
            return candidate
        candidate += 1


class HashCodeTable:
    """Bloom's Method 1 with ``n_cells`` cells of ``code_bits`` bits each.

    The number of cells is rounded up to a prime so that the double-hashing probe
    sequence (a + j*b) mod h, with 1 <= b < h, visits every cell. Bloom assumes a
    pseudorandom probe sequence [1]; double hashing is the usual stand-in.

    Codes are stored in a Python list (0 = empty cell). ``memory_bits`` reports the
    space the method needs, h * c bits, as in Bloom's analysis, not Python's overhead.
    """

    def __init__(self, n_cells: int, code_bits: int, seed: int = 0) -> None:
        """Create an empty table.

        Raises:
            ValueError: if code_bits < 2 or n_cells < 2.
        """
        if code_bits < 2:
            raise ValueError("code_bits must be at least 2 (one flag bit plus code)")
        if n_cells < 2:
            raise ValueError("n_cells must be at least 2")
        self.n_cells: int = next_prime(n_cells)
        self.code_bits: int = code_bits
        self.seed: int = seed
        self.n_stored: int = 0
        self.cells: list[int] = [0] * self.n_cells

    def _hash(self, key: Key) -> tuple[int, int, int]:
        """Return (start cell, probe step, c-bit code) for a key from one digest."""
        d = digest(key, self.seed, 24)
        h1 = int.from_bytes(d[:8], "little")
        h2 = int.from_bytes(d[8:16], "little")
        h3 = int.from_bytes(d[16:], "little")
        start = h1 % self.n_cells
        step = 1 + h2 % (self.n_cells - 1)
        flag = 1 << (self.code_bits - 1)
        code = flag | (h3 & (flag - 1))
        return start, step, code

    def add(self, key: Key) -> None:
        """Store the key's code in the first empty cell of its probe sequence.

        If a cell on the way already holds the same code, nothing is stored: the key
        would already be accepted, so no false negative can arise.

        Raises:
            OverflowError: if the table is full.
        """
        start, step, code = self._hash(key)
        for j in range(self.n_cells):
            cell = (start + j * step) % self.n_cells
            stored = self.cells[cell]
            if stored == 0:
                self.cells[cell] = code
                self.n_stored += 1
                return
            if stored == code:
                return
        raise OverflowError("hash area is full")

    def __contains__(self, key: Key) -> bool:
        """Return True if the key is accepted (member or allowable error)."""
        return self.probe_cost(key)[0]

    def probe_cost(self, key: Key) -> tuple[bool, int]:
        """Return (accepted, bits tested), counting time in Bloom's unit [1, "Time"].

        Bloom charges one unit per bit compared. An empty cell is detected after 1 bit
        (its flag). A cell holding another code is abandoned at the first differing bit;
        the flag bit always matches, so this costs (position of first mismatch) bits.
        A matching cell costs c bits and ends in acceptance.
        """
        start, step, code = self._hash(key)
        bits = 0
        for j in range(self.n_cells):
            stored = self.cells[(start + j * step) % self.n_cells]
            if stored == 0:
                return False, bits + 1
            if stored == code:
                return True, bits + self.code_bits
            # Bits compared, from the top: all bits above the highest differing bit, plus it.
            bits += self.code_bits - ((stored ^ code).bit_length() - 1)
        return False, bits

    @property
    def memory_bits(self) -> int:
        """Size of the hash area in bits: n_cells * code_bits [1, eq. (9)-(10)]."""
        return self.n_cells * self.code_bits

    @property
    def empty_fraction(self) -> float:
        """Fraction of empty cells, Bloom's phi' [1, eq. (9)]."""
        return 1.0 - self.n_stored / self.n_cells

    def __repr__(self) -> str:
        """Short description with the table shape and fill."""
        return f"HashCodeTable(n_cells={self.n_cells}, code_bits={self.code_bits}, n_stored={self.n_stored})"
