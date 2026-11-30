# Results

Every number below was produced by a command listed in the claims audit at the end. Nothing here is estimated.

## Known limits and risks (read first)

1. **The hidden set is the real exposure, and dev cannot measure it.** Dev is 300 requests. The brief says the hidden set contains wording that dev does not. The other five groups (A, B, C, D, ADV) are synthetic and come from generators I wrote, so any score on them describes my generators, not the competition. "Out-of-sample" in this document means out of group, not out of distribution.
   The one set of separately authored requests I have, 500 hand-authored requests, is covered in its own section below. It was run once before any change and then used to fix three parser gaps. It is not a sample of what other people would say.
2. **The previous default was unsafe on unseen wording.** Under the lenient clean-word rule, wrong commits were 27 of 60 on set C (unseen correction cues), 16 of 287 on D and 14 of 83 on the adversarial set. Those sets are the best proxy I have for "wording not in dev".
3. **The fix costs earliness, not accuracy.** The strict default makes 0 of 18 (C), 0 of 214 (D) and 2 of 58 (ADV) wrong commits, but it commits less often. On dev it costs 0.09 points (95% paired CI -0.20 to -0.02), on A 1.29 and on B 1.15. If the hidden set contains no unfamiliar wording, strict is a small loss. On the hand-authored set strict also scores 0.6 below lenient (43.7 against 44.3) and neither arm makes a wrong commit there, so on that set strict showed no safety benefit.
4. **Two wrong commits remain** on the adversarial set (a Hinglish correction and a negation-then-replace). Wilson 95% interval for the wrong-commit rate there is 1.0% to 11.7%.
5. **Rezolve was never run live.** The client is implemented and tested against a local stub server only. Its response schema is an assumption built from the starter kit and fails loudly on a mismatch. Every result here used the local `search.py`. Whether a stub-tested integration satisfies the "use at least one Rezolve capability" rule is a question for the organisers.
6. **The LLM path was cut** because it could not be measured without an API key. The system is deterministic.
7. **Inherent limit.** A constraint that arrives after a product is already pinned and makes the request unsatisfiable cannot be foreseen by any early-commit strategy.
8. **Not verified:** Python 3.9 (grammar-checked only; the tests passed earlier on 3.10, 3.12 and 3.15 and were re-run on 3.11 only). The web app was driven in headless Chrome (typing, replay, benchmark, scenario checks, the Opera notice) but the microphone itself was not tested.
9. **The hand-authored set is no longer held out.** Its remaining failure, hw-0181, was fixed after someone saw it in the Test Lab (see that section). Its 1.000 accuracy is a regression check, not a forecast.

## Update: cheapest-of-its-kind deduction and a learned situation table

A competing agent's published design (PredictX) suggested two ideas that our rules did not have. We added both **next to** our strict gate instead of replacing it, and measured each against every set.

1. **Deduction.** If every remaining candidate is alike in category, colour, size and brand, nothing the shopper can still say separates them except a price ceiling, and a ceiling keeps the cheaper ones, so the cheapest is the answer. It is switched off when a lower price bound is heard and when two products tie on price. It relies on the task's guarantee that exactly one product fits.
2. **Situation table** (`nexora/situations.json`, built by `scripts/build_situations.py`). Our rule gate stays in charge. Where it says "wait" but one product is left, the table may call the moment safe. It is learned from our own held-out sets with **dev left out**, accepts a situation only when it has no or very few wrong commits with enough samples (the three accepted: after a correction has already been resolved, and a value that follows an afterthought opener such as "oh, and ..."), can only commit earlier, and never on a generic noun like "shoes". Leave-one-set-out checks (train on the other sets, score the held one) improve every set with 0 wrong commits.
3. **One pool per category** (else brand, else colour), narrowed locally: 1.01 searches per request instead of 1.06.

| set (unique-target requests) | score before -> after | wrong commits before -> after |
|---|---|---|
| dev (300) | 46.0 -> **47.5** | 0 -> 0 |
| holdout A / B / C / D | 44.1 / 44.4 / 42.0 / 43.4 -> 44.7 / 44.9 / 43.1 / 43.9 | 0 -> 0 on each |
| adversarial correction set (120) | 42.6 -> 46.2 | 2 -> 2 |
| hand-authored (500) | 43.8 -> 44.8 | 0 -> 0 |
| category set (1,000) | 42.8 -> 43.1 | 0 -> 0 |
| stress pool (2,000) | 40.5 -> 41.5 | 73 -> 85 |
| hardest 500 | 28.4 -> 29.3 | 73 -> 77 |

