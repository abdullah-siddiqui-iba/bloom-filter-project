# Report skeleton: Bloom filters

> **Scaffold only.** The bullets below are notes and pointers. Write every sentence of the report
> yourself in the "✍️ Your text" boxes. The structure follows §6 of `docs/proposal.pdf`.
>
> Key: **notes** = `report/notes.md`, **RE** = `report/running_example.md`,
> **summary** = `results/summary.md`, figures are in `report/figures/`.
> Cite papers as [1]–[10] (proposal reference list). [1] has no numbered sections, so cite it by heading or equation.

---

## 1. Introduction: the membership problem, motivation, history and the main result

*Purpose:* define the problem, explain why approximate answers are useful, and state the main theorem up front.

**Points to make**
- Membership query "x ∈ S?", |S| = n, universe U; exact storage ∝ total item size.
- One-sided error: no false negatives; false positives ≤ ε, ε chosen in advance.
- Bloom's setting: most queries are non-members → reject time matters; set too big for fast memory; slow exact check catches errors.
- Hyphenation example: ~90% of words follow rules, ~10% need disk dictionary.
- Bloom's three factors: space, reject time (bits tested), allowable error fraction.
- Main theorem: ε ≈ (1 − e^(−kn/m))^k; optimum k = (m/n) ln 2; ε ≈ 0.6185^(m/n); m ≈ 1.44 n log₂(1/ε), independent of item size.
- History pointer: deletions [3], tighter analysis [5, 6], smaller filters [7, 8, 9], learned [10].
- Roadmap of the report.

**Sources**
- notes §1 "Introduction: the membership problem and the main result".
- [1] Introduction, "Computational Factors", "A Sample Application"; [1] eqs. (1), (22).
- [4] Sec. 2.1 (modern form of the theorem); [3] Sec. 4.3 (same formula, 0.6185 constant).

**Figures**
- None required. Optional: `running_1_inserts.png` as a teaser (caption: "Bloom filter, m = 16, k = 3").

**Numbers to quote**
- exp5: Bloom filter (ε = 1%) vs Python set + keys: 84× (email) to 115× (URL) less memory (summary §5).

**Watch out**
- Proposal §2 cites LevelDB/RocksDB/Bigtable to [4]; cite [8, Sec. 2] instead (notes §6 item 3).

**✍️ Your text**

> _(write here)_

---

## 2. Bloom's two methods and the Bloom filter's insertion and lookup

*Purpose:* present Bloom's conventional method, Method 1 and Method 2 in modern notation, then walk through insert and lookup on the running example.

**Points to make**
- Notation table Bloom → modern: N → m, P → ε, d → k; φ = fraction empty; T = bits tested to reject.
- Conventional method: open-addressed table storing whole items.
- Method 1: same table, cells store a c-bit code; reject on empty cell; accept on code match → errors of commission.
- Method 1 analysis: E = 3 bits per non-matching cell; T = 3/φ − 2; P′ from eq. (13), and its correction 2^(−(c−1))(1−φ′)/φ′.
- Method 2 = Bloom filter: m bits, k positions per item, set on insert, test all on query, stop at first 0.
- Running example steps 1–3: inserts (shared bits 9, 15), correct rejection (grape, 1 bit read), false positive (kiwi).
- Bloom's comparison: S′ eq. (23) vs S″ eq. (24); S″ minimum log₂ e at T″ = 2 (half the bits set).
- Hyphenation numbers: N ≈ 288,539 bits ("less than 300,000"); disk accesses cut by 84%.
- Cost-model caveat: Bloom counts bits tested; footnote 2.

**Sources**
- notes §2 "Bloom's two methods in modern notation" (incl. "Derivations to present (Method 1)", "Hyphenation numbers").
- RE "Step 1: insertions", "Step 2: a correct rejection", "Step 3: a false positive".
- [1] "Two Hash-Coding Methods with Allowable Errors", "Comparison of Methods 1 and 2", eqs. (5)–(15), (23)–(24), footnotes 1–2, Table I.
- Code: `src/bloomproj/method1.py`, `src/bloomproj/bloom.py`.

