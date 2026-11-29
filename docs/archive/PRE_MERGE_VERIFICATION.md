# Pre-merge verification of the candidate

> **Decision recorded after this review: lenient is the default.** `candidate/agent.py` now has `AGENT_STRICT_CLEAN` default `"0"` (strict is opt-in with `AGENT_STRICT_CLEAN=1`). The two tests that state the default were updated first and failed, then passed after the one-line change; all 71 tests pass and the official dev score is **46.2**. Sections 3 to 7 below were measured with both modes and remain valid; where they say the candidate "defaults to strict", that was true when they were measured and is no longer the case. Nothing has been merged into the frozen tree.

Verification only. No feature was added, the frozen implementation and the candidate were not modified, the official evaluator, catalogue and
dev set were not touched (hashes below), nothing was tuned on any earlier holdout, and nothing was merged.

## Verdict

- **The candidate is clearly safer and better than the frozen implementation**, in every comparison run here (section 3).
- **Strict mode is only a partial and costly mitigation.** Against lenient mode on the same requests it halves wrong commits on unfamiliar correction structures
  (154 to 74) but still leaves about a third of commits wrong there, and it costs about **2 official-score points on ordinary requests**, more than the 0.15 seen on dev.
  Under the official penalty it only pays if roughly 28% of the hidden set is unfamiliar-structure corrections (section 4).
- **The strict rule has two identifiable design gaps** that explain all of its remaining misses (section 5). They were found, not fixed.
- Remaining unresolved risks: silently incomplete search results, malformed products, and near-match answers to impossible requests (sections 6 and 7).

## 1. Exact files to merge

Compared every file in `candidate/` against the frozen tree. 22 files are identical. The only differences:

| file | change | reason |
|---|---|---|
| `agent.py` (27 lines) | search failures contained and counted, failed result never cached; cache marked incomplete when the backend reports `has_more`; strict clean-word rule with `BENIGN_TAIL` and `AGENT_STRICT_CLEAN`; unknown-brand hold | crash on search error; truncated backend results; unseen correction wording; out-of-catalogue brand |
| `nlu.py` (30 lines) | "not above/over N" is a maximum; "any colour but X" negation; colour abbreviations; extra correction cue words; unknown brand after "by/from" detected | wrong commits found on the diagnostic set |
| `rezolve.py` (11 lines) | returns a `HitList` carrying `has_more` | the cache must not call a truncated list exhaustive |
| `tests/test_holdout_fixes.py` (new) | 20 tests; 12 fail on the frozen code | failing-test-first evidence |

Candidate-only extras that are **not** part of the merge: `holdout/*` and `verify/*` analysis scripts and data, `candidate/holdout/strict_compare.py`, a 2-line change to `candidate/holdout/configs.py`, `candidate/reports/*`.
`llm.py`, `server.py`, `ui.html`, `calibration.json`, `synth.py`, `benchmark.py` and every other test file are identical. The search-failure handling lives in `agent.py` and is covered by the merge. It is tested by `SearchFailureIsContained`, which is in the merged test file.
Cosmetic: `BENIGN_TAIL` contains a meaningless token `nahi_hai`; it is harmless.

**New dependencies: none.** Every import in the merged code is standard library (checked mechanically against `sys.stdlib_module_names`).

**Do the tests modify official files?** No. No test or script writes to `evaluate.py`, `search.py`, `catalogue.csv` or `dev.jsonl` (searched for every write operation; the only writers are the analysis scripts, which write inside `holdout/`, `verify/` and `reports/`). SHA-256 before and after running every test and script:
`evaluate.py 9bbfbfaae91a7982`, `search.py 9a8ef9bca139a9b8`, `catalogue.csv 59a52102c3e3ae22`, `dev.jsonl fdccb3bff1d3600e`; identical in the candidate copies.

**Merge rehearsal** (applied the command below to a throwaway copy of the frozen tree): code files identical to the candidate, 71 tests pass, official dev score 46.0.

## 2. Tests