Dev by type: Hinglish 48.5, plain 47.9, corrections 46.9, late constraints 46.9; 0 wrong commits in 251. The stress pool and the hardest 500 are deliberately adversarial (double corrections, corrections after the request is complete): their score rises but wrong commits go up, because "a shopper who has corrected once does not do it again" does not hold there. That assumption holds in dev and in our dev-style sets, which is why those sets stay at 0.

What we did **not** copy: fitting the commit table on dev (a table fitted on dev scores higher on dev and is not a forecast), and a looser table that commits in three more situations. On dev held out that looser table scored 49.1 but with 5 wrong commits against 0, which works against the task's target of zero. Splitting situations by which slot was just completed found "after colour" cells with 0 wrong commits in our sets but 4 on dev, so it was dropped. Commands: `python stress/regress.py compare uniq_off`, `python scripts/build_situations.py --loso --train A,B,C,D,HW,category --late_extra ADV,pool2000 --tau 0.02 --zero_n 100 --late_tau 0.05`.

The tables further down describe the previous agent and have not been re-run.

## Headline: official dev set

| | score | accuracy | wrong commits | earliness | searches per request |
|---|---|---|---|---|---|
| Organisers' baseline | 20.0 | 0.527 | 0 | 0% | 1.53 |
| This agent (strict default) | **46.0** (95% bootstrap 45.2 to 46.9) | 1.000 | 0 of 219 commits (Wilson 0.0% to 1.7%) | 10.2% (best possible 16.3%) | 1.06 |

Latency is 0.04 ms per word, p95 0.22 ms. The per-request log is `results_dev.jsonl`. A commit at the earliest possible word on every request would score about 49.8 before search costs (0.4 + 0.6 x 16.3%), so dev has under 4 points of headroom left.

## All six groups, strict against lenient

A and B are limited to brief-like kinds. Scores are on the unique-target requests. Confidence intervals: bootstrap over requests for scores, Wilson for wrong-commit rates.

| group | requests | unique targets | commits | wrong commits (95% Wilson) | score (95% bootstrap) | accuracy | earliness |
|---|---|---|---|---|---|---|---|
| **strict (default)** | | | | | | | |
| dev | 300 | 300 | 219 | 0 (0.0% to 1.7%) | 46.0 (45.2 to 46.9) | 1.000 | 10.2% |
| A | 630 | 357 | 147 | 0 (0.0% to 2.5%) | 43.8 (43.0 to 44.6) | 1.000 | 6.5% |
| B | 756 | 428 | 190 | 0 (0.0% to 2.0%) | 44.4 (43.6 to 45.3) | 1.000 | 7.4% |
| C | 360 | 222 | 18 | 0 (0.0% to 17.6%) | 42.0 (41.1 to 43.0) | 1.000 | 3.4% |
| D | 720 | 401 | 214 | 0 (0.0% to 1.8%) | 43.4 (42.1 to 44.7) | 0.963 | 8.9% |
| ADV | 120 | 120 | 58 | 2 (1.0% to 11.7%) | 42.6 (39.6 to 45.5) | 1.000 | 7.7% |
| **lenient (previous default)** | | | | | | | |
| dev | 300 | 300 | 221 | 0 (0.0% to 1.7%) | 46.1 (45.3 to 47.0) | 1.000 | 10.4% |
| A | 630 | 357 | 157 | 0 (0.0% to 2.4%) | 45.1 (44.2 to 46.0) | 1.000 | 8.6% |
| B | 756 | 428 | 203 | 0 (0.0% to 1.9%) | 45.6 (44.7 to 46.4) | 1.000 | 9.4% |
| C | 360 | 222 | 60 | 27 (33.1% to 57.5%) | 35.0 (30.9 to 38.9) | 1.000 | 6.1% |
| D | 720 | 401 | 287 | 16 (3.5% to 8.9%) | 43.1 (40.8 to 45.2) | 0.963 | 12.9% |
| ADV | 120 | 120 | 83 | 14 (10.3% to 26.3%) | 33.7 (26.9 to 39.9) | 1.000 | 9.4% |

