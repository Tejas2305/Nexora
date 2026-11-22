## final_B (default configuration)

Requests: 1476 (unique target 574, several valid products 734, no valid product 96, contradictory 72).

- Commitments emitted (all are final in the harness): 344
- Wrong commitments (product violates the final constraints, or none exist): **56** = 16.28% per commit, 95% CI 12.75% to 20.55%
- Requests with at least one wrong commit: 55 of 1476 = 3.73%
- Wrong commits later invalidated by a correction in the same request: 3
- Provisional candidates held back (unique but not committed): 621, of which would have been wrong: 169
- Unique-target subset (574): official score **38.5** (95% bootstrap 36.1 to 40.4), final accuracy 516/574 = 89.90% (95% CI 87.16% to 92.10%), earliness 8.67%
- Several-valid-products subset (734): final answer valid 659/734 = 89.78%
- No-valid-answer requests (168): commits emitted 34 in 33 requests; a final answer was still returned for 168
- Searches per request 1.94, wasted 0.94; latency 0.063 ms/word, p95 0.228 ms

- Scope, kinds like the brief (plain, Hinglish, corrections, late constraints): 756 requests, 208 commits, 6 wrong = 2.88% (95% CI 1.33% to 6.15%)
- Scope, stress kinds beyond the brief: 720 requests, 136 commits, 50 wrong = 36.76% (95% CI 29.13% to 45.13%)

| kind | requests | commits | wrong commits | wrong rate (95% CI) | requests with wrong commit | unique: final accuracy | unique: score |
|---|---|---|---|---|---|---|---|
| ambiguous | 72 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 17/18 | 37.4 |
| brand_correction | 108 | 19 | 1 | 5.26% (0.94% to 24.64%) | 1 | 55/59 | 42.0 |
| budget_correction | 108 | 26 | 0 | 0.00% (0.00% to 12.87%) | 0 | 52/61 | 39.7 |
| colour_negation | 108 | 18 | 12 | 66.67% (43.75% to 83.72%) | 12 | 5/11 | -8.6 |
| contradictory | 72 | 25 | 25 | 100.00% (86.68% to 100.00%) | 24 | - | - |
| hinglish | 120 | 63 | 0 | 0.00% (0.00% to 5.75%) | 0 | 63/63 | 52.0 |
| incomplete | 84 | 4 | 0 | 0.00% (0.00% to 48.99%) | 0 | 6/6 | 41.0 |
| last_moment | 108 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 64/68 | 37.0 |
| late_category | 84 | 45 | 1 | 2.22% (0.39% to 11.57%) | 1 | 44/46 | 41.4 |
| misspell | 132 | 45 | 1 | 2.22% (0.39% to 11.57%) | 1 | 57/72 | 35.8 |
| no_product | 96 | 9 | 9 | 100.00% (70.08% to 100.00%) | 9 | - | - |
| non_unique | 84 | 2 | 0 | 0.00% (0.00% to 65.76%) | 0 | 2/2 | 51.6 |
| plain | 120 | 53 | 2 | 3.77% (1.04% to 12.75%) | 2 | 60/64 | 41.1 |
| repeated | 72 | 33 | 3 | 9.09% (3.14% to 23.57%) | 3 | 31/37 | 32.5 |
| size_correction | 108 | 2 | 2 | 100.00% (34.24% to 100.00%) | 2 | 60/67 | 32.1 |