**Figures**
- `running_1_inserts.png`: "Inserting apple, banana, cherry (m = 16, k = 3)".
- `running_2_queries.png`: "Correct rejection (grape) and false positive (kiwi)".
- `exp6_bloom_methods.png` (or keep for §5): "Method 1 vs Method 2, n = 50,000".

**Numbers to quote**
- RE: 7 of 16 bits set; fill 0.4375; estimated rate 0.0837; formula 0.0796.
- summary §6: Method 2 at φ″ = 0.5: S = 1.4427, T = 1.73 (P = 1/16), T = 1.97 (P = 1/256).
- summary §6: Method 1 smallest S = 2.500 (P = 1/16), 1.806 (P = 1/256).
- summary §6: hyphenation N = 288,542 bits in our filter, 288,539 from the formula; Bloom: "less than 300,000 bits".
- summary §6: Method 1 error / corrected form = 0.97–1.03; / eq. (13) = 0.10–0.90.

**Watch out**
- Proposal §3.1 "Method 2 needs less space": true only in Bloom's bit-tested model; state it (notes §6 item 2).
- [1] prints log₂ e as 1.47; use 1.4427 (notes §6 item 5).
- Bloom's eq. (13) overestimates Method 1's error by 1/(1 − φ′) (coverage "Things the experiments contradict" item 1).

**✍️ Your text**

> _(write here)_

---

## 3. False positive analysis, optimal parameters, and comparison with the lower bound

*Purpose:* derive the rate step by step, mark each independence assumption, derive optimal k and m, and compare with n log₂(1/ε).

**Points to make**
- Assumption A1: each hash position uniform and independent.
- Pr[bit still 0] = (1 − 1/m)^(kn) ≈ e^(−kn/m).
- Assumption A2 (false): the k query bits treated as independent → ε ≈ (1 − e^(−kn/m))^k.
- Why it still works for large m: concentration of the number of zero bits.
- Optimisation: substitute p = e^(−kn/m); symmetry p ↔ 1 − p → p = 1/2 → k* = (m/n) ln 2, half the bits set.
- m = −n ln ε / (ln 2)² = log₂ e · n log₂(1/ε) ≈ 1.44 n log₂(1/ε).
- Lower bound: counting argument, 2^m · C(n + ε(u−n), n) ≥ C(u, n) → m ≥ n log₂(1/ε).
- Gap = log₂ e ≈ 1.44 (44% more); at m = jn bits: 0.6185^j vs best 0.5^j.
- Bose et al. [6]: classical formula is a strict lower bound; exact formula with Stirling numbers; counterexample n = 1, k = 2, m = 2 (5/8 vs 9/16).
- Double hashing [5]: g_i = h₁ + i·h₂ mod m; same rate asymptotically (Theorem 5.2), but only asymptotically.

**Sources**
- notes §3.1 "Step-by-step derivation (state each assumption)".
- notes §3.2 "Optimal k and m".
- notes §3.3 "Lower bound and the 1.44 factor".
- notes §3.4 "Bose et al.'s correction [6]".
- notes §3.5 "Double hashing [5]".
- [4] Sec. 2.1–2.2; [6] Sec. 1, Sec. 2 Theorem 1, Theorem 3; [5] Sec. 1, 4, 5.2; [1] eqs. (16)–(17).

**Figures**
- `exp1_fpr_vs_bits.png`: "Measured vs formula, m/n = 2..20, n = 10⁶".
- `exp2_fpr_vs_k.png`: "Rate vs k; minimum near (m/n) ln 2, half the bits set".
- `exp3_small_filters.png`: "Small filters: standard vs Bose vs measured".
- `exp4_space.png`: "Bits per item vs ε: lower bound, Bloom (1.44×), xor (1.23×)".