| suite | result |
|---|---|
| frozen tree, `python3 -m unittest discover -s tests` | 51 passed |
| candidate, same command | 71 passed |
| new tests against the frozen code | 12 failed, as intended (they demonstrate the defects) |
| merge rehearsal | 71 passed |
| official dev, candidate strict / lenient | 46.0 / 46.2, accuracy 1.000, 0 wrong commits, 1.06 searches |

## 3. Strict versus lenient, and versus the frozen code

New sets, never used before (generator `verify/gen_verify.py`, text overlap with all earlier sets and dev: 0): **E** 1,200 correction-heavy requests in 12 structural families; **F1** 600 ordinary requests with familiar tails; **F2** 600 ordinary requests with unfamiliar tails.
Truth = catalogue products satisfying the final constraints; a commit is wrong if its product is not among them. Official score uses `evaluate.score_one` on the requests with exactly one valid product. SHA-256 (first 16): E 9dd107d89eeaa94d, F1 7c2220f1d797d90d, F2 00b98830af66a492.
Rows marked "informational" use an existing setting (`FAST_SLOTS = ()`) only to show where the misses come from; nothing was chosen from them.

### Set E: 1,200 correction-heavy requests with unfamiliar structures

| config | requests / unique | commits | wrong commits (95% CI) | requests with wrong commit | unique accuracy | official score | earliness | avg first-commit word | requests with an early commit | searches (wasted) |
|---|---|---|---|---|---|---|---|---|---|---|
| candidate strict (proposed default) | 1200 / 734 | 226 | 74 (32.7%; 27.0% to 39.1%) | 74 | 100.0% | 33.4 | 3.1% | 15.8 | 18.4% | 1.41 (0.41) |
| candidate lenient | 1200 / 734 | 398 | 154 (38.7%; 34.0% to 43.6%) | 154 | 100.0% | 28.0 | 6.4% | 14.2 | 31.6% | 1.41 (0.41) |
| candidate strict, fast path off (informational) | 1200 / 734 | 164 | 37 (22.6%; 16.8% to 29.5%) | 37 | 100.0% | 36.8 | 1.2% | 19.2 | 13.4% | 1.41 (0.41) |
| candidate lenient, fast path off (informational) | 1200 / 734 | 361 | 132 (36.6%; 31.8% to 41.7%) | 132 | 100.0% | 29.9 | 5.2% | 15.0 | 28.7% | 1.41 (0.41) |
| frozen implementation | 1200 / 734 | 379 | 152 (40.1%; 35.3% to 45.1%) | 152 | 85.8% | 21.2 | 5.3% | 14.0 | 30.1% | 1.89 (0.89) |

- strict minus lenient, official score, paired on the same unique-target requests: **+5.36** (95% CI +3.47 to +7.46)
- wrong commits strict vs lenient: 74 vs 154
- strict waited longer than lenient on 116 requests where lenient's first commit was correct (87 of them never committed early under strict); average extra wait 4.7 words
- informational: strict with the fast path off minus strict, paired score: +3.35 (95% CI +1.81 to +4.89)

### Correction structures (set E): wrong commits / commits by family

| family | frozen | candidate lenient | candidate strict | strict, fast path off (informational) |
|---|---|---|---|---|
| after_polite_tail | 13 / 22 | 14 / 24 | 14 / 23 | 13 / 20 |
| another_option | 25 / 33 | 25 / 32 | 5 / 9 | 0 / 0 |
| changed_mind | 4 / 10 | 5 / 9 | 5 / 7 | 0 / 0 |
| embedded_in_sentence | 14 / 61 | 13 / 70 | 12 / 69 | 10 / 67 |
| forget_earlier | 6 / 10 | 7 / 11 | 3 / 6 | 0 / 0 |
| hinglish_structure | 18 / 71 | 15 / 71 | 0 / 56 | 0 / 56 |
| multi_constraint | 9 / 10 | 8 / 9 | 3 / 3 | 0 / 0 |
| no_longer_applies | 18 / 28 | 19 / 28 | 4 / 7 | 0 / 0 |
| no_trigger_words | 7 / 67 | 7 / 74 | 5 / 6 | 0 / 0 |
| not_wanted | 17 / 31 | 18 / 33 | 5 / 10 | 0 / 0 |
| replace_requirement | 6 / 10 | 6 / 9 | 3 / 5 | 0 / 0 |
| should_have_said | 15 / 26 | 17 / 28 | 15 / 25 | 14 / 21 |

