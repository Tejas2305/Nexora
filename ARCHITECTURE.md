# Architecture note: anticipatory commerce agent

## Pipeline (per word)

1. **Incremental NLU (`nlu.py`)**: re-parses the words so far into five slots (category, colour, brand, size, max price).
   Vocabularies come from `catalogue.csv`; synonyms, English and Hindi number words (`saadhe teen hazaar`, `pandrah sau`),
   size words (`double XL`, `das number`), Hindi colours, typos, min price and `between X and Y` are handled. A later mention of a slot overrides an earlier one,
   which is how "black, no wait, white" and late sizes or brands are resolved. Open phrases (`navy` + `blue`, `twenty` + `five hundred`,
   `size` + number, `Kesar` + `Loom`) mark the state pending, so the agent never acts on half a value.
2. **One early search**: as soon as two slots are known, one search retrieves up to 100 candidates and the agent caches them.
   Every later, tighter state is answered by refining that cached set locally, so a request costs about 1.06 searches.
   A loosened or changed state (a correction or a higher budget) triggers a fresh search.
3. **Commit policy**: commit only when the state pins exactly one product. A late constraint can never change that product,
   but a correction can, so the agent also needs a clean word after the pinning word. It does not commit on a cue
   (`no`, `wait`, `sorry`, `I meant`, `my bad`, `nahi`, `matlab`, `make that`), a sentence-final period, an open clause
   (`UK`, `size`, `under`, `up to`) or a connector. After a cue it holds until a new slot value arrives.
4. **Final check (`finish`)**: the full request is re-parsed and verified against the committed product. If they disagree, the
   final answer comes from the full filters, relaxed price → size → brand → colour → category, with the semantic ranker breaking ties.
   When the rules still cannot resolve to one product, an optional LLM extractor proposes filters, validated against the catalogue vocabulary.

## Rezolve Labs capabilities

- **Semantic product search**: runs the early searches over the catalogue (`rezolve.py`, `POST /product-discovery/search`, with
  `price_lte` and column filters) and ranks ambiguous finals by meaning.
- **Managed knowledge retrieval**: holds `catalogue.csv` as a knowledge base (`setup_rezolve.py`, three calls).
- Every Rezolve call goes through `tools.record_search()` so it counts as a search. Without `REZOLVE_API_KEY` and
  `REZOLVE_KB_ID` set, the agent falls back to the local `search.py`.

## Safety design

- A wrong commit costs more than any earliness gain, so the policy trades about one word of earliness for near-zero wrong commits.
- The agent never reads `dev.jsonl`, and run-time lookups go through counted searches.
- Latency is about 0.03 ms per word locally, plus one network call per request when Rezolve is used.
