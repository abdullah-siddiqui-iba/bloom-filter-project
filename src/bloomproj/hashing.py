"""Key encoding and hashing shared by every structure in the package.

All hash values come from one ``hashlib.blake2b`` digest per key. The filter
seed is passed as the blake2b *salt*, so different seeds give independent-looking
hash functions (needed for repeated trials and for xor-filter retries [8, Sec. 3.2]).
"""

from __future__ import annotations

import hashlib

Key = str | bytes | int


def key_to_bytes(key: Key) -> bytes:
    """Encode a key as bytes, with a one-byte type tag.

    The tag keeps the str ``"1"``, the bytes ``b"1"`` and the int ``1`` distinct.

    Raises:
        TypeError: if the key is not a str, bytes or int.
    """
    if isinstance(key, bytes):
        return b"b" + key
    if isinstance(key, str):
        return b"s" + key.encode("utf-8")
    if isinstance(key, int):
        return b"i" + str(key).encode("ascii")
    raise TypeError(f"keys must be str, bytes or int, not {type(key).__name__}")


def seed_salt(seed: int) -> bytes:
    """Turn a non-negative integer seed into a 16-byte blake2b salt."""
    if seed < 0:
        raise ValueError("seed must be non-negative")
    return seed.to_bytes(16, "little")


def digest(key: Key, seed: int, size: int) -> bytes:
    """Return the ``size``-byte blake2b digest of ``key`` under ``seed``."""
    return hashlib.blake2b(key_to_bytes(key), digest_size=size, salt=seed_salt(seed)).digest()


def hash_pair(key: Key, seed: int = 0) -> tuple[int, int]:
    """Return the two 64-bit hash values (h1, h2) of a key.

    Both values are taken from a single 16-byte blake2b digest: bytes 0-7 give h1
    and bytes 8-15 give h2 (little-endian).
    """
    d = digest(key, seed, 16)
    return int.from_bytes(d[:8], "little"), int.from_bytes(d[8:], "little")


def double_hash_positions(h1: int, h2: int, m: int, k: int) -> list[int]:
    """Return the k array positions g_i = (h1 + i*h2) mod m for i = 0..k-1.

    This is the double hashing scheme analysed by Kirsch and Mitzenmacher
    [5, Sec. 5.2, Theorem 5.2], with h1 and h2 reduced to [0, m). As in [5],
    positions may repeat (for example when h2 mod m = 0).
    """
    a = h1 % m
    b = h2 % m
    return [(a + i * b) % m for i in range(k)]
