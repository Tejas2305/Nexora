# aage: anticipatory commerce agent (AgentX Challenge 1)

A shopping agent that reads a request one word at a time, searches early, and commits to a product only when it is safe to. Python standard library only, no model in the loop.

**Result:** official dev score **46.0** (95% bootstrap 45.2 to 46.9) against the organisers' baseline of 20.0, accuracy 1.000, 0 wrong commits in 219. On 500 hand-authored requests (templated, one author, not collected from other people) it scores 43.7 against the baseline's 34.3. Dev is 300 requests and the hidden set will use wording dev does not contain, so read the limits first: [docs/RESULTS.md](docs/RESULTS.md).

## How it works

- **Search early, commit late.** One search after the second known filter, then local narrowing. A commit needs exactly one matching product from a complete result list, and a clean-word gate: the agent will not commit on a word it does not recognise as harmless, because that word may start a correction ("no wait", "swap it for", "arre nahi yaar").
- **Corrections.** The last mention of a filter wins. Negations become exclusions. Correction cues hold commits.
- **Why a rule gate.** A wrong commit costs 1.0 and committing one word earlier gains about 0.04, so a commit is only worth it above a break-even of about 96% confidence (derived from the `evaluate.py` constants by `scripts/calibrate.py`, using `gate.break_even`). Learned gates trained on synthetic data lost on the real dev set and were not adopted. Details and numbers are in [docs/RESULTS.md](docs/RESULTS.md).
- **Deterministic.** No LLM and no network call is needed. Latency is about 0.1 ms per word.

## Run it

```bash
python3 evaluate.py --agent agent.py --log results_dev.jsonl   # official scorer
python3 -m unittest discover -s tests                          # 145 tests
python3 app/server.py                                          # web app on http://localhost:8000
python3 app/demo.py                                            # four scenarios, word by word, in the terminal
python3 app/demo.py --fast --scenario held_correction
```

`results_dev.jsonl` is the `--log` deliverable: one line per dev request produced by the first command.

## Web app

`python3 app/server.py`, then open http://localhost:8000. Three tabs:

- **Shop.** The storefront in `web/` (React + Vite). Every word goes to the live Python agent through `/api/run`; the page shows what it understood, corrections (the replaced value struck through), "A or B" choices, exclusions ("instead of", "rather than"), how many products still fit, and the product it picked and how many words early. Test Lab replays real requests word by word with injected search faults and a ground-truth check. Benchmark scores the agent live on the dev and hold-out sets with the same arithmetic as `evaluate.py`. A microphone button uses the browser's free speech-to-text (Chrome or Edge; Opera shows a notice). Product photos are mapped from `catalogue.csv` only (brand, title, category, colour), so the CSV is the single source for products. The previous single-file page is still at `/classic`.

  Run it: `python -m app.server` then open http://localhost:8000. The built site is in `web/dist`; after changing the UI run `cd web && npm install && npm run build`, or `npm run dev` (port 5173, proxies `/api` to the Python server).

  API docs: open http://localhost:8000/docs for Swagger UI (works offline), or fetch the OpenAPI spec at `/openapi.json`. The spec lives in `app/openapi.py`, and `tests/test_openapi.py` fails if a route is documented but not served, or served but not documented.
- **Test Lab.** One request at a time: the four ready-made scenarios, random dev requests, live typing, injected search failures, a per-word trace table and that request's score with the formula written out.
- **Benchmark.** Scores a whole set (dev, hand-authored, adversarial and two generated sets) with the same functions `evaluate.py` uses, then the baseline on the same requests. Shows the score breakdown, earliness histogram, results by request type and every request, each replayable in the Test Lab. The numbers equal `evaluate.py`'s output exactly.

## Layout

```
agent.py              entry point evaluate.py loads (re-exports aage.agent.Agent)
evaluate.py           starter kit: scorer and baseline (unchanged)
search.py             starter kit: local catalogue search (unchanged)
catalogue.csv         starter kit: 1,074 products
dev.jsonl             starter kit: 300 dev requests
results_dev.jsonl     deliverable: per-request log on dev
aage/                 the agent
  agent.py            orchestrator: observe and finish
  word_parser.py      word classification
  nlu.py              filter parsing: Hinglish numbers, colours, sizes, brands, negation
  normalise.py        size, text and price normalisation
  wordlists.py/.json  every hand-written word list, one test per entry
  candidates.py       search, caching, exclusions, fallback counting
  policy.py, gate.py  commit state, features, rule gate, break-even, optional learned gates
  calibration.json    fitted parameters for the optional learned gates
  config.py           AgentConfig: every tunable, passed to the constructor
  rezolve.py          Rezolve Labs search client (optional, off without a key)
app/                  demos
  server.py, ui.html  web app: Shop, Test Lab, Benchmark
  demo.py             terminal demo
  faults.py           search failure injection
  scenarios.json      the four demo scenarios
scripts/              analysis and reports, run from the project root
  calibrate.py        break-even threshold, learned-gate comparison, calibration.json
  gate_train.py       learned-gate training used by calibrate.py
  benchmark.py        synthetic-set benchmark and latency
  safety_report.py    commit-safety report
  coverage_report.py  test coverage per module
  synth.py            synthetic request generator
  setup_rezolve.py    uploads catalogue.csv to a Rezolve knowledge base
holdout/              evaluation beyond dev: generators, sweeps, bootstrap tables
  data/               the evaluation sets (hand-authored, adversarial, generated)
  handwritten_spec/   templates the hand-authored set is built from
collect/              kit for collecting real requests from other people
tests/                unit and integration tests
reports/              generated reports (every number in docs/RESULTS.md)
docs/                 abstract, results, video script; older notes in docs/archive/
```

`python3 holdout/results_table.py`, `holdout/knob_ablation.py`, `holdout/sweep.py` and `scripts/calibrate.py` regenerate everything in docs/RESULTS.md.

## Rezolve Labs (optional)

The updated problem statement no longer requires Rezolve Labs. The client stays in the code and is off unless `REZOLVE_API_KEY` is set:

- **Semantic product search**, `POST /product-discovery/search`, in `aage/rezolve.py`. Every call goes through `tools.record_search()`.
- **Managed knowledge retrieval**, uploading `catalogue.csv` as a knowledge base, in `scripts/setup_rezolve.py`.

No call to the live Rezolve API was made by any command in this work. Only a local stub server exercised the client, schema validation and fallback. Every number in this repository comes from the local `search.py`. With no key set the agent prints `Rezolve: off`.

## What was cut

An optional LLM slot extractor was removed because it could not be measured without an API key. An unmeasured model call in the pipeline was judged a liability.

## Failure injection

The web app and `app/demo.py` can make searches raise, time out, or return truncated results. The agent counts the errors, retries, never commits on a truncated result, and still reaches the right answer on the demo scenarios.

## Known gaps

Hidden-set wording is unknown. Python 3.9 is only grammar-checked (tests ran on 3.10, 3.11, 3.12, 3.15). `scripts/calibrate.py --check` does not reproduce `aage/calibration.json` exactly on Windows with Python 3.11 (the cause is not yet traced); the default agent does not use that file. See [docs/RESULTS.md](docs/RESULTS.md).
