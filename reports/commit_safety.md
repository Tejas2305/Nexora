# Commit safety report

Default configuration. Reasons are the per-word state of the commit engine.

## dev (300 requests)

- commit attempts (emitted commits): 221
- correct: 221, wrong: 0
- wrong-commit rate, 95% upper bound: 1.709% per commit
- requests with a commit reversal (second commit): 0
- requests with no early commit: 79
- commits earlier than the oracle point: 5
- requests that waited past the oracle point: 163
- words waited past the oracle point, by reason: {"lag": 159, "pending": 73, "hold": 1}
- all words by commit-engine state: {"not_unique": 1256, "few_slots": 1066, "pending": 665, "already_committed": 405, "lag": 297, "committed": 221, "hold": 77}

## synthetic_heldout (1500 requests)

- commit attempts (emitted commits): 1148
- correct: 1148, wrong: 0
- wrong-commit rate, 95% upper bound: 0.334% per commit
- requests with a commit reversal (second commit): 0
- requests with no early commit: 352
- all words by commit-engine state: {"few_slots": 5844, "not_unique": 5128, "pending": 3193, "already_committed": 2741, "hold": 1758, "lag": 1563, "committed": 1148}