**Numbers to quote**
- summary §1: within 0.98% for m/n = 2..12; m/n = 8: 2.163e-02 measured vs 2.158e-02 theory.
- summary §2: m/n = 8 → k* = 6 (5.55), fill 0.528; m/n = 16 → theory k = 11, measured k = 12 (within noise), fill 0.497.
- summary §3: at m = 8, Bose = 1.26× standard, double hashing 1.48×; Bose vs simulation within 0.21%.
- summary §4: Bloom ratio 1.437–1.453 (log₂ e = 1.4427); 9.585 bits/item at ε = 1%.

**Watch out**
- [2] missing: source the bound from [4, Sec. 2.2] and say so (notes §6 item 6).
- Bose [6] is exact only under fully random hashing; not for double hashing; Christensen et al. 2010 unchecked (notes §6 item 1, notes §3.4).
- Our copy of [6] is the 2004 preprint, not the IPL 2008 version (notes §3.4).
- m/n ≥ 13 in exp1: few false positives per run → up to 11.7% noise; don't read it as a model failure.

**✍️ Your text**

> _(write here)_

---

## 4. Follow-up work: counting Bloom filters, xor filters, and a short survey of other variants

*Purpose:* explain the two focus extensions in full (with the running example), then survey the rest briefly.

**Points to make**
- Counting filters [3]: why plain bits can't delete; counters inc/dec; bit "on" iff count > 0.
- 4 bits "amply sufficient" [3]; overflow bound Pr[max ≥ 16] ≤ m(e ln 2/16)^16 ≈ 1.37e-15·m [4].
- Overflow rules: [4] stay at max but still decrement vs spec "never decrement" (implemented); trade-off: stale counters → extra false positives only, never false negatives.
- Memory 4× a Bloom filter.
- Running example step 4: remove(banana); counter 12 → 0; 9 and 15 → 1; kiwi still a false positive.
- Xor filters [8]: static set; array of ⌊1.23n⌋ + 32 f-bit fingerprints in 3 blocks; invariant XOR of 3 slots = fingerprint; query = 3 lookups + compare; rate 2^(−f).
- Construction: peel slots with one key (stack), retry with new seed on failure, assign in reverse order.
- Why 1.23: peelability threshold of random 3-partite hypergraphs.
- Running example step 5: c = 9 toy; peel banana → cherry → apple; assign B[3] = 155, B[5] = 247, B[2] = 185; kiwi rejected.
- Survey: cuckoo filters [7] (fingerprints, 2 buckets, deletion, beat Bloom for ε < 3%); binary fuse [9] (1.125× / 1.075×); learned Bloom filters [10] (model + backup filter, query-distribution dependence, sandwiching).

**Sources**
- notes §4.1 "Counting Bloom filters", §4.2 "Xor filters", §4.3 "Discussion only".
- RE "Step 4: counting filter and a deletion", "Step 5: a tiny xor filter".
- [3] Sec. 4.3; [4] Sec. 2.5 (+ footnote 2); [8] Sec. 1–3, Table 1, Algorithms 1–4; [7] Sec. 1, 3.1–3.3, 5–6, Table 2; [9] abstract, Sec. 3, Table 1; [10] Sec. 3–5.

**Figures**
- `running_3_counting.png`: "Counting filter: remove(banana)".
- `running_4_xor_peel.png`: "Xor filter: peeling (toy, c = 9)".
- `running_5_xor_assign.png`: "Xor filter: assignment in reverse order".
- `exp7_counting.png` (or keep for §5): "Counting filter: deletions, saturation, churn, memory".

