## diag_A (default configuration)

Requests: 1230 (unique target 480, several valid products 610, no valid product 80, contradictory 60).

- Commitments emitted (all are final in the harness): 245
- Wrong commitments (product violates the final constraints, or none exist): **15** = 6.12% per commit, 95% CI 3.75% to 9.85%
- Requests with at least one wrong commit: 15 of 1230 = 1.22%
- Wrong commits made before the correction point: 0
- Provisional candidates held back (unique but not committed): 542, of which would have been wrong: 126
- Unique-target subset (480): official score **44.4** (95% bootstrap 43.4 to 45.3), final accuracy 469/480 = 97.71% (95% CI 95.94% to 98.72%), earliness 9.21%
- Several-valid-products subset (610): final answer valid 589/610 = 96.56%
- No-valid-answer requests (140): commits emitted 15 in 15 requests; a final answer was still returned for 140
- Searches per request 1.84, wasted 0.84; latency 0.065 ms/word, p95 0.231 ms

| kind | requests | commits | wrong commits | wrong rate (95% CI) | requests with wrong commit | unique: final accuracy | unique: score |
|---|---|---|---|---|---|---|---|
| ambiguous | 60 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 19/19 | 39.8 |
| brand_correction | 90 | 8 | 0 | 0.00% (0.00% to 32.44%) | 0 | 45/45 | 43.7 |
| budget_correction | 90 | 14 | 0 | 0.00% (0.00% to 21.53%) | 0 | 47/47 | 48.1 |
| colour_negation | 90 | 7 | 0 | 0.00% (0.00% to 35.43%) | 0 | 8/8 | 51.0 |
| contradictory | 60 | 14 | 14 | 100.00% (78.47% to 100.00%) | 14 | - | - |
| hinglish | 100 | 55 | 0 | 0.00% (0.00% to 6.53%) | 0 | 55/55 | 52.0 |
| incomplete | 70 | 2 | 0 | 0.00% (0.00% to 65.76%) | 0 | 5/5 | 40.0 |
| last_moment | 90 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 63/63 | 39.9 |
| late_category | 70 | 38 | 0 | 0.00% (0.00% to 9.18%) | 0 | 38/38 | 47.0 |
| misspell | 110 | 30 | 0 | 0.00% (0.00% to 11.35%) | 0 | 44/55 | 35.4 |
| no_product | 80 | 1 | 1 | 100.00% (20.65% to 100.00%) | 1 | - | - |
| non_unique | 70 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 1/1 | 40.0 |
| plain | 100 | 43 | 0 | 0.00% (0.00% to 8.20%) | 0 | 53/53 | 46.8 |
| repeated | 60 | 33 | 0 | 0.00% (0.00% to 10.43%) | 0 | 35/35 | 53.6 |
| size_correction | 90 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 56/56 | 39.8 |