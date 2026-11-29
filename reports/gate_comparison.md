# Commit gate comparison, leave-one-group-out

Each held-out group is scored by models trained on the other five groups. Groups: dev (official), A, B, C, D, ADV (synthetic). A and B are limited to brief-like kinds. Cells are wrong commits / commits, then the unique-target official score.

Break-even per fold: `p* = (P + w*r/n) / (P + w*(r+1)/n)` with P = wrong-commit penalty, w = earliness weight, n = mean request words, r = mean words still to come at commit under the rule gate, all measured on the training groups. P = 1.0, w = 0.6 are read from `evaluate.py`. Final fit: n = 14.23, r = 1.06, p* = 0.9612.

| policy | dev | A | B | C | D | ADV | mean score | total wrong |
|---|---|---|---|---|---|---|---|---|
| rule | 0/219, 46.0 | 0/147, 43.8 | 0/190, 44.4 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 | 43.70 | 2 |
| bucket&rule | 0/123, 43.5 | 0/127, 43.7 | 0/166, 44.3 | 0/18, 42.0 | 0/172, 42.7 | 1/28, 42.1 | 43.05 | 1 |
| LR | 9/261, 44.1 | 0/316, 48.0 | 1/347, 48.0 | 2/205, 46.2 | 7/345, 47.2 | 9/122, 42.3 | 45.98 | 28 |
| LR&rule | 0/210, 45.5 | 0/147, 43.7 | 0/185, 44.3 | 0/18, 42.0 | 0/208, 43.3 | 1/57, 43.5 | 43.72 | 1 |
| stumps | 6/203, 43.9 | 0/257, 47.9 | 1/306, 47.8 | 2/138, 45.4 | 6/328, 45.8 | 5/114, 44.9 | 45.95 | 20 |
| stumps&rule | 0/171, 44.7 | 0/145, 43.7 | 0/181, 44.3 | 0/18, 42.0 | 0/203, 43.2 | 1/56, 43.4 | 43.56 | 1 |

## Paired dev difference against the rule gate (95% bootstrap, 2000 draws)

| policy | dev score difference | 95% CI |
|---|---|---|
| bucket&rule | -2.50 | -2.99 to -2.03 |
| LR | -1.94 | -4.15 to -0.09 |
| LR&rule | -0.51 | -0.75 to -0.29 |
| stumps | -2.15 | -4.01 to -0.61 |
| stumps&rule | -1.34 | -1.72 to -0.96 |

## Calibration quality, in-sample against out-of-sample

| model | Brier in-sample | Brier out-of-sample | log loss in-sample | log loss out-of-sample | moments |
|---|---|---|---|---|---|
| logistic | 0.0309 | 0.0472 | 0.1199 | 0.1900 | 6973 |
| stumps | 0.0328 | 0.0421 | 0.1286 | 0.1634 | 6973 |

Realised wrong rate among out-of-sample moments the model rated at or above p*:

- LR: 60 wrong of 4234 = 1.42% (p* implies a marginal rate near 3.9%)
- stumps: 54 wrong of 3569 = 1.51% (p* implies a marginal rate near 3.9%)

## Threshold sweep

Selection rule fixed before the sweep was read: adopt a learned gate only if out-of-sample dev score is within 0.2 of the rule gate, total wrong commits across the six groups are at most the rule gate's plus 1, and the six-group mean score improves by at least 0.5.

Rule gate: dev 46.01, mean 43.70, wrong 2.

| gate | threshold | dev | mean of six | total wrong | meets rule |
|---|---|---|---|---|---|
| LR | 0.5 | 45.94 | 41.65 | 138 | no |
| LR | 0.7 | 45.98 | 44.62 | 86 | no |
| LR | 0.8 | 46.20 | 45.88 | 62 | no |
| LR | 0.9 | 45.27 | 46.22 | 47 | no |
| LR | 0.95 | 44.43 | 45.97 | 30 | no |
| LR | 0.96 | 44.15 | 46.01 | 28 | no |
| LR | 0.97 | 43.88 | 45.78 | 28 | no |
| LR | 0.98 | 44.15 | 45.73 | 22 | no |
| LR | 0.99 | 43.80 | 45.15 | 18 | no |
| LR | 0.995 | 43.98 | 44.88 | 13 | no |
| LR | 0.999 | 43.18 | 43.57 | 11 | no |
| LR&rule | 0.5 | 46.01 | 43.70 | 2 | no |
| LR&rule | 0.7 | 46.01 | 43.70 | 2 | no |
| LR&rule | 0.8 | 45.99 | 43.70 | 2 | no |
| LR&rule | 0.9 | 45.83 | 43.67 | 2 | no |
| LR&rule | 0.95 | 45.67 | 43.61 | 2 | no |
| LR&rule | 0.96 | 45.53 | 43.72 | 1 | no |
| LR&rule | 0.97 | 45.40 | 43.69 | 1 | no |
| LR&rule | 0.98 | 45.16 | 43.63 | 1 | no |
| LR&rule | 0.99 | 44.82 | 43.51 | 1 | no |
| LR&rule | 0.995 | 44.50 | 43.13 | 1 | no |
| LR&rule | 0.999 | 43.45 | 42.00 | 1 | no |
| stumps | 0.5 | 45.86 | 41.77 | 137 | no |
| stumps | 0.7 | 46.31 | 45.98 | 66 | no |
| stumps | 0.8 | 46.01 | 46.34 | 58 | no |
| stumps | 0.9 | 44.45 | 45.47 | 39 | no |
| stumps | 0.95 | 44.84 | 45.83 | 25 | no |
| stumps | 0.96 | 43.86 | 45.95 | 20 | no |
| stumps | 0.97 | 43.97 | 45.68 | 18 | no |
| stumps | 0.98 | 43.84 | 45.24 | 11 | no |
| stumps | 0.99 | 44.33 | 44.48 | 7 | no |
| stumps | 0.995 | 44.02 | 43.71 | 4 | no |
| stumps | 0.999 | 43.57 | 41.24 | 2 | no |
| stumps|rule | 0.5 | 45.86 | 41.77 | 137 | no |
| stumps|rule | 0.7 | 46.31 | 45.98 | 66 | no |
| stumps|rule | 0.8 | 46.01 | 46.34 | 58 | no |
| stumps|rule | 0.9 | 44.80 | 45.53 | 39 | no |
| stumps|rule | 0.95 | 45.33 | 45.97 | 25 | no |
| stumps|rule | 0.96 | 45.20 | 46.09 | 21 | no |
| stumps|rule | 0.97 | 45.31 | 45.83 | 19 | no |
| stumps|rule | 0.98 | 45.42 | 45.48 | 12 | no |
| stumps|rule | 0.99 | 46.15 | 45.01 | 8 | no |
| stumps|rule | 0.995 | 46.40 | 44.73 | 5 | no |
| stumps|rule | 0.999 | 46.22 | 44.05 | 3 | no |

Gates meeting the selection rule: none

![score against threshold](threshold_sweep.png)
