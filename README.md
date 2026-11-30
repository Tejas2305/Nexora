# nexora: anticipatory commerce agent (AgentX Challenge 1)

GitHub: https://github.com/Tejas2305/Nexora

A shopping agent that reads a request one word at a time, searches early, and commits to a product only when it is safe to. Python standard library only, no model in the loop.

**Result:** official dev score **47.3** (95% bootstrap 46.4 to 48.2) against the organisers' baseline of 20.0, accuracy 1.000, 0 wrong commits in 236. It commits 1.67 words (12.2% of the request) before the end on average, against a best possible 16.3%, with 1.01 searches per request. It combines our strict rule gate with a cheapest-of-its-kind deduction and a situation table learned from other data (dev held out): see [docs/RESULTS.md](docs/RESULTS.md). On 500 hand-authored requests (one author, not collected from other people) it scores 43.8 against the baseline's 34.3, but that set was used to find bugs, so treat it as a regression check, not a forecast. Dev is 300 requests and the hidden set will use wording dev does not contain, so read the limits first: [docs/RESULTS.md](docs/RESULTS.md).

## Submission documents

| Deliverable | File |
|---|---|
| Abstract (491 words, limit 500) | [docs/abstract.md](docs/abstract.md), PDF: [docs/pdf/Abstract.pdf](docs/pdf/Abstract.pdf) |
| Abstract with architecture diagram and results table (491 words) | [docs/abstract_architecture.md](docs/abstract_architecture.md), PDF: [docs/pdf/Abstract_with_Architecture.pdf](docs/pdf/Abstract_with_Architecture.pdf) |
| One-page architecture note | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), PDF: [docs/pdf/Architecture_Note.pdf](docs/pdf/Architecture_Note.pdf) |
| Three-minute demo video script | [docs/video_script.md](docs/video_script.md) |
| Demo film (2 min) | `video/Nexora_Demo.mp4`; rebuild with `python video/record_site.py` then `python video/build_video.py` (needs Chrome, ffmpeg, `pip install playwright edge-tts numpy`); your own voice-over goes in `video/voice/<scene>.mp3` |
| Outputs on the public dev set | [results/dev_output.txt](results/dev_output.txt): readable one-glance proof (scorer summary plus one line per request); raw log `results_dev.jsonl` (made by `python3 evaluate.py --agent agent.py --log results_dev.jsonl`); rebuild the text with `python3 scripts/make_dev_output.py` |
| Every number, with the command that produced it | [docs/RESULTS.md](docs/RESULTS.md) |

## How it works

- **Search early, commit late.** One search after the second known filter, then local narrowing. A commit needs exactly one matching product from a complete result list, and a clean-word gate: the agent will not commit on a word it does not recognise as harmless, because that word may start a correction ("no wait", "swap it for", "arre nahi yaar").
- **Corrections and choices.** The last mention of a filter wins. Negations and "instead of" / "rather than" become exclusions. "A or B" between categories keeps both. "Cap" is read as a price limit or a hat from context ("price cap", "cap at 1600" against "black cap"). Correction cues hold commits.
- **Why a rule gate.** A wrong commit costs 1.0 and committing one word earlier gains about 0.04, so a commit is only worth it above a break-even of about 96% confidence (derived from the `evaluate.py` constants by `scripts/calibrate.py`, using `gate.break_even`). Learned gates trained on synthetic data lost on the real dev set and were not adopted. Details and numbers are in [docs/RESULTS.md](docs/RESULTS.md).
- **Deterministic.** No LLM and no network call is needed. Latency is about 0.10 ms per word.

## Run it

```bash
python3 evaluate.py --agent agent.py --log results_dev.jsonl   # official scorer
python3 -m unittest discover -s tests                          # 163 tests
python3 -m app.server                                          # web app on http://localhost:8000
python3 -m app.server 8001                                     # same, on another port
python3 app/demo.py                                            # four scenarios, word by word, in the terminal
python3 app/demo.py --fast --scenario held_correction
```

### Check it on larger test sets

Every command scores with the official `evaluate.py`, so numbers match the organisers' scorer. Add `--no-baseline` to skip the baseline run, `--limit N` to score the first N requests.

