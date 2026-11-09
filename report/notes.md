# Notes for the report

Working notes, derivations and source pointers, organised by the report structure in
§6 of the proposal. These are notes, not report prose. Paper numbers [1]–[10] follow
the proposal's reference list. [1] (Bloom) has no numbered sections, so it is cited by
heading and equation number.

**Sources not available here:**
- [2] (Carter et al.) could not be downloaded (papers/MISSING.txt). Lower-bound
  material is taken from the survey [4, Sec. 2.2] instead.
- Our copy of [3] is the SIGCOMM '98 conference version (converted from the authors'
  PostScript), not the 2000 IEEE/ACM ToN version cited in the proposal. Section numbers
  for [3] refer to this copy.

Running example: `report/running_example.md`. Key numbers: `results/summary.md`.

---

## 1. Introduction: the membership problem and the main result

**Problem** (proposal §1). Set S ⊆ U, |S| = n. A query asks "x ∈ S?". The structure may
answer "yes" for some x ∉ S, with probability at most ε, but never "no" for x ∈ S.

**Bloom's motivation** [1, Introduction; "A Sample Application"]
- Applications where "the great majority of messages to be tested will not belong to
  the given set" [1, Introduction], so the time to *reject* matters most.
- The full set is too big for core memory. A small in-core hash area plus a slow
  secondary test (disk) "catches" the errors [1, abstract].
- Example: automatic hyphenation. About 90% of words follow simple rules and 10% need
  a dictionary on disk. A false "yes" costs only one needless disk access
  [1, "A Sample Application"].

**Bloom's three computational factors** [1, Introduction; "Computational Factors"]
1. *Space*: N bits of hash area. Normalised as S = N / (−n log2 P) [1, eq. (22)].
2. *Reject time*: the mean time to classify a non-member. The unit is "the time required
   to calculate a single bit address in the hash area, to access the addressed bit,
   and to make an appropriate test of the bit's contents" [1, "Time"], i.e. **bits
   tested**. Footnote 1 calls this "a very strong assumption", since real machines
   compare words, not bits.
3. *Allowable fraction of errors*: P = (n_a − n)/(n_t − n) [1, eq. (1)], where n_a is
   the number of messages accepted and n_t the size of the message space. This is the
   false positive rate over non-members.

**Main result** (proposal §3 theorem): ε ≈ (1 − e^(−kn/m))^k, minimised at k = (m/n) ln 2,
where ε = 2^(−k) ≈ 0.6185^(m/n). Hence m ≈ 1.44 n log2(1/ε). Sources: [4, Sec. 2.1]; [3,
Sec. 4.3] has the same formula and the 0.6185 constant; [1, eqs. (16)–(24)] in Bloom's notation.

---

## 2. Bloom's two methods in modern notation [1, "Two Hash-Coding Methods with Allowable Errors"]

| Bloom | modern | meaning |
|---|---|---|
| n | n | number of stored messages (keys) |
| N, N', N'' | m | hash area size in bits |
| P, P', P'' | ε | false positive rate |
| d | k | bits set per message (Method 2) |
| φ', φ'' | — | fraction of empty cells / zero bits |
| T, T', T'' | — | mean bits tested to reject |
| c | — | code length in bits (Method 1) |

**Conventional method** [1, "A Conventional Hash-Coding Method"]: h cells of b+1 bits,
open addressing; the first bit of each message is set to 1 to mark a non-empty cell.

**Method 1** (hash codes): the same table, but each cell holds a c-bit *code* of the
message (c < b) instead of the message itself. The first bit is again forced to 1.
- Store: probe until an empty cell, write the code.
- Test: probe until an empty cell (reject) or a cell with the same code (accept).
- Codes are not unique, so a non-member whose code matches a probed cell is falsely
  accepted ("errors of commission").