**Numbers to quote**
- summary §7: after deleting 50% of 10⁶ keys, rate 0.0253% = fresh filter 0.0253% (theory 0.0251%); 0 saturated counters.
- summary §7: churn at load 6, 20 rounds: 259 saturated, 229 stale, 0 false negatives.
- summary §7: memory ratio 4.00×.
- summary §4: xor 9.8403 bits/item, rate 0.00387 vs 1/256 = 0.00391, 1.228× bound.
- summary §8: xor build 0.03 s / 0.28 s / 4.18 s for 10⁴ / 10⁵ / 10⁶ keys.

**Watch out**
- "Never decrement once saturated" is not in our copy of [3] (the 1998 conference version, not the 2000 journal version cited) (notes §6 item 4).
- The name "counting Bloom filter" is from Mitzenmacher 2002 [4, Sec. 2.5, fn. 2], not [3].
- Toy xor uses c = 9, not 35; say so in the caption (RE step 5).
- 1.13 for binary fuse: [9] gives 1.125 (3-wise) and 1.075 (4-wise); be precise about which.

**✍️ Your text**

> _(write here)_

---

## 5. Implementation and experimental results

*Purpose:* describe what you built and how you measured, then present the experiments as evidence for §2–§4.

**Points to make**
- Python package `bloomproj`: Bloom filter (bytearray, double hashing from one blake2b digest), Method 1, counting filter (4-bit, two per byte), xor filter (8-bit).
- Testing: no false negatives, formula checks, measured vs theory with fixed seeds (39 tests).
- Method: n up to 10⁶, ≥ 10⁶ non-member queries, 5 seeds, mean ± sd; numpy versions (`fast.py`) for big FPR runs, checked to match the classes exactly.
- Memory via `tracemalloc`, not `sys.getsizeof`.
- One paragraph per experiment: question → result → which theory it confirms.
- Interpretation caveat: Python timing = interpreter overhead; Bloom's bits-tested is the machine-independent measure; the C `set` is faster.
- Deviations: sizes for exp3, exp6, exp7b/c, timings; Method 1 prime table size; single keyword constructor.

**Sources**
- notes §5 "Implementation and experimental results (pointers)".
- `README.md` "Design decisions and deviations from the spec".
- summary §1–§8 and "Run time".

**Figures**
- `exp1_fpr_vs_bits.png`, `exp2_fpr_vs_k.png`, `exp3_small_filters.png`, `exp4_space.png` (if not already in §3).
- `exp5_memory_vs_set.png`: "Bloom filter vs Python set: memory, rate, time".
- `exp6_bloom_methods.png`: "Bloom's Method 1 vs Method 2" (if not in §2).
- `exp7_counting.png`: "Counting filter experiments" (if not in §4).
- `exp8_timing.png`: "Insert / reject / confirm time; xor build time".

**Numbers to quote**
- summary §5: Bloom measured 1,198,508 B vs theory 1,198,132 B (10⁶ URLs); set + keys 84–115× larger; rate 0.993–1.01% vs 1%.
- summary §5: per key at 10⁶: Bloom insert 1.84 / reject 1.46 / confirm 1.76 µs; set 0.059 / 0.060 / 0.111 µs.
- summary §8 table: Bloom 9.59, counting 38.34, Method 1 16.00, xor 9.84 bits/key.
- summary "Run time": run_all.py 330.1 s (5.5 min).

**Watch out**
- exp5 and exp8 timings come from different runs (e.g. Bloom insert 1.84 vs 1.91 µs); quote each from its own experiment.
- Don't present the set comparison as a speed claim; it's about memory and error (coverage item 5).

**✍️ Your text**

> _(write here)_

---

## 6. Discussion: real-world uses and open directions

*Purpose:* where Bloom filters are used today, what their limits are, and what remains open.