### Set F1: 600 ordinary requests, familiar tails

| config | requests / unique | commits | wrong commits (95% CI) | requests with wrong commit | unique accuracy | official score | earliness | avg first-commit word | requests with an early commit | searches (wasted) |
|---|---|---|---|---|---|---|---|---|---|---|
| candidate strict (proposed default) | 600 / 332 | 280 | 0 (0.0%; 0.0% to 1.4%) | 0 | 100.0% | 45.8 | 9.8% | 11.3 | 46.7% | 1.04 (0.04) |
| candidate lenient | 600 / 332 | 283 | 0 (0.0%; 0.0% to 1.3%) | 0 | 100.0% | 47.7 | 13.0% | 10.7 | 47.2% | 1.04 (0.04) |
| candidate strict, fast path off (informational) | 600 / 332 | 195 | 0 (0.0%; 0.0% to 1.9%) | 0 | 100.0% | 42.1 | 3.6% | 11.6 | 32.5% | 1.04 (0.04) |
| candidate lenient, fast path off (informational) | 600 / 332 | 234 | 0 (0.0%; 0.0% to 1.6%) | 0 | 100.0% | 44.5 | 7.6% | 11.5 | 39.0% | 1.04 (0.04) |
| frozen implementation | 600 / 332 | 277 | 12 (4.3%; 2.5% to 7.4%) | 12 | 91.9% | 41.0 | 12.1% | 10.7 | 46.2% | 1.29 (0.29) |

- strict minus lenient, official score, paired on the same unique-target requests: **-1.98** (95% CI -2.51 to -1.49)
- wrong commits strict vs lenient: 0 vs 0
- strict waited longer than lenient on 65 requests where lenient's first commit was correct (3 of them never committed early under strict); average extra wait 2.6 words
- informational: strict with the fast path off minus strict, paired score: -3.67 (95% CI -4.33 to -2.96)

### Set F2: 600 ordinary requests, unfamiliar tails

| config | requests / unique | commits | wrong commits (95% CI) | requests with wrong commit | unique accuracy | official score | earliness | avg first-commit word | requests with an early commit | searches (wasted) |
|---|---|---|---|---|---|---|---|---|---|---|
| candidate strict (proposed default) | 600 / 318 | 248 | 0 (0.0%; 0.0% to 1.5%) | 0 | 100.0% | 47.9 | 13.3% | 11.3 | 41.3% | 1.05 (0.05) |
| candidate lenient | 600 / 318 | 297 | 0 (0.0%; 0.0% to 1.3%) | 0 | 100.0% | 50.0 | 16.9% | 11.3 | 49.5% | 1.05 (0.05) |
| candidate strict, fast path off (informational) | 600 / 318 | 168 | 0 (0.0%; 0.0% to 2.2%) | 0 | 100.0% | 43.1 | 5.3% | 11.8 | 28.0% | 1.05 (0.05) |
| candidate lenient, fast path off (informational) | 600 / 318 | 265 | 0 (0.0%; 0.0% to 1.4%) | 0 | 100.0% | 46.4 | 10.9% | 12.0 | 44.2% | 1.05 (0.05) |
| frozen implementation | 600 / 318 | 287 | 5 (1.7%; 0.7% to 4.0%) | 5 | 94.3% | 45.8 | 16.2% | 11.2 | 47.8% | 1.21 (0.21) |

- strict minus lenient, official score, paired on the same unique-target requests: **-2.15** (95% CI -2.67 to -1.65)
- wrong commits strict vs lenient: 0 vs 0
- strict waited longer than lenient on 99 requests where lenient's first commit was correct (49 of them never committed early under strict); average extra wait 1.7 words
- informational: strict with the fast path off minus strict, paired score: -4.77 (95% CI -5.54 to -4.02)


