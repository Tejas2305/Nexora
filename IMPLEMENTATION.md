# Implementation guide: anticipatory commerce agent

Techfest 2026-27, AgentX Challenge 1. Round 1 deadline: **30 Nov 2026, 11:59 PM IST** (team leader submits).

## 1. Status at a glance

| Item | State |
|---|---|
| Rule-based NLU and commit policy | Done, tested |
| Dev score (`python3 evaluate.py --agent agent.py`) | **46.2** vs baseline 20.0, accuracy 1.000, 0 wrong commits, 1.06 searches/request |
| Synthetic stress sets (`synth.py`, seeds 1-14, about 4,200 requests) | 0 wrong commits, score 47-48 |
| Unit tests (`python3 -m unittest discover -s tests`) | 51 passing |
| Rezolve Labs search (`rezolve.py`, `setup_rezolve.py`) | Written from the README, **not tested against the live API** |
| LLM fallback (`llm.py`) | Written, JSON validation tested with a mock, **not tested live** |
| Voice demo, web UI | Not built |
| Abstract, demo video, Drive folder | Not started |

The dev score is optimistic because the policy was tuned on dev. The synthetic sets use wordings that are not in dev, so
they are the fairer check.

## 2. Files

| File | Purpose |
|---|---|
| `nlu.py` | Incremental parser. Turns the words so far into slots (category, colour, brand, size, max/min price) and flags half-spoken values as pending. |
| `agent.py` | The `Agent` class: search cache, commit policy, final verification, LLM and Rezolve hooks. |
| `rezolve.py` | Rezolve Labs semantic search client (`POST /product-discovery/search`). Every call goes through `tools.record_search()`. |
| `setup_rezolve.py` | Creates the knowledge base, uploads `catalogue.csv`, waits until it is ready. |
| `llm.py` | Optional LLM slot extractor, used only in `finish()` when the rules cannot resolve to one product. |
| `synth.py` | Generates synthetic requests (corrections, late constraints, unseen cues and tails) for stress testing. |
| `demo.py` | Streams a request word by word, showing filters, confidence and the commit moment. Good for the demo video. |
| `tests/test_agent.py` | Parser, agent and LLM-validation tests. |
| `ARCHITECTURE.md` | The 1-page architecture note for submission. |
| `DESIGN.md` | Full design, spec feature map, modes and measured ablations. |
| `calibrate.py`, `calibration.json` | Builds the calibrated confidence table. |
| `benchmark.py`, `safety_report.py`, `calibration_report.py`, `coverage_report.py`, `reports/` | Ablations with confidence intervals, commit safety, calibration audit, coverage. |
| `AUDIT.md` | Engineering audit: findings, evidence, recommended configuration. |
| `server.py`, `ui.html` | Local tester UI with replay and live-typing session API. |

## 3. How it works

1. **Parse every prefix** (`nlu.parse`). Vocabularies come from `catalogue.csv`. It handles synonyms, English and Hindi number
   words, size words, Hindi colours, typos (fuzzy match), `above/over` min price, and `between X and Y`. The last mention of
   a slot wins, which resolves corrections. A half-spoken value (`navy`, `twenty`, `size`, `Kesar`) marks the state pending.
2. **One early search.** Once two slots are known, one search fetches up to 100 candidates. The agent caches them. Later,
   tighter states are filtered locally from the cache, so a request costs about 1.06 searches. A changed or loosened
   state triggers a fresh search. The cap is `AGENT_MAX_SEARCHES` (default 6).
3. **Commit only when one product matches** and it is safe:
   - A late constraint can never change a pinned product. A correction can.
   - Default: wait for one clean word after the pinning word.
   - Hold on a correction cue (`no`, `wait`, `sorry`, `I meant`, `my bad`, `nahi`, `matlab`, `make that`), a
     sentence-final period, an open clause (`UK`, `size`, `under`, `up to`) or a connector. After a cue, hold until
     a new slot value arrives or 6 words pass.
   - Fast path (no lag): the pinning word completes a price or category, has no punctuation, and that slot was not overridden. In dev
     this pattern was 64 right and 0 wrong. It is a dev-derived rule, so keep an eye on it (`Agent.FAST_SLOTS`).
4. **Final check in `finish()`.** Re-parse the full request, search with the full filters, and relax in order price, size, brand,
   colour, category if nothing matches. If the result is still not exactly one product, the LLM fallback (if enabled)
   proposes filters, which are validated against the catalogue vocabulary before use. Ties go to the semantic ranker.

## 4. Setup and run

```bash
cd ps1-anticipatory-commerce
python3 evaluate.py --agent agent.py --log results_dev.jsonl
python3 -m unittest discover -s tests
python3 synth.py 7 synthetic.jsonl && python3 evaluate.py --agent agent.py --data synthetic.jsonl
python3 demo.py "show me black Pacevo running shoes size nine under four thousand"
```

Rezolve Labs (after you get the account and coupon):

```bash
export REZOLVE_API_KEY=...
python3 setup_rezolve.py              # prints REZOLVE_KB_ID
export REZOLVE_KB_ID=...
python3 evaluate.py --agent agent.py  # now uses Rezolve search
```

LLM fallback (optional):

```bash
export ANTHROPIC_API_KEY=...          # AGENT_LLM=0 turns it off, AGENT_LLM_MODEL overrides the model
```

Without the keys the agent uses the local `search.py` and no LLM. Only the request text is sent to the LLM, and only
when the rules cannot resolve a request.

## 5. Phases

| Phase | Dates | Work | Exit check |
|---|---|---|---|
| 0. Admin | 17-18 Nov | Register team, create Rezolve account, redeem coupon, run `setup_rezolve.py`, fix `rezolve.py` to the real response shape | Same dev score on Rezolve as on local search |
| 1. Core | done | Parser, cache, commit policy | 0 wrong commits, accuracy 1.000 |
| 2. Robustness | done | Typos, min price, ranges, pending numbers, cue list, tests | Tests pass, synthetic sets clean |
| 3. LLM live test | 19-21 Nov | Try `llm.py` with a real key on hard paraphrases and Hinglish; measure gain and latency | Fewer ambiguous finals, no new wrong commits |
| 4. Earliness | 21-25 Nov | Replace the hand rules for the fast path with a calibrated safe-to-commit model trained on dev plus synthetic data | Earliness above 12% at 0 wrong commits on held-out data |
| 5. Demo | 26-28 Nov | Web UI or voice demo using Rezolve live transcription; script a Hinglish example | Video recorded |
| 6. Submission | 28-30 Nov | Abstract (max 500 words), 3-minute video, repo, `results_dev.jsonl`, architecture note, Rezolve capability list, one Drive folder | Team leader submits before 30 Nov 11:59 PM IST |
| 7. Finals | 16-18 Dec | Latency and cost numbers, jury live-test rehearsal, code walkthrough | Q&A answers ready |

## 6. Known gaps and risks

- Earliness is 10.5% against a best possible 16.3%. The gap is the safety lag, and closing it is phase 4.
- Rezolve response parsing in `rezolve.py` is a guess until tested live. If it fails the agent falls back to local search silently.
- The scoring weights "may be tuned before the competition opens". A heavier wrong-commit penalty favours the current safe policy.
- The fast-path rule comes from dev statistics. If the hidden set differs, set `Agent.FAST_SLOTS = ()` to return to the one-word lag.
- Run-time rule: the agent must not read `dev.jsonl` or any test data. It does not.
