# Bloom filters: Space/Time Trade-offs in Hash Coding with Allowable Errors

Course project, Algorithms (Fall 2026): an exposition of Bloom (1970) and follow-up
work, with Python implementations and experiments. The spec is `docs/proposal.pdf`;
paper numbers [1]–[10] follow its reference list and match the files in `papers/`.

## Layout

```
docs/proposal.pdf        project proposal (the spec)
papers/                  reference papers 01-10 (02 missing, see papers/MISSING.txt)
src/bloomproj/           the package
  bloom.py               BloomFilter (Bloom's Method 2) with double hashing [5]
  method1.py             HashCodeTable (Bloom's Method 1) [1]
  counting.py            CountingBloomFilter, 4-bit saturating counters [3, 4]
  xor.py                 XorFilter, 8-bit fingerprints [8]
  hashing.py             key encoding, blake2b hashing, double hashing
  formulas.py            closed forms: optimal m/k, standard FPR, Bose et al. exact FPR [6], bounds
  fast.py                numpy versions used by the large experiments (tested to agree with the classes)
  workloads.py           seeded key generators (random ints, URL-like and email-like strings)
tests/                   pytest suite
experiments/             one script per experiment, run_all.py, make_summary.py, running_example.py
results/                 CSV per experiment, figures/ (PNG), summary.md (key numbers)
report/                  notes.md, running_example.md, coverage.md, figures/ (final figures)
```

## Setup

Python 3.11 or newer. The only dependencies are numpy, matplotlib, pandas and pytest.

```bash
cd "Bloom Filter Project"
python3 -m venv .venv            # this machine: /opt/homebrew/bin/python3.15 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Run

```bash
.venv/bin/python -m pytest                      # all tests (~5 s)
.venv/bin/python experiments/run_all.py         # all 8 experiments, figures, summary (~6 min)
.venv/bin/python experiments/exp3_small_filters.py   # any single experiment
.venv/bin/python experiments/running_example.py # running-example figures in report/figures/
```

`run_all.py` writes `results/<experiment>.csv`, `results/figures/<experiment>.png`,
copies the figures to `report/figures/`, and writes `results/summary.md` (including the
time each experiment took).

## Using the package

```python
import sys; sys.path.insert(0, "src")
from bloomproj import BloomFilter, CountingBloomFilter, XorFilter, HashCodeTable

bf = BloomFilter(n_expected=1_000_000, fp_rate=0.01)   # m = -n ln eps / (ln 2)^2, k = (m/n) ln 2
bf = BloomFilter(m=8_000, k=6)                         # or give m and k directly
bf.add("https://example.com/x"); "https://example.com/x" in bf
bf.estimated_fp_rate(); bf.fill_ratio; bf.memory_bits

cbf = CountingBloomFilter(m=8_000, k=6); cbf.add(42); cbf.remove(42); cbf.saturated_counters
xf = XorFilter(["a", "b", "c"]); "a" in xf
m1 = HashCodeTable(n_cells=2_000, code_bits=8); m1.add(b"key"); m1.probe_cost(b"other")
```

Keys can be `str`, `bytes` or `int`. All structures take a `seed` (default 0).

## Design decisions and deviations from the spec

- **Hashing.** h1, h2 = the two 64-bit halves of one 16-byte blake2b digest. The seed is
  passed as the blake2b salt. Keys are tagged by type before hashing, so `"1"`, `b"1"`
  and `1` are different keys. Positions are (h1 + i·h2) mod m, i = 0..k−1, exactly as
  in [5, Sec. 5.2]; as in [5], positions may repeat.
- **Constructors.** One `__init__` handles both forms, by keyword:
  `BloomFilter(m=..., k=...)` or `BloomFilter(n_expected=..., fp_rate=...)`.
  k is rounded to the nearest integer and m is rounded up.
- **`estimated_fp_rate()`** returns fill_ratio^k, an estimate from the filter's current
  state. The formula (1 − e^(−kn/m))^k is in `formulas.standard_fp_rate`.
- **Method 1.** The number of cells is rounded up to a prime so that the double-hashing
  probe sequence visits every cell. Codes have their first bit forced to 1 to mark
  occupied cells, as in [1].
- **Counting filter.** Saturating counters never decrement, as the spec asks. This rule
  is not in our copy of [3]; [4, Sec. 2.5] describes a different variant (see
  `report/notes.md` §4.1). `remove()` raises `KeyError` for keys that are definitely absent.
- **Xor filter.** The three blocks and multiply-shift reduction follow [8, Table 1 and
  Sec. 4]. The fingerprint is one byte of the same blake2b digest. Peeling uses a FIFO
  queue and the (count, xor-of-ids) set representation from [8, Sec. 3.2]. Retries use
  seed + 1, seed + 2, ... (at most 100). Duplicate keys are ignored.
- **Vectorised helpers (`fast.py`).** The pure-Python classes are too slow for
  10^6 keys × 10^6 queries × 5 seeds × many settings within 10 minutes. The FPR
  experiments therefore use numpy versions that compute the *same* hashes, bits and
  answers; `tests/test_fast.py` checks they agree exactly. Memory and timing
  measurements (experiments 5, 6, 8) use the classes.
- **Experiment sizes.** Every FPR measurement uses ≥ 10^6 non-member queries per seed and
  5 seeds. n = 10^6 everywhere except:
  - experiment 3 (small filters, m ≤ 512 by design);
  - experiment 6 (n = 50,000, the size of Bloom's hyphenation exception list [1]);
  - experiment 7b/7c (overloaded filters, chosen to make saturation happen);
  - timing samples use 10^5 lookups.
- **Toy xor filter** in the running example uses c = 9 slots instead of
  ⌊1.23·3⌋ + 32 = 35, for readability (stated in `report/running_example.md`).