- Implementation: `src/bloomproj/method1.py` (`HashCodeTable`; double-hash probing over a
  prime number of cells; `probe_cost` counts bits in Bloom's unit).

**Method 2** (= the Bloom filter): N individually addressable bits, all 0. Each message
sets d bits a1..ad to 1. A test accepts if all d bits are 1 and rejects on the first 0.
- Implementation: `src/bloomproj/bloom.py` (`BloomFilter`; m bits in a bytearray; k
  positions by double hashing [5]).
- Note: Bloom says "d distinct bit addresses" [1, Method 2]. With double hashing [5] the
  k positions can coincide (e.g. h2 ≡ 0 mod m); with fully independent hashes [6] too.

**Bloom's comparison** [1, "Comparison of Methods 1 and 2"]
- S' = (T'+2)/(T'−1) · (1 + (1 + log2((T'+2)/3)) / (−log2 P)) [1, eq. (23)]
- S'' = log2 e / (log2(1/T'') · log2(1 − 1/T'')) [1, eq. (24)]
- S'' is smallest at T'' = 2, i.e. φ'' = 1/2 (half the bits are 1), where S'' = log2 e.
  (The paper prints "1.47", but log2 e = 1.4427 [1, p. 426].)
- Bloom's conclusion that Method 2 beats Method 1 depends on his bit-level cost model;
  footnote 2 says it "may no longer hold" with multibit chunks and the cost of computing
  more hash addresses [1, footnote 2]. Experiment 6 shows this in wall-clock terms.

**Derivations to present (Method 1)** [1, eqs. (5)–(15)]
- E = expected bits tested in a non-matching non-empty cell = Σ_{x≥1} (x+1)(1/2)^x = 3.
  The first bit always matches, and each later bit matches with probability 1/2 [1, eq. (6)].
- T = (1−φ)(E+T) + φ·1 ⇒ T = 3/φ − 2 [1, eqs. (5), (7), (11)]. Verified:
  `tests/test_method1.py::test_probe_cost_matches_bloom_time_formula`.
- P' = (1/2)^(c−1) / φ' [1, eq. (13)].
- **Finding (Bloom's eq. (13) overestimates P'):** an unsuccessful search probes on
  average 1/φ' cells, but the last one is empty and cannot match. Only (1−φ')/φ'
  occupied cells are compared, so P' ≈ 2^(−(c−1)) · (1−φ')/φ'. Measured errors match this
  corrected form within a few percent (summary §6; `tests/test_method1.py`). Bloom's form
  is high by a factor 1/(1−φ'), which is 2× at φ' = 1/2. Bloom's equations are an upper
  estimate here, so this only makes Method 1 look slightly worse than it is.

**Hyphenation numbers** [1, "Analysis of Hyphenation Sample Application", Table I]
- n = 50,000 dictionary words out of 500,000. Conventional method with b = 19, T = 4:
  about 2,000,000 bits.
- Method 2 with P = 1/16, T = 2: N = n · log2 e · log2 16 = 50,000 · 1.4427 · 4 ≈
  288,539 bits ("less than 300,000 bits"); the filter built in our experiment 6 has N = 288,542 bits (results/summary.md §6).
- Disk accesses: 50,000 + 450,000/16 ≈ 78,000 of 500,000 (16%), an 84% reduction.

---

## 3. False positive analysis, optimal parameters, lower bound

### 3.1 Step-by-step derivation (state each assumption)
Assumption A1 (ideal hashing): each of the k positions of every key is uniform on
{0..m−1}, independent of everything else [4, Sec. 2.1; 6, Sec. 1 footnote 1].

1. One position misses a fixed bit b with probability 1 − 1/m.
2. After n insertions (kn positions, independent by A1): Pr[b = 0] = (1 − 1/m)^(kn) =: p'.
3. Approximation: (1 − 1/m)^(kn) ≈ e^(−kn/m) =: p, using ln(1 − 1/m) ≈ −1/m for large m
   [4, Sec. 2.1].
4. A non-member z is a false positive iff all k of its bits are 1. **Here independence
   is assumed a second time (A2):** the events "bit z_i = 1" are treated as independent,
   each with probability 1 − p', which gives ε ≈ (1 − p')^k ≈ (1 − e^(−kn/m))^k. A2 is
   *false*: the bits are not independent. Knowing z_1's bit is 1 makes it more likely
   there are many 1 bits, so z_2's bit is more likely 1 [6, Sec. 1, Sec. 3.2].
5. Justification that the formula is still accurate for large m: the number of zero bits
   is concentrated around its mean p'm (Azuma–Hoeffding / negative dependence)
   [4, Sec. 2.1, citing Mitzenmacher 2002].

