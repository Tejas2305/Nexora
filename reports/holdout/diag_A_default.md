## diag_A (default configuration)

Requests: 1230 (unique target 480, several valid products 610, no valid product 80, contradictory 60).

- Commitments emitted (all are final in the harness): 254
- Wrong commitments (product violates the final constraints, or none exist): **34** = 13.39% per commit, 95% CI 9.74% to 18.12%
- Requests with at least one wrong commit: 34 of 1230 = 2.76%
- Wrong commits made before the correction point: 0
- Provisional candidates held back (unique but not committed): 523, of which would have been wrong: 143
- Unique-target subset (480): official score **38.3** (95% bootstrap 36.3 to 40.3), final accuracy 422/480 = 87.92% (95% CI 84.70% to 90.54%), earliness 8.42%
- Several-valid-products subset (610): final answer valid 541/610 = 88.69%
- No-valid-answer requests (140): commits emitted 18 in 18 requests; a final answer was still returned for 140
- Searches per request 2.03, wasted 1.03; latency 0.064 ms/word, p95 0.231 ms

| kind | requests | commits | wrong commits | wrong rate (95% CI) | requests with wrong commit | unique: final accuracy | unique: score |
|---|---|---|---|---|---|---|---|
| ambiguous | 60 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 19/19 | 39.8 |
| brand_correction | 90 | 11 | 3 | 27.27% (9.75% to 56.57%) | 3 | 36/45 | 29.7 |
| budget_correction | 90 | 17 | 0 | 0.00% (0.00% to 18.43%) | 0 | 40/47 | 39.8 |
| colour_negation | 90 | 13 | 7 | 53.85% (29.14% to 76.79%) | 7 | 7/8 | 43.5 |
| contradictory | 60 | 14 | 14 | 100.00% (78.47% to 100.00%) | 14 | - | - |
| hinglish | 100 | 55 | 0 | 0.00% (0.00% to 6.53%) | 0 | 55/55 | 52.0 |
| incomplete | 70 | 2 | 0 | 0.00% (0.00% to 65.76%) | 0 | 5/5 | 40.0 |
| last_moment | 90 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 59/63 | 36.8 |
| late_category | 70 | 36 | 1 | 2.78% (0.49% to 14.17%) | 1 | 35/38 | 42.7 |
| misspell | 110 | 28 | 0 | 0.00% (0.00% to 12.06%) | 0 | 38/55 | 29.9 |
| no_product | 80 | 4 | 4 | 100.00% (51.01% to 100.00%) | 4 | - | - |
| non_unique | 70 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 1/1 | 40.0 |
| plain | 100 | 43 | 1 | 2.33% (0.41% to 12.06%) | 1 | 48/53 | 41.0 |
| repeated | 60 | 29 | 2 | 6.90% (1.91% to 21.96%) | 2 | 29/35 | 38.8 |
| size_correction | 90 | 2 | 2 | 100.00% (34.24% to 100.00%) | 2 | 50/56 | 33.1 |