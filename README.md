# Nexora: anticipatory commerce agent (AgentX Challenge 1)

GitHub: https://github.com/Tejas2305/Nexora

A shopping agent that reads a request one word at a time, searches early, and commits to a product only when it is safe to. Python standard library only, no model in the loop, no network call.

**Result on the public dev set** (official `evaluate.py`): score **47.3** against the organisers' baseline of 20.0, accuracy 1.000, **0 wrong commits** in 236. It commits 1.67 words (12.2% of the request) before the end on average, against a best possible 16.3%, with 1.01 searches per request.

## Submission contents

| Deliverable | Where |
|---|---|
| Abstract, with architecture diagram (491 words) | [Abstract.pdf](Abstract.pdf) |
| Code | this repository: `agent.py` (entry point), `nexora/` (the agent), `app/` (server and API), `web/` (storefront) |
| Outputs on the public dev set | [results/dev_output.txt](results/dev_output.txt) (readable, one line per request, with the scorer summary) and [results_dev.jsonl](results_dev.jsonl) (raw log) |
| Demo video (3 min) | submitted separately on the Techfest site |

## Run it

Needs Python 3.9 or newer. Nothing to install.

```bash
git clone https://github.com/Tejas2305/Nexora && cd Nexora
python3 evaluate.py --agent agent.py --log results_dev.jsonl   # official scorer on the dev set
python3 -m unittest discover -s tests                          # 178 tests
python3 -m app.server                                          # web app and API on http://localhost:8000
python3 -m app.server 8001                                     # same, on another port
python3 scripts/make_dev_output.py                             # rebuild results/dev_output.txt
```

The server refuses to start if its port is busy (it does not share it with an old copy). Swagger docs are at http://localhost:8000/docs.

## Test it on larger sets

Every command scores with the official `evaluate.py`, so the numbers match the organisers' scorer. Add `--no-baseline` to skip the baseline run and `--limit N` to score the first N requests.

```bash
# any request file: one JSON per line with id, words, filters, target, earliest, tags (same format as dev.jsonl)
python3 evaluate.py --agent agent.py --data your_requests.jsonl

python3 evaluate.py --agent agent.py --data stress/pool_2000.jsonl     # 2,000 hard requests
python3 evaluate.py --agent agent.py --data stress/hard_500.jsonl      # the 500 hardest for this agent
python3 evaluate.py --agent agent.py --data stress/category_E.jsonl    # products named by category words
python3 evaluate.py --agent agent.py --data holdout/data/adversarial.jsonl   # tricky corrections (also: cues_C, fresh_D, final_B, diag_A, handwritten)

python3 stress/regress.py save mytag        # score every set above in one run and store it
python3 stress/regress.py compare mytag     # after a change: score and wrong commits, before against after
python3 stress/gen_stress.py 3000           # a new stress set with N requests (overwrites stress/pool_2000.jsonl, copy it first)
```

A smaller search budget without editing code: `python3 -c "import evaluate as e, json; from nexora.agent import Agent; r=[json.loads(l) for l in open('dev.jsonl')]; print(e.summarise(e.run(lambda t: Agent(t, max_searches=1), r)[0]))"`.

## How it works

- **Search early, commit late.** One search per category, then local narrowing. A commit needs exactly one matching product from a complete result list and a clean-word gate: the agent will not commit on a word it does not recognise as harmless, because that word may start a correction ("no wait", "swap it for", "arre nahi yaar").
- **Corrections and choices.** The last mention of a filter wins. Negations and "instead of" become exclusions. "A or B" keeps both. Generic nouns ("shoes", "pants") search a family of categories but never commit early.
- **Break-even.** A wrong commit costs 1.0 and one word earlier gains about 0.04, so a commit pays only above about 96% confidence (derived from the `evaluate.py` constants; `scripts/calibrate.py`).
- **Cheapest-of-its-kind deduction.** If the remaining products differ only in price, a price ceiling can only keep the cheaper ones, so the cheapest is the answer.
- **Situation table.** A small table learned from other data (dev held out; `scripts/build_situations.py`) may relax the rule gate where no set showed a wrong commit. It can only commit earlier, never later.
- **Deterministic and fast.** About 0.2 ms of CPU per word.

## Web app and API

Open http://localhost:8000. The storefront (`web/`, React + Vite, already built into `web/dist`) has three tabs and talks to the live Python agent through `/api`:

- **Shop.** Type or speak a request and watch it understood word by word.
- **Test Lab.** One request at a time, with ground truth, fault injection (failed, slow or truncated searches), a per-word trace and a search-budget control.
- **Benchmark.** Scores a whole set with the same functions as `evaluate.py`, next to the baseline.

After changing the UI: `cd web && npm install && npm run build`.

## Layout

```
agent.py             entry point the scorer loads (class Agent)
evaluate.py          the organisers' scorer
search.py            the organisers' catalogue search
catalogue.csv        the catalogue
nexora/              parser (nlu.py), candidates, commit policy and gate, config, category and word lists
app/                 HTTP server, OpenAPI spec, offline Swagger UI
web/                 React storefront (src, built dist)
tests/               178 tests
stress/              stress-set generators, 2,000 and 500 request sets, regression runner
holdout/             generators and data for the held-out and adversarial sets
scripts/             calibration, situation-table builder, dev output writer
collect/             tools to turn hand-collected requests into a test file
results/             dev_output.txt
```

## Rezolve Labs (optional)

`nexora/rezolve.py` can use Rezolve Labs product search instead of the local one: `python3 scripts/setup_rezolve.py`. It was only tested against a stub. Without it the agent uses `search.py`.

## Known limits

Dev is 300 requests; every other set was written or generated by us, so the hidden set may behave differently. A correction after a finished request cannot be foreseen by any early-commit agent, so the agent holds rather than gambles.
