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
