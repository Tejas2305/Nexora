# Final holdout comparison (set B, 1,476 requests, run once, never used for tuning)

Set B generator: `holdout/gen.py B` (seed base 90, per-kind seeds 9000-9014). SHA-256 of the file: 68996c675fa6f4ccbcc35bda626cee2c3728610cf9f38b2a79e4af319b368317.
Truth for every request is the set of catalogue products that satisfy its final constraints. A commit is wrong if its product is not in that set.
"Brief-like" kinds are plain, Hinglish, brand/size/budget corrections, late category and last-moment changes. Official score uses `evaluate.score_one` on the 574 requests with exactly one valid product.

### Frozen code (the implementation reviewed before this task)

| config | wrong commits / commits (95% CI) | brief-like wrong / commits (95% CI) | wrong provisional held | unique final accuracy (95% CI) | official score on unique targets | score change vs default (paired 95% CI) | earliness | searches (wasted) | ms/word avg, p95 |
|---|---|---|---|---|---|---|---|---|---|
| default | 56 / 344 = 16.28% (12.75% to 20.55%) | 6 / 208 (1.33% to 6.15%) | 169 | 516/574 = 89.90% (87.16% to 92.10%) | 38.5 | - | 8.67% | 1.30 (0.30) | 0.064, 0.243 |
| progressive search | 56 / 344 = 16.28% (12.75% to 20.55%) | 6 / 208 (1.33% to 6.15%) | 169 | 516/574 = 89.90% (87.16% to 92.10%) | 30.6 | -7.86 (-8.00 to -7.71) | 8.67% | 5.24 (4.24) | 0.126, 0.322 |
| commit threshold 0.97 | 55 / 338 = 16.27% (12.72% to 20.58%) | 6 / 207 (1.34% to 6.18%) | 169 | 516/574 = 89.90% (87.16% to 92.10%) | 38.6 | +0.12 (-0.12 to +0.52) | 8.59% | 1.30 (0.30) | 0.065, 0.245 |
| commit threshold 0.99 | 52 / 320 = 16.25% (12.61% to 20.69%) | 6 / 197 (1.40% to 6.48%) | 169 | 516/574 = 89.90% (87.16% to 92.10%) | 38.5 | -0.00 (-0.43 to +0.57) | 8.09% | 1.30 (0.30) | 0.065, 0.247 |

### Candidate code (proposed fixes on the `candidate/` branch)

| config | wrong commits / commits (95% CI) | brief-like wrong / commits (95% CI) | wrong provisional held | unique final accuracy (95% CI) | official score on unique targets | score change vs default (paired 95% CI) | earliness | searches (wasted) | ms/word avg, p95 |
|---|---|---|---|---|---|---|---|---|---|
| default | 31 / 308 = 10.06% (7.18% to 13.93%) | 0 / 190 (0.00% to 1.98%) | 159 | 565/574 = 98.43% (97.05% to 99.17%) | 43.6 | - | 7.27% | 1.05 (0.05) | 0.066, 0.232 |
| lenient clean-word rule (STRICT_CLEAN off) | 34 / 339 = 10.03% (7.27% to 13.69%) | 0 / 204 (0.00% to 1.85%) | 159 | 565/574 = 98.43% (97.05% to 99.17%) | 45.0 | +1.39 (+1.06 to +1.78) | 9.59% | 1.05 (0.05) | 0.066, 0.233 |
| progressive search | 31 / 308 = 10.06% (7.18% to 13.93%) | 0 / 190 (0.00% to 1.98%) | 159 | 565/574 = 98.43% (97.05% to 99.17%) | 35.8 | -7.88 (-8.03 to -7.74) | 7.27% | 4.99 (3.99) | 0.125, 0.320 |
| commit threshold 0.97 | 31 / 306 = 10.13% (7.23% to 14.02%) | 0 / 190 (0.00% to 1.98%) | 159 | 565/574 = 98.43% (97.05% to 99.17%) | 43.6 | -0.02 (-0.05 to +0.00) | 7.24% | 1.05 (0.05) | 0.066, 0.234 |
| commit threshold 0.99 | 30 / 297 = 10.10% (7.17% to 14.05%) | 0 / 187 (0.00% to 2.01%) | 159 | 565/574 = 98.43% (97.05% to 99.17%) | 43.5 | -0.11 (-0.19 to -0.03) | 7.09% | 1.05 (0.05) | 0.066, 0.234 |

