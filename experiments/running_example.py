"""Build the running example used in report/running_example.md and draw its figures.

m = 16 bits, k = 3, three stored keys and two query keys, all computed with the real
hash functions of this package (so every number in the example can be re-checked).
The search below picks the first seed where the example shows everything we need:
a shared bit, a correct rejection and a false positive. The xor part uses a toy array
of c = 9 slots (three blocks of 3) instead of floor(1.23 n) + 32, which would be 35
slots for 3 keys; the +32 only matters for tiny sets [8, Sec. 3.2, Fig. 1].

Output: report/figures/running_*.png and a text dump printed to stdout.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from bloomproj import BloomFilter, CountingBloomFilter  # noqa: E402
from bloomproj.xor import assign_step, block_bounds, map_step, xor_hash  # noqa: E402

M, K = 16, 3
STORED = ["apple", "banana", "cherry"]
QUERIES = ["grape", "lemon", "mango", "peach", "plum", "kiwi", "melon", "olive"]
XOR_C = 9
OUT = ROOT / "report" / "figures"
BLUE, ORANGE, RED, GREY, GREEN = "#1f5aa6", "#e67e22", "#c0392b", "#7f7f7f", "#2e8b57"


def uses_xor(stack: list[tuple[int, int]], hashes: list[tuple[int, int, int, int]]) -> bool:
    """True if some assignment step xors in a non-zero value (so the example shows the xor at work)."""
    table = bytearray(XOR_C)
    nontrivial = False
    for index, slot in reversed(stack):
        others = [table[q] for q in hashes[index][:3] if q != slot]
        nontrivial |= any(others)
        table[slot] = hashes[index][3] ^ table[hashes[index][0]] ^ table[hashes[index][1]] ^ table[hashes[index][2]]
    return nontrivial


def choose_seed() -> tuple[int, str, str]:
    """Return (seed, rejected query, false-positive query) for the first seed that works."""
    for seed in range(10_000):
        bf = BloomFilter(m=M, k=K, seed=seed)
        pos = [bf.positions(x) for x in STORED]
        if any(len(set(p)) < K for p in pos):
            continue
        flat = [q for p in pos for q in p]
        if len(set(flat)) not in (7, 8):  # want one or two shared bits
            continue
        for x in STORED:
            bf.add(x)
        rejected = [q for q in QUERIES if q not in bf and len(set(bf.positions(q))) == K]
        fps = [q for q in QUERIES if q in bf and len(set(bf.positions(q))) == K]
        if not rejected or not fps:
            continue
        hashes = [xor_hash(x, seed, XOR_C) for x in STORED]
        stack = map_step(hashes, XOR_C)
        if stack is None:
            continue
        table = assign_step(stack, hashes, XOR_C)
        if not uses_xor(stack, hashes):
            continue
        s0, s1, s2, f = xor_hash(fps[0], seed, XOR_C)
        if table[s0] ^ table[s1] ^ table[s2] != f:  # the xor filter should reject the Bloom false positive
            return seed, rejected[0], fps[0]
    raise RuntimeError("no suitable seed")


def draw_array(ax: plt.Axes, y: float, values: list[int], highlight: dict[int, str], label: str) -> None:
    """Draw one row of cells with their values; ``highlight`` maps index -> fill colour."""
    for i, v in enumerate(values):
        ax.add_patch(Rectangle((i, y), 1, 1, facecolor=highlight.get(i, "white"), edgecolor="black", lw=0.8))
        ax.text(i + 0.5, y + 0.5, str(v), ha="center", va="center", fontsize=10)
    ax.text(-0.4, y + 0.5, label, ha="right", va="center", fontsize=9)


def bits_of(bf: BloomFilter) -> list[int]:
    """Return the filter's bits as a list of 0/1."""
    return [1 if bf.bits[i >> 3] & (1 << (i & 7)) else 0 for i in range(bf.m)]