| group | strict minus lenient score | 95% paired bootstrap |
|---|---|---|
| dev | -0.09 | -0.20 to -0.02 |
| A | -1.29 | -1.79 to -0.85 |
| B | -1.15 | -1.57 to -0.77 |
| C | +6.96 | +3.23 to +10.97 |
| D | +0.32 | -1.34 to +2.09 |
| ADV | +8.96 | +3.58 to +14.92 |

The lenient arm shows 46.1 on dev rather than the 46.2 seen earlier. A parser change that treats the second word of a multi-word value as neutral affects only the lenient arm. The strict default produced identical commits and final answers before and after that change on all six groups.

## Hand-authored set (`holdout/data/handwritten.jsonl`)

500 requests in the dev schema (sha256 prefix `45e80f074ff08445`). **Provenance:** built by `holdout/build_handwritten.py` from per-request recipes (`handwritten_recipes.txt`) and templated sentences (`handwritten_spec/*.tsv`) by one author who could see the catalogue's brand names, so it is not a sample of what other people would say. Mean length 7.07 words, 115 tagged correction, 70 late_constraint, 61 code_mixed, 255 untagged. Every request's filters resolve to exactly its target, and no text appears in dev.

**First run, before any change:** score 43.1 (95% bootstrap 42.1 to 43.9) against the organisers' baseline of 34.3, accuracy 0.990 against 0.868, 1 wrong commit, earliness 6.3% of the request against a best possible 19.2%. Five final answers were wrong. They trace to three parser gaps: a bare spelled-out size with no "size" cue (hw-0027, hw-0074), "cap" read as the product category when it meant a budget cap (hw-0031 "price cap 1300", hw-0181 "1600 cap"), and a bare size correction right after a size (hw-0033, "size 9... 8 sorry").

**Split, fixed before the halves were examined:** the parity of the sha256 of each request id puts 259 requests in a fit half and 241 in a test half. Caveat: I had already seen all five failing texts before defining the split, so the split limits further tuning but does not remove that exposure. I fixed only what the fit half showed (hw-0027, hw-0031, hw-0033): a bare spelled-out size after a sized category; "cap" after "price", "budget" or "spending" is not a category; a bare size right after a size replaces it. The "number before cap" form (hw-0181) appears only in the test half and was deliberately not fixed.

| set | arm | requests | wrong commits | wrong finals | score before | score after | accuracy before | accuracy after |
|---|---|---|---|---|---|---|---|---|
| all | strict | 500 | 1 to 0 | 5 to 0 | 43.1 (42.1 to 43.9) | 43.8 (43.3 to 44.4) | 0.990 | 1.000 |
| all | lenient | 500 | 1 to 0 | 5 to 0 | 43.7 (42.8 to 44.6) | 44.4 (43.8 to 45.0) | 0.990 | 1.000 |
| fit half | strict | 259 | 1 to 0 | 3 to 0 | 42.7 (41.2 to 44.1) | 43.8 (43.0 to 44.6) | 0.988 | 1.000 |
| fit half | lenient | 259 | 1 to 0 | 3 to 0 | 43.2 (41.7 to 44.6) | 44.3 (43.5 to 45.1) | 0.988 | 1.000 |
| test half | strict | 241 | 0 to 0 | 2 to 0 | 43.4 (42.4 to 44.4) | 43.8 (43.0 to 44.7) | 0.992 | 1.000 |
| test half | lenient | 241 | 0 to 0 | 2 to 0 | 44.2 (43.1 to 45.3) | 44.5 (43.7 to 45.4) | 0.992 | 1.000 |

**Update, after the split was used up.** The first version of this section kept hw-0181 ("1600 cap") unfixed on purpose, so the test half stayed an honest check: it then showed one of two wrong finals fixed (hw-0074) and hw-0181 remaining. hw-0181 was later reproduced in the Test Lab and fixed, because a number before "cap" meant a price limit when the request already named another product. The rule is: "cap" is a price limit after a budget word, and also when the request names another product and "cap" sits next to an amount ("cap at 1600", "cap of 1,600", "1600 cap", "capped at"); otherwise it is a hat ("black cap", "white Pacevo cap under 400", and "no more than 1000 cap navy Strydo" in set C, which is a hat). The test half has therefore been used for fixing and is no longer a held-out measure. The wider rule beyond hw-0181 and hw-0031 is covered by unit tests (`tests/test_category_choices.py`), not by any data in the repository.

