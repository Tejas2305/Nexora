# Design: anticipatory commerce agent (Challenge 1)

Principle: **predict early, search once, verify everything, commit only when safe.**
Search is cheap and reversible. A commit is not, and a wrong one costs more than any earliness gain.

## 1. Two layers

| Layer | Job | Where |
|---|---|---|
| A. Intelligence | Understand the words so far: slots, corrections, Hinglish, typos, predicted filters, optional LLM view | `nlu.py`, `llm.py`, `Agent._predicted` |
| B. Reliability | Decide whether a commit is safe. Only deterministic code can authorise one | `Agent.observe`, `Agent.finish` |

The LLM sits in layer A. It can **veto** a commit or propose filters at the end, and it can never trigger one.

## 2. Per-word flow

```
word -> parse prefix (explicit filters, pending?) -> early search (cached) -> candidate set
     -> exactly one product? -> safety gates -> calibrated confidence -> commit
```

Safety gates, in order: not pending, no active correction hold, one clean word seen (or the fast path), not ambiguous,
calibrated confidence above `COMMIT_THRESHOLD`, no LLM veto.

## 3. Spec feature map

| Spec feature | Decision | Implementation |
|---|---|---|
| Word-by-word processing, request versions | Built | `Agent.version`; `server.py` `/session/*` rejects stale updates with 409 |
| LLM intent extraction | Built as fallback and veto, not per word | `llm.py`, `AGENT_LLM_MODE` = `fallback` (default), `veto`, `every`, `off` |
| Explicit vs predicted filters | Built | `observe()` returns `filters` (explicit) and `predicted` (hypotheses with shares, never used as constraints) |
| Calibrated confidence and thresholds | Built | `calibrate.py` writes `calibration.json`; `confidence` is a smoothed evidence count per situation, not a calibrated risk (see `reports/calibration.md`); `AGENT_COMMIT_THRESHOLD`, off by default |
| Early search | Built, lean | One search at two known slots, local refinement afterwards |
| Progressive search | Built as a switch, off by default | `AGENT_SEARCH_MODE=progressive` |
| Ranking weights | Not needed | Filters are hard constraints; only ties are ranked, by the search function |
| Corrections, late constraints | Built | Last mention wins; cue words hold commits; late constraints cannot change a pinned product |
| Counterfactual testing | Reduced to an ambiguity gate | `_ambiguous`: no commit while a word like "shoes" is unresolved |
| Hindi-English | Built | `nlu.py` lexicons; LLM handles unseen phrasing |
| Search budget | Built | `AGENT_MAX_SEARCHES`, cache, no duplicate searches |
| React, FastAPI, WebSocket, Redis | Not used | Standard-library server plus one HTML page; same session semantics as a WebSocket |
| Evaluation and reports | Built | `evaluate.py`, `benchmark.py`, `safety_report.py`, `calibration_report.py`, `coverage_report.py` -> `reports/` |

## 3a. Measured effect of each choice (`python3 benchmark.py`; superseded by `AUDIT.md` and `reports/benchmark.md`)

Dev, 300 requests. Baseline scores 20.0.

| Config | Score | Wrong commits | Earliness | Searches/request |
|---|---|---|---|---|
| **Default** | **46.2** | 0 | 10.5% | 1.06 |
| Progressive search (spec style) | 38.9 | 0 | 10.5% | 4.71 |
| Fast path off | 44.6 | 0 | 7.8% | 1.06 |
| Commit threshold 0.99 | 45.7 | 0 | 9.7% | 1.06 |
| Commit threshold 0.97 | 46.1 | 0 | 10.5% | 1.06 |
| Lag 0 (reckless) | 45.4 | 14 | 17.0% | 1.06 |
| Lag 2 (extra cautious) | 43.7 | 0 | 6.5% | 1.06 |

Reading it: progressive search gains no earliness and loses 7 points to wasted searches. Lag 0 doubles the earliness but makes
14 wrong commits; if the hidden scoring weights punish a wrong commit more than 1.0, it collapses.
The threshold knob trades earliness for safety smoothly. Full tables, including the synthetic sets, are in `reports/benchmark.md`.

## 4. Confidence: what it means and what it does not

`calibrate.py` replays 10 synthetic seeds (dev is excluded to avoid leakage) and counts, for each situation (fast or lag path, last slot set,
punctuation, correction seen), how often the commit was right. Confidence is `(right + 1) / (total + 2)`.
Every observed commit was correct, so the value mostly reflects **how much evidence** each situation has. Rare situations get
lower confidence and wait. It is not a probability model of correction risk, and the synthetic data has a different correction
rate from the real hidden set. Re-run `calibrate.py` if the generator or policy changes.

## 5. Modes and settings

| Setting | Values | Default | Effect |
|---|---|---|---|
| `AGENT_SEARCH_MODE` | `lean`, `progressive` | `lean` | Search count |
| `AGENT_COMMIT_THRESHOLD` | 0 to 1 | `0` (off) | Hold commits below this calibrated confidence |
| `AGENT_LLM_MODE` | `fallback`, `veto`, `every`, `off` | `fallback` | `veto` asks the LLM once per commit attempt and holds on any conflict; `every` also calls it after each word (costly) |
| `AGENT_MAX_SEARCHES` | integer | `6` | Hard cap per request |
| `Agent.FAST_SLOTS` | tuple of slots | `("max_price","category")` | Empty tuple returns to a pure one-word lag |
| `ANTHROPIC_API_KEY`, `AGENT_LLM_MODEL` | | unset | LLM stays off without a key |
| `REZOLVE_API_KEY`, `REZOLVE_KB_ID` | | unset | Optional Rezolve search backend |

If the LLM is slow or fails in `veto` mode, the agent behaves as the default policy (fail-open), so an outage never blocks the demo.
The veto and per-word modes are tested with mocks only. They have not been run against a live model.

## 6. Test and run

```bash
python3 evaluate.py --agent agent.py --log results_dev.jsonl
python3 -m unittest discover -s tests
python3 calibrate.py && python3 benchmark.py
python3 server.py          # UI at http://localhost:8000, tick "Live typing" to send each finished word
```
