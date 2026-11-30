# NEXORA — final script (narration and on-screen captions)

One narrator: `en-US-AvaMultilingualNeural`. Total 154s. Captions describe what is on screen at that moment; narration adds the explanation.

## HOOK  (0.0s – 8.9s)

- **Narration** @0.7s: Every shopping search starts with a finished sentence.
- **Narration** @4.6s: But what if the search could begin before the sentence ends?

## PROBLEM  (8.4s – 25.0s)

- **Narration** @0.5s: A typical assistant waits for the whole request, then searches.
- **Narration** @4.5s: But intent builds word by word.
- **Narration** @7.3s: After one word, seventy four products are left.
- **Narration** @11.1s: After three, seventeen.
- **Narration** @13.8s: After five, just four.

## REVEAL  (24.5s – 29.9s)

- **Narration** @1.2s: This is Nexora. Commerce that thinks ahead.

## SHOP  (29.4s – 54.0s)

- **Narration** @0.5s: Here's the real Nexora storefront. A shopper starts typing.
- **Narration** @4.8s: Blue. A colour. Seventy four products left.
- **Narration** @8.7s: Running shoes. Seventeen.
- **Narration** @11.3s: Size nine. Just four.
- **Narration** @15.6s: And a budget: under six thousand.
- **Narration** @18.6s: Four products fit, so Nexora doesn't guess. It waits for the full request.
- **Caption** 1.0–3.3s: One shopper · one request
- **Caption** 4.6–7.9s: Colour read · 74 products
- **Caption** 7.9–11.2s: Category read · 17 products
- **Caption** 11.2–16.2s: Size read · 4 products
- **Caption** 16.2–19.5s: Budget read · ₹6,000 · still 4
- **Caption** 20.0–24.5s: 4 fit · no guessing

## EARLY  (53.5s – 67.4s)

- **Narration** @0.5s: Next, the Test Lab. It replays real requests one word at a time.
- **Narration** @6.3s: At word eleven of fifteen, exactly one product fits. Nexora commits, four words early.
- **Caption** 0.6–2.6s: Test Lab · pick a scenario
- **Caption** 2.8–7.0s: Replayed one word at a time
- **Caption** 7.4–9.9s: Picked at word 11 of 15 · 4 words early
- **Caption** 10.4–12.8s: Matches ground truth

## MATH  (66.9s – 83.3s)

- **Narration** @0.5s: Why wait for exactly one? The scoring is lopsided.
- **Narration** @4.7s: One word earlier earns four hundredths of a point.
- **Narration** @8.3s: One wrong commit costs a full point.
- **Narration** @11.3s: So Nexora commits only at ninety six percent confidence.

## CORR  (82.8s – 98.3s)

- **Narration** @0.4s: Now the shopper changes their mind.
- **Narration** @3.4s: Size XL, sorry, I meant M.
- **Narration** @6.8s: Nexora hears the correction cue, holds, and only commits once it's safe.
- **Narration** @12.2s: The right dress, at word fifteen.
- **Caption** 0.5–3.5s: A request with a correction
- **Caption** 3.6–7.0s: Possible correction · holding
- **Caption** 7.0–7.6s: Correction lands · size M
- **Caption** 7.6–10.2s: Only one fits · committed
- **Caption** 11.1–14.8s: Right product · matches ground truth

## HIN  (97.8s – 104.8s)

- **Narration** @0.5s: Hinglish works too. Picked at word five of eight.
- **Caption** 0.6–2.8s: Hinglish request · replayed live
- **Caption** 2.9–7.0s: Picked at word 5 of 8

## FAIL  (104.3s – 111.7s)

- **Narration** @0.5s: And when searches fail on purpose, the answer doesn't change.
- **Caption** 0.6–4.2s: Scenario: search failure injected
- **Caption** 4.4–7.4s: 2 injected faults · same product

## STRESS  (111.2s – 119.9s)

- **Narration** @0.5s: Two thousand adversarial requests. Every weakness fixed. Accuracy up from eighty eight to ninety nine percent.

## BENCH  (119.4s – 135.4s)

- **Narration** @0.5s: Then five different benchmarks.
- **Narration** @3.0s: Forty six on the official dev set.
- **Narration** @6.0s: Between forty two and forty four on every harder set we threw at it,
- **Narration** @11.3s: with zero wrong commits on four of the five.

## SCORE  (134.9s – 142.4s)

- **Narration** @0.5s: About a tenth of a millisecond per word. No paid model. Zero cost per request.

## CLOSE  (141.9s – 154.4s)

- **Narration** @0.5s: We're upfront about the limits: a correction after a finished request can't be foreseen, so Nexora holds rather than gambles.
- **Narration** @8.9s: Nexora. Commerce that thinks ahead.
