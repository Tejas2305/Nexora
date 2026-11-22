# Anticipatory commerce agent (AgentX Challenge 1)

A shopping agent that reads a request one word at a time, searches early, and commits to a product only when it is safe.
Python 3.9+, standard library only. The organisers' original readme is in `STARTER_KIT_README.md`.

## 1. Problem

Requests like "black running shoes, size nine, under two thousand" arrive word by word. The score rewards committing the right product early,
punishes any wrong commit, requires accuracy at least equal to the baseline, and charges for extra searches.

## 2. What is different

- **Search early, commit late.** One cheap search at the second known filter, then local narrowing. A commit needs a unique product *and* evidence that the shopper is not about to correct themselves.
- **Corrections are first-class.** The last mention of a filter wins, correction cues hold commits, negations become exclusions.
- **Rules first, LLM optional.** The measured system is deterministic. An LLM can only veto or help the final lookup, never trigger a commit.

## 3. Architecture (as implemented)

`nlu.parse` (explicit filters, exclusions, pending values) -> `Agent.observe` (cache, one search, commit gates) -> `Agent.finish` (full re-check). See `AUDIT.md` section 1 for the diagram.

## 4. Early search

After two known filters the agent runs one search for up to 100 products and keeps them. Later filters narrow that list locally. A new search happens only when a correction invalidates the list. Dev average: 1.06 searches per request. The largest possible first-search result in this catalogue is 49 products, so the 100 limit never truncates.

## 5. Commit safety

A commit is emitted only if exactly one product matches and none of these hold: a correction cue was just seen, the sentence just ended, a value is half spoken (`twenty`, `size`, `navy`), the word is a unit or connector, a negation is unresolved, or the category is ambiguous. By default it waits one clean word after the product is pinned; price and category completions commit immediately.

## 6. Corrections and late constraints

"black, no wait, white", "size 9, sorry size 8", "under 4000, actually under 3000" resolve to the last value. A late extra constraint cannot change an already unique product, so it is safe to ignore for commit timing. Negations ("not red") are applied as exclusions to the candidates.

## 7. The LLM's actual role

Off unless `ANTHROPIC_API_KEY` is set. When on, it proposes filters only when the rules cannot reach exactly one product (and optionally vetoes a commit). Its output is validated against catalogue values, and brands must appear in the request text. No live model has been measured; see `AUDIT.md` section 7.

## 8. Run locally

```bash
python3 server.py        # tester UI at http://localhost:8000 (tick "Live typing" to send each finished word)
python3 demo.py "show me black Pacevo running shoes size nine under four thousand"
```

Optional settings are in `.env.example`. None are needed.

## 9. Evaluate

```bash
python3 evaluate.py --agent agent.py --log results_dev.jsonl
python3 -m unittest discover -s tests
python3 benchmark.py && python3 safety_report.py && python3 calibration_report.py && python3 coverage_report.py
```

## 10. Results (measured)

| | score | accuracy | wrong commits | earliness | searches/request |
|---|---|---|---|---|---|
| Official baseline, dev (300 requests) | 20.0 | 0.527 | 0 | 0% | 1.53 |
| This agent, dev (300 requests) | **46.2** (95% CI 45.4-47.0) | 1.000 | 0 of 221 commits | 10.5% | 1.06 |
| This agent, synthetic held-out (1,500, not official) | 47.8 | 1.000 | 0 of 1,148 commits | 13.2% | 1.06 |

"0 wrong commits" means none were observed. On the dev sample the 95% upper bound on the true wrong-commit rate is 1.7% per commit.
Synthetic requests come from our own generator (`synth.py`) and are not official results. Full ablations, per-tag and per-category tables are in `reports/`.
The Rezolve Labs integration (`rezolve.py`) and the live LLM path have not been tested against the real services.