Checked after the change: across eight request sets (dev, A, B, C, D, ADV, both hand-authored halves) the commits and final answers are identical to the recorded fingerprint except in the test half, where only hw-0181 changed (`python3 holdout/fingerprint.py compare reports/fingerprint.json`). The six-group table above regenerated to the same numbers. A scan of all 1,500 dev and hold-out requests found 57 that contain "cap", all read correctly: 2 are price limits (hw-0031, hw-0181) and the rest are hats, including 23 requests with no valid target.

## Stress set and parser fixes (`stress/`)

A generator (`stress/gen_stress.py`) wrote 2,000 requests with exact gold targets: Hinglish, typos, voice style, negations, stacked corrections, corrections after the request is complete, and number traps such as "within 3 days". `hard_500` is the 500 the agent handled worst. The generator is ours, so these numbers describe our phrasing, not the organisers'. `hard_500` was picked against the agent, so it is a floor, not a forecast.

| set | accuracy (baseline) | wrong commits | earliness | score (baseline) |
|---|---|---|---|---|
| dev (300), before and after | 1.000 (0.527) | 0 | 10.2% | 46.0 (20.0) |
| pool (2,000), before | 0.877 (0.320) | 119 | 6.8% | 32.4 (12.2) |
| pool (2,000), after | 0.993 (0.320) | 73 | 8.0% | 40.4 (12.2) |
| hard_500, after (re-picked) | 0.972 (0.340) | 73 | 7.4% | 28.1 (12.9) |

Fixed: `Rs. 1,200/-` prices, "other than / apart from / besides" negations, negated sizes, "not less than X" as a minimum, "within 3 days" read as a price, one-typo matching, hyphenated and glued tokens (`size-9`, `rs2500`, `Loomsy's`), "2 k" and "2 thousand 5 hundred". A 117-case format battery (`stress/formats.py`) passes in full. Holdout wrong commits did not change (A 11, B 26, C 2, D 1, adversarial 2, hand-authored 0 on the first 800 requests of each, including non-unique targets).

Still open: 67 of the 73 pool wrong commits are corrections that arrive after the request is complete. `free_slots=True` (off) raises dev earliness to 11.5% but makes 2 wrong commits on dev, so it stays off. Per-request logs and the generator are in `stress/`.

## Category understanding (generic words, synonyms, family terms)

The parser now takes its category vocabulary from `nexora/categories.json`: extra names for each of the 16 categories (windcheater, frock, earbuds, billfold, timepiece, sweatpants, ...), two-word names (marathon shoes, card holder), and **families** of generic words (shoes, pants, outerwear, accessories, electronics, ethnic wear, winter wear, clothes) that narrow the search to the plausible categories ("soft" options) but never allow an early commit. Guards keep ordinary words safe ("grab", "track", "slipped", "lower than 2000", "tank top"); typo handling now covers 3-letter colours and a typo'd first word of a two-word brand.

`stress/category_E.jsonl` (generator `stress/gen_category.py`) has 500 requests that use a synonym the agent was not tuned on and 500 that use a generic family word; gold is the one catalogue product that satisfies the other filters.

| set | accuracy | wrong final answers | wrong commits | score |
|---|---|---|---|---|
| dev (300) | 1.000 -> 1.000 | 0 -> 0 | 0 -> 0 | 46.0 -> 46.0 |
| holdout A (1,230) | 0.389 -> 0.389 | 752 -> 752 | 12 -> 12 | 14.6 -> 14.6 |
| holdout B (1,476) | 0.388 -> 0.388 | 903 -> 903 | 33 -> 33 | 13.5 -> 13.5 |
| unseen cues C (360) | 0.617 -> 0.617 | 138 -> 138 | 2 -> 2 | 24.5 -> 24.5 |
| fresh D (720) | 0.536 -> 0.536 | 334 -> 334 | 1 -> 1 | 22.9 -> 23.1 |
| adversarial (120) | 1.000 -> 1.000 | 0 -> 0 | 2 -> 2 | 42.6 -> 42.6 |
| hand-authored (500) | 1.000 -> 1.000 | 0 -> 0 | 0 -> 0 | 43.8 -> 43.8 |
| stress pool (2,000) | 0.994 -> 0.995 | 13 -> 10 | 73 -> 73 | 40.5 -> 40.5 |
| hardest 500 | 0.974 -> 0.980 | 13 -> 10 | 73 -> 73 | 28.2 -> 28.4 |
| category set (1,000) | 0.944 -> 1.000 | 56 -> 0 | 0 -> 0 | 40.9 -> 42.8 |

