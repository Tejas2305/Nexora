# Engineering audit: AgentX Challenge 1 agent

Every number here was produced by the commands in section 15 on the final code. Scoring always uses the unchanged official
`evaluate.score_one` and `evaluate.summarise`. File hashes of the organiser files (`evaluate.py 9bbfbfaa…`, `search.py 9a8ef9bc…`,
`catalogue.csv 59a52102…`, `dev.jsonl fdccb3bf…`) were recorded before any change, and these four files were not modified.

## 1. Actual architecture

```
 evaluate.py / server.py / demo.py
            | word by word
            v
      Agent.observe(word)                       agent.py
        |-- nlu.parse(words so far)             nlu.py     explicit filters, exclusions, pending flag, last_set, cue_seen
        |-- _word_kind(): cue | event | connector | starter | clean
        |-- _candidates(): cache -> local refine, or one counted search   (search.py or rezolve.py)
        |-- unique? -> gates: hold, lag/fast path, conflict, ambiguity, [threshold], [LLM veto]
        v
   {"commit": pid} or filters/predicted/confidence only
            |
   Agent.finish(): re-parse full text -> exact candidates (forced search if cache cannot answer)
                   -> relax filters only if nothing matches -> [LLM fallback] -> semantic tie-break
```

Brackets are optional and off by default. Session API (`server.py`) wraps the same `Agent` with versioned words.

## 2. Findings

| ID | Sev | Where | Finding | Status |
|---|---|---|---|---|
| F1 | P0 | `nlu.parse` | Negation ignored: "not red Pacevo sneakers" parsed colour = red, so the agent could commit to the excluded product | Fixed: exclusions tracked, applied to candidates; `NegationTests` |
| F2 | P1 | `Agent.finish` | When the search cap was hit, `finish` dropped hard constraints (price first) and ignored the cap. Cap 1 gave accuracy 0.997 | Fixed: forced exact search before any relaxation; `SearchCapTests` |
| F3 | P1 | `Agent._candidates` | A truncated cache re-searched identical filters on every word (3.73 searches at limit 5) | Fixed: reuse by cache key; see section 5 for why the real catalogue never truncates |
| F4 | P1 | `server.session_word/start` | `word: null` crashed the handler, sessions never expired (memory growth), no body limit, no JSON error handling, unlocked shared state | Fixed: validation, 400/404/409/413, 200-session cap, 15-minute expiry, lock, threaded server; `ServerHardeningTests`, `HttpIntegrationTests` |
| F5 | P1 | `calibrate.py`, `calibration.json` | Calibration table was fitted partly on dev, then evaluated on dev | Fixed: fitted on synthetic seeds 21-30 only; held-out report in `reports/calibration.md` |
| F6 | P1 | `llm.extract` | Non-object JSON crashed validation; brand could be set by text injected into the request; a timeout stalled every later call | Fixed: schema check, brand must be grounded in the request, `<request>` delimiters, 30 s circuit breaker; `LlmRobustnessTests` |
| F7 | P2 | `nlu.parse` | Bare size ("Pacevo black sneakers 9") ignored, so finals could pick the wrong size | Fixed for numeric-size categories |
| F8 | P2 | `nlu.Lexicon` | Ragged or None CSV cells could crash | Fixed |
| F9 | P2 | `calibrate.collect` | Mutated `Agent` class settings permanently | Fixed (try/finally) |
| F10 | P2 | `agent` import | A non-numeric `AGENT_MAX_SEARCHES` crashed on import | Fixed (`_env_int`, `_env_float`) |
| F11 | P2 | `ui.html` | A rejected live update left the UI stuck | Fixed: one bounded resync, no loops |
| F12 | P3 | `Agent._search` | Rezolve failures fall back to local search silently; the failed remote call and the local call both count as searches | Open, documented |
| F13 | P3 | `nlu.parse` | Hindi direction words after a number ("se zyada") are not parsed as a minimum. The gold schema has only `max_price`, so this cannot occur in the data | Open, documented |
| F14 | P3 | all modules | No type annotations. Line coverage is 64-70% per module (section 9) | Open |
| F15 | P3 | `Agent.PREDICT`, `AMBIGUITY_GATE`, `CALIBRATION_ENABLED` | No measurable effect on score (section 11). Kept because they cost nothing, but they are not evidence of strength | Noted |

Checked and found fine: no duplicate imports, no unreachable branches in the commit path, no secrets in the repository, the server binds 127.0.0.1
only, static routes are fixed (no path traversal; tested with `/etc/passwd` and `/../agent.py`), and the `Agent` instance holds no state shared between requests
(`start()` resets everything; tested for repeated request ids).

