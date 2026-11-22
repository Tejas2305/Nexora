## cues_C (default configuration)

Requests: 360 (unique target 222, several valid products 138, no valid product 0, contradictory 0).

- Commitments emitted (all are final in the harness): 64
- Wrong commitments (product violates the final constraints, or none exist): **31** = 48.44% per commit, 95% CI 36.63% to 60.42%
- Requests with at least one wrong commit: 31 of 360 = 8.61%
- Wrong commits later invalidated by a correction in the same request: 31
- Provisional candidates held back (unique but not committed): 298, of which would have been wrong: 99
- Unique-target subset (222): official score **28.1** (95% bootstrap 23.7 to 32.3), final accuracy 198/222 = 89.19% (95% CI 84.42% to 92.63%), earliness 4.37%
- Several-valid-products subset (138): final answer valid 129/138 = 93.48%
- No-valid-answer requests (0): commits emitted 0 in 0 requests; a final answer was still returned for 0
- Searches per request 1.71, wasted 0.71; latency 0.059 ms/word, p95 0.213 ms

- Scope, kinds like the brief (plain, Hinglish, corrections, late constraints): 360 requests, 64 commits, 31 wrong = 48.44% (95% CI 36.63% to 60.42%)
- Scope, stress kinds beyond the brief: 0 requests, 0 commits, 0 wrong = 0.00% (95% CI 0.00% to 100.00%)

| kind | requests | commits | wrong commits | wrong rate (95% CI) | requests with wrong commit | unique: final accuracy | unique: score |
|---|---|---|---|---|---|---|---|
| brand_correction | 90 | 18 | 6 | 33.33% (16.28% to 56.25%) | 6 | 49/55 | 34.9 |
| budget_correction | 90 | 22 | 1 | 4.55% (0.81% to 21.80%) | 1 | 47/58 | 35.9 |
| last_moment | 90 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 46/49 | 37.1 |
| size_correction | 90 | 24 | 24 | 100.00% (86.20% to 100.00%) | 24 | 56/60 | 6.8 |