Bloom's own version [1, eqs. (16)–(17)]: φ'' = (1 − d/N'')^n (d distinct bits per
message, so a bit avoids one message's d bits with probability 1 − d/N''), then
P'' = (1 − φ'')^d, with the same independence assumption at the last step.

### 3.2 Optimal k and m [4, Sec. 2.1; 1, "Comparison"]
- Write ε = exp(k ln(1 − e^(−kn/m))). Minimise g = k ln(1 − e^(−kn/m)).
- Substitute p = e^(−kn/m), so k = −(m/n) ln p: g = −(m/n) ln p · ln(1 − p). This is
  symmetric in p ↔ 1 − p, so the minimum is at p = 1/2 [4, Sec. 2.1].
- Hence k* = (m/n) ln 2, half the bits are 0, and ε = 2^(−k*) = (1/2)^((m/n) ln 2) ≈
  0.6185^(m/n).
- Solve for m: ln ε = −(m/n)(ln 2)², so m = −n ln ε / (ln 2)² = n log2(1/ε) / ln 2 =
  log2 e · n log2(1/ε) ≈ 1.44 n log2(1/ε) [4, Sec. 2.2].
- [4, Sec. 2.1] notes that p = 1/2 is also optimal without the e^x approximation.
- Experiment 2 (fig. exp2): at m/n = 8 the minimum is at k = 6 (5.55 rounded), fill ratio
  0.528; at m/n = 16 the theoretical minimum is k = 11 (fill 0.497), and measured k = 11
  and 12 are within noise.

### 3.3 Lower bound and the 1.44 factor [4, Sec. 2.2] (original: [2], unavailable)
Counting argument:
- A structure of m bits has 2^m possible states. Each state must represent some n-sets
  and accepts at most n + ε(u − n) elements.
- One state can therefore represent at most C(n + ε(u−n), n) sets, so
  2^m · C(n + ε(u−n), n) ≥ C(u, n).
- For n ≪ u, C(u, n)/C(εu, n) ≈ ε^(−n), so m ≥ n log2(1/ε) [4, Sec. 2.2].

Gap: Bloom m = log2 e · n log2(1/ε), so the ratio is log2 e ≈ 1.44, i.e. 44% more than
the bound [4, Sec. 2.2]. At fixed m = jn bits, a Bloom filter gets 0.6185^j against a
best possible 0.5^j [4, Sec. 2.2]. A static set can meet the bound with a perfect hash
plus fingerprints [4, Sec. 2.2], which motivates the xor filter [8, Sec. 1–2].
Experiment 4 measures ratios 1.437–1.453 for the Bloom filter and 1.228 for the xor
filter (summary §4).

### 3.4 Bose et al.'s correction [6]
- Claim [6, Sec. 1]: the step-4 independence assumption is wrong. Counterexample with
  n = 1, k = 2, m = 2: the true rate is 5/8 but p^k = 9/16 [6, Sec. 1].
  Checked in `tests/test_formulas.py::test_bose_counterexample_and_lower_bound`.
- Exact formula [6, Sec. 2, Theorem 1] (balls into urns; i = number of 1 bits):
  p_{k,n,m} = m^(−k(n+1)) Σ_{i=1}^{m} i^k · i! · C(m, i) · S(kn, i),
  where S(·,·) are Stirling numbers of the second kind.
  Derivation: Pr[1 bits = I] = |I|! S(kn,|I|) / m^(kn) (surjections onto I), and
  Pr[query hits only I] = (|I|/m)^k.
- Bounds [6, Theorem 3]: p^k < p_{k,n,m} ≤ p^k (1 + O((k/p)√((ln m − k ln p)/m))) for k ≥ 2.
  So the classical formula is a strict *lower* bound, and the gap vanishes as m grows.
- **Checked here:** the formula equals exhaustive enumeration for 6 small (n, m, k)
  (`tests/test_formulas.py::test_bose_formula_matches_enumeration`), and simulation
  agrees within 0.2% for m = 8..512 (experiment 3). At m = 8, n = 2, k = 3 the true rate
  is 1.26× the standard formula.
