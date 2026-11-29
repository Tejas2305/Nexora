# Commit safety report

Default configuration. Reasons are the per-word state of the commit engine.

## dev (300 requests)

- commit attempts (emitted commits): 219
- correct: 219, wrong: 0
- wrong-commit rate, 95% upper bound: 1.724% per commit
- requests with a commit reversal (second commit): 0
- requests with no early commit: 81
- commits earlier than the oracle point: 5
- requests that waited past the oracle point: 163
- words waited past the oracle point, by reason: {"lag": 166, "pending": 74, "hold": 1}
- all words by commit-engine state: {"not_unique": 1256, "few_slots": 1066, "pending": 665, "already_committed": 398, "lag": 306, "committed": 219, "hold": 77}

## synthetic_heldout (1500 requests)

- commit attempts (emitted commits): 1133
- correct: 1133, wrong: 0
- wrong-commit rate, 95% upper bound: 0.338% per commit
- requests with a commit reversal (second commit): 0
- requests with no early commit: 367
- all words by commit-engine state: {"few_slots": 5844, "not_unique": 5072, "pending": 3193, "already_committed": 2483, "hold": 1834, "lag": 1760, "committed": 1133, "incomplete_results": 56}