## 4. The trade-off, with the arithmetic

### Strict minus lenient: official-score change if the wrong-commit penalty were P (paired, 95% CI)

The official penalty is P = 1. The README says weights may change, so heavier values are shown for sensitivity only; nothing was tuned.

| set | P = 1 (official) | P = 2 | P = 3 | P = 5 |
|---|---|---|---|---|
| E: unfamiliar correction structures | +5.36 (+3.49 to +7.49) | +12.72 (+9.16 to +16.91) | +20.07 (+14.75 to +26.32) | +34.79 (+25.98 to +45.12) |
| F1: ordinary, familiar tails | -1.98 (-2.53 to -1.48) | -1.98 (-2.53 to -1.48) | -1.98 (-2.53 to -1.48) | -1.98 (-2.53 to -1.48) |
| F2: ordinary, unfamiliar tails | -2.15 (-2.67 to -1.66) | -2.15 (-2.67 to -1.66) | -2.15 (-2.67 to -1.66) | -2.15 (-2.67 to -1.66) |

Real dev requests (official evaluator, 300 requests, no wrong commits either way): strict minus lenient **-0.15** (95% CI -0.33 to -0.03).

### Break-even: what share q of the hidden set must be corrections with unfamiliar structure for strict to win?

Model: expected change = q x (gain on set E) + (1 - q) x (average change on F1 and F2). Break-even q = cost / (gain + cost).

| penalty P | gain on E-like requests | cost on ordinary requests | break-even q |
|---|---|---|---|
| 1 | +5.36 | -2.07 | 28% |
| 2 | +12.72 | -2.07 | 14% |
| 3 | +20.07 | -2.07 | 9% |
| 5 | +34.79 | -2.07 | 6% |

In the dev set about 18% of requests contain a correction at all, and every dev correction uses wording the agent already knows.

## 5. Correction robustness (set E)

Unfamiliar structures include "I changed my mind", "another option", "that isn't what I wanted", "I should have said", "replace that requirement", "forget the earlier choice", "the previous condition no longer applies", corrections embedded in long sentences, corrections with no trigger words, multi-constraint corrections, Hinglish restructurings, and corrections after a polite tail.

Where strict mode's 74 remaining wrong commits (of 226) come from (classified by the word the commit happened on):

| cause | count | share | explanation |
|---|---|---|---|
| fast path | 44 | 59% | a price or category just completed and the agent commits with no waiting word; the correction follows. Strict mode does not touch this path |
| harmless word accepted as the end of the request | 30 | 41% | e.g. "I should have said UK 7": the commit lands on "have". All 30 came *after an unknown word* that should have held the commit. A design gap in the strict rule |

Strict mode does remove the families that hinge on unfamiliar *words* (`hinglish_structure` 15 to 0, `another_option` 25 to 5, `no_longer_applies` 19 to 4). It fails on `should_have_said` (15), `after_polite_tail` (14) and `embedded_in_sentence` (12). A correction after a polite tail ("thanks a lot. On reflection ...") is inherently unpredictable for any early-commit policy.
Both gaps are fixable in principle, but fixing them is new work that would need its own failing tests and a fresh holdout. It is recommended as a follow-up and was not attempted here.

## 6. Impossible and contradictory requests (29 requests plus 4 real controls)

Candidate: Impossible or contradictory requests that still produced a commit: 1 of 29. Final answer still returned (near-match): 27 of 29. Controls that failed to commit: 0 of 4.
Frozen: Impossible or contradictory requests that still produced a commit: 2 of 29. Final answer still returned (near-match): 27 of 29. Controls that failed to commit: 0 of 4.

The only impossible request that still produced a commit was an unknown category the agent silently dropped. The full table, including what the agent parsed (the "parsed constraints" column shows what was silently ignored):

