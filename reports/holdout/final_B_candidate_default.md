## final_B (default configuration)

Requests: 1476 (unique target 574, several valid products 734, no valid product 96, contradictory 72).

- Commitments emitted (all are final in the harness): 308
- Wrong commitments (product violates the final constraints, or none exist): **31** = 10.06% per commit, 95% CI 7.18% to 13.93%
- Requests with at least one wrong commit: 31 of 1476 = 2.10%
- Wrong commits later invalidated by a correction in the same request: 0
- Provisional candidates held back (unique but not committed): 652, of which would have been wrong: 159
- Unique-target subset (574): official score **43.6** (95% bootstrap 42.9 to 44.5), final accuracy 565/574 = 98.43% (95% CI 97.05% to 99.17%), earliness 7.27%
- Several-valid-products subset (734): final answer valid 715/734 = 97.41%
- No-valid-answer requests (168): commits emitted 30 in 30 requests; a final answer was still returned for 168
- Searches per request 1.78, wasted 0.78; latency 0.066 ms/word, p95 0.236 ms

- Scope, kinds like the brief (plain, Hinglish, corrections, late constraints): 756 requests, 190 commits, 0 wrong = 0.00% (95% CI 0.00% to 1.98%)
- Scope, stress kinds beyond the brief: 720 requests, 118 commits, 31 wrong = 26.27% (95% CI 19.17% to 34.87%)

| kind | requests | commits | wrong commits | wrong rate (95% CI) | requests with wrong commit | unique: final accuracy | unique: score |
|---|---|---|---|---|---|---|---|
| ambiguous | 72 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 17/18 | 37.4 |
| brand_correction | 108 | 12 | 0 | 0.00% (0.00% to 24.25%) | 0 | 59/59 | 45.1 |
| budget_correction | 108 | 16 | 0 | 0.00% (0.00% to 19.36%) | 0 | 61/61 | 46.5 |
| colour_negation | 108 | 10 | 0 | 0.00% (0.00% to 27.75%) | 0 | 11/11 | 46.6 |
| contradictory | 72 | 24 | 24 | 100.00% (86.20% to 100.00%) | 24 | - | - |
| hinglish | 120 | 63 | 0 | 0.00% (0.00% to 5.75%) | 0 | 63/63 | 52.0 |
| incomplete | 84 | 1 | 0 | 0.00% (0.00% to 79.35%) | 0 | 6/6 | 41.0 |
| last_moment | 108 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 68/68 | 39.9 |
| late_category | 84 | 46 | 0 | 0.00% (0.00% to 7.71%) | 0 | 46/46 | 40.9 |
| misspell | 132 | 48 | 1 | 2.08% (0.37% to 10.90%) | 1 | 64/72 | 39.5 |
| no_product | 96 | 6 | 6 | 100.00% (60.97% to 100.00%) | 6 | - | - |
| non_unique | 84 | 2 | 0 | 0.00% (0.00% to 65.76%) | 0 | 2/2 | 48.6 |
| plain | 120 | 53 | 0 | 0.00% (0.00% to 6.76%) | 0 | 64/64 | 46.3 |
| repeated | 72 | 27 | 0 | 0.00% (0.00% to 12.46%) | 0 | 37/37 | 45.1 |
| size_correction | 108 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 67/67 | 39.9 |