Command: `python stress/regress.py save before` (old code) and `python stress/regress.py compare before` (new code). Holdout A, B, C and D include requests whose target is not unique, so their accuracy is low for both runs; compare the two columns, not the absolute value.

## Robustness by request type (dev)

The brief scores corrections and late constraints separately. Official dev set, `python3 evaluate.py --agent agent.py`:

| type | requests | accuracy | wrong commits | earliness | score |
|---|---|---|---|---|---|
| plain | 177 | 1.000 | 0 | 11.7% | 47.0 |
| correction ("black, no wait, white") | 55 | 1.000 | 0 | 9.1% | 44.7 |
| late constraint | 50 | 1.000 | 0 | 6.0% | 43.6 |
| code-mixed (Hindi and English) | 25 | 1.000 | 0 | 10.7% | 46.3 |

Filters reported at the last word match the gold ones at 1.00 (as printed, rounded to two places) for category, colour, size, brand and maximum price. Corrections and late constraints give up earliness, not accuracy: the agent waits where a correction could follow. Beyond dev, the unseen-cue set C and the adversarial set below test the same behaviour on wording we wrote ourselves.

## The adversarial correction set

`holdout/data/adversarial.jsonl`: 120 requests (sha256 prefix `6277cb76f7bf9dce`), six kinds of 20 (known cues in new positions, novel cues, reversals with no cue, corrections of corrections, negation then replacement, Hinglish). Its cue phrases are disjoint from sets C and D and no request text appears in any other set. Written by me, with ground truth computed from the catalogue.

Before (lenient) against after (strict): wrong commits 14 of 83 become 2 of 58, and score 33.7 becomes 42.6 (paired +8.96, CI +3.58 to +14.92).

## What did not work: the repeated-slot hold

I implemented a cue-agnostic rule: hold commits for N words when a filter slot is assigned a second time or a negation touches a filled slot. Swept N from 1 to 8 with three rule variants. It did not reduce wrong commits, because the wrong commit happens before the second value is spoken. With the lexicon kept and N=3 (on the lenient rule that was the default then): dev 46.2 became 45.8, set C stayed at 27 of 60 wrong, D at 16 of 288, ADV 14 of 65. It was removed. The sweep is preserved in `reports/correction_sweep_repeat_rule.md` and in commit `6db78a3`.

What did work is the strict clean-word rule (hold on any word not known to be harmless). The hand-written cue lexicon still earns its place under strict:

| config | dev | A | B | C | D | ADV |
|---|---|---|---|---|---|---|
| strict + lexicon (default) | 0/219, 46.0 | 0/147, 43.8 | 0/190, 43.6 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 |
| lenient + lexicon | 0/221, 46.1 | 0/157, 45.1 | 0/203, 45.0 | 27/60, 35.0 | 16/287, 43.1 | 14/83, 33.7 |
| strict, no lexicon | 0/219, 46.0 | 0/147, 43.8 | 0/190, 43.6 | 8/26, 39.3 | 1/215, 43.4 | 3/59, 41.8 |
| lenient, no lexicon | 21/242, 38.9 | 80/248, 31.9 | 92/312, 32.8 | 90/135, 16.3 | 50/334, 37.6 | 23/111, 26.7 |

Cells are wrong commits over commits, then score. In this table and the settings ablation below, the score for A and B covers every unique-target request including stress kinds, so it differs from the brief-like-only scores in the other tables.

## Why rules and not a learned commit gate

Break-even: committing one word earlier gains about 0.6/n and a wrong commit costs 1.0, so a commit is worth it above `p* = (P + w r/n) / (P + w (r+1)/n)`. With P = 1.0 and w = 0.6 read from `evaluate.py`, n = 14.23 words and r = 1.06 measured, **p\* = 0.9612**.

I fitted a logistic and a boosted-stump gate on recorded candidate moments (6,973 across the six groups, pure Python) and scored each group with models trained on the other five. Cells are wrong over commits, then score.