| group | request | commits emitted | final answer returned | parsed constraints | result |
| contradictory | Red shoes, but not red. | none | none | {'colour': 'red', 'excluded': {'colour': ['red']}} | ok |
| contradictory | red running shoes but not red size 9 | none | P0044 | {'category': 'running shoes', 'colour': 'red', 'size': '9', 'excluded': {'colour': ['red']}} | ok |
| contradictory | Under 1000 and above 5000 black Pacevo sneakers size 9 | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 1000, 'min_price': 5000} | ok |
| contradictory | black Pacevo sneakers size 9 under 1000 and above 5000 | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 1000, 'min_price': 5000} | ok |
| contradictory | Nike, but no Nike. | none | none | {} | ok |
| contradictory | Pacevo sneakers but no Pacevo size 9 black | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '9'} | ok |
| contradictory | black white Pacevo sneakers size 9 under 4000 | none | P0083 | {'category': 'sneakers', 'colour': 'white', 'brand': 'Pacevo', 'size': '9', 'max_price': 4000} | ok |
| contradictory | black Pacevo Urbanyx sneakers size 9 under 4000 | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Urbanyx', 'size': '9', 'max_price': 4000} | ok |
| contradictory | black Pacevo sneakers size 9 size 10 under 4000 | none | P0125 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '10', 'max_price': 4000} | ok |
| contradictory | Pacevo running shoes and sandals black size 9 under 4000 | none | P0170 | {'category': 'sandals', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 4000} | ok |
| no such brand | Nike running shoes black size 9 | none | P0063 | {'category': 'running shoes', 'colour': 'black', 'size': '9'} | ok |
| no such brand | black running shoes by Adidas size 9 under 4000 | none | P0063 | {'category': 'running shoes', 'colour': 'black', 'size': '9', 'max_price': 4000} | ok |
| no such brand | I want Puma hoodie grey size M | none | P0704 | {'category': 'hoodies', 'colour': 'grey', 'size': 'M'} | ok |
| no such brand | black Reebok sneakers size 9 | none | P0113 | {'category': 'sneakers', 'colour': 'black', 'size': '9'} | ok |
| no such brand | from Zara black dress size M under 3000 | none | P0544 | {'category': 'dresses', 'colour': 'black', 'size': 'M', 'max_price': 3000} | ok |
| no such brand | Levis blue jeans waist 32 under 3000 | none | P0402 | {'category': 'jeans', 'colour': 'blue', 'size': '32', 'max_price': 3000} | ok |
| no such category | black Pacevo umbrella under 1000 | none | P0951 | {'colour': 'black', 'brand': 'Pacevo', 'max_price': 1000} | ok |
| no such category | Pacevo laptop black | none | P0951 | {'colour': 'black', 'brand': 'Pacevo'} | ok |
| no such category | black Pacevo perfume under 2000 | none | P0951 | {'colour': 'black', 'brand': 'Pacevo', 'max_price': 2000} | ok |
| no such category | red Urbanyx socks size M under 500 | none | P0933 | {'colour': 'red', 'brand': 'Urbanyx', 'size': 'M', 'max_price': 500} | ok |
| no such category | blue Mehrin saree size M under 3000 | P0611 @7 | P0611 | {'colour': 'blue', 'brand': 'Mehrin', 'size': 'M', 'max_price': 3000} | **FAIL** |
| no such category | black Pacevo belt under 1000 | none | P0951 | {'colour': 'black', 'brand': 'Pacevo', 'max_price': 1000} | ok |
| unsatisfiable budget | black Pacevo running shoes size 9 under 50 | none | P0063 | {'category': 'running shoes', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 50} | ok |
| unsatisfiable budget | Mehrin yellow dress size L under 100 | none | P0523 | {'category': 'dresses', 'colour': 'yellow', 'brand': 'Mehrin', 'size': 'L', 'max_price': 100} | ok |
| unsatisfiable budget | Tanaro red dress size M under 10 rupees | none | P0477 | {'category': 'dresses', 'colour': 'red', 'brand': 'Tanaro', 'size': 'M', 'max_price': 10} | ok |
| unsatisfiable budget | Urbanyx olive jacket size L below 200 | none | P0778 | {'category': 'jackets', 'colour': 'olive', 'brand': 'Urbanyx', 'size': 'L', 'max_price': 200} | ok |
| no such size | black Pacevo running shoes size 14 under 4000 | none | P0061 | {'category': 'running shoes', 'colour': 'black', 'brand': 'Pacevo', 'max_price': 4000} | ok |
| no such size | black Pacevo sneakers size 2 under 4000 | none | P0122 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'max_price': 4000} | ok |
| no such size | Urbanyx jeans waist 44 | none | P0392 | {'category': 'jeans', 'brand': 'Urbanyx'} | ok |
| CONTROL (real dev request, should commit) | hi, I want Loomsy navy blue casual sneakers within forty five hundred, size 7 if you have it | P0086 @15 | P0086 | {'category': 'sneakers', 'colour': 'navy', 'brand': 'Loomsy', 'size': '7', 'max_price': 4500} | ok |
| CONTROL (real dev request, should commit) | show me olive Urbanyx size 6 UK slides not more than seven hundred nothing too flashy | P0171 @8 | P0171 | {'category': 'sandals', 'colour': 'olive', 'brand': 'Urbanyx', 'size': '6', 'max_price': 700} | ok |
| CONTROL (real dev request, should commit) | I need black size 9 UK floaters by Strydo less than 0.8k for the gym | P0206 @12 | P0206 | {'category': 'sandals', 'colour': 'black', 'brand': 'Strydo', 'size': '9', 'max_price': 800} | ok |
| CONTROL (real dev request, should commit) | looking for t shirt only Pacevo, in red, size XS if you have it | P0266 @11 | P0266 | {'category': 't-shirts', 'colour': 'red', 'brand': 'Pacevo', 'size': 'XS'} | ok |