def figure_inserts(seed: int) -> list[str]:
    """Three insertions, one row each; new bits in blue, already-set bits outlined in orange."""
    bf = BloomFilter(m=M, k=K, seed=seed)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    lines = []
    for row, key in enumerate(STORED):
        pos = bf.positions(key)
        before = bits_of(bf)
        bf.add(key)
        after = bits_of(bf)
        y = (len(STORED) - 1 - row) * 1.6
        hl = {p: ("#cfe0f5" if before[p] == 0 else "#f8d9b5") for p in pos}
        draw_array(ax, y, after, hl, f"after add({key})\n$h(\\mathrm{{{key}}})$ = {{{', '.join(map(str, pos))}}}")
        lines.append(f"add({key}): positions {pos}; bits set now {[i for i, b in enumerate(after) if b]}")
    for i in range(M):
        ax.text(i + 0.5, -0.35, str(i), ha="center", va="top", fontsize=7, color=GREY)
    ax.set_xlim(-6.2, M + 0.2)
    ax.set_ylim(-0.8, (len(STORED) - 1) * 1.6 + 1.2)
    ax.axis("off")
    ax.set_title(f"Running example: Bloom filter, m = {M}, k = {K} (blue = bit newly set, orange = already 1)", fontsize=10)
    fig.savefig(OUT / "running_1_inserts.png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    return lines


def figure_queries(seed: int, rejected: str, false_pos: str) -> list[str]:
    """Two queries on the final filter: a correct rejection and a false positive."""
    bf = BloomFilter(m=M, k=K, seed=seed)
    for key in STORED:
        bf.add(key)
    bits = bits_of(bf)
    fig, axes = plt.subplots(2, 1, figsize=(9, 3.4))
    lines = []
    for ax, key, verdict in ((axes[0], rejected, "rejected: a checked bit is 0 (correct)"),
                             (axes[1], false_pos, "accepted: all checked bits are 1, but never inserted (false positive)")):
        pos = bf.positions(key)
        hl = {p: ("#f5c6c0" if bits[p] == 0 else "#d4edda") for p in pos}
        draw_array(ax, 0, bits, hl, f"query({key})\n$h(\\mathrm{{{key}}})$ = {{{', '.join(map(str, pos))}}}")
        for i in range(M):
            ax.text(i + 0.5, -0.3, str(i), ha="center", va="top", fontsize=7, color=GREY)
        ax.text(M / 2, 1.25, verdict, ha="center", fontsize=9, color=RED if key == false_pos else GREEN)
        ax.set_xlim(-6.2, M + 0.2)
        ax.set_ylim(-0.7, 1.6)
        ax.axis("off")
        lines.append(f"query({key}): positions {pos}; bit values {[bits[p] for p in pos]}; answer {key in bf}")
    fig.suptitle("Queries on the filter holding {" + ", ".join(STORED) + "} (green = bit is 1, red = bit is 0)", fontsize=10)
    fig.savefig(OUT / "running_2_queries.png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    lines.append(f"fill ratio {bf.fill_ratio:.4f}; estimated FPR (fill^k) {bf.estimated_fp_rate():.4f}")
    return lines


def figure_counting(seed: int, false_pos: str) -> list[str]:
    """Counting filter: counters after the three inserts, then after remove(banana)."""
    cbf = CountingBloomFilter(M, K, seed=seed)
    for key in STORED:
        cbf.add(key)
    before = [cbf.get_counter(i) for i in range(M)]
    removed = STORED[1]
    pos = cbf.positions(removed)
    cbf.remove(removed)
    after = [cbf.get_counter(i) for i in range(M)]
    fig, ax = plt.subplots(figsize=(9, 2.6))
    draw_array(ax, 1.6, before, {p: "#f8d9b5" for p in pos}, "counters after\n3 inserts")
    draw_array(ax, 0, after, {p: ("#cfe0f5" if after[p] == 0 else "#f8d9b5") for p in pos}, f"after\nremove({removed})")
    for i in range(M):
        ax.text(i + 0.5, -0.35, str(i), ha="center", va="top", fontsize=7, color=GREY)
    ax.set_xlim(-6.2, M + 0.2)
    ax.set_ylim(-0.8, 2.8)
    ax.axis("off")
    ax.set_title(f"Counting Bloom filter: remove({removed}) decrements counters {pos} (blue = back to 0)", fontsize=10)
    fig.savefig(OUT / "running_3_counting.png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    return [f"counters after inserts {before}", f"remove({removed}) positions {pos}", f"counters after remove {after}",
            f"{removed} in filter after remove: {removed in cbf}; others: {[k in cbf for k in STORED if k != removed]}; "
            f"{false_pos} now: {false_pos in cbf}", f"memory: {cbf.memory_bits} bits (4 x {M})"]


def figure_xor(seed: int, false_pos: str) -> list[str]:
    """Toy xor filter: slot hypergraph, peeling order, assignment, and two queries."""
    hashes = [xor_hash(x, seed, XOR_C) for x in STORED]
    stack = map_step(hashes, XOR_C)
    assert stack is not None
    table = assign_step(stack, hashes, XOR_C)
    lines = [f"blocks {block_bounds(XOR_C)}"]
    for key, (s0, s1, s2, f) in zip(STORED, hashes):
        lines.append(f"{key}: slots ({s0}, {s1}, {s2}), fingerprint {f} = {f:08b}")
    lines.append("peeling order (key, slot): " + ", ".join(f"({STORED[i]}, {s})" for i, s in stack))
    order = []
    partial = bytearray(XOR_C)
    for index, slot in reversed(stack):
        s0, s1, s2, f = hashes[index]
        partial[slot] = 0
        partial[slot] = f ^ partial[s0] ^ partial[s1] ^ partial[s2]
        order.append((STORED[index], slot, list(partial)))
        lines.append(f"assign {STORED[index]} -> B[{slot}] = {partial[slot]} ; B = {list(partial)}")
    for key in (STORED[0], false_pos):
        s0, s1, s2, f = xor_hash(key, seed, XOR_C)
        got = table[s0] ^ table[s1] ^ table[s2]
        lines.append(f"query({key}): B[{s0}]^B[{s1}]^B[{s2}] = {got} vs fingerprint {f} -> {got == f}")

    fig, ax = plt.subplots(figsize=(9, 1.6 + 1.25 * len(order)))
    y = 1.25 * len(order)
    draw_array(ax, y, [0] * XOR_C, {}, "B (all 0)")
    for j, (lo, hi) in enumerate(block_bounds(XOR_C)):
        ax.text((lo + hi) / 2, y + 1.3, f"block {j}", ha="center", fontsize=8, color=GREY)
        if j:
            ax.plot([lo, lo], [-0.2, y + 1.2], color=GREY, lw=1.5, ls=":")
    for row, (key, slot, values) in enumerate(order):
        yy = y - 1.25 * (row + 1)
        s = hashes[STORED.index(key)][:3]
        hl = {p: "#e8e8e8" for p in s}
        hl[slot] = "#cfe0f5"
        draw_array(ax, yy, values, hl, f"step {row + 1}: B[{slot}] for {key}\nfp = {hashes[STORED.index(key)][3]}")
    for i in range(XOR_C):
        ax.text(i + 0.5, y + 1.05, str(i), ha="center", va="bottom", fontsize=7, color=GREY)
    ax.set_xlim(-5.5, XOR_C + 0.3)
    ax.set_ylim(-0.4, y + 1.7)
    ax.axis("off")
    ax.set_title("Toy xor filter (c = 9): assign in reverse peeling order; grey = the key's 3 slots, blue = slot set", fontsize=9)
    fig.savefig(OUT / "running_5_xor_assign.png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    return lines


def figure_peeling(seed: int) -> list[str]:
    """Mapping step [8, Algorithm 3]: keys per slot, then peel one key from a slot holding exactly one key."""
    hashes = [xor_hash(x, seed, XOR_C) for x in STORED]
    stack = map_step(hashes, XOR_C)
    assert stack is not None
    count = [0] * XOR_C
    for s0, s1, s2, _ in hashes:
        for slot in (s0, s1, s2):
            count[slot] += 1
    rows = [("keys per slot\n(start)", list(count), {i: "#d4edda" for i in range(XOR_C) if count[i] == 1})]
    for index, slot in stack:
        for other in hashes[index][:3]:
            count[other] -= 1
        ones = {i: "#d4edda" for i in range(XOR_C) if count[i] == 1}
        ones[slot] = "#cfe0f5"
        rows.append((f"peel {STORED[index]}\nvia slot {slot}", list(count), ones))
    fig, ax = plt.subplots(figsize=(9, 1.2 + 1.25 * len(rows)))
    for r, (label, values, hl) in enumerate(rows):
        draw_array(ax, 1.25 * (len(rows) - 1 - r), values, hl, label)
    top = 1.25 * (len(rows) - 1)
    for i in range(XOR_C):
        ax.text(i + 0.5, top + 1.05, str(i), ha="center", va="bottom", fontsize=7, color=GREY)
    for j, (lo, hi) in enumerate(block_bounds(XOR_C)):
        ax.text((lo + hi) / 2, top + 1.35, f"block {j}", ha="center", fontsize=8, color=GREY)
        if j:
            ax.plot([lo, lo], [-0.2, top + 1.2], color=GREY, lw=1.5, ls=":")
    ax.set_xlim(-5.5, XOR_C + 0.3)
    ax.set_ylim(-0.4, top + 1.8)
    ax.axis("off")
    ax.set_title("Toy xor filter, mapping step: green = slot with exactly one key, blue = slot used to peel", fontsize=9)
    fig.savefig(OUT / "running_4_xor_peel.png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    return ["peeling rows: " + " | ".join(f"{label.replace(chr(10), ' ')}: {values}" for label, values, _ in rows)]


def main() -> None:
    """Pick the seed, draw all figures and print the numbers for the write-up."""
    OUT.mkdir(parents=True, exist_ok=True)
    seed, rejected, false_pos = choose_seed()
    print(f"seed = {seed}; stored = {STORED}; rejected query = {rejected}; false positive = {false_pos}")
    for line in figure_inserts(seed) + figure_queries(seed, rejected, false_pos):
        print(line)
    for line in figure_counting(seed, false_pos):
        print(line)
    for line in figure_peeling(seed) + figure_xor(seed, false_pos):
        print(line)


if __name__ == "__main__":
    main()