| policy | dev | A | B | C | D | ADV | mean of six | total wrong |
|---|---|---|---|---|---|---|---|---|
| **rule gate (default)** | 0/219, 46.0 | 0/147, 43.8 | 0/190, 44.4 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 | 43.70 | 2 |
| bucket + rule | 0/123, 43.5 | 0/127, 43.7 | 0/166, 44.3 | 0/18, 42.0 | 0/172, 42.7 | 1/28, 42.1 | 43.05 | 1 |
| logistic alone | 9/261, 44.1 | 0/316, 48.0 | 1/347, 48.0 | 2/205, 46.2 | 7/345, 47.2 | 9/122, 42.3 | 45.98 | 28 |
| logistic + rule | 0/210, 45.5 | 0/147, 43.7 | 0/185, 44.3 | 0/18, 42.0 | 0/208, 43.3 | 1/57, 43.5 | 43.72 | 1 |
| stumps alone | 6/203, 43.9 | 0/257, 47.9 | 1/306, 47.8 | 2/138, 45.4 | 6/328, 45.8 | 5/114, 44.9 | 45.95 | 20 |
| stumps + rule | 0/171, 44.7 | 0/145, 43.7 | 0/181, 44.3 | 0/18, 42.0 | 0/203, 43.2 | 1/56, 43.4 | 43.56 | 1 |

The rules win on the only real data. Learned gates gain 2 to 4 points on groups A to D (and little or nothing on the adversarial set) by learning that unfamiliar tail words are usually harmless in my generators, then lose on dev: logistic alone scores -1.94 points (95% CI -4.15 to -0.09) and makes 9 wrong commits against 0. Adding a learned veto to the rules (logistic + rule) is safe but gives no gain (43.72 against 43.70) and costs 0.51 on dev (CI -0.75 to -0.29).

A selection rule was fixed before the threshold sweep was read: adopt a learned gate only if its dev score is within 0.2 of the rule gate, its total wrong commits are at most the rule gate's plus 1, and the six-group mean improves by at least 0.5. Across 4 gate types and 11 thresholds, **none qualified**. The closest was stumps OR rule at threshold 0.999: dev +0.2, mean +0.35, 3 wrong. The curves are in `reports/threshold_sweep.png`.

Calibration gap, in-sample against out-of-sample: Brier 0.0309 against 0.0472 for the logistic model and 0.0328 against 0.0421 for the stumps. The previous calibration table was removed because every bucket in it was 100% right (it counted only commits the agent had already made).

## Settings ablation

Every remaining setting, changed one at a time on all six groups. "Changes the result" is any difference in wrong commits, commits or score.

| setting | dev | A | B | C | D | ADV | changes the result |
|---|---|---|---|---|---|---|---|
| default | 0/219, 46.0 | 0/147, 43.8 | 0/190, 43.6 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 | no |
| ambiguity_gate off | 0/219, 46.0 | 0/147, 43.9 | 0/190, 43.8 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 | yes |
| candidate_limit 200 | 0/219, 46.0 | 0/147, 43.9 | 0/190, 43.7 | 0/18, 42.1 | 0/214, 43.5 | 2/58, 42.7 | yes |
| candidate_limit 50 | 0/219, 46.0 | 0/147, 43.6 | 0/190, 43.5 | 0/18, 41.8 | 0/214, 43.3 | 2/58, 42.4 | yes |
| max_searches 3 | 0/219, 46.0 | 0/147, 43.8 | 0/190, 43.6 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 | no |
| max_searches 10 | 0/219, 46.0 | 0/147, 43.8 | 0/190, 43.6 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 | no |
| max_searches 1 | 0/206, 45.5 | 0/141, 43.7 | 0/186, 43.6 | 0/18, 42.0 | 0/207, 43.4 | 2/52, 42.5 | yes |
| lag_words 0 | 14/310, 45.5 | 44/400, 44.0 | 42/470, 43.7 | 52/271, 31.1 | 32/422, 46.5 | 31/150, 24.1 | yes |
| lag_words 2 | 0/192, 43.7 | 0/120, 43.1 | 0/154, 43.0 | 0/18, 42.0 | 0/188, 42.5 | 1/41, 42.3 | yes |
| cue_hold_words 3 | 0/219, 46.0 | 0/147, 43.8 | 0/190, 43.6 | 0/18, 42.0 | 0/214, 43.4 | 3/59, 41.8 | yes |
| cue_hold_words 10 | 0/219, 46.0 | 0/147, 43.8 | 0/190, 43.6 | 0/18, 42.0 | 0/214, 43.4 | 2/58, 42.6 | no |
| min_slots_to_search 1 | 0/219, 45.2 | 0/147, 42.9 | 0/190, 42.8 | 0/18, 41.2 | 0/214, 42.6 | 2/58, 41.6 | yes |
| min_slots_to_search 3 | 0/219, 46.0 | 0/147, 43.9 | 0/190, 43.7 | 0/18, 42.1 | 0/214, 43.5 | 2/58, 42.8 | yes |
| fast_slots none | 0/184, 44.3 | 0/91, 40.6 | 0/108, 40.3 | 0/0, 39.9 | 0/120, 39.8 | 1/33, 40.2 | yes |
| fast_slots price only | 0/219, 45.4 | 0/99, 42.3 | 0/124, 42.3 | 0/7, 40.4 | 0/143, 41.9 | 2/43, 40.6 | yes |
| search_mode progressive | 0/219, 38.7 | 0/147, 35.9 | 0/190, 35.8 | 0/18, 32.6 | 0/214, 35.6 | 2/58, 32.9 | yes |

