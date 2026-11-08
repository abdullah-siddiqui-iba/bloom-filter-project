# Coverage check against docs/proposal.pdf

Every claim, planned contribution and report section in the proposal, section by
section. Status: ✅ covered, ⚠️ covered with a caveat or correction, ❌ not covered.
"notes" = `report/notes.md`, "summary" = `results/summary.md`.

## Summary (abstract)

| # | Claim / plan | Status | Where |
|---|---|---|---|
| S1 | Membership normally needs memory to store the whole set | ✅ | notes §1; exp5 (set + keys is 84–115× the Bloom filter) |
| S2 | Allowing a controlled fraction of false positives cuts memory to a few bits per element, regardless of element size | ✅ | exp5: 9.59 bits/key for both 26-char emails and 48-char URLs; exp4 |
| S3 | Method 2 (Bloom filter): bit array + k hashes, "definitely not" / "probably" | ✅ | `src/bloomproj/bloom.py`; running example steps 1–3 |
| S4 | Exposition of the two hash-coding methods | ✅ | notes §2; `method1.py`, `bloom.py`; exp6 |
| S5 | Derivation of the false positive rate | ✅ | notes §3.1 |
| S6 | Optimal choice of parameters | ✅ | notes §3.2; exp1, exp2 |
| S7 | Focus on counting Bloom filters and the xor filter | ✅ | notes §4.1–4.2; `counting.py`, `xor.py`; exp7, exp4, exp8 |
| S8 | Implement and compare them in Python | ✅ | `src/bloomproj/`, `tests/` (39 tests), exp1–8 |

## §1 Problem statement

