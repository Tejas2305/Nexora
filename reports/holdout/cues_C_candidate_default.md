## cues_C (default configuration)

Requests: 360 (unique target 222, several valid products 138, no valid product 0, contradictory 0).

- Commitments emitted (all are final in the harness): 60
- Wrong commitments (product violates the final constraints, or none exist): **27** = 45.00% per commit, 95% CI 33.09% to 57.51%
- Requests with at least one wrong commit: 27 of 360 = 7.50%
- Wrong commits later invalidated by a correction in the same request: 27
- Provisional candidates held back (unique but not committed): 305, of which would have been wrong: 93
- Unique-target subset (222): official score **35.0** (95% bootstrap 30.7 to 38.7), final accuracy 222/222 = 100.00% (95% CI 98.30% to 100.00%), earliness 6.09%
- Several-valid-products subset (138): final answer valid 138/138 = 100.00%
- No-valid-answer requests (0): commits emitted 0 in 0 requests; a final answer was still returned for 0
- Searches per request 1.43, wasted 0.42; latency 0.061 ms/word, p95 0.216 ms

- Scope, kinds like the brief (plain, Hinglish, corrections, late constraints): 360 requests, 60 commits, 27 wrong = 45.00% (95% CI 33.09% to 57.51%)
- Scope, stress kinds beyond the brief: 0 requests, 0 commits, 0 wrong = 0.00% (95% CI 0.00% to 100.00%)

| kind | requests | commits | wrong commits | wrong rate (95% CI) | requests with wrong commit | unique: final accuracy | unique: score |
|---|---|---|---|---|---|---|---|
| brand_correction | 90 | 16 | 3 | 18.75% (6.59% to 43.01%) | 3 | 55/55 | 44.0 |
| budget_correction | 90 | 20 | 0 | 0.00% (0.00% to 16.11%) | 0 | 58/58 | 48.5 |
| last_moment | 90 | 0 | 0 | 0.00% (0.00% to 100.00%) | 0 | 49/49 | 39.9 |
| size_correction | 90 | 24 | 24 | 100.00% (86.20% to 100.00%) | 24 | 60/60 | 9.8 |