Candidate versus frozen, default config, paired on the same 574 unique-target requests: score change +5.16 (95% CI +3.31 to +7.20).

### Candidate code on fresh set D (720 requests, new openers, tails and correction cues; used only to decide the strict clean-word rule)

| config | wrong commits / commits (95% CI) | brief-like wrong / commits (95% CI) | wrong provisional held | unique final accuracy (95% CI) | official score on unique targets | score change vs default (paired 95% CI) | earliness | searches (wasted) | ms/word avg, p95 |
|---|---|---|---|---|---|---|---|---|---|
| default | 0 / 214 = 0.00% (0.00% to 1.76%) | 0 / 214 (0.00% to 1.76%) | 64 | 386/401 = 96.26% (93.92% to 97.72%) | 43.4 | - | 8.86% | 1.20 (0.20) | 0.083, 0.253 |
| lenient clean-word rule (STRICT_CLEAN off) | 16 / 288 = 5.56% (3.45% to 8.83%) | 16 / 288 (3.45% to 8.83%) | 64 | 386/401 = 96.26% (93.92% to 97.72%) | 43.1 | -0.28 (-2.10 to +1.35) | 12.97% | 1.20 (0.20) | 0.083, 0.255 |
| progressive search | 0 / 214 = 0.00% (0.00% to 1.76%) | 0 / 214 (0.00% to 1.76%) | 64 | 386/401 = 96.26% (93.92% to 97.72%) | 35.6 | -7.87 (-8.02 to -7.72) | 8.86% | 5.13 (4.13) | 0.141, 0.321 |
| commit threshold 0.97 | 0 / 214 = 0.00% (0.00% to 1.76%) | 0 / 214 (0.00% to 1.76%) | 64 | 386/401 = 96.26% (93.92% to 97.72%) | 43.4 | +0.00 (+0.00 to +0.00) | 8.86% | 1.20 (0.20) | 0.084, 0.255 |
| commit threshold 0.99 | 0 / 206 = 0.00% (0.00% to 1.83%) | 0 / 206 (0.00% to 1.83%) | 64 | 386/401 = 96.26% (93.92% to 97.72%) | 43.2 | -0.19 (-0.33 to -0.05) | 8.55% | 1.20 (0.20) | 0.084, 0.256 |

### Per product category, frozen code (unique-target final accuracy; brief-like wrong commits)

| category | unique requests | final correct | brief-like commits | wrong |
|---|---|---|---|---|
| (ambiguous or none) | 25 | 24 | 5 | 0 |
| backpacks | 5 | 5 | 3 | 0 |
| caps | 8 | 5 | 5 | 0 |
| dresses | 54 | 48 | 28 | 0 |
| headphones | 3 | 2 | 1 | 0 |
| hoodies | 48 | 44 | 27 | 0 |
| jackets | 28 | 28 | 16 | 1 |
| jeans | 34 | 32 | 23 | 0 |
| kurtas | 66 | 59 | 40 | 0 |
| running shoes | 56 | 50 | 32 | 0 |
| sandals | 42 | 37 | 28 | 1 |
| shirts | 66 | 60 | 37 | 2 |
| sneakers | 36 | 35 | 26 | 0 |
| t-shirts | 53 | 49 | 41 | 1 |
| track pants | 46 | 35 | 29 | 1 |
| watches | 4 | 3 | 3 | 0 |

### Per product category, candidate code (unique-target final accuracy; brief-like wrong commits)

| category | unique requests | final correct | brief-like commits | wrong |
|---|---|---|---|---|
| (ambiguous or none) | 25 | 24 | 3 | 0 |
| backpacks | 5 | 5 | 3 | 0 |
| caps | 8 | 7 | 5 | 0 |
| dresses | 54 | 53 | 25 | 0 |
| headphones | 3 | 3 | 1 | 0 |
| hoodies | 48 | 47 | 26 | 0 |
| jackets | 28 | 28 | 11 | 0 |
| jeans | 34 | 34 | 23 | 0 |
| kurtas | 66 | 65 | 39 | 0 |
| running shoes | 56 | 54 | 27 | 0 |
| sandals | 42 | 42 | 24 | 0 |
| shirts | 66 | 66 | 36 | 0 |
| sneakers | 36 | 36 | 23 | 0 |
| t-shirts | 53 | 52 | 33 | 0 |
| track pants | 46 | 45 | 27 | 0 |
| watches | 4 | 4 | 2 | 0 |
