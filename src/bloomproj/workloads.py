"""Seeded key generators for tests and experiments.

``int_keys`` gives random integers; ``url_keys`` and ``email_keys`` give realistic
strings for the blocked-URL / spam-address use case. Members and non-members are
always disjoint.
"""

from __future__ import annotations

import numpy as np

_WORDS = (
    "news shop blog mail cloud data maps photo video music game sport travel food health "
    "bank market store tech code learn school city home auto fashion money crypto deal "
    "free promo win offer secure login account update verify support service"
).split()
_TLDS = ["com", "net", "org", "io", "info", "biz", "co", "pk", "uk", "de"]
_FIRST = (
    "ali sara omar fatima ahmed ayesha bilal zainab hassan maryam john emma liam olivia noah "
    "ava lucas mia ethan sofia adam hana yusuf amna"
).split()
_LAST = "khan siddiqui ahmed malik shah smith jones brown garcia miller wilson lee patel".split()
_MAIL = ["gmail", "yahoo", "outlook", "hotmail", "proton", "mail", "inbox", "fastmail"]


def int_keys(n_members: int, n_queries: int, seed: int) -> tuple[list[int], list[int]]:
    """Return (members, non-members): distinct random integers from disjoint ranges.

    Members are drawn from [0, 2^62) and non-members from [2^62, 2^63).
    """
    rng = np.random.default_rng(seed)
    members = np.unique(rng.integers(0, 2**62, size=n_members + 64, dtype=np.int64))
    rng.shuffle(members)
    queries = rng.integers(2**62, 2**63 - 1, size=n_queries, dtype=np.int64)
    return members[:n_members].tolist(), queries.tolist()


def _token(rng: np.random.Generator, count: int, length: int) -> list[str]:
    """Return ``count`` random lowercase alphanumeric strings of the given length."""
    alphabet = np.array(list("abcdefghijklmnopqrstuvwxyz0123456789"))
    letters = alphabet[rng.integers(0, len(alphabet), size=(count, length))]
    return ["".join(row) for row in letters]


def _make_urls(rng: np.random.Generator, count: int) -> list[str]:
    """Generate ``count`` URL-like strings (not guaranteed unique)."""
    w1 = rng.choice(_WORDS, count)
    w2 = rng.choice(_WORDS, count)
    tld = rng.choice(_TLDS, count)
    num = rng.integers(0, 1000, count)
    path = rng.choice(_WORDS, count)
    slug = _token(rng, count, 8)
    return [
        f"https://www.{a}{b}{c}.{d}/{e}/{f}.html"
        for a, b, c, d, e, f in zip(w1, w2, num, tld, path, slug)
    ]


def _make_emails(rng: np.random.Generator, count: int) -> list[str]:
    """Generate ``count`` email-address-like strings (not guaranteed unique)."""
    first = rng.choice(_FIRST, count)
    last = rng.choice(_LAST, count)
    sep = rng.choice([".", "_", ""], count)
    num = rng.integers(0, 100000, count)
    host = rng.choice(_MAIL, count)
    tld = rng.choice(_TLDS, count)
    return [f"{a}{s}{b}{c}@{h}.{t}" for a, s, b, c, h, t in zip(first, sep, last, num, host, tld)]


def string_keys(kind: str, n_members: int, n_queries: int, seed: int) -> tuple[list[str], list[str]]:
    """Return distinct (members, non-members) of the given kind: "url" or "email"."""
    make = {"url": _make_urls, "email": _make_emails}[kind]
    rng = np.random.default_rng(seed)
    members: dict[str, None] = {}
    while len(members) < n_members:
        for key in make(rng, n_members - len(members) + 1000):
            members[key] = None
    member_list = list(members)[:n_members]
    member_set = set(member_list)
    queries: list[str] = []
    while len(queries) < n_queries:
        queries.extend(k for k in make(rng, n_queries - len(queries) + 1000) if k not in member_set)
    return member_list, queries[:n_queries]