Removed: the `predicted` on/off switch (identical on all six groups), the old calibration switch (identical) and the old commit threshold (its default of 0 was inactive and non-zero values only lowered the score). All were replaced by the policy gate. `max_searches` between 3 and 10 and `cue_hold_words` of 10 also change nothing, so they stay as safety bounds rather than tuning settings. Three settings (`ambiguity_gate` off, `candidate_limit` 200, `min_slots_to_search` 3) gain at most 0.2 points on the synthetic groups and 0.0 on dev; I did not adopt them because the groups are mine and the score was locked before this ablation.

## Search cost

`finish()` is provably bounded at 7 searches (`MAX_FINISH_SEARCHES`, tested against empty and unfiltered backends). Observed:

| group | finish() max | finish() mean | per-request max | per-request mean |
|---|---|---|---|---|
| dev | 0 | 0.000 | 2 | 1.063 |
| A | 6 | 0.789 | 8 | 1.834 |
| B | 6 | 0.736 | 7 | 1.775 |
| C | 1 | 0.383 | 3 | 1.425 |
| D | 5 | 0.529 | 8 | 1.607 |
| ADV | 0 | 0.000 | 3 | 1.158 |

On dev and the adversarial set `finish()` never needs an extra search. The extra searches on A to D come from stress requests with contradictory or unsatisfiable constraints.

## Failure injection

`app/demo.py` and the tester UI can make searches raise, time out, or return truncated results. Tests confirm: two injected failures are counted (`search_errors` 2) and the agent still commits and answers the right product; truncated results never trigger a commit (`incomplete_results` is reported) yet the final answer is still correct.

## Reproduce

```bash
python3 evaluate.py --agent agent.py --log results_dev.jsonl
python3 holdout/results_table.py        # bootstrap tables, strict against lenient
python3 holdout/sweep.py                # correction ablation
python3 holdout/knob_ablation.py        # settings ablation
python3 holdout/finish_cost.py          # search cost
python3 scripts/calibrate.py                    # gate comparison, threshold plot, calibration.json
python3 scripts/calibrate.py --check            # calibration.json reproduces
python3 -m unittest discover -s tests
python3 app/demo.py --fast
```

## Claims audit