- Note on Christensen, Roginsky and Jimeno (IPL 2010, "A new analysis of the false
  positive rate of a Bloom filter"): this paper is often cited as finding a further
  problem with [6]'s analysis. **It is not in papers/ and was not checked.** What was
  checked is that [6]'s Theorem 1 is exactly correct for the model it states (all
  k(n+1) hash values independent and uniform, positions may repeat). Our copy of [6]
  is the 2004 preprint (dated 30 May 2004), not the IPL 2008 version; we did not check
  whether the two differ.
- Model mismatch: real filters use double hashing [5], not independent positions. For
  small m, double hashing is *worse* than both formulas (1.48× standard at m = 8;
  experiment 3), because a key's k positions are correlated (if h2 ≡ 0, all k coincide).

### 3.5 Double hashing [5]
- Scheme: g_i(x) = h1(x) + i·h2(x) mod m, i = 0..k−1, with h1, h2 independent and
  uniform on [m] [5, Sec. 1; Sec. 5.2]. "Enhanced" double hashing adds f(i), e.g. i²
  [5, Sec. 5.2], as suggested by Dillinger and Manolios [5, Sec. 1].
- Theorem 5.2 [5, Sec. 5.2]: for m = cn and fixed k, lim_{n→∞} Pr(false positive) =
  (1 − e^(−k/c))^k, the same as with k independent hash functions. The guarantee is
  **asymptotic** only.
- Proof idea [5, Sec. 4]: treat insertion as balls into bins and show the number of
  query positions that hit occupied bins converges to the same Poisson-type limit.
- Partition variant (k sub-arrays of size m/k, Theorem 5.1) [5, Sec. 5.1]; the Sec. 3
  warm-up uses a prime p.
- In this project: h1, h2 = the two halves of one 128-bit blake2b digest
  (`src/bloomproj/hashing.py`). Experiments 1–2 match the standard formula within 1%
  for m/n ≤ 12 at n = 10^6.

---

## 4. Follow-up work

### 4.1 Counting Bloom filters [3, Sec. 4.3; 4, Sec. 2.5]
- Motivation: a web proxy's summary of its cache must follow insertions *and*
  evictions [3, Sec. 4.3]. Clearing bits on delete would break other keys that share
  them [4, Sec. 2.5].
- Structure: each position keeps a count c(ℓ) of how many keys hash there. Increment on
  insert, decrement on delete. A bit is "on" iff its count > 0 [3, Sec. 4.3].
- Counter size: "allocating 4 bits per count is amply sufficient" [3, Sec. 4.3]. Analysis
  in [4, Sec. 2.5]: Pr[a counter ≥ j] ≤ C(nk, j) m^(−j) ≤ (enk/(jm))^j. With
  k ≤ (ln 2) m/n, Pr[max counter ≥ 16] ≤ m (e ln 2 / 16)^16 ≈ 1.37 × 10^(−15) · m.
- Memory: 4 bits per position, i.e. 4× a Bloom filter with the same m (experiment 7d: 4.00×).
- The name "counting Bloom filter" comes from Mitzenmacher 2002, not [3] [4, Sec. 2.5,
  footnote 2].
- **Overflow rule, compared with the sources:**
  - [4, Sec. 2.5]: "when a counter does overflow, one approach is to leave it at its
    maximum value. This can cause a later false negative only if eventually the counter
    goes down to 0 when it should have remained nonzero." In this version the saturated
    counter *is* still decremented later.
  - Our copy of [3] does not discuss overflow handling.
  - This project implements the rule given in the spec: saturate at 15 and *never*
    decrement afterwards (`src/bloomproj/counting.py`). It never causes false negatives
    (experiment 7c: 0 in all runs). Its cost is that stuck counters can only add false
    positives (experiment 7c: about 230 stale saturated counters after 20 churn rounds,
    but only in a deliberately overloaded filter at load nk/m = 6).
- Experiment 7a: after deleting x% of keys, the counting filter's FPR equals that of a
  plain Bloom filter built from the remaining keys in every run (no saturation at
  optimal load).

### 4.2 Xor filters [8, Sec. 3]
- Static set S. Array B of c = ⌊1.23|S|⌋ + 32 fingerprints of f bits each. Three hash
  functions into three equal blocks of B, plus a fingerprint hash [8, Sec. 3, Table 1].
