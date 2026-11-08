# Running example

One small example used throughout the report. Every number is computed by the
package's real hash functions; regenerate the figures and this data with

    .venv/bin/python experiments/running_example.py

Settings: m = 16 bits, k = 3 positions per key, hashing seed 32. Positions are
g_i(x) = h1(x) + i·h2(x) mod 16 for i = 0, 1, 2 [5, Sec. 5.2], with h1, h2 from one
blake2b digest. The seed was chosen by the script as the first seed where the
example shows a shared bit, a correct rejection, a false positive and a non-trivial
xor assignment.

Notation: S = set of stored keys, h(x) = the set of positions of key x, B = bit array.

## Step 1: insertions

S = {apple, banana, cherry}.

| step | key | h(key) | bits that are 1 afterwards |
|---|---|---|---|
| 1 | apple | {3, 14, 9} | {3, 9, 14} |
| 2 | banana | {9, 12, 15} | {3, 9, 12, 14, 15} (bit 9 was already 1) |
| 3 | cherry | {13, 15, 1} | {1, 3, 9, 12, 13, 14, 15} (bit 15 was already 1) |

Final array (index 0..15): `0 1 0 1 0 0 0 0 0 1 0 0 1 1 1 1`. Seven of 16 bits are 1,
so the fill ratio is 7/16 = 0.4375 and `estimated_fp_rate()` = 0.4375³ ≈ 0.0837.
The standard formula gives (1 − e^(−3·3/16))³ ≈ 0.0796. Both are rough for a filter
this small (see experiment 3).

Figure: `figures/running_1_inserts.png`

## Step 2: a correct rejection

query(grape): h(grape) = {10, 13, 0}; bits = (0, 1, 0). Bit 10 is 0, so grape is
**definitely not** in S. The scan stops at the first 0, so only 1 bit is read:
Bloom's reject time [1, "Time"].

## Step 3: a false positive

query(kiwi): h(kiwi) = {13, 3, 9}; bits = (1, 1, 1). All three are 1, so the filter
says "probably present", but kiwi was never inserted. Bit 3 was set by apple, bit 9
by apple and banana, and bit 13 by cherry.

Figure: `figures/running_2_queries.png`

## Step 4: counting filter and a deletion

Same m, k and seed, with 4-bit counters instead of bits (memory 4 × 16 = 64 bits).

| | counters 0..15 |
|---|---|
| after the 3 inserts | `0 1 0 1 0 0 0 0 0 2 0 0 1 1 1 2` |
| after remove(banana), h(banana) = {9, 12, 15} | `0 1 0 1 0 0 0 0 0 1 0 0 0 1 1 1` |

- Counter 12 drops to 0, so banana is now rejected.
- Counters 9 and 15 drop from 2 to 1 and stay non-zero, because apple (bit 9) and
  cherry (bit 15) still need them. A plain Bloom filter cannot do this: clearing
  bits 9 and 15 would cause false negatives for apple and cherry.
- apple and cherry are still accepted. kiwi is *still* a false positive: its counters
  {13, 3, 9} come from apple and cherry, so deleting banana does not affect it.

Figure: `figures/running_3_counting.png`

## Step 5: a tiny xor filter

Toy array of c = 9 one-byte slots in three blocks {0,1,2}, {3,4,5}, {6,7,8}. The real
filter would use c = ⌊1.23·3⌋ + 32 = 35 [8, Table 1]; the +32 only matters for tiny
sets, so it is dropped here for readability.

| key | slots (h0, h1, h2) | fingerprint |
|---|---|---|
| apple | (0, 3, 8) | 155 = 10011011 |
| banana | (2, 3, 6) | 34 = 00100010 |
| cherry | (0, 5, 8) | 247 = 11110111 |

**Mapping (peeling) step** [8, Algorithm 3]. Count the keys in each slot:
`2 0 1 2 0 1 1 0 2`. Slots 2, 5 and 6 hold exactly one key.

1. Slot 2 holds only banana: push (banana, 2) and remove banana from slots 2, 3, 6.
   Counts become `2 0 0 1 0 1 0 0 2`.
2. Slot 5 holds only cherry: push (cherry, 5) and remove cherry. Counts become `1 0 0 1 0 0 0 0 1`.
3. Slot 3 now holds only apple: push (apple, 3). All counts are 0, so peeling succeeded.

Figure: `figures/running_4_xor_peel.png`

**Assigning step** [8, Algorithm 4]: process the stack in reverse order, starting with B all 0.

1. apple → B[3] = fp(apple) ⊕ B[0] ⊕ B[8] = 155 ⊕ 0 ⊕ 0 = 155
2. cherry → B[5] = fp(cherry) ⊕ B[0] ⊕ B[8] = 247 ⊕ 0 ⊕ 0 = 247
3. banana → B[2] = fp(banana) ⊕ B[3] ⊕ B[6] = 34 ⊕ 155 ⊕ 0 = 185

Final B = `0 0 185 155 0 247 0 0 0`. Each slot is written once, and no later step
changes a slot that an earlier-assigned key depends on. This is why the reverse order works.

**Queries** [8, Algorithm 1]:
- apple: B[0] ⊕ B[3] ⊕ B[8] = 0 ⊕ 155 ⊕ 0 = 155 = fp(apple) → accepted.
- kiwi: B[1] ⊕ B[5] ⊕ B[8] = 247 ≠ fp(kiwi) = 161 → rejected. The Bloom filter's false
  positive is rejected here; in general a non-member passes with probability 1/256.

Figure: `figures/running_5_xor_assign.png`
