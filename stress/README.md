# Stress set

| File | What |
|---|---|
| `gen_stress.py` | Generator (seed 20261130). Gold = the one catalogue product matching the final constraints. |
| `pool_2000.json` / `.jsonl` | 2,000 requests, every gold target checked unique against `catalogue.csv`. |
| `hard_500.json` / `.jsonl` | The 500 requests this agent handled worst (wrong commits first, then wrong final answer, then the biggest earliness gap). Capped per family so one failure type cannot fill the set. |
| `pool_results.jsonl`, `hard_results.jsonl` | Per-request `evaluate.py` logs. |

Run: `python evaluate.py --agent agent.py --data stress/hard_500.jsonl`

## Where the phrasing comes from (honest)
A web search found **no public set of 1-2k Indian shopping phrases with gold products**. Flipkart's Hinglish
sets are private, and VoiSeR/PSCon are not built on this catalogue. The generator uses the patterns those papers
describe (Hinglish transliteration, colloquial amounts such as "saadhe teen hazaar", brand/category misspellings,
voice self-repair) plus cue words that are deliberately absent from `nexora/wordlists.json`.
Sources: arXiv 2208.03713 (Flipkart code-mix query translation), ACL Industry 2023 (Flipkart Hinglish brands),
EACL 2021 VoiSeR, arXiv 2502.13881 (PSCon).

## Results (after the parser fixes)
| set | accuracy (baseline) | wrong commits | earliness | score (baseline) |
|---|---|---|---|---|
| dev (300) | 1.000 (0.527) | 0 | 10.2% (ceiling 16.3%) | 46.0 (20.0) |
| pool (2,000) | 0.993 (0.320) | 73 | 8.0% | 40.4 (12.2) |
| hard_500 (re-picked against the fixed agent) | 0.972 (0.340) | 73 | 7.4% | 28.1 (12.9) |
| hard_500_v1 (picked against the old agent) | 0.974 (0.214) | 67 | 6.9% | 29.1 (7.7) |

Before the fixes: pool accuracy 0.877 with 119 wrong commits; hard_500_v1 accuracy 0.510, score -3.7.

Fixed: `Rs. 1,200/-` prices, "other than / apart from / besides" negations, negated sizes ("not size 34"),
"not less than X" as a minimum, "within 3 days" read as a price, lower-case "in m", one-typo matching of colours,
brands and categories, "daypack / sliders / flip flops / tee shirt", Hinglish cues "chhodo / chodo / hatao".

Still open: 67 of the 73 pool wrong commits are corrections that arrive after the request is complete
("... size M under 2000, oh wait, the colour should be red"). No early-commit agent can see that coming.
`free_slots=True` (off by default) commits during price/size phrases the product does not depend on:
dev earliness 11.5% but 2 wrong commits, so it stays off.
