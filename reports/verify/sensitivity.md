### Strict minus lenient: official-score change if the wrong-commit penalty were P (paired, 95% CI)

The official penalty is P = 1. The README says weights may change, so heavier values are shown for sensitivity only; nothing was tuned.

| set | P = 1 (official) | P = 2 | P = 3 | P = 5 |
|---|---|---|---|---|
| E: unfamiliar correction structures | +5.36 (+3.49 to +7.49) | +12.72 (+9.16 to +16.91) | +20.07 (+14.75 to +26.32) | +34.79 (+25.98 to +45.12) |
| F1: ordinary, familiar tails | -1.98 (-2.53 to -1.48) | -1.98 (-2.53 to -1.48) | -1.98 (-2.53 to -1.48) | -1.98 (-2.53 to -1.48) |
| F2: ordinary, unfamiliar tails | -2.15 (-2.67 to -1.66) | -2.15 (-2.67 to -1.66) | -2.15 (-2.67 to -1.66) | -2.15 (-2.67 to -1.66) |

Real dev requests (official evaluator, 300 requests, no wrong commits either way): strict minus lenient **-0.15** (95% CI -0.33 to -0.03).

### Break-even: what share q of the hidden set must be corrections with unfamiliar structure for strict to win?

Model: expected change = q x (gain on set E) + (1 - q) x (average change on F1 and F2). Break-even q = cost / (gain + cost).

| penalty P | gain on E-like requests | cost on ordinary requests | break-even q |
|---|---|---|---|
| 1 | +5.36 | -2.07 | 28% |
| 2 | +12.72 | -2.07 | 14% |
| 3 | +20.07 | -2.07 | 9% |
| 5 | +34.79 | -2.07 | 6% |

In the dev set about 18% of requests contain a correction at all, and every dev correction uses wording the agent already knows.