**Points to make**
- LSM-tree stores (LevelDB, RocksDB, WiredTiger; Bigtable) skip disk reads [8, Sec. 2].
- Web caching: Summary Cache [3, Sec. 4.4]; [4, Sec. 4].
- Networking [4]: resource routing (Sec. 6), packet routing / loop detection / queues (Sec. 7), measurement, IP traceback (Sec. 8), P2P / set reconciliation (Sec. 5).
- Older uses: spell checkers, weak passwords [4, Sec. 3.1]; database semi-joins [4, Sec. 3.2].
- Trade-off summary: Bloom (simple, dynamic insert, 1.44×) vs counting (deletes, 4×) vs xor (static, 1.23×) vs cuckoo (deletes, near-bound) vs binary fuse (1.125×).
- Open directions (choose and argue yourself): dynamic filters near the bound; learned filters depend on the query distribution [10]; cache/SIMD-friendly layouts (blocked Bloom filters [8, Sec. 2]).

**Sources**
- notes §4.3 "Discussion only" ("Real-world uses", "Open directions to mention").
- [4] Sec. 3–8; [8] Sec. 2; [3] Sec. 4.4; [10] Sec. 3.2.

**Figures**
- Optional: `exp4_space.png` again, or a small comparison table of your own.

**Numbers to quote**
- summary §4 and §8: bits/key — Bloom 9.59, xor 9.84 (at 1/256), counting 38.34.

**Watch out**
- Don't cite LSM stores to [4] (notes §6 item 3).
- "Open directions" is not covered by the project work; it's your own discussion (coverage §6.6).

**✍️ Your text**

> _(write here)_

---

## References

Use the proposal's list unchanged in numbering:

- [1] B. H. Bloom. Space/time trade-offs in hash coding with allowable errors. *CACM* 13(7):422–426, 1970.
- [2] L. Carter, R. Floyd, J. Gill, G. Markowsky, M. Wegman. Exact and approximate membership testers. *STOC*, 1978. *(not obtained; see papers/MISSING.txt)*
- [3] L. Fan, P. Cao, J. Almeida, A. Z. Broder. Summary cache. *IEEE/ACM ToN* 8(3), 2000. *(our copy: SIGCOMM '98 version)*
- [4] A. Broder, M. Mitzenmacher. Network applications of Bloom filters: a survey. *Internet Mathematics* 1(4), 2004.
- [5] A. Kirsch, M. Mitzenmacher. Less hashing, same performance. *Random Structures & Algorithms* 33(2), 2008.
- [6] P. Bose et al. On the false-positive rate of Bloom filters. *IPL* 108(4), 2008. *(our copy: 2004 preprint)*
- [7] B. Fan, D. G. Andersen, M. Kaminsky, M. Mitzenmacher. Cuckoo filter. *CoNEXT*, 2014.
- [8] T. M. Graf, D. Lemire. Xor filters. *ACM JEA* 25, 2020.
- [9] T. M. Graf, D. Lemire. Binary fuse filters. *ACM JEA* 27, 2022.
- [10] M. Mitzenmacher. A model for learned Bloom filters and optimizing by sandwiching. *NeurIPS*, 2018.
- If you discuss it: Christensen, Roginsky, Jimeno. A new analysis of the false positive rate of a Bloom filter. *IPL*, 2010 (not checked here).

---

## Final checklist

- [ ] All 13 figures in `report/figures/` are used or deliberately left out
      (exp1–exp8; running_1–running_5).
- [ ] Every figure caption says it is your own drawing/plot and states n, m, k or ε.
- [ ] All 7 paper-vs-proposal items in `OVERVIEW.md` §5 / `notes.md` §6 are addressed in the text.
- [ ] Missing [2] handled: lower bound cited via [4, Sec. 2.2], with a note.
- [ ] Bose / Christensen issue handled: [6] described as exact *under fully random hashing*; Christensen et al. either checked or not relied on.
- [ ] LSM-store claim cited to [8, Sec. 2], not [4].
- [ ] Counting-filter overflow rule: both variants described, implemented one named.
- [ ] Every number in the text matches `results/summary.md`.
- [ ] Every claim cites a paper number and section.