```bash
# any request file: one JSON per line with id, words, filters, target, earliest, tags
python3 evaluate.py --agent agent.py --data stress/pool_2000.jsonl     # 2,000 hard requests
python3 evaluate.py --agent agent.py --data stress/hard_500.jsonl      # the 500 worst for this agent
python3 evaluate.py --agent agent.py --data stress/category_E.jsonl    # product named by category words
python3 evaluate.py --agent agent.py --data your_requests.jsonl        # the organisers' hidden set, same format as dev.jsonl

# all our sets in one table (dev, holdouts A-D, adversarial, hand-authored, category, 2,000 pool, hardest 500)
python3 stress/regress.py save mytag
python3 stress/regress.py compare mytag     # after a change: score and wrong commits, before against after

# make a fresh stress set with a new seed, then score it
python3 stress/gen_stress.py 3000           # N requests (overwrites stress/pool_2000.jsonl, so copy it first)
```

A different search budget, without editing code: `python3 -c "import evaluate as e, json; from nexora.agent import Agent; r=[json.loads(l) for l in open('dev.jsonl')]; print(e.summarise(e.run(lambda t: Agent(t, max_searches=1), r)[0]))"`.

`results_dev.jsonl` is the `--log` deliverable: one line per dev request produced by the first command.

The server binds its port exclusively, so a second copy refuses to start and says so, instead of silently sharing the port with an old one. If it reports the port is busy, find the old copy with `netstat -ano | findstr :8000` and stop it with `taskkill /PID <pid> /F`. Ctrl+C stops it cleanly.

## Web app and API

Open http://localhost:8000. The storefront is in `web/` (React + Vite) and is already built into `web/dist`. It has three tabs and talks to the live Python agent through `/api`; nothing in it is simulated.

- **Shop.** Type or speak a request. The page shows the request word by word, with each word tagged by what it set (category, colour, brand, size, budget), a correction held, or the pick. It also shows corrections struck through, "A or B" choices, exclusions, how many products still fit, and the product picked and how many words early. Searching opens its own results page. A microphone button uses the browser's free speech-to-text (Chrome or Edge; Opera shows a notice).
- **Test Lab.** One request at a time: a request console with ground truth and fault injection, four ready-made scenarios, a check that all four reach their ground truth, the per-word trace, and that request's score with the formula written out.
- **Benchmark.** Scores a whole set (dev, hand-authored, adversarial and two generated sets) with the same functions `evaluate.py` uses, then the baseline on the same requests. Shows the score breakdown, the earliness histogram in words, results by request type and every request, each replayable in the Test Lab. The numbers equal `evaluate.py`'s output exactly.

Product photos are mapped from `catalogue.csv` only (brand, title, category, colour). They are representative AI-generated category photographs, not photos of the exact fictional products.

After changing the UI run `cd web && npm install && npm run build`, or `npm run dev` (port 5173, proxies `/api` to the Python server).

**API docs.** Open http://localhost:8000/docs for Swagger UI (it works offline), or fetch the OpenAPI spec at `/openapi.json`. The spec is in `app/openapi.py`, and `tests/test_openapi.py` fails if a route is documented but not served, or served but not documented.

## Mapping to the brief's scorecard

| Criterion (points) | Where the evidence is |
|---|---|
| Benchmark performance (25) | Dev 47.3 against 20.0; `results_dev.jsonl`; the Benchmark tab; [docs/RESULTS.md](docs/RESULTS.md) |
| Technical depth (20) | This repository; [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md); 163 tests; behaviour fingerprints over eight sets |
| Robustness (15) | Dev by type: corrections 55, late constraints 50, code-mixed 25, all accuracy 1.000 with 0 wrong commits; adversarial and unseen-cue sets in RESULTS.md |
| Innovation (15) | Break-even commit threshold from the scorer's constants; strict clean-word gate; the kept negative result on learned gates |
| Feasibility, cost and scale (15) | [docs/abstract.md](docs/abstract.md); 0.10 ms per word, 1.06 searches per request; the search budget ablation in RESULTS.md |
| Presentation and Q&A (10) | [docs/video_script.md](docs/video_script.md); the web app |