| # | Claim / plan | Status | Where |
|---|---|---|---|
| 1.1 | Exact storage needs memory proportional to total element size | ✅ | exp5 (set + key strings grows with key length: URL vs email) |
| 1.2 | No false negatives | ✅ | tests: `test_no_false_negatives` (Bloom), `test_deletion_correctness` (counting), `test_no_false_negatives_mixed_keys` (xor), Method 1 test; exp7c: 0 false negatives |
| 1.3 | Bounded false positives ε chosen in advance | ✅ | exp5: target 1%, measured 0.99–1.01%; exp4 |
| 1.4 | Trade-off between bits/element, query time and ε | ✅ | exp4 (space vs ε), exp6 (Bloom's space/time/error), exp8 (time) |

## §2 Background and significance

| # | Claim / plan | Status | Where |
|---|---|---|---|
| 2.1 | Bloom's motivation: most lookups are non-members; hyphenation example | ✅ | notes §1, §2 (hyphenation numbers); exp6 uses n = 50,000 as in [1] |
| 2.2 | Reject time matters most; set too large for fast memory | ✅ | notes §1 |
| 2.3 | Three factors: space, reject time, allowable errors | ✅ | notes §1; exp6 measures all three |
| 2.4 | Used in LevelDB, RocksDB, Bigtable; web caching, network routing, duplicate detection [4] | ⚠️ | notes §4.3. **Citation issue:** [4] (2004) covers caching and routing but not LevelDB, RocksDB or Bigtable, and has no duplicate-detection section. The LSM claim is supported by [8, Sec. 2]. See notes §6 item 3 |
| 2.5 | Later work added deletions [3], tightened the analysis [5, 6], smaller filters [7, 8, 9] | ✅ | notes §3.4–3.5, §4 |
| 2.6 | "Every result can be checked with a short experiment" | ✅ | exp1–8 plus tests (Bose formula checked by enumeration) |

## §3 Main result and proof strategy

| # | Claim / plan | Status | Where |
|---|---|---|---|
| 3.0a | Theorem: ε ≈ (1 − e^(−kn/m))^k | ✅ | notes §3.1; exp1: within 1% for m/n ≤ 12 at n = 10^6 |
| 3.0b | Minimised at k = (m/n) ln 2, ε ≈ 0.6185^(m/n) | ✅ | notes §3.2; exp2: minimum at k = 6 for m/n = 8 (5.55), k = 11–12 for m/n = 16 (11.09) |
| 3.0c | m ≈ 1.44 n log2(1/ε), independent of element size | ✅ | exp4 (ratio 1.437–1.453); exp5 (same m for URLs and emails) |
| 3.1 | Bloom compares a conventional method and two new methods | ✅ | notes §2 |
| 3.1 | Method 1 stores short codes; rejection needs a code comparison | ✅ | `method1.py`; notes §2 |
| 3.1 | Method 2 needs less space than Method 1 for the same error rate | ⚠️ | exp6 confirms it in Bloom's bit-tested model (min S'' = 1.4427 vs Method 1's S' ≥ 1.8–2.5 at comparable T). [1, footnote 2] limits the claim to that cost model. In Python wall-clock time the two methods are similar (1.2–2.4 µs). See notes §6 item 2 |
| 3.2 | Insertion / lookup; false positive when all k bits were set by others | ✅ | running example steps 1–3 (kiwi) |
| 3.2 | Figure 1 redrawn | ✅ | `report/figures/running_1_inserts.png`, `running_2_queries.png` (own example: m = 16, k = 3) |
| 3.3 | Pr[bit = 0] = (1 − 1/m)^(kn) ≈ e^(−kn/m) | ✅ | notes §3.1 steps 1–3 |
| 3.3 | Show where independence is assumed | ✅ | notes §3.1 (A1 hashing; A2 the k bit events, which is false) |
| 3.3 | Standard formula slightly underestimates for small filters [6] | ✅ | exp3: up to 1.26× at m = 8; notes §3.4 |
| 3.4 | Optimal k, half the bits are 1 | ✅ | exp2 fill ratio 0.528 / 0.497 at the optimal integer k |
| 3.4 | Lower bound n log2(1/ε) [2]; Bloom uses 44% more | ⚠️ | notes §3.3; exp4. [2] unavailable, so the derivation is from [4, Sec. 2.2] |

## §4 Follow-up work

| # | Claim / plan | Status | Where |
|---|---|---|---|
| 4.1 | Carter et al. [2]: about n log2(1/ε) bits are necessary | ⚠️ | Source not available (papers/MISSING.txt); bound taken from [4, Sec. 2.2] |
| 4.2 | Counting Bloom filters [3] allow removal; introduced for cache summaries | ✅ | notes §4.1; `counting.py`; exp7. Name from Mitzenmacher 2002 [4, Sec. 2.5 fn. 2] |
| 4.3 | Kirsch–Mitzenmacher [5]: two hashes simulate k with the same asymptotic error | ✅ | notes §3.5; used in `hashing.py`; exp1 (n = 10^6 matches); exp3 shows the guarantee is only asymptotic (1.48× at m = 8) |
| 4.4 | Bose et al. [6] gave the exact false positive rate | ⚠️ | Exact for the independent-hash model (checked by enumeration and simulation, exp3), but not for double-hashed filters. Christensen et al. (2010) not available to check. See notes §6 item 1 |
| 4.5 | Cuckoo filters [7]: fingerprints, deletion | ✅ (discussion) | notes §4.3 |
| 4.6 | Xor [8] ≈ 1.23 and binary fuse [9] ≈ 1.13 times the bound; Bloom 1.44; static sets | ✅ | notes §4.2–4.3; exp4 measures xor at 1.228 (8-bit). [9]: 1.125 for 3-wise, 1.075 for 4-wise |
| 4.7 | Mitzenmacher [10]: learned Bloom filters (model + backup filter) | ✅ (discussion) | notes §4.3 |
| 4.8 | Focus: counting [3] and xor [8]; cuckoo, binary fuse, learned in discussion only | ✅ | implemented: `counting.py`, `xor.py`; discussion only: notes §4.3 |

## §5 Scope and planned contributions

| # | Planned contribution | Status | Where |
|---|---|---|---|
| 5.1 | Problem, Bloom's motivation, two methods in modern notation | ✅ | notes §1–2 (notation table) |
| 5.2 | Derive FPR, optimal k and m in full, stating independence | ✅ | notes §3.1–3.2 |
| 5.3 | Explain the lower bound and the 1.44 factor | ✅ | notes §3.3; exp4 |
| 5.4 | Counting filters including counter overflow | ✅ | notes §4.1; exp7b (saturation vs load, matches the binomial tail), exp7c (churn) |
| 5.5 | Xor filter construction and query | ✅ | notes §4.2; running example step 5 (peeling + assignment figures) |
| 5.6 | Implement Bloom (double hashing [5]), counting, xor in Python | ✅ | `src/bloomproj/`; plus Bloom's Method 1 (`method1.py`) |
| 5.7 | Compare measured FPR and memory with theory | ✅ | exp1–4 (FPR), exp5 (memory: measured within 0.4% of m/8 bytes at n ≥ 10^5; +370 bytes of object overhead) |
| 5.8 | ...and against Python's built-in set | ✅ | exp5 (memory via tracemalloc, FPR, timing) |
| 5.9 | Running example throughout | ✅ | `report/running_example.md` |
| 5.10 | Redraw all figures in my own notation | ✅ | `report/figures/running_*.png` (own example); experiment figures are original plots |

## §6 Planned report structure

| # | Report section | Status | Supporting material |
|---|---|---|---|
| 6.1 | Introduction: membership problem, motivation, history, main result | ✅ | notes §1 |
| 6.2 | Bloom's two methods; insertion and lookup | ✅ | notes §2; running example 1–3; exp6 |
| 6.3 | False positive analysis, optimal parameters, lower bound | ✅ | notes §3; exp1–4 |
| 6.4 | Follow-up: counting, xor, short survey | ✅ | notes §4; running example 4–5; exp7 |
| 6.5 | Implementation and experimental results | ✅ | notes §5; results/summary.md; report/figures/exp1–8 |
| 6.6 | Discussion: real-world uses and open directions | ✅ | notes §4.3 (uses, open directions) |

Report prose itself: ❌ not written, by design (Stage 4 says do not write it).

## Not covered

- [2] Carter et al. 1978: paper not obtained. Its lower bound is covered from [4].
- Christensen, Roginsky and Jimeno (2010): not in papers/, so the critique of [6] could
  not be checked.
- Report prose (intentionally).

## Things the experiments contradict or qualify

1. **Bloom's eq. (13) for Method 1 overestimates the error** by a factor 1/(1 − φ').
   Measured / eq. (13) = 0.10–0.90; measured / corrected form 2^(−(c−1))(1−φ')/φ' =
   0.97–1.03 (exp6, summary §6). This concerns [1], not the proposal, but the derivation
   in the report should use the corrected count.
2. **"Bose et al. gave the exact rate"**: exact only under independent hashing. With the
   double hashing the proposal plans to use [5], small filters are worse still (exp3:
   1.48× the standard formula at m = 8, vs 1.26× for Bose's formula).
3. **"Method 2 needs less space than Method 1"**: true in Bloom's bit-count model (exp6
   left panels). In wall-clock Python time the reject times differ by under 1 µs and are
   dominated by interpreter overhead (exp6 middle panels, exp8). This is consistent with
   [1, footnote 2].
4. **Counting filters vs plain filters**: no contradiction at normal load (exp7a:
   identical FPR, 0 saturated counters). The spec's "never decrement once saturated"
   rule leaves stale counters under heavy churn (exp7c: 229 of 259 saturated counters
   stale after 20 rounds at load 6). It never caused a false negative.
5. **Python set vs Bloom filter time**: the proposal implies the comparison is about
   memory and FPR. In this pure-Python implementation the set is ~16–31× *faster* per
   operation (exp5, exp8). Report this so the comparison is not read as a speed claim.
