# Project overview: Bloom filters (read me first)

> **This is a guide for you, not text to submit.** It explains what is in this project,
> what was built and what the experiments found. Write the course report in your own words.
> Use `report/REPORT_SKELETON.md` as the outline for it.
> Paper numbers [1]–[10] are the reference list in `docs/proposal.pdf`; the PDFs are in `papers/`.
> Every number below is copied from `results/summary.md` (which is generated from the CSVs in `results/`).

---

## 1. What the project is about

**The problem.** You have a large set S of n items (say, a million blocked URLs) and you
want to answer "is x in S?" quickly. Storing S exactly costs memory proportional to the
items themselves: long URLs cost a lot.

**Bloom's idea (1970) [1].** Allow a small, controlled error in one direction only:
- If x is in S, always answer "yes" (no false negatives).
- If x is not in S, usually answer "no", but sometimes wrongly "yes" (a *false
  positive*), with probability at most ε that you choose in advance.

In exchange, memory drops to a few bits per item, **no matter how long the items are**.
Bloom was thinking of a hyphenation program: most words follow simple rules and only a
small list of exceptions lives on a slow disk. A quick in-memory test that says "definitely
not an exception" for most words saves almost all the disk reads; an occasional wrong "maybe"
costs only one wasted disk read.

**The Bloom filter (Bloom's "Method 2").** An array of m bits, all 0, and k hash
functions. To add x, set the k bits h₁(x)…h_k(x) to 1. To query z, check its k bits: any 0
means "definitely not in S"; all 1 means "probably in S". A false positive happens when
other items have already set all k of z's bits.

**The main result.** With n items in m bits and k hashes, the false positive rate is about
ε ≈ (1 − e^(−kn/m))^k. It is smallest at k = (m/n) ln 2 (then half the bits are 1), and a
target ε needs about m ≈ 1.44 · n · log₂(1/ε) bits. The best any structure can do is about
n · log₂(1/ε) bits, so Bloom filters use about 44% more space than necessary. That gap
drives most of the follow-up work.

---

## 2. What was built

All code is in `src/bloomproj/`. Each structure has tests in `tests/` (39 tests, all passing).

| Structure | What it does | File | Paper |
|---|---|---|---|
| **Bloom filter** | The standard filter: m bits in a `bytearray`, k positions per key. Instead of k separate hash functions it uses *double hashing*, g_i(x) = h₁(x) + i·h₂(x) mod m, with h₁ and h₂ cut from one blake2b hash. It can be built from (n, ε) or from (m, k) directly. | `bloom.py`, `hashing.py` | [1], [5] |
| **Bloom's Method 1** | Bloom's other method: a hash table whose cells store a short c-bit *code* of each item instead of the item. Rejecting a non-member needs only code comparisons. Built so Method 1 and Method 2 can be compared the way Bloom did. | `method1.py` | [1] |
| **Counting Bloom filter** | Replaces each bit with a 4-bit counter (two per byte), so items can be *deleted*: adding increments the k counters, removing decrements them. Counters stop at 15 (saturate) and are never decremented after that; the number of saturated counters is tracked. | `counting.py` | [3], [4] |
| **Xor filter** | A newer filter for sets that don't change. It stores an 8-bit fingerprint table of about 1.23n + 32 slots, built by a "peeling" process so that, for every item, the XOR of its three slots equals its fingerprint. A query computes that XOR and compares. It uses less space than a Bloom filter. | `xor.py` | [8] |

Helpers:
- `formulas.py`: all closed-form formulas (optimal m and k, the standard rate, Bose et al.'s exact rate [6], the lower bound).
- `fast.py`: numpy versions of the filters for the very large experiments; tests check they give exactly the same bits and answers as the classes.
- `workloads.py`: seeded key generators (random integers, URL-like and email-like strings).

---

## 3. How to run it and where the outputs go

Full instructions are in `README.md`. In short, from the project folder:

```bash
.venv/bin/python -m pytest                    # 39 tests, a few seconds
.venv/bin/python experiments/run_all.py       # all 8 experiments, about 5.5 minutes
.venv/bin/python experiments/running_example.py   # redraws the running-example figures
```

- `results/*.csv`: raw numbers, one file per experiment.
- `results/figures/` and `report/figures/`: the charts (the report copy is the one to use).
- `results/summary.md`: the key numbers, regenerated on every run.
- `report/notes.md`: derivations and explanations with paper citations.
- `report/running_example.md`: the small worked example (m = 16, k = 3, keys apple, banana, cherry).
- `report/coverage.md`: every proposal claim checked against the work.

---

## 4. What the experiments found

All experiments use 5 random seeds and plot the mean with error bars.

### Experiment 1: does the false positive rate match the formula?
**Question:** at the best k, does the measured rate follow (1 − e^(−kn/m))^k as bits per item go from 2 to 20?
**Answer:** yes. At n = 10⁶ with 10⁶ test queries, measured/theory stays within 0.98% for m/n = 2..12
(e.g. m/n = 8: 2.163e-02 measured vs 2.158e-02 theory). For m/n = 13..20 the rate is so low that
only about 70–500 false positives occur per run, so the noise is larger (up to 11.7%).

![exp1](figures/exp1_fpr_vs_bits.png)

### Experiment 2: is the best k really (m/n) ln 2, with half the bits set?
**Answer:** yes. At m/n = 8, (m/n) ln 2 = 5.55 and the minimum is at k = 6 both in theory and
measured, with 0.528 of the bits set. At m/n = 16 (11.09) the theory minimum is k = 11 (fill 0.497)
and the measured minimum is k = 12; the two differ by less than the noise (4.642e-04 vs 4.572e-04).

![exp2](figures/exp2_fpr_vs_k.png)

### Experiment 3: does the standard formula underestimate for small filters?
**Answer:** yes. Bose et al.'s exact formula [6] matches simulation with independent hashes
within 0.21%. At m = 8 bits (n = 2, k = 3) the true rate is 1.26× the standard formula, and
with double hashing it is 1.48×. By m = 512 the differences almost vanish.

![exp3](figures/exp3_small_filters.png)

### Experiment 4: how close to the lower bound are Bloom and xor filters?
**Answer:** the Bloom filter uses 1.437 to 1.453 times the lower bound log₂(1/ε) bits per item
(theory: log₂ e = 1.4427); at ε = 1% that is 9.585 bits per item. The 8-bit xor filter uses
9.8403 bits per item at a measured rate of 0.00387 (theory 1/256 = 0.00391), i.e. 1.228× the bound.

![exp4](figures/exp4_space.png)

### Experiment 5: Bloom filter vs Python's built-in set, with realistic keys
**Answer:**
- *Memory:* the Bloom filter (ε = 1%) measured with `tracemalloc` is within a few hundred bytes of
  the formula's m/8 bytes (e.g. 1,198,508 vs 1,198,132 bytes for 10⁶ URLs).
- *Set size:* the set plus its key strings is 84× (emails) to 115× (URLs) larger.
- *Accuracy:* the measured false positive rate is 0.993%–1.01% against the 1% target; the set has 0.
- *Speed:* the set is much faster in Python, because it is written in C: per key at n = 10⁶,
  Bloom insert 1.84 µs vs set 0.059 µs; reject 1.46 vs 0.060 µs; confirm 1.76 vs 0.111 µs.

![exp5](figures/exp5_memory_vs_set.png)

### Experiment 6: Bloom's own comparison of Method 1 and Method 2
**Question:** for the same allowable error, which method needs less space and fewer bit tests to reject?
**Answer:** with n = 50,000 (Bloom's hyphenation size), Method 2 reaches its smallest space
S = 1.4427 at half the bits set, testing 1.73 bits per rejection (P = 1/16) or 1.97 (P = 1/256).
Method 1's smallest S is 2.500 (P = 1/16) and 1.806 (P = 1/256). For Bloom's example (P = 1/16) Method 2 needs
288,542 bits, matching his "less than 300,000 bits" (formula 288,539). In Python wall-clock time,
though, the two methods take about the same time per rejection (1.2–2.4 µs).

![exp6](figures/exp6_bloom_methods.png)

### Experiment 7: counting Bloom filter
**Answer:**
- *Deletion works:* after deleting 50% of 10⁶ keys, the rate is 0.0253%, identical to a fresh
  filter built from the remaining keys (theory 0.0251%), in every run.
- *Saturation is rare at normal load:* no saturated counters at the optimal load; the fraction that
  saturates at higher loads matches the binomial prediction (e.g. load 6: 1.40e-03 measured and predicted).
- *Stuck counters under heavy churn:* in a deliberately overloaded filter, after 20 rounds of
  delete-and-insert there are 259 saturated counters, 229 of them "stale" (their true count fell below 15).
  There were still 0 false negatives.
- *Memory:* exactly 4.00× a plain Bloom filter.

![exp7](figures/exp7_counting.png)

### Experiment 8: timing of all structures
**Answer (µs per key at n = 10⁶, pure Python except the set):**

| structure | insert | reject non-member | confirm member | bits/key |
|---|---|---|---|---|
| Bloom | 1.91 | 1.52 | 1.84 | 9.59 |
| counting | 2.79 | 1.95 | 2.30 | 38.34 |
| Method 1 | 1.35 | 1.46 | 1.36 | 16.00 |
| set | 0.07 | 0.05 | 0.04 | — |
| xor | 4.18 (build/n) | 1.75 | 1.77 | 9.84 |

Xor construction takes 0.03 s, 0.28 s and 4.18 s for 10⁴, 10⁵ and 10⁶ keys. In Python, every filter
costs about the same per query because interpreter overhead dominates; the memory column is the real difference.

![exp8](figures/exp8_timing.png)

---

## 5. Where the papers disagree with your proposal

Your rule was "the papers are right". Each item says what to change in the report.
Details are in `report/notes.md` §6 and `report/coverage.md`.

1. **"Bose et al. [6] gave the exact false positive rate"** (proposal §4).
   Their formula is exact only when every hash position is independent; it was verified here by
   brute-force enumeration and by simulation. Your filter uses double hashing [5], for which it is
   not exact, and small filters do worse still (exp 3: 1.48× vs 1.26×).
   *Change:* say they gave an exact formula *under the fully random hashing model*, and that the
   classical formula is a strict lower bound. A later critique (Christensen et al., 2010) is often
   cited against [6]; it is not in `papers/` and was **not** checked.
2. **"The paper shows [Method 2] needs less space than Method 1"** (proposal §3.1).
   True in Bloom's cost model, where time is counted in bits tested (exp 6). Bloom's own footnote 2
   says it "may no longer hold" on real hardware, and Python wall-clock times are similar.
   *Change:* state the cost model when you make the claim.
3. **LevelDB, RocksDB and Bigtable cited to [4]** (proposal §2).
   [4] is from 2004 and doesn't mention them, and it has no "duplicate detection" section.
   *Change:* cite [8, Sec. 2] for the LSM-store claim; keep [4] for web caching and routing.
4. **Counting-filter overflow rule** (spec; proposal §5 "counter overflow").
   "Never decrement once saturated" is not in our copy of [3] (the 1998 conference version, not the
   2000 journal version you cite). [4, Sec. 2.5] describes a different rule: stay at the maximum,
   but keep decrementing. The project implements the spec's rule.
   *Change:* describe both rules and say which one you implemented. Also: the name
   "counting Bloom filter" comes from Mitzenmacher 2002 [4, Sec. 2.5, footnote 2], not from [3].
5. **The lower bound is cited to [2]** (proposal §3.4, §4). [2] could not be downloaded.
   *Change:* cite the derivation from [4, Sec. 2.2] (you can still name Carter et al. as the original).
6. **Bloom's eq. (13) for Method 1 overestimates the error** by a factor 1/(1 − φ′); the corrected
   form matches measurements within about 3% (exp 6). This is about [1], not your proposal, but use
   the corrected form if you derive Method 1's error.
7. **Typo in [1]:** it prints log₂ e = 1.47; the correct value is 1.4427. Your proposal already uses 1.44.

Confirmed as written: the 1.23 (xor) and 1.13 (binary fuse) factors agree with [8] and [9]
([9] gives 1.125 for the 3-wise version and also 1.075 for a 4-wise version).

---

## 6. Where the implementation departs from the spec

- **Constructors:** one constructor taking keywords, `BloomFilter(m=…, k=…)` or
  `BloomFilter(n_expected=…, fp_rate=…)`, rather than two separate ones.
- **Method 1 table size:** rounded up to a prime, so the probe sequence can reach every cell.
- **Big false-positive experiments** use the numpy versions in `fast.py` (tested to match the classes
  exactly); memory and timing experiments use the real classes.
- **Experiment sizes:** n = 10⁶ with 10⁶ queries and 5 seeds everywhere, except experiment 3 (tiny
  filters, on purpose), experiment 6 (n = 50,000, Bloom's hyphenation size), experiments 7b/7c
  (deliberately overloaded filters so counters saturate) and the timings (10⁵ lookups).
- **Running example xor filter:** 9 slots instead of the formula's 35, so the figure is readable
  (stated in `running_example.md`).

---

## 7. What is still left for you

- **Write the report** in your own words. Start from `report/REPORT_SKELETON.md`.
- **Open directions** for the discussion section: `notes.md` §4.3 lists candidates (dynamic filters
  near the bound, learned filters' dependence on the query distribution [10], cache/SIMD layouts),
  but choosing and arguing them is yours.
- **Decide how to handle the missing [2]** (Carter et al.): cite via [4, Sec. 2.2], or get the paper
  through the IBA library and check it yourself.
- **Decide about Christensen et al. (2010)**: either get the paper and check its critique of [6], or
  avoid calling [6]'s formula "the exact rate" without qualification.
- **Fix the proposal wording** listed in section 5 above wherever it reappears in the report.