- Invariant: B[h0(x)] ⊕ B[h1(x)] ⊕ B[h2(x)] = fingerprint(x) for every x ∈ S.
- Query [8, Algorithm 1]: compute the xor and compare. A non-member matches a random
  f-bit value, so the FPR is 2^(−f) [8, Sec. 3].
- Construction [8, Sec. 3.2, Algorithms 2–4]:
  1. *Mapping (Alg. 3)*: put each key into its three slots. Repeatedly take a slot holding
     exactly one key, push (key, slot) on a stack, and remove that key from all three of
     its slots ("peeling" a 3-partite hypergraph, after Botelho et al.). Success iff all
     keys are pushed.
  2. *Retry (Alg. 2)*: on failure, pick new hash functions (new seed) and repeat. Success
     probability > 0.8 for small sets at c = 1.23|S| + 32, approaching 1 for large sets
     [8, Sec. 3.2, Fig. 1]. Here: 1 attempt for every n = 10^6 build.
  3. *Assigning (Alg. 4)*: pop in reverse order, setting B[i] = fingerprint(x) ⊕ (the
     other two slots). Each entry is written once, and later steps never change a slot
     an earlier key relies on [8, Sec. 3.2].
- Sets of keys per slot stored as (count, xor of key ids) [8, Sec. 3.2]. Used in
  `src/bloomproj/xor.py`.
- Space: 1.23 · f bits per key = 1.23 log2(1/ε) for ε = 2^(−f) [8, Sec. 3, Fig. 2].
  8-bit: 9.84 bits/key (9.840 at n = 10^6 including the +32; measured FPR 0.00387 vs 1/256 = 0.00391).
- Trade-offs: no insertions or deletions after construction [8, Sec. 1–2]; three random
  memory accesses per query regardless of ε [8, Sec. 3.1]; xor+ variant compresses to
  ≈ 1.08 log2(1/ε) + 0.5 [8, Sec. 3.3].
- Why 1.23: a random 3-partite hypergraph is peelable when the array has at least about
  1.23 slots per key (threshold from the hypergraph literature cited in [8, Sec. 3.2]).

### 4.3 Discussion only
- **Cuckoo filters [7]**: store an f-bit fingerprint in one of two buckets (b entries
  each), using partial-key cuckoo hashing: i2 = i1 ⊕ hash(fingerprint) [7, Sec. 3.1,
  eq. (1)]. Lookup checks 2 buckets [7, Sec. 3.2, Alg. 2]; delete removes one copy of
  the fingerprint [7, Sec. 3.3]. They support deletion with ≈ (log2(1/ε) + 3)/α bits
  per item (α = load, 95.5% at b = 4), or (log2(1/ε) + 2)/α with semi-sorting
  [7, Sec. 5, Table 2]. They beat space-optimised Bloom filters when ε < 3% [7, Sec. 1,
  Sec. 6]. They cannot store the same item more than 2b times [7, Sec. 3.1].
- **Binary fuse filters [9]**: like xor filters, but each key's three locations fall in
  consecutive segments ("fuse graphs", after Dietzfelbinger and Walzer). About
  1.125 log2(1/ε) bits/key for 3-wise (within 13% of the bound) and 1.075 for 4-wise
  (within 7.5%) [9, abstract, Sec. 3, Table 1]. Construction can be over 2× faster than
  xor filters [9, abstract].
- **Learned Bloom filters [10]**: a learned classifier f with threshold τ answers "yes"
  if f(y) ≥ τ, and a backup Bloom filter holds the keys with f < τ, so there are no false
  negatives [10, Sec. 3.1, Definition 1]. The FPR guarantee depends on the *query
  distribution* (it is measured on a test set), unlike a standard Bloom filter
  [10, Sec. 3.2]. Sandwiching adds a Bloom filter *before* f as well; the optimal backup
  filter has bounded size [10, Sec. 5]. A model for how small f must be [10, Sec. 4].
- **Real-world uses:**
  - LSM-tree stores: Bloom filters avoid disk reads in LevelDB, RocksDB and WiredTiger
    [8, Sec. 2]; Bigtable is cited there too [8, Sec. 2, ref. 11]. Not in [4] (2004
    predates LevelDB and RocksDB; see disagreements below).
  - Web caching: Summary Cache [3, Sec. 4.4] and [4, Sec. 4].
  - Networking [4]: resource routing (Sec. 6), packet routing, loop detection and queue
    management (Sec. 7), measurement such as heavy flows and IP traceback (Sec. 8),
    P2P / set reconciliation (Sec. 5).
  - Older uses: spell checkers and weak-password lists (dictionaries) [4, Sec. 3.1],
    databases (semi-joins) [4, Sec. 3.2].
