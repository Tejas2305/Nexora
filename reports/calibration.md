# Confidence calibration audit

Fit: synthetic seeds 21-30 only. Evaluated on dev and on synthetic seeds 201-205, neither used for fitting.

Fit data: 3000 requests, 3000 unique texts, 2346 commits.

## dev (never used for fitting)

- commits: 221, Brier 0.00010, ECE 0.00541, error-rate 95% upper bound 1.71%

| confidence bin | n | mean confidence | observed accuracy |
|---|---|---|---|
| [0.50,0.90) | 1 | 0.8889 | 1.0000 |
| [0.95,0.99) | 24 | 0.9843 | 1.0000 |
| [0.99,1.00) | 196 | 0.9964 | 1.0000 |

## synthetic held-out seeds

- commits: 1148, Brier 0.00009, ECE 0.00518, error-rate 95% upper bound 0.33%

| confidence bin | n | mean confidence | observed accuracy |
|---|---|---|---|
| [0.50,0.90) | 3 | 0.8889 | 1.0000 |
| [0.95,0.99) | 148 | 0.9841 | 1.0000 |
| [0.99,1.00) | 997 | 0.9967 | 1.0000 |

## Bucket support (fit set)

| bucket | right | total |
|---|---|---|
| fast|category|n|0 | 470 | 470 |
| lag|size|n|0 | 418 | 418 |
| lag|colour|n|0 | 411 | 411 |
| lag|brand|n|0 | 292 | 292 |
| fast|max_price|n|0 | 230 | 230 |
| fast|category|n|1 | 108 | 108 |
| lag|size|n|1 | 106 | 106 |
| lag|colour|n|1 | 94 | 94 |
| lag|brand|n|1 | 89 | 89 |
| lag|max_price|n|0 | 49 | 49 |
| fast|max_price|n|1 | 48 | 48 |
| lag|category|n|0 | 21 | 21 |
| lag|max_price|n|1 | 7 | 7 |
| lag|category|n|1 | 3 | 3 |

Leave-one-seed-out Brier: mean 0.00021 (min 0.00006, max 0.00057).

## Interpretation

- Every observed commit is correct, so observed accuracy is 1.0 in every bin and the table can only measure how much evidence
  each situation has. The confidence is a smoothed evidence count, **not** a calibrated probability of a wrong commit.
- Synthetic requests are drawn from the same 1,074-product catalogue with a correction rate chosen by us; they are not independent
  of each other and do not match the hidden set's distribution.
- Decision: keep `COMMIT_THRESHOLD = 0`. A threshold here would only cost earliness (see benchmark.md) without a measured safety gain.