## 3. Commit safety (`reports/commit_safety.md`)

| | dev | synthetic held-out (seeds 201-205) |
|---|---|---|
| requests | 300 | 1,500 |
| commits emitted | 221 | 1,148 |
| wrong | 0 | 0 |
| wrong-commit rate, 95% upper bound | **1.71%** | 0.33% |
| requests with a reversal | 0 | 0 |
| requests with no early commit | 79 | 352 |

- "Zero wrong commits" is a measured result on these samples, not a guarantee. On the 300 dev requests the data only supports "below 1.7% per commit".
- Where the agent waits past the dataset's own pinning point on dev: lag 159 words, pending value 73, correction hold 1 (words, not requests).
- Five dev commits come one to two words before the dataset's pinning point. All are fast-path commits at a price number before a trailing unit word ("rupees", "se kam"). All were correct, and the gold schema has no minimum price (F13).
- The structural gates (single matching product, correction-cue hold, clean-word lag, pending values, exclusions) carry the safety. No confidence threshold is used.
- The tested scenarios from the brief, "Black shoes. Actually white.", "Size 9, sorry size 8", "Under 4000. Actually under 3000", "Not running shoes, casual shoes" and "but not black", all resolve to the last stated value (`tests/test_audit.py`, `tests/test_agent.py`).

## 4. Provisional versus final commits

A commit is final in the harness (every non-target commit counts). The agent has no retraction. It therefore never emits a commit it might want to revise: any cue word holds commits until a new value arrives or 6 words pass. Internally the candidate set is recomputed on every word, so state can always change, but only a commit is irreversible.

## 5. Search and cache

- The first search happens at two known slots and fetches up to 100 products. Across all **582** possible two-slot states in the catalogue the largest candidate set is **49** (colour black, brand Urbanyx), so the first search is never truncated.
- Cache is marked complete only if fewer than 100 results came back. A truncated cache is never filtered locally (it re-searches), and identical filters reuse the cache.
- Limit sweep on dev: 10 gives 44.2, 30 gives 45.8, 100 and 200 give 46.2. Keep 100.
- A relaxed search happens only when the exact filters match nothing (parser miss). It never runs when the exact result is non-empty.
- Budget sweep on dev: 1 gives 45.6, 2 and above give 46.2. After F2 the cap never costs accuracy; `finish()` may add one verification search beyond the cap.

## 6. Confidence calibration (`reports/calibration.md`)

- The number is `(right + 1) / (total + 2)` for a situation bucket. With no wrong commits observed, it measures **how much evidence** a bucket has. It is **not** a calibrated probability of a wrong commit.
- Held-out Brier 0.0001 (dev) and 0.00009 (synthetic), ECE about 0.005, but these are tiny only because nothing failed.
- The synthetic fit data are 3,000 unique request texts built from one catalogue with a correction rate we chose. They are not independent and not the hidden distribution.
- Decision: `COMMIT_THRESHOLD` stays 0. Thresholds 0.97 and 0.99 lower the score (46.1 and 45.6) with no measured safety gain.

## 7. LLM integration (`reports/benchmark.md`, bottom table)

No API key was available, so **no live model was measured**. The table uses a simulated extractor that reads the same prefix the rules read, with a chosen misread rate:

| mode | misread | score | wrong | LLM calls/request | est. input tokens/request |
|---|---|---|---|---|---|
| off / fallback | - | 46.2 | 0 | 0 | 0 |
| veto | 0% | 46.2 | 0 | 0.74 | ~290 |
| veto | 5% | 46.0 | 0 | 0.76 | ~295 |
| veto | 15% | 45.6 | 0 | 0.83 | ~325 |
| every update | 0% | 46.2 | 0 | 8.49 | ~3,260 |

Findings: the rules already make no wrong commits on these sets, so a veto has nothing to prevent and can only cost earliness when it misreads.
Calling on every update costs 11 times more calls than veto for no gain. Token counts are estimates (characters / 4). No money cost is reported because no price list was available.
Recommendation: keep the LLM off for the competition run (`AGENT_LLM=0`) for determinism, unless a live test shows it fixes failures the rules miss.
Hardening done: invalid or non-object JSON returns empty, vocabulary-validated values only, brands must appear in the request text, 8 s timeout, 30 s cooldown after any failure, fail-open on error.

## 8. Security

No secrets in the repo (pattern scan clean). Keys are read from environment variables only and are never sent to the page. `.env.example` and `.gitignore` provided.
The server listens on 127.0.0.1, limits bodies to 64 KB, words to 200 characters, and sessions to 200. LLM output is untrusted and validated. The request text sent to the LLM is the only user data that leaves the machine, and only when a key is set.

## 9. Test coverage (`reports/coverage.md`)

51 tests, all passing. Line coverage by the standard-library `trace` module: agent 70%, nlu 70%, llm 64%, server 70%, rezolve 65%. Not covered: live network paths, the Rezolve response variants, parts of the fuzzy and number-word parsing.
Tests include unit, HTTP integration (real server on an ephemeral port), concurrency (10 parallel sessions), adversarial parsing, data cases (empty catalogue, duplicate ids, ragged rows) and the dev parser accuracy check (300 of 300 final filter sets).

## 10. Performance

Profile of the full dev run: 0.52 s total for 300 requests. 43% is the organisers' `search.py`, 22% fuzzy matching. Latency is 0.034 ms per word (p95 0.23 ms). Nothing is a measurable bottleneck, so nothing was optimised.

## 11. Benchmark and ablations (`reports/benchmark.md`, 95% bootstrap intervals)

Dev (official public set, 300 requests): baseline **20.0** (17.7-22.2). Default **46.2** (45.4-47.0), accuracy 1.000, 0 wrong, 1.06 searches.
Synthetic held-out (1,500, not official): baseline 25.8, default 47.8 (47.4-48.2).

| Single change from default (dev) | Score | Wrong | Reading |
|---|---|---|---|
| calibration disabled, predicted metadata off, ambiguity gate off | 46.2 each | 0 | no effect |
| commit threshold 0.97 / 0.99 | 46.1 / 45.6 | 0 | only costs earliness |
| progressive search | 38.9 | 0 | 4.71 searches, no earliness gain |
| candidate limit 10 / 30 / 200 | 44.2 / 45.8 / 46.2 | 0 | 100 is enough |
| search budget 1 / 2 / 3 | 45.6 / 46.2 / 46.2 | 0 | 2 is enough |
| fast path off | 44.6 | 0 | fast path is worth +1.6 |
| lag 0, fast path off | 45.5 (42.6-48.4) | 14 | not better, much riskier |
| lag 2 | 43.7 | 0 | too slow |

Caveat on lag 0: on the synthetic set it scores higher (51.8) with 27 wrong commits, because our generator has a higher correction rate than dev and the wrong-commit penalty is only 1.0. The README says the weights may be tuned; if they are, lag 0 loses.

## 12. Files changed

Changed: `agent.py`, `nlu.py`, `llm.py`, `server.py`, `ui.html`, `calibrate.py`, `calibration.json`, `tests/test_agent.py`, `DESIGN.md`, `IMPLEMENTATION.md`, `ARCHITECTURE.md`.
Added: `benchmark.py`, `safety_report.py`, `calibration_report.py`, `coverage_report.py`, `tests/test_audit.py`, `README.md`, `AUDIT.md`, `.env.example`, `requirements.txt`, `.gitignore`, `reports/*`.
Removed: `report.py` (replaced by `benchmark.py`). Renamed: the organisers' `README.md` to `STARTER_KIT_README.md`.
Rollback: pre-audit copies of `agent.py`, `nlu.py`, `server.py`, `ui.html` and `calibrate.py` are in `reports/audit/*.orig`.

## 13. Remaining risks

1. The hidden set may differ from dev in correction placement; the one-word lag is the main protection and costs about 6 points against the theoretical best.
2. Rezolve and LLM paths have only been tested against mocks.
3. Wrong-commit penalty weights may change; the default is the conservative end of the trade-off.
4. The parser is rule-based: wording far from the dev templates (new Hindi phrases, brand aliases) will be missed. It then waits or falls back to the final search instead of committing wrongly, as measured on synthetic wording.
5. F12, F13, F14.

## 14. Recommended competition configuration

Defaults as shipped: lean search, candidate limit 100, budget 6, lag 1, fast path on, threshold 0, no LLM (`AGENT_LLM=0` for the evaluation run). No other setting is supported by a measured gain.

## 15. Reproduce everything

```bash
python3 -m unittest discover -s tests
python3 evaluate.py --agent agent.py --log results_dev.jsonl
python3 benchmark.py          # reports/benchmark.{md,json}, per_tag.csv, latency.json
python3 safety_report.py      # reports/commit_safety.{md,json}
python3 calibrate.py          # refits calibration.json (synthetic only)
python3 calibration_report.py # reports/calibration.{md,json}
python3 coverage_report.py    # reports/coverage.md
```