Honest reading: the small number of commits is partly luck. In every no-such-brand and no-such-category case the agent **ignores the unknown word silently**; commits were avoided because the request ended, the remaining filters matched several products, or the brand appeared after "by/from" (the only place the unknown-brand check looks). `finish()` still returns a near-match final answer for 27 of 29 impossible requests, which breaks the "no near-match" principle you set, even though no commit is emitted for it. The official data has no impossible requests, so this does not affect the score.

## 7. Search failure and backend behaviour (600 ordinary requests; candidate strict default, then frozen)

## candidate (strict default)
| backend condition | crashed | commits | wrong commits | unique-target accuracy | searches/request | ms/request |
|---|---|---|---|---|---|---|
| normal (exact official search) | no | 280 | 0 | 100.0% | 1.49 | 1.0 |
| timeout on every call | no | 0 | 0 | 0.0% | 0.00 | 0.6 |
| exception on every 3rd call | no | 280 | 0 | 100.0% | 1.34 | 1.0 |
| empty result on every call | no | 0 | 0 | 0.0% | 5.00 | 0.6 |
| partial: 20% of hits silently missing | no | 281 | 2 | 99.4% | 1.56 | 1.0 |
| duplicate hits | no | 0 | 0 | 100.0% | 2.11 | 1.2 |
| malformed products (10% no price, 10% 'abc', 10% None) | **YES: TypeError: int() argument must be a string, a bytes-like obje** | | | | | |
| delayed: 10 ms per search | no | 280 | 0 | 100.0% | 1.49 | 22.8 |
| out-of-order: stale result 50% of the time | no | 280 | 0 | 100.0% | 1.51 | 1.0 |
| silently returns only the first 2 matches | no | 117 | 7 | 100.0% | 2.17 | 1.0 |
| returns only 3 matches AND signals has_more | no | 280 | 0 | 100.0% | 3.90 | 1.4 |