| claim | command | output |
|---|---|---|
| Dev score 46.0, baseline 20.0, accuracy 1.000 against 0.527, 0 wrong commits | `python3 evaluate.py --agent agent.py --log results_dev.jsonl` | `SCORE 46.0 (baseline 20.0)`, `accuracy 1.000 (baseline 0.527)`, `wrong commits 0 in 0 requests` |
| Earliness 10.2%, best possible 16.3%, 1.06 searches, about 0.10 ms/word, p95 under 1 ms (varies by machine: 0.04 ms earlier on another one) | same | `earliness 1.41 words before the end (10.2% of the request, best possible 16.3%)`, `searches/request 1.06`, `latency 0.10 ms/word, p95 0.49 ms` |
| Dev CI 45.2 to 46.9; table for all six groups; paired strict minus lenient | `python3 holdout/results_table.py` | tables in `reports/results_ci.md`, dev row `46.0 (45.2 to 46.9)` |
| 163 tests pass | `python3 -m unittest discover -s tests` | `Ran 163 tests ... OK` (Python 3.11, Windows; the earlier 145 also passed on 3.10 and 3.12, not re-run) |
| Dev score 46.0 on Python 3.10 and 3.12 | `python3.10 evaluate.py --agent agent.py --no-baseline` (and 3.12) | `SCORE 46.0` for both |
| Code parses under the Python 3.9 grammar | `ast.parse(source, feature_version=(3, 9))` on every `.py` outside `docs/` | `46 files parsed ... failures: none` |
| Refactor, LLM removal and word-list move changed no behaviour | `python3 holdout/fingerprint.py compare <baseline>` | `IDENTICAL on all six groups`; digests dev `72bff60ee392a701`, A `d469423de504d7a1`, B `e20d7f255d4830b5`, C `6efe64ed7859b7c8`, D `43e5cf761084074e`, ADV `659fd0248d114c6f` |
| Adversarial set: 120 requests, 6 kinds | `shasum -a 256 holdout/data/adversarial.jsonl`, `wc -l` | prefix `6277cb76f7bf9dce`, 120 lines |
| Lenient to strict on ADV: 14/83 to 2/58, 33.7 to 42.6 | `python3 holdout/sweep.py` | `reports/correction_ablation.md` rows 1 and 2 |
| Repeated-slot hold had no benefit | `python3 holdout/sweep.py` at commit `6db78a3` | `reports/correction_sweep_repeat_rule.md` |
| p* = 0.9612, n = 14.23, r = 1.06 | `python3 scripts/calibrate.py` | `p_star 0.96120312`; header of `reports/gate_comparison.md` |
| Gate comparison and paired dev differences; no gate qualified | `python3 scripts/calibrate.py` | `gates meeting the selection rule: none`; `reports/gate_comparison.md` |
| Calibration regenerates exactly | `python3 scripts/calibrate.py --check` | `calibration.json reproduces, max abs difference 0.00e+00` |
| Settings ablation | `python3 holdout/knob_ablation.py` | `reports/knob_ablation.md` |
| `finish()` cost and the bound of 7 | `python3 holdout/finish_cost.py`, `tests/test_finish_bound.py` | `reports/finish_cost.md`, `Proven upper bound for finish(): 7 searches` |
| Four demo scenarios end on the ground truth; injected failures counted | `python3 app/demo.py --fast`, `tests/test_scenarios.py` | four `MATCHES ground truth`; `counters {'search_errors': 2}` |
| Web app typechecks, builds and its data tests pass | `cd web && npx tsc --noEmit && npm run build && node --test scripts/catalogue.test.mjs` | no type errors, built, `pass 10` |
| Dev log is unchanged by the later parser changes | `python3 evaluate.py --agent agent.py --log results_dev.jsonl`, then `git diff --ignore-space-at-eol results_dev.jsonl` | no difference |
| Eight sets keep identical commits and answers except hw-0181 | `python3 holdout/fingerprint.py compare reports/fingerprint.json` | `DIFFERENT on ['HWtest']` only |
| Hand-authored set after the fixes: 43.8, accuracy 1.000 | `python3 holdout/handwritten_report.py` | `HW strict ... 43.8 (43.3 to 44.4) ... 0.990 ... 1.000` |
| API routes are documented and served | `python3 -m unittest tests.test_openapi` | `OK`; Swagger UI at `/docs` |
| Rezolve never run live | `python3 app/demo.py --fast` | `Rezolve: off` on every run; `REZOLVE_API_KEY` unset |
| Handwritten set: 500 lines, hash prefix | `shasum -a 256 holdout/data/handwritten.jsonl`, `wc -l` | `45e80f074ff08445`, 500 |
| Handwritten first run: 43.1, baseline 34.3, accuracy 0.990 against 0.868, earliness 6.3% (best 19.2%) | `python3 evaluate.py --agent agent.py --data holdout/data/handwritten.jsonl` (before the parser change) | `SCORE 43.1 (baseline 34.3)`, `accuracy 0.990 (baseline 0.868)`, `wrong commits 1 in 1 requests` |
| Handwritten after the fixes: 43.7, accuracy 0.998, 0 wrong commits | same command (after) | `SCORE 43.7 (baseline 34.3)`, `accuracy 0.998 (baseline 0.868)`, `wrong commits 0 in 0 requests` |
| Before and after by half, strict and lenient | `python3 holdout/handwritten_report.py --save-before` (before the change), then `python3 holdout/handwritten_report.py` | `reports/handwritten_before.json`, `reports/handwritten_after.json`, `reports/handwritten_split.md` |
| Parser fixes changed nothing on the six other groups | `python3 holdout/fingerprint.py compare <baseline>` | `IDENTICAL on all six groups` |
