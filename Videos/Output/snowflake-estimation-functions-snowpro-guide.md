# Snowflake Estimation (Approximate) Functions — SnowPro Core Study Guide

> **The four families:** Cardinality → Similarity → Frequency → Percentile
> **Memory hook for the order:** *"Careful Snowflakes Fall Precisely"* (**C-S-F-P**)
> **Memory hook for the algorithms:** *"Huge Mice Save Time"* (**H**yperLogLog · **M**inHash · **S**pace-Saving · **t**-Digest)
>
> Built from the four slides you're studying (Tom Bailey Courses deck) plus Snowflake's official documentation, with corrections/annotations added where the slides simplified something or an exam-relevant detail was missing.

---

## Table of Contents

1. [Why This Topic Exists](#1-why-this-topic-exists-exam--real-world)
2. [The Big Picture](#2-the-big-picture)
3. [Cardinality Estimation — HyperLogLog](#3-cardinality-estimation--hyperloglog-hll)
4. [Similarity Estimation — MinHash](#4-similarity-estimation--minhash)
5. [Frequency Estimation — Space-Saving](#5-frequency-estimation--space-saving-approx_top_k)
6. [Percentile Estimation — t-Digest](#6-percentile-estimation--t-digest-approx_percentile)
7. [The ACE Pattern (and MinHash's Exception)](#7-the-universal-pattern-ace--why-minhash-breaks-it)
8. [Master Comparison Table](#8-master-comparison-table)
9. [Numbers Worth Memorizing](#9-numbers-worth-memorizing-quick-revision)
10. [Common Misconceptions](#10-common-misconceptions)
11. [Exam Traps — Consolidated](#11-exam-traps--consolidated)
12. [Practice Questions](#12-practice-questions)
13. [Sources](#13-sources)

---

## 1. Why This Topic Exists (Exam + Real World)

**Exam angle:** Estimating Functions is its own line item in the SnowPro Core exam domain guide. Questions here are usually narrow and factual — *which algorithm powers which function, what's the function family called, what does a parameter do, what's the boundary/limit.* You are very unlikely to be asked to hand-compute a HyperLogLog register. You ARE likely to be asked "which function returns state without a final estimate" or "what's the max value of k."

**Real-world angle:** Every one of these four families exists because computing the *exact* answer gets expensive at scale:

| Exact operation | Gets expensive because... | Approximate replacement |
|---|---|---|
| `COUNT(DISTINCT col)` | Has to track every unique value seen | `APPROX_COUNT_DISTINCT()` |
| Jaccard similarity via `INTERSECT`/`UNION` | Has to materialize both sets fully | `APPROXIMATE_SIMILARITY()` |
| `GROUP BY ... ORDER BY COUNT(*) DESC LIMIT k` | Has to group and sort *everything* | `APPROX_TOP_K()` |
| `PERCENTILE_CONT()` / full sort | Has to sort the entire data set | `APPROX_PERCENTILE()` |

Every single function in this guide is the same trade: **give up a small, bounded amount of accuracy, get back a large amount of speed and memory savings.** That trade-off is the one idea the exam keeps testing from different angles — remember it and half the "why would you use this" questions answer themselves.

---

## 2. The Big Picture

| # | Question it answers | Snowflake's name for it | Algorithm underneath | "Give me the answer directly" function |
|---|---|---|---|---|
| 1 | How many **distinct** values? | Cardinality Estimation | HyperLogLog (HLL) | `HLL()` / `APPROX_COUNT_DISTINCT()` |
| 2 | How **similar** are 2+ sets? | Similarity Estimation | MinHash | `APPROXIMATE_SIMILARITY()` |
| 3 | What are the **most frequent** values? | Frequency Estimation | Space-Saving | `APPROX_TOP_K()` |
| 4 | What value sits at the **Nth percentile**? | Percentile Estimation | t-Digest | `APPROX_PERCENTILE()` |

**Gotcha #0 (context, not detail):** All four families are *aggregate functions* (three of the four also work as *window functions* — `MINHASH`, `APPROX_TOP_K` support `OVER()`; check current docs before assuming any specific one does or doesn't). None of them are scalar row-by-row functions — they always summarize a set of rows into an approximate answer.

---

## 3. Cardinality Estimation — HyperLogLog (HLL)

### 3.1 What it's trying to teach you
`COUNT(DISTINCT col)` is exact but has to remember every unique value it has ever seen — for a billion-row column, that's a lot of memory and a lot of shuffling. HyperLogLog answers "roughly how many distinct values?" using a fixed, tiny amount of memory, regardless of how many rows you throw at it.

### 3.2 Why this feature exists
Distinct-count queries (unique visitors, unique IPs, unique customers) are extremely common in analytics, and they're one of the most expensive aggregate operations to compute exactly at scale. HLL gives near-real-time answers to a question that would otherwise require a slow, memory-heavy exact computation.

### 3.3 How it works internally (plain English)
1. Every input value is hashed into a 64-bit number.
2. The top 12 bits of that hash pick one of **4,096 "sub-streams" (buckets)** — like sorting each value into one of 4,096 bins.
3. Within each bucket, HLL just remembers **one number**: the longest run of leading zeros seen so far in that bucket's hash values.
4. Longer leading-zero runs are exponentially rarer, so the *biggest* leading-zero run seen across all buckets lets you back-calculate roughly how many distinct items must have been hashed to produce it.
5. Averaging this estimate across all 4,096 buckets cancels out most of the noise from any single bucket.

```
Raw values ──► hash (64-bit) ──► top 12 bits pick 1-of-4096 buckets
                                        │
                                        ▼
                         each bucket keeps ONE number:
                         "longest leading-zero run seen"
                                        │
                                        ▼
                    combine all 4096 bucket values ──► estimated distinct count
```

### 3.4 The function family

| Function | What it does |
|---|---|
| `HLL(expr)` | Returns the final estimated distinct count directly. **Alias: `APPROX_COUNT_DISTINCT()`** — these are literally the same function, not just similar. |
| `HLL_ACCUMULATE(expr)` | Skips the final estimate — returns the raw HLL **state** at the end of aggregation. |
| `HLL_COMBINE(state)` | Merges two or more HLL states into one combined state. |
| `HLL_ESTIMATE(state)` | Turns a state (from `ACCUMULATE` or `COMBINE`) into the final estimated count. |
| `HLL_EXPORT(state)` | Converts a binary HLL state into an `OBJECT` (so it can be printed/serialized as JSON). |
| `HLL_IMPORT(object)` | Converts that `OBJECT` back into the internal binary state. |

`HLL_ESTIMATE(HLL_ACCUMULATE(x))` is mathematically equivalent to `HLL(x)` — just split into two steps so the intermediate state can be stored, moved, or merged first.

### 3.5 Code walkthrough (from your slide)

```sql
-- Approximate: fast
SELECT APPROX_COUNT_DISTINCT(L_ORDERKEY) FROM LINEITEM;
-- Output: 1,491,111,415        Execution time: 44 seconds

-- Exact: slow
SELECT COUNT(DISTINCT L_ORDERKEY) FROM LINEITEM;
-- Output: 1,500,000,000        Execution time: 4 minutes 20 seconds
```

Relative error here: `(1,500,000,000 − 1,491,111,415) / 1,500,000,000 ≈ 0.59%` — comfortably inside HLL's documented average error band (see 3.6), for roughly a **6× speedup**.

### 3.6 Implementation numbers (exam gold — memorize these)

- **Average relative error: 1.62338%** — for a true `COUNT(DISTINCT)` of 1,000,000, HLL typically lands between **983,767 and 1,016,234**.
- Formula: `sqrt(3·ln(2) − 1) / sqrt(2^precision)`, with `precision = 12` fixed → `2^12 = 4096` buckets.
- Memory footprint: up to **4,096 bytes per aggregation group** (dense format), but Snowflake uses a space-optimized **sparse** representation for small cardinalities, which can shrink this down to **~32 bytes per group**.
- If total memory is exceeded (huge cardinality × huge number of groups), Snowflake **spills to temp/disk** and keeps going — it doesn't fail the query.
- `HLL_EXPORT`/`HLL_IMPORT` exist because the *internal binary state format may change between Snowflake versions* — export to a stable JSON `OBJECT` format for long-term storage or moving state outside Snowflake.

### 3.7 Real-world example
A daily-active-users pipeline: run `HLL_ACCUMULATE(user_id)` grouped by day, `HLL_EXPORT` the state into a small summary table. Weeks or months later, `HLL_IMPORT` + `HLL_COMBINE` + `HLL_ESTIMATE` those daily states to get weekly/monthly/yearly unique-user counts — **without ever re-scanning the raw event data.**

### 3.8 Edge cases & gotchas
- `HLL()` and `APPROX_COUNT_DISTINCT()` are **the same function** (alias), not two different implementations — trick-question bait.
- `HLL(col1, col2, ...)` supports multiple expressions, approximating `COUNT(DISTINCT col1, col2, ...)` — the combination of columns is treated as the "value" being counted.
- `DISTINCT` can appear inside the call (`HLL(DISTINCT col)`) but is redundant — HLL already estimates *distinct* values by definition.
- Precision is **fixed at 12** in the current implementation — it isn't a tunable parameter you pass in.
- On small/skewed data, the sparse format keeps memory tiny; you don't need to reason about dense vs. sparse yourself — Snowflake picks automatically.

### 3.9 Common misconceptions
- *"HLL and APPROX_COUNT_DISTINCT are different algorithms you'd choose between."* No — one is an alias of the other.
- *"The accumulate/estimate split functions are a completely different algorithm."* No — same HyperLogLog math, just exposing the intermediate state so you can store/merge it instead of always going straight from raw rows to a final number.

### 3.10 Exam traps
- Naming which algorithm: **HyperLogLog**, not "HyperLog" or "LogLog" alone.
- The error percentage: commonly tested as "~1.6%" or the exact figure 1.62338%.
- Knowing `HLL_EXPORT`/`HLL_IMPORT` convert **BINARY ↔ OBJECT**, not "binary ↔ CSV" or similar.
- Recognizing that `HLL_ACCUMULATE` "skips the final estimation step" — exact phrase pattern reused for every `_ACCUMULATE` function in this whole topic.

---

## 4. Similarity Estimation — MinHash

### 4.1 What it's trying to teach you
The classic way to measure how similar two sets are is the **Jaccard index**: `J(A,B) = |A ∩ B| / |A ∪ B|`. Computing that exactly means fully materializing the intersection and union — expensive for large tables. MinHash estimates `J(A,B)` **without ever computing the intersection or union.**

### 4.2 Why this feature exists
Comparing customer lists, comparing two versions of a dataset, deduplication candidates, "how much overlap does this new batch have with the old one" — all Jaccard-similarity problems that don't need an exact answer, just a fast, close one.

### 4.3 How it works internally (plain English)
1. Pick `k` different hash functions.
2. For a set `A`, run all `k` hash functions across every element of `A`, and for each hash function keep only the **minimum** value produced — that gives a `k`-length array called the **MinHash state**.
3. Do the same for set `B`.
4. Compare the two arrays position-by-position: the **fraction of positions where they agree** is your estimate of the Jaccard index.

Why this works (the underlying math, worth knowing conceptually): for any single hash function, the probability that `A` and `B` produce the *same* minimum value is exactly `J(A,B)`. One hash function alone is too noisy (it can only ever say "match" or "no match" — 1 or 0). Averaging across `k` independent hash functions is what turns that noisy coin-flip into a usable estimate — **which is exactly why `k` matters so much** (see 4.6).

```
Set A ──► k hash functions ──► keep min of each ──► MinHash_A (array of length k)
Set B ──► k hash functions ──► keep min of each ──► MinHash_B (array of length k)

Similarity ≈ (# positions where MinHash_A and MinHash_B agree) / k
```

### 4.4 The function family

| Function | What it does |
|---|---|
| `MINHASH(k, expr)` | Returns a MinHash **state** (array of length `k`) for the input set — this is always a state, never a final similarity number by itself. |
| `MINHASH_COMBINE(state)` | Merges two or more MinHash states into one (e.g., combining per-partition states into one whole-table state). |
| `APPROXIMATE_SIMILARITY(state)` **(alias: `APPROXIMATE_JACCARD_INDEX`)** | Takes one or more MinHash states and returns the estimated Jaccard similarity — a float between **0.0 and 1.0**. |

### 4.5 Code walkthrough (from your slide, annotated)

```sql
-- Step 1: build a MinHash state for one set
SELECT MINHASH(1, C_CUSTKEY) FROM CUSTOMER;
-- Returns a JSON-ish state object: {"minhash": [...], "type": "minhash", "version": 1}

-- Step 2: compare two sets' MinHash states
SELECT APPROXIMATE_SIMILARITY(m) FROM (
  (SELECT MINHASH(1, C_CUSTKEY) AS m FROM CUSTOMER)
  UNION
  (SELECT MINHASH(1, O_CUSTKEY) AS m FROM ORDERS)
);
-- Slide shows: 18.4
```

**Two annotations worth knowing for the exam, not just for this slide:**

1. **`k = 1` in this example is a teaching simplification, not something you'd do in real use.** As shown in 4.3, one hash function alone is a high-variance, near coin-flip estimator. Snowflake's own docs *suggest `k = 100` as the default choice* and cap `k` at **1024**. Larger `k` = better accuracy, but computation time scales *linearly* with `k` — that trade-off is a favorite exam angle.
2. **The output must be between 0.0 and 1.0 per the docs** (1.0 = identical sets, 0.0 = no overlap). A value like `18.4` is outside that valid range — treat any out-of-range number in reference material as a rendering/formatting artifact, not a special case to memorize. Snowflake's own documented example for this exact two-table pattern returns `0.79` for two mostly-overlapping tables.

### 4.6 Implementation numbers (exam gold)
- Suggested `k`: **100**. Maximum `k`: **1024**.
- `APPROXIMATE_SIMILARITY` / `APPROXIMATE_JACCARD_INDEX` inputs must be **MinHash states**, not raw columns — passing a raw column instead of a `MINHASH(...)` output is a category error.
- All MinHash states being compared must have **equal-length arrays** (i.e., were built with the same `k`) — you can't compare a `k=50` state against a `k=100` state.
- `DISTINCT` can be included as an argument to `APPROXIMATE_SIMILARITY`, but it **has no effect.**
- Official docs' own recommended join pattern uses **`UNION ALL`**, not plain `UNION`, between the two `MINHASH(...)` selects — `UNION` would (harmlessly, but needlessly) attempt row deduplication on data that's already been reduced to hash states.

### 4.7 Real-world example
Two data pipelines both ingest overlapping-but-not-identical customer lists after a merger. Instead of a full `INTERSECT`/`EXCEPT` scan across billions of rows, run `MINHASH` on each side and `APPROXIMATE_SIMILARITY` between them to quickly flag "these two customer files are ~80% the same, worth a full dedup pass" vs. "these are basically unrelated."

### 4.8 Edge cases & gotchas
- There is **no all-in-one function** that goes straight from two raw columns to a similarity score — similarity is inherently a *comparison between two things*, so you always need at least the two-step `MINHASH` → `APPROXIMATE_SIMILARITY` pattern. This is the conceptual reason MinHash's function family looks different from the other three (more on this in Section 7).
- `MINHASH` can be called as an aggregate function *or* a window function (`OVER (PARTITION BY ...)`).
- `MINHASH_COMBINE` exists specifically for **horizontal partitioning** scenarios — running `MINHASH` over row-chunks of the same table and merging the results, equivalent to one `MINHASH` call over the whole table.

### 4.9 Common misconceptions
- *"MinHash computes similarity."* No — `MINHASH` alone only produces a *state*. `APPROXIMATE_SIMILARITY` computes the similarity, from states.
- *"Bigger k always costs the same."* No — computation time scales linearly with k. It's a genuine speed/accuracy dial, not a free upgrade.

### 4.10 Exam traps
- There is **no `MINHASH_ACCUMULATE`** and **no `MINHASH_ESTIMATE`** — don't pattern-match this family onto the ACE naming convention used by the other three (see Section 7).
- `APPROXIMATE_SIMILARITY` and `APPROXIMATE_JACCARD_INDEX` are the **same function**, offered as aliases — same trap pattern as `HLL`/`APPROX_COUNT_DISTINCT`.
- Suggested `k = 100`, max `k = 1024` — easy to mix up with the *other* max-value-100,000 numbers from the Frequency family (Section 5). Keep them separate: MinHash's ceiling is four-digit (1024); Space-Saving's ceiling is six-digit (100,000).

---

## 5. Frequency Estimation — Space-Saving (`APPROX_TOP_K`)

### 5.1 What it's trying to teach you
"What are the top K most common values in this column, and roughly how often does each occur?" Doing this exactly means a full `GROUP BY` + sort over every distinct value — expensive when there are millions of distinct values but you only care about the top handful. Space-Saving tracks only a small, fixed number of "counters" and still reliably surfaces the heavy hitters.

### 5.2 Why this feature exists
Classic use cases: top search terms, most-ordered products, most active IP addresses, most common error codes — all "find the heavy hitters in a huge, long-tail distribution" problems.

### 5.3 How it works internally (plain English)
Space-Saving keeps a small, fixed number of **counters**, each tracking one value and an estimated count. As new values stream in:
- If a value already has a counter, increment it.
- If not, and there's a free counter, start tracking it.
- If all counters are full, the algorithm evicts the *current lowest* counter and gives the new value that counter's count + 1 (an over-estimate that gets corrected as more data streams by).

This means the true heavy-hitters almost always survive and end up with counters close to their real frequency, while rare/one-off values get pushed out.

```
Stream of values ──► do you have a counter already?
                         │yes                 │no
                         ▼                    ▼
                   increment it      free counter available?
                                        │yes           │no
                                        ▼              ▼
                                  start tracking   evict lowest counter,
                                                    reuse it for new value
```

### 5.4 The function family

| Function | What it does |
|---|---|
| `APPROX_TOP_K(expr, k, counters)` | Returns the final top-`k` approximation directly, as a JSON array of `[value, estimated_frequency]` pairs, sorted by descending frequency. |
| `APPROX_TOP_K_ACCUMULATE(expr, counters)` | Skips the final step — returns the raw Space-Saving **state**. |
| `APPROX_TOP_K_COMBINE(state)` | Merges states (uses the *parallel* Space-Saving algorithm to do this correctly). |
| `APPROX_TOP_K_ESTIMATE(state, k)` | Turns a state into the final top-`k` result. |

`APPROX_TOP_K_ESTIMATE(APPROX_TOP_K_ACCUMULATE(...), k)` ≡ `APPROX_TOP_K(..., k)`.

### 5.5 Code walkthrough (from your slide)

```sql
-- Approximate top-3 part sizes
SELECT APPROX_TOP_K(P_SIZE, 3, 1000000) FROM PART;
-- Output: [[15,481487],[38,480974],[26,480692]]

-- Exact equivalent, for comparison
SELECT P_SIZE, COUNT(P_SIZE) AS C
FROM PART
GROUP BY P_SIZE
ORDER BY C DESC
LIMIT 3;
-- Output:
-- P_SIZE | C
-- 15     | 481,987
-- 38     | 480,974
-- 26     | 480,613
```

Notice: the approximate function found the **correct set** of top-3 values, and two of the three estimated counts are extremely close (one is exact: `480,974`). This is the normal pattern — Space-Saving is very good at identifying *which* values are the heavy hitters; the small noise shows up in the *exact counts* attached to them, not in which values make the list.

### 5.6 Implementation numbers (exam gold)
- `k` default (if omitted): **1**.
- Maximum `k`: **100,000** — automatically *reduced* (not errored) if results can't fit.
- Maximum `counters`: **100,000**.
- Accuracy depends on **data skew** and **number of counters**: more skewed data (a few values dominate) → more accurate; more counters → more accurate. Runtime is largely *independent* of the counter count — using more counters isn't expensive.
- Rule of thumb from the docs: `counters` should be **considerably larger than `k`** for good accuracy.
- Memory: roughly **100 bytes per counter, per aggregation group** (`counters × groups × 100 bytes`); spills to disk if this exceeds the memory budget.
- Available as a **window function** too — but with restrictions: no `ORDER BY` inside the `OVER()` clause, and no explicit window frame.

### 5.7 Real-world example
A product catalog with millions of SKUs: instead of a full `GROUP BY sku ORDER BY count DESC` scan every time a dashboard loads, periodically compute and store `APPROX_TOP_K_ACCUMULATE` state, and let the dashboard just call `APPROX_TOP_K_ESTIMATE` against the pre-computed state — instant, cheap, "good enough" top sellers.

### 5.8 Edge cases & gotchas
- **The slide's own example passes `counters = 1,000,000`, which exceeds the documented maximum of 100,000.** Snowflake doesn't error on this — it silently caps `counters` at 100,000. Worth knowing both the number *and* the fact that Snowflake auto-reduces rather than fails.
- `DECFLOAT` values aren't supported as input.
- As a window function: no `ORDER BY` in `OVER()`, no explicit frame — a plain `PARTITION BY` only.

### 5.9 Common misconceptions
- *"More counters costs meaningfully more compute time."* Mostly false — the docs specifically call out that runtime is largely unaffected by counter count, only memory is.
- *"The exact top-k values found will differ from the true top-k."* Usually false for anything but pathologically flat (non-skewed) data — the *set* of top values found is typically correct; only the attached frequency counts carry the error.

### 5.10 Exam traps
- Algorithm name: **Space-Saving**, and specifically the **parallel** Space-Saving algorithm for the `_COMBINE` step — that "parallel" qualifier is a detail slide decks often drop but the docs call out explicitly.
- Both `k` and `counters` cap at **100,000** — same number for both, easy to blur together, but they're conceptually different (`k` = how many results you want back; `counters` = how much tracking capacity the algorithm uses internally).
- Default `k` if omitted is **1**, not "all" or an error.

---

## 6. Percentile Estimation — t-Digest (`APPROX_PERCENTILE`)

### 6.1 What it's trying to teach you
"What value sits at the 95th percentile of response times?" Exactly answering this means fully sorting the data. t-Digest builds a compact summary ("digest") of the data's distribution using **constant space regardless of input size**, and can answer percentile queries against that summary.

### 6.2 Why this feature exists
Latency percentiles (p50/p95/p99), score distributions, SLA reporting — anywhere you need "where does this value rank relative to everything else" on a data set too large to comfortably sort.

### 6.3 How it works internally (plain English)
t-Digest builds a set of weighted "centroids" that summarize clusters of nearby values — using **more, smaller centroids near the tails (extreme percentiles)** and **fewer, larger centroids in the middle** of the distribution, because tail percentiles are usually where precision matters most. The result is a small fixed-size structure you can query against for *any* percentile, cheaply, after building it once.

```
Raw values ──► t-Digest builds weighted centroids
               (finer resolution near p0/p100, coarser near the middle)
                                │
                                ▼
                 query the digest for ANY percentile, repeatedly,
                    without re-touching the raw data
```

### 6.4 The function family

| Function | What it does |
|---|---|
| `APPROX_PERCENTILE(expr, p)` | Returns the final percentile estimate directly. |
| `APPROX_PERCENTILE_ACCUMULATE(expr)` | Skips the final step — returns the intermediate t-Digest **state**. |
| `APPROX_PERCENTILE_COMBINE(state)` | Merges states from multiple horizontal partitions. |
| `APPROX_PERCENTILE_ESTIMATE(state, p)` | Turns a state into a percentile estimate for a *specific* `p`. |

`APPROX_PERCENTILE_ESTIMATE(APPROX_PERCENTILE_ACCUMULATE(...), p)` ≡ `APPROX_PERCENTILE(..., p)`.

**Key distinguishing feature of this family:** the state is **independent of `p`** — build it once with `ACCUMULATE`, then call `ESTIMATE` as many times as you want for different percentiles (p50, p90, p99...) without rebuilding anything.

### 6.5 Code walkthrough (from your slide)

```sql
INSERT INTO TEST_NUMBERS VALUES (1),(2),(3),(4),(5),(6),(7),(8),(9),(10);

SELECT APPROX_PERCENTILE(score, 0.8) FROM TEST_NUMBERS;
-- Output: 7.8
```

### 6.6 Implementation numbers (exam gold)
- `p` (the percentile argument): a constant real number, **`0.0 ≤ p < 1.0`**. You cannot pass `1.0` directly — there's no "100th percentile" via this function (use `MAX()` for that).
- Uses **constant space** regardless of how large the input data set is.
- `DECFLOAT` isn't supported as input.
- Snowflake's t-Digest is described as having a **constant relative error** with **strong empirical support but no rigorous mathematical proof** of accuracy guarantees — a deliberate contrast with HyperLogLog, whose error rate (1.62338%) *is* a derived, provable formula. Good "compare and contrast" fact for the exam.
- `APPROX_PERCENTILE` can return a value that **was never actually in the underlying data** — it's an interpolated estimate, not a lookup. Snowflake's own docs example: values `0–10`, requesting the 50th percentile returns `5.5`, which isn't a value in the set.

### 6.7 Real-world example
An SLA dashboard tracking p95/p99 API latency across billions of log rows: build the t-Digest state once per time window with `APPROX_PERCENTILE_ACCUMULATE`, store it, then cheaply query `APPROX_PERCENTILE_ESTIMATE` for p50, p90, p95, and p99 against the same stored state — one pass over raw data, many percentiles answered.

### 6.8 Edge cases & gotchas
- Asking for `p = 1.0` is invalid syntax/out of range — remember the upper bound is *exclusive*.
- The returned value can be a number that doesn't literally exist in your column — don't assume `APPROX_PERCENTILE` always returns "an actual row's value" the way `PERCENTILE_DISC` conceptually implies.
- Because the state doesn't depend on `p`, computing 10 different percentiles from one `ACCUMULATE` call is far cheaper than calling `APPROX_PERCENTILE` (the all-in-one function) 10 separate times against raw data.

### 6.9 Common misconceptions
- *"APPROX_PERCENTILE always returns a real observed value."* False — see 6.6/6.8.
- *"t-Digest has the same kind of provable error bound as HyperLogLog."* False — HLL's error is a derived formula; t-Digest's accuracy is empirically supported only.

### 6.10 Exam traps
- The valid range for `p` is **`[0.0, 1.0)`** — half-open, upper bound excluded. A question offering `APPROX_PERCENTILE(col, 1.0)` as a "valid call" is testing exactly this.
- Algorithm name: **t-Digest** (Snowflake explicitly notes theirs is an *improved* version of the published Dunning & Ertl t-Digest algorithm).
- Constant space regardless of input size — a detail that distinguishes it from a naive "just sort everything" approach.

---

## 7. The Universal Pattern: ACE — and Why MinHash Breaks It

Three of the four families follow the exact same three-function naming pattern:

**A**ccumulate → **C**ombine → **E**stimate

| Step | HyperLogLog | Space-Saving | t-Digest |
|---|---|---|---|
| Skip final step, get state | `HLL_ACCUMULATE` | `APPROX_TOP_K_ACCUMULATE` | `APPROX_PERCENTILE_ACCUMULATE` |
| Merge states | `HLL_COMBINE` | `APPROX_TOP_K_COMBINE` | `APPROX_PERCENTILE_COMBINE` |
| State → final answer | `HLL_ESTIMATE` | `APPROX_TOP_K_ESTIMATE` | `APPROX_PERCENTILE_ESTIMATE` |
| All-in-one shortcut | `HLL()` / `APPROX_COUNT_DISTINCT()` | `APPROX_TOP_K()` | `APPROX_PERCENTILE()` |

**MinHash is the odd one out**, and there's a real conceptual reason, not just an inconsistent naming choice: Cardinality, Frequency, and Percentile are all *single-input* summaries — you feed in one set of rows and get one answer. Similarity is inherently a *comparison between two or more things* — there's no such thing as "the similarity of one set" in isolation. So MinHash's family only needs:

- `MINHASH` — build a state (this *is* the "accumulate" step, there's no separate all-in-one shortcut because a single MinHash state alone isn't a final answer to anything)
- `MINHASH_COMBINE` — merge states (e.g., across partitions of the *same* set)
- `APPROXIMATE_SIMILARITY` — this **is** the "estimate" step, comparing two-or-more states

There is **no `MINHASH_ACCUMULATE`** and **no `MINHASH_ESTIMATE`** — those steps don't exist as separate functions because `MINHASH` itself always returns state, and `APPROXIMATE_SIMILARITY` itself always produces the final number. This is the single highest-value "gotcha" in the whole topic, because it's the one place a question can bait you into assuming a naming pattern applies where it doesn't.

---

## 8. Master Comparison Table

| | Cardinality | Similarity | Frequency | Percentile |
|---|---|---|---|---|
| **Algorithm** | HyperLogLog | MinHash | Space-Saving | t-Digest |
| **All-in-one function** | `HLL()` / `APPROX_COUNT_DISTINCT()` | *(none — always 2-step, see §7)* | `APPROX_TOP_K()` | `APPROX_PERCENTILE()` |
| **State-only function** | `HLL_ACCUMULATE` | `MINHASH` (always returns state) | `APPROX_TOP_K_ACCUMULATE` | `APPROX_PERCENTILE_ACCUMULATE` |
| **Merge function** | `HLL_COMBINE` | `MINHASH_COMBINE` | `APPROX_TOP_K_COMBINE` | `APPROX_PERCENTILE_COMBINE` |
| **State → answer function** | `HLL_ESTIMATE` | `APPROXIMATE_SIMILARITY` / `APPROXIMATE_JACCARD_INDEX` | `APPROX_TOP_K_ESTIMATE` | `APPROX_PERCENTILE_ESTIMATE` |
| **Extra functions** | `HLL_EXPORT` / `HLL_IMPORT` | — | — | — |
| **Key limit(s)** | precision fixed at 12 (4096 buckets) | suggested k=100, max k=1024 | max k = max counters = 100,000 | p ∈ [0.0, 1.0) |
| **Documented error behavior** | provable formula, avg 1.62338% | improves with larger k (linear cost) | improves with more counters / more skew | empirical support, no formal proof |
| **Output type** | integer estimate | float in [0.0, 1.0] | JSON array of `[value, freq]` pairs | numeric estimate (may be interpolated) |

---

## 9. Numbers Worth Memorizing (Quick Revision)

- **HyperLogLog:** average relative error **1.62338%**; precision fixed at **12** → **4096** buckets; memory **~32 bytes (sparse) up to 4096 bytes (dense)** per group.
- **MinHash:** suggested `k` = **100**; max `k` = **1024**; output range **[0.0, 1.0]**.
- **Space-Saving / APPROX_TOP_K:** default `k` (if omitted) = **1**; max `k` = **100,000**; max `counters` = **100,000**; memory ≈ **100 bytes per counter per group**.
- **t-Digest / APPROX_PERCENTILE:** valid `p` range = **[0.0, 1.0)** — 1.0 itself is invalid.
- **Alias pairs:** `HLL()` = `APPROX_COUNT_DISTINCT()`; `APPROXIMATE_SIMILARITY()` = `APPROXIMATE_JACCARD_INDEX()`.
- **The one family without ACE naming:** MinHash (`MINHASH` / `MINHASH_COMBINE` / `APPROXIMATE_SIMILARITY` — no `_ACCUMULATE`, no `_ESTIMATE`).

---

## 10. Common Misconceptions

- Thinking `HLL()` and `APPROX_COUNT_DISTINCT()` are two different algorithms you'd pick between — they're aliases of the *same* function.
- Assuming every family follows the same `X`, `X_ACCUMULATE`, `X_COMBINE`, `X_ESTIMATE` naming pattern — MinHash doesn't (Section 7).
- Assuming `APPROX_PERCENTILE` returns a value that actually exists in the data set — it can interpolate.
- Assuming a larger `counters`/`k` value passed to `APPROX_TOP_K` always gets honored as-is — it's silently capped at 100,000.
- Assuming the accuracy guarantees are the same in kind across families — HLL's error is a provable formula; Space-Saving's and t-Digest's accuracy claims are empirical/heuristic, not formally proven.

---

## 11. Exam Traps — Consolidated

1. Which function is an **alias** of which (`HLL`↔`APPROX_COUNT_DISTINCT`, `APPROXIMATE_SIMILARITY`↔`APPROXIMATE_JACCARD_INDEX`).
2. Which family does **not** have `_ACCUMULATE`/`_ESTIMATE` functions (MinHash).
3. Numeric ceilings that look similar but aren't: MinHash's `k` max is **1024**; Top-K's `k`/`counters` max is **100,000**.
4. The **exclusive** upper bound on `APPROX_PERCENTILE`'s percentile argument (`< 1.0`, not `≤ 1.0`).
5. That `APPROXIMATE_SIMILARITY`'s inputs must be **MinHash states**, not raw columns.
6. That oversized parameters (e.g., `counters` above 100,000) get **auto-reduced**, not rejected with an error.
7. Which algorithm has a **provable** error formula (HyperLogLog) vs. which are **empirically** supported only (Space-Saving, t-Digest).
8. Matching algorithm names to families: HyperLogLog↔Cardinality, MinHash↔Similarity, Space-Saving↔Frequency, t-Digest↔Percentile.

---

## 12. Practice Questions

**Q1.** Which algorithm underlies `APPROX_COUNT_DISTINCT()`?
A) MinHash B) HyperLogLog C) Space-Saving D) t-Digest
**Answer: B.** `APPROX_COUNT_DISTINCT` is an alias for `HLL`, which implements HyperLogLog.

**Q2.** True or False: `HLL()` and `APPROX_COUNT_DISTINCT()` are two different functions that happen to produce similar results.
**Answer: False.** They are aliases — the exact same function under two names.

**Q3.** What is the approximate average relative error of Snowflake's HyperLogLog implementation?
A) 0.16% B) 1.62% C) 5% D) 16.2%
**Answer: B** — 1.62338%, precisely.

**Q4.** You want the raw internal state of a cardinality estimation, without the final number, so you can store and merge it later. Which function do you call?
**Answer:** `HLL_ACCUMULATE()`.

**Q5.** True or False: There is a function called `MINHASH_ACCUMULATE`.
**Answer: False** — this is a trap. MinHash's family is `MINHASH`, `MINHASH_COMBINE`, and `APPROXIMATE_SIMILARITY` — no `_ACCUMULATE` or `_ESTIMATE` variants exist, because `MINHASH` itself already returns state and `APPROXIMATE_SIMILARITY` itself already returns the final answer.

**Q6.** What is the Snowflake-suggested value, and the maximum allowed value, of `k` in the `MINHASH` function?
**Answer:** Suggested `k = 100`; maximum `k = 1024`.

**Q7.** Which algorithm powers `APPROX_TOP_K`?
**Answer:** Space-Saving (specifically, the parallel Space-Saving algorithm for the `_COMBINE` step).

**Q8.** What are the maximum values for `k` and `counters` in `APPROX_TOP_K(expr, k, counters)`?
**Answer:** Both cap at 100,000.

**Q9. (Scenario)** You run `APPROX_TOP_K(product_id, 5, 2000000)`. What happens to the `counters` argument?
**Answer:** It's silently **capped at 100,000** (the documented maximum) — the query still runs, it doesn't error.

**Q10.** Which algorithm powers `APPROX_PERCENTILE`?
**Answer:** t-Digest (an improved version of the Dunning & Ertl implementation).

**Q11.** True or False: `APPROX_PERCENTILE(col, 1.0)` is a valid call that returns the maximum value.
**Answer: False.** The valid range for the percentile argument is `0.0 ≤ p < 1.0` — 1.0 itself is out of range. Use `MAX()` for the true maximum.

**Q12.** Why can you call `APPROX_PERCENTILE_ESTIMATE` multiple times with different percentile values against the same stored state, without re-scanning the source data?
**Answer:** The t-Digest state produced by `APPROX_PERCENTILE_ACCUMULATE` is **independent of the percentile value** — it summarizes the whole distribution once, and any percentile can be queried from it afterward.

**Q13. (Trick)** Which of these does **not** follow the Accumulate → Combine → Estimate pattern?
A) `HLL` family B) `APPROX_TOP_K` family C) `MINHASH` family D) `APPROX_PERCENTILE` family
**Answer: C.** MinHash uses `MINHASH` / `MINHASH_COMBINE` / `APPROXIMATE_SIMILARITY` instead.

**Q14. (Scenario)** You need daily unique-visitor counts, and later want to roll them up into monthly and yearly uniques without re-scanning raw event logs. Which functions form this pipeline?
**Answer:** `HLL_ACCUMULATE(user_id)` grouped by day → `HLL_EXPORT` to store each day's state as JSON → later, `HLL_IMPORT` + `HLL_COMBINE` to merge the days you need → `HLL_ESTIMATE` for the final rolled-up count.

**Q15. (Conceptual)** Why can't you just compute exact Jaccard similarity with `INTERSECT`/`UNION` for very large tables instead of using MinHash?
**Answer:** Exact Jaccard similarity requires fully materializing the intersection and/or union of the two sets, which is memory- and time-expensive at scale. MinHash estimates the same value from small, fixed-size hash-based summaries, without ever computing the intersection or union directly.

---

## 13. Sources

- [Estimating the Number of Distinct Values](https://docs.snowflake.com/en/user-guide/querying-approximate-cardinality) — Snowflake Docs
- [HLL / HLL_ACCUMULATE / HLL_COMBINE / HLL_ESTIMATE / HLL_EXPORT / HLL_IMPORT](https://docs.snowflake.com/en/sql-reference/functions/hll) — Snowflake Docs
- [Estimating Similarity of Two or More Sets](https://docs.snowflake.com/en/user-guide/querying-approximate-similarity) — Snowflake Docs
- [MINHASH](https://docs.snowflake.com/en/sql-reference/functions/minhash) / [MINHASH_COMBINE](https://docs.snowflake.com/en/sql-reference/functions/minhash_combine) / [APPROXIMATE_SIMILARITY](https://docs.snowflake.com/en/sql-reference/functions/approximate_similarity) / [APPROXIMATE_JACCARD_INDEX](https://docs.snowflake.com/en/sql-reference/functions/approximate_jaccard_index) — Snowflake Docs
- [Estimating Frequent Values](https://docs.snowflake.com/en/user-guide/querying-approximate-frequent-values) — Snowflake Docs
- [APPROX_TOP_K](https://docs.snowflake.com/en/sql-reference/functions/approx_top_k) / [APPROX_TOP_K_ACCUMULATE](https://docs.snowflake.com/en/sql-reference/functions/approx_top_k_accumulate) / [APPROX_TOP_K_ESTIMATE](https://docs.snowflake.com/en/sql-reference/functions/approx_top_k_estimate) — Snowflake Docs
- [Estimating Percentile Values](https://docs.snowflake.com/en/user-guide/querying-approximate-percentile-values) — Snowflake Docs
- [APPROX_PERCENTILE](https://docs.snowflake.com/en/sql-reference/functions/approx_percentile) / [APPROX_PERCENTILE_ACCUMULATE](https://docs.snowflake.com/en/sql-reference/functions/approx_percentile_accumulate) / [APPROX_PERCENTILE_COMBINE](https://docs.snowflake.com/en/sql-reference/functions/approx_percentile_combine) / [APPROX_PERCENTILE_ESTIMATE](https://docs.snowflake.com/en/sql-reference/functions/approx_percentile_estimate) — Snowflake Docs