## frozen implementation
| backend condition | crashed | commits | wrong commits | unique-target accuracy | searches/request | ms/request |
|---|---|---|---|---|---|---|
| normal (exact official search) | no | 277 | 12 | 91.9% | 1.70 | 1.0 |
| timeout on every call | **YES: TimeoutError: search timed out** | | | | | |
| exception on every 3rd call | **YES: RuntimeError: backend error** | | | | | |
| empty result on every call | no | 0 | 0 | 0.0% | 5.08 | 0.5 |
| partial: 20% of hits silently missing | no | 281 | 15 | 90.4% | 1.73 | 1.0 |
| duplicate hits | no | 0 | 0 | 91.9% | 2.30 | 1.1 |
| malformed products (10% no price, 10% 'abc', 10% None) | **YES: TypeError: int() argument must be a string, a bytes-like obje** | | | | | |
| delayed: 10 ms per search | no | 277 | 12 | 91.9% | 1.70 | 26.1 |
| out-of-order: stale result 50% of the time | no | 276 | 11 | 92.2% | 1.67 | 1.0 |
| silently returns only the first 2 matches | no | 124 | 16 | 91.9% | 2.34 | 1.0 |
| returns only 3 matches AND signals has_more | no | 174 | 23 | 91.9% | 2.19 | 1.0 |


Findings:
- Timeout and exception: **contained in the candidate; the frozen code crashes the whole run.** With every call failing the candidate emits nothing and answers nothing, but does not crash.
- **Malformed products crash both versions** (`int(None)` on the price). Not fixed. The official local search cannot produce them.
- **Incomplete results are not always protected from being treated as exhaustive.** They are protected when the backend signals it: the list reaches the limit, or `has_more` is reported (candidate: 0 wrong commits; frozen: 23). If a backend silently returns fewer matches (20% missing, or only the first 2), the agent trusts the list: 2 and 7 wrong commits respectively.
- Duplicate hits make a product look non-unique, so there are no early commits but no wrong ones. Stale (out-of-order) responses produced no wrong commit in this run, but the agent does not check returned products against the request, so that is not a guarantee. Delay scales linearly with the number of searches (about 1.5 searches per request).
- Empty results trigger up to 5 relaxation searches per request (5.00 searches per request), a wasteful but harmless path.

## 8. Remaining known limitations

- The hidden set's wording and correction structures are unknown; all sets here are generated by us and their intervals describe those sets only.
- Strict mode leaves about a third of commits wrong on unfamiliar correction structures (27% to 39% interval) and costs about 2 points on ordinary requests.
- Two strict-mode design gaps (section 5), a malformed-product crash, silent-omission backends, near-match answers to impossible requests, out-of-catalogue brands without a marker word.
- Rezolve and LLM paths were never run live. Zero observed failures anywhere in this document is reported with an upper bound, not as zero risk.
- The organisers' runs will not carry our environment variables: the code defaults decide the behaviour.

## 9. Recommended configuration and commands

**Merge the candidate** (the three code files and the test file; verified by rehearsal; nothing has been merged):
```bash
cd ps1-anticipatory-commerce
cp candidate/agent.py candidate/nlu.py candidate/rezolve.py .
cp candidate/tests/test_holdout_fixes.py tests/
```

**Strict or lenient: decided, lenient.** The candidate's code default is now lenient, so the organisers' runs (which will not set our environment variables) use it. Strict mode stays available with `AGENT_STRICT_CLEAN=1` for a heavier-penalty scenario (section 4: break-even falls to 14% at 2x and 9% at 3x).
Everything else in this recommendation is unchanged: no LLM, no Rezolve variables, local search.

Run the agent: `AGENT_LLM=0 python3 evaluate.py --agent agent.py --log results_dev.jsonl` (after merging; or `cd candidate && AGENT_LLM=0 python3 evaluate.py --agent agent.py` without merging)

Reproduce everything in this document:
```bash
python3 verify/gen_verify.py
python3 verify/run_verify.py candidate candidate verify/E_corrections.jsonl verify/F1_ordinary.jsonl verify/F2_ordinary_unfamiliar.jsonl
python3 verify/run_verify.py . frozen verify/E_corrections.jsonl verify/F1_ordinary.jsonl verify/F2_ordinary_unfamiliar.jsonl
python3 verify/report_verify.py && python3 verify/sensitivity.py
python3 verify/impossible.py candidate candidate && python3 verify/impossible.py . frozen
python3 verify/backend_probe.py candidate "candidate" && python3 verify/backend_probe.py . "frozen"
python3 -m unittest discover -s tests; (cd candidate && python3 -m unittest discover -s tests)
```