- Open directions to mention: dynamic filters near the bound (cuckoo, quotient),
  learned filters' dependence on the query distribution [10], and cache and SIMD
  layout (blocked Bloom filters [8, Sec. 2]).

---

## 5. Implementation and experimental results (pointers)

| Topic | Code | Experiment / figure | Numbers |
|---|---|---|---|
| Bloom filter, double hashing | `bloom.py`, `hashing.py` | exp1, exp2 | summary §1–2 |
| Bose correction | `formulas.bose_exact_fp_rate` | exp3 | summary §3 |
| Lower bound / 1.44 / 1.23 | `formulas.py`, `xor.py` | exp4 | summary §4 |
| vs Python set (URL/email keys) | `workloads.py` | exp5 | summary §5 |
| Bloom's Method 1 vs 2 | `method1.py` | exp6 | summary §6 |
| Counting filter | `counting.py` | exp7 | summary §7 |
| Timing | all | exp8 | summary §8 |

- **Method of measurement:** FPR experiments use `bloomproj.fast`, numpy versions that
  produce the same bits and answers as the classes (checked by `tests/test_fast.py`).
  Timing and memory experiments (5, 6, 8) use the pure-Python classes.
- **Interpretation caveats:** Python timings measure interpreter overhead (~1–2 µs per
  call), not memory accesses, so all filters cost about the same per query and the C
  `set` is about 16–31× faster. Bloom's bit-count model (experiment 6, T) is the
  machine-independent measure.

---

## 6. Paper vs proposal: places where the proposal should change

1. **Proposal §4 / ref. [6]: "Bose et al. [6] gave the exact false positive rate."**
   [6, Theorem 1] is exact under the independent-uniform model, and we verified it by
   enumeration. However, it is not the exact rate of a filter using double hashing [5]
   (as ours does), which is higher for small m (experiment 3). The later critique by
   Christensen et al. (2010) could not be checked here. Suggested wording: "Bose et al.
   showed the classical formula is a strict lower bound and gave an exact formula under
   the fully random hashing model."
2. **Proposal §3.1: "the paper shows [Method 2] needs less space than Method 1 for the
   same error rate."** True in Bloom's bit-tested cost model, but [1, footnote 2]
   explicitly limits it: with word-sized accesses and the cost of computing extra hash
   addresses it "may no longer hold". Worth stating.
3. **Proposal §2: "...LSM-tree key-value stores such as LevelDB, RocksDB and Bigtable,
   and are used for web caching, network routing and duplicate detection [4]."** [4]
   (2004) covers web caching and routing but does not mention LevelDB, RocksDB or
   Bigtable, and "duplicate detection" is not a section of it. The LSM claim is
   supported by [8, Sec. 2] (LevelDB, RocksDB; Bigtable as [8]'s ref. 11). Cite [8] for it.
4. **Counting filters "were introduced for sharing cache summaries" [3]**: correct
   [3, Sec. 4.3]. But the name comes from Mitzenmacher 2002 [4, Sec. 2.5, fn. 2], and the
   overflow rule in the spec ("never decrement once saturated") is not in our copy of
   [3]. [4, Sec. 2.5] describes a different rule (stay at max, keep decrementing).
5. **Bloom's S'' at T'' = 2**: the paper prints "S'' = log2 e = 1.47"; log2 e = 1.4427.
   The proposal correctly uses 1.44.
6. **Proposal §3.4 cites the lower bound to [2]**: [2] is unavailable here, so the
   derivation follows [4, Sec. 2.2]. [6, Sec. 1] says [2] showed the probability "is at
   most about" p^k, so [2] also discusses the Bloom-filter-like tester.
7. **Proposal §4: Xor 1.23 and binary fuse 1.13**: consistent with [8] (1.23) and
   [9] (1.125 for 3-wise, "within 13%"); [9] also gives 1.075 for 4-wise.
