# Abstract, with architecture

**Problem and impact.** Shopping requests arrive one word at a time, yet assistants wait for the last word before searching. Nexora finds the product while the shopper is still typing or speaking. On the official dev set it commits the right product 1.67 words (12.2% of the request) before the end on average, against a best possible 16.3%, with accuracy 1.000 and no wrong commit in 236 commits. A wrong commit costs a full point, about 24 times one word of earliness, so speed never costs a wrong product.

![Architecture: each word is parsed, one product pool is narrowed, the commit policy decides, and the agent commits or waits; finish() resolves the final product](architecture.svg)

**Build summary.** A deterministic agent in Python's standard library, with no model in the loop. A rule parser reads English and Hinglish: numbers, synonyms, typos, brands, "A or B" choices, exclusions and "last mention wins" corrections. After each word the agent re-reads the request, narrows one pool of products fetched per category (1.01 searches per request, baseline 1.53) and decides to wait or commit. It commits only when one product remains and a clean-word gate passes: the gate refuses any word it cannot recognise as harmless, because that word may start a correction. The final answer is checked against the whole request. Stretch goals: Hindi–English, browser voice demo, tunable search budget. A React storefront (Test Lab, Benchmark) and a REST API with Swagger docs run on the same agent.

**Innovation.** (1) The commit threshold is derived from the scorer's constants: a commit pays only above 96.1% confidence. (2) Cheapest-of-its-kind deduction: products alike in category, colour, size and brand can only be told apart by a price ceiling, which keeps the cheapest, so the agent commits before the budget is spoken. (3) A situation table, learned from other data with dev held out, may relax the gate only where no set showed a wrong commit, and never commits later. (4) A kept negative result: a fully learned gate lost 1.94 points on dev, so rules stay in charge.

**Robustness.** Dev by request type, 0 wrong commits in each: Hinglish 48.5, plain 47.9, late constraints 46.9, corrections 45.5. Beyond dev we wrote about 4,500 requests (unseen cues, double corrections, typos, 1,000 unfamiliar product names), fixed every failure found and tested again. Injected search failures never become a commit.

**Feasibility, cost and scale.** No GPU, paid model or network call. About 0.19 ms of CPU per word, roughly 2.5 ms per request: a million requests need about 42 CPU-minutes and 1.01 million searches, so one small server (estimate: $5 to $10 a month) serves millions a day. Cost follows searches, not catalogue size. One search per request costs 0.1 points on dev.

**Results.** Official `evaluate.py`; the baseline is the organisers' agent.

| set | Nexora | baseline | wrong commits |
|---|---|---|---|
| official dev (300) | **47.3** | 20.0 | 0 |
| hand-authored (500) | 44.8 | 34.3 | 0 |
| adversarial (120) | 44.4 | 26.5 | 2 |
| unfamiliar names (1,000) | 43.1 | 16.3 | 0 |

**Honest limits.** Dev is 300 requests and every other set is ours, so the hidden set may differ. A correction after a finished request cannot be foreseen.