Stretch goals: Hindi-English requests (25 in dev, all correct), a voice demo (browser speech-to-text), and a tunable search budget (`AgentConfig.max_searches`; one search costs 0.5 points on dev and still makes no wrong commit).

## Layout

```
agent.py              entry point evaluate.py loads (re-exports nexora.agent.Agent)
evaluate.py           starter kit: scorer and baseline (unchanged)
search.py             starter kit: local catalogue search (unchanged)
catalogue.csv         starter kit: 1,074 products, the only product source
dev.jsonl             starter kit: 300 dev requests
results_dev.jsonl     deliverable: per-request log on dev
nexora/                 the agent
  agent.py            orchestrator: observe and finish
  word_parser.py      word classification
  nlu.py              filter parsing: Hinglish numbers, colours, sizes, brands, negation, choices
  normalise.py        size, text and price normalisation
  wordlists.py/.json  every hand-written word list, one test per entry
  candidates.py       search, caching, exclusions, fallback counting
  policy.py, gate.py  commit state, features, rule gate, break-even, optional learned gates
  calibration.json    fitted parameters for the optional learned gates
  config.py           AgentConfig: every tunable, passed to the constructor
  rezolve.py          Rezolve Labs search client (optional, off without a key)
app/                  server and demos
  server.py           JSON API, serves web/dist
  openapi.py          OpenAPI spec and the /docs page
  swagger/            Swagger UI files, bundled so /docs works offline
  ui.html             the original single-file page, still at /classic
  demo.py             terminal demo
  faults.py           search failure injection
  scenarios.json      the four demo scenarios
web/                  React storefront (src/), built output (dist/), product photos (public/)
scripts/              analysis and reports, run from the project root
holdout/              evaluation beyond dev: generators, sweeps, bootstrap tables
  data/               the evaluation sets (hand-authored, adversarial, generated)
collect/              kit for collecting real requests from other people
tests/                unit and integration tests
reports/              generated reports (every number in docs/RESULTS.md)
docs/                 abstract, architecture note, results, video script, and their PDFs in docs/pdf/
```

`python3 holdout/results_table.py`, `holdout/knob_ablation.py`, `holdout/sweep.py` and `scripts/calibrate.py` regenerate everything in docs/RESULTS.md.
`python3 scripts/make_pdfs.py` rebuilds the PDFs in `docs/pdf/` from the Markdown (needs `pip install markdown-it-py` and Chrome or Edge).

## Rezolve Labs (optional)

The updated problem statement no longer requires Rezolve Labs. The client stays in the code and is off unless `REZOLVE_API_KEY` is set:

- **Semantic product search**, `POST /product-discovery/search`, in `nexora/rezolve.py`. Every call goes through `tools.record_search()`.
- **Managed knowledge retrieval**, uploading `catalogue.csv` as a knowledge base, in `scripts/setup_rezolve.py`.

No call to the live Rezolve API was made by any command in this work. Only a local stub server exercised the client, schema validation and fallback. Every number in this repository comes from the local `search.py`. With no key set the agent prints `Rezolve: off`.

## What was cut

An optional LLM slot extractor was removed because it could not be measured without an API key. An unmeasured model call in the pipeline was judged a liability.

## Failure injection

The web app and `app/demo.py` can make searches raise, time out, or return truncated results. The agent counts the errors, retries, never commits on a truncated result, and still reaches the right answer on the demo scenarios.

## Known gaps

- Hidden-set wording is unknown. Dev is the only data not written by us.
- The hand-authored set was used to find and fix bugs, including the "cap" cases, so its accuracy of 1.000 is no longer a held-out measure. The wider "cap" rule ("cap at 1600", "capped at", "cap of") rests on unit tests, not on data.
- Two wrong commits remain on the adversarial set.
- No call to the live Rezolve API was ever made.
- The web app was driven in headless Chrome, but the microphone itself was not tested.
- Python 3.9 is only grammar-checked (the tests ran earlier on 3.10, 3.12 and 3.15; the 163 tests were re-run on 3.11 only). `scripts/calibrate.py --check` does not reproduce `nexora/calibration.json` exactly on Windows with Python 3.11 (the cause is not yet traced); the default agent does not use that file. See [docs/RESULTS.md](docs/RESULTS.md).
