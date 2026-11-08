"""Closed-form results used for parameter choice, tests and theory curves.

Each function cites the paper and section it comes from.
"""

from __future__ import annotations

import math
from fractions import Fraction

LN2 = math.log(2)


def optimal_m(n: int, fp_rate: float) -> int:
    """Bits needed for n elements at false positive rate eps: m = -n ln(eps) / (ln 2)^2.

    Rounded up to a whole number of bits. See [4, Sec. 2.1] and the proposal, Sec. 3.4.
    """
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0.0 < fp_rate < 1.0:
        raise ValueError("fp_rate must be in (0, 1)")
    return math.ceil(-n * math.log(fp_rate) / LN2**2)


def optimal_k(m: int, n: int) -> int:
    """Number of hash functions minimising the false positive rate: k = (m/n) ln 2.

    Rounded to the nearest integer, and at least 1 [4, Sec. 2.1].
    """
    if n <= 0 or m <= 0:
        raise ValueError("m and n must be positive")
    return max(1, round(m / n * LN2))


def standard_fp_rate(n: int, m: int, k: int) -> float:
    """The standard approximation eps = (1 - e^(-kn/m))^k [4, Sec. 2.1]."""
    return (1.0 - math.exp(-k * n / m)) ** k


def finite_fp_rate(n: int, m: int, k: int) -> float:
    """Bloom-style formula before the exponential approximation: (1 - (1 - 1/m)^(kn))^k.

    This is the quantity p^k that Bose et al. show is a strict lower bound on the
    true rate for k >= 2 [6, Sec. 1 and Theorem 3].
    """
    return (1.0 - (1.0 - 1.0 / m) ** (k * n)) ** k


def stirling2_row(total: int, max_parts: int) -> list[int]:
    """Return [S(total, 0), ..., S(total, max_parts)], Stirling numbers of the second kind.

    Computed with the recurrence S(t, i) = i*S(t-1, i) + S(t-1, i-1), using exact integers.
    """
    row = [1] + [0] * max_parts  # S(0, 0) = 1
    for t in range(1, total + 1):
        new = [0] * (max_parts + 1)
        for i in range(1, min(t, max_parts) + 1):
            new[i] = i * row[i] + row[i - 1]
        row = new
    return row


def bose_exact_fp_rate(n: int, m: int, k: int) -> Fraction:
    """Exact false positive rate of Bose et al. [6, Sec. 2, Theorem 1].

        p_{k,n,m} = 1 / m^(k(n+1)) * sum_{i=1..m} i^k * i! * C(m, i) * S(kn, i)

    The model: each of the kn hash values of the stored elements and each of the k
    hash values of the query is independent and uniform on {1..m} (positions may repeat).
    Returned as an exact Fraction.
    """
    s = stirling2_row(k * n, m)
    total = sum(i**k * math.factorial(i) * math.comb(m, i) * s[i] for i in range(1, m + 1))
    return Fraction(total, m ** (k * (n + 1)))


def lower_bound_bits_per_element(fp_rate: float) -> float:
    """Information-theoretic lower bound log2(1/eps) bits per element.

    Source used here: Broder and Mitzenmacher [4, Sec. 2.2] (the original, Carter et
    al. [2], could not be downloaded; see papers/MISSING.txt).
    """
    return math.log2(1.0 / fp_rate)


def bloom_bits_per_element(fp_rate: float) -> float:
    """Bits per element of an optimally configured Bloom filter: log2(e) * log2(1/eps).

    Uses real-valued (not rounded) k; log2(e) ~ 1.44 [4, Sec. 2.2].
    """
    return math.log2(math.e) * math.log2(1.0 / fp_rate)


def xor_bits_per_element(fingerprint_bits: int, n: int | None = None) -> float:
    """Bits per element of a xor filter with f-bit fingerprints [8, Sec. 3, Table 1].

    With capacity c = floor(1.23 n) + 32 this is f * c / n; without n it is the
    asymptotic value 1.23 * f.
    """
    if n is None:
        return 1.23 * fingerprint_bits
    return fingerprint_bits * (math.floor(1.23 * n) + 32) / n


def method1_space(t: float, p: float) -> float:
    """Bloom's normalised space S' of Method 1 as a function of time T' [1, eq. (23)]."""
    return (t + 2) / (t - 1) * (1 + (1 + math.log2((t + 2) / 3)) / (-math.log2(p)))


def method1_space_limit(t: float) -> float:
    """Bloom's lower limit of S' as P -> 0: (T' + 2) / (T' - 1) [1, eq. (25)]."""
    return (t + 2) / (t - 1)


def method2_space(t: float) -> float:
    """Bloom's normalised space S'' of Method 2 as a function of time T'' [1, eq. (24)].

    S'' = log2(e) / (log2(1/T'') * log2(1 - 1/T'')), minimised at T'' = 2 where
    S'' = log2(e) ~ 1.44 [1, p. 426].
    """
    return math.log2(math.e) / (math.log2(1 / t) * math.log2(1 - 1 / t))


def counter_overflow_bound(m: int, threshold: int = 16) -> float:
    """Union bound on P(max counter >= j) at k <= (ln 2) m/n: m * (e ln2 / j)^j [4, Sec. 2.5].

    With j = 16 this is about 1.37e-15 * m.
    """
    return m * (math.e * LN2 / threshold) ** threshold
