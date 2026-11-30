# NEXORA — final script (narration and on-screen captions)

One narrator: `en-US-AvaMultilingualNeural`. Total 179s. Captions describe what is on screen at that moment; narration adds the explanation.

## HOOK  (0.0s – 8.5s)

- **Narration** @0.7s: Every shopping search starts with a finished sentence.
- **Narration** @4.5s: But what if the search could begin before the sentence ends?

## PROBLEM  (8.0s – 21.7s)

- **Narration** @0.5s: A typical assistant waits for the whole request, then searches.
- **Narration** @4.7s: After one word, seventy four products are left.
- **Narration** @8.5s: After three, seventeen.
- **Narration** @11.3s: After five, just four.

## REVEAL  (21.2s – 26.4s)

- **Narration** @1.2s: This is Nexora. Commerce that thinks ahead.

## SHOP  (25.9s – 50.4s)

- **Narration** @0.5s: Here's the real Nexora storefront. A shopper starts typing.
- **Narration** @4.8s: Blue. A colour. Seventy four products left.
- **Narration** @8.7s: Running shoes. Seventeen.
- **Narration** @11.3s: Size nine. Just four.
- **Narration** @15.6s: And a budget: under six thousand.
- **Narration** @18.7s: Four products fit, so Nexora doesn't guess. It waits for the full request.
- **Caption** 1.0–3.3s: One shopper · one request
- **Caption** 4.9–8.7s: Colour read · 74 products
- **Caption** 8.7–10.6s: Category read · 17 products
- **Caption** 10.6–16.3s: Size read · 4 products
- **Caption** 16.3–19.5s: Budget read · ₹6,000 · still 4
- **Caption** 20.0–24.5s: 4 fit · no guessing

## VOICE  (49.9s – 62.4s)

- **Narration** @0.5s: You can also just speak.
- **Narration** @2.5s: Nexora listens, and every word streams straight into the same agent, so it understands as you talk.
- **Narration** @8.8s: Hinglish works by voice too.
- **Caption** 0.2–1.3s: Tap the microphone
- **Caption** 1.3–2.5s: Listening
- **Caption** 2.5–8.2s: Words stream in as you speak
- **Caption** 8.9–13.0s: The search runs the moment you stop

## EARLY  (61.9s – 75.2s)

- **Narration** @0.5s: Next, the Test Lab, replaying real requests word by word.
- **Narration** @6.3s: At word eleven of fifteen, one product fits, so Nexora commits: four words early.
- **Caption** 0.6–2.6s: Test Lab · pick a scenario
- **Caption** 2.8–7.0s: Replayed one word at a time
- **Caption** 7.4–9.9s: Picked at word 11 of 15 · 4 words early
- **Caption** 10.4–12.8s: Matches ground truth

## MATH  (74.7s – 88.6s)

- **Narration** @0.5s: Why wait? The scoring is lopsided.
- **Narration** @3.6s: One word earlier: four hundredths of a point.
- **Narration** @7.0s: One wrong commit: a full point.
- **Narration** @9.9s: So Nexora acts only at ninety six percent.

## CORR  (88.1s – 101.6s)

- **Narration** @0.4s: Now the shopper changes their mind.
- **Narration** @3.4s: Size XL, sorry, I meant M.
- **Narration** @6.8s: Nexora holds until it's safe, then commits.
- **Narration** @10.6s: The right dress, at word fifteen.
- **Caption** 0.5–3.5s: A request with a correction
- **Caption** 3.6–7.0s: Possible correction · holding
- **Caption** 7.0–7.6s: Correction lands · size M
- **Caption** 7.6–10.2s: Only one fits · committed
- **Caption** 11.1–14.8s: Right product · matches ground truth

## HIN  (101.1s – 108.1s)

- **Narration** @0.5s: Hinglish works too. Picked at word five of eight.
- **Caption** 0.6–2.8s: Hinglish request · replayed live
- **Caption** 2.9–7.0s: Picked at word 5 of 8

## FAIL  (107.6s – 115.0s)

- **Narration** @0.5s: And when searches fail on purpose, the answer doesn't change.
- **Caption** 0.6–4.2s: Scenario: search failure injected
- **Caption** 4.4–7.4s: 2 injected faults · same product

## BUDGET  (114.5s – 124.0s)

- **Narration** @0.5s: And you control the cost. Cap the searches per request, here at two, and Nexora still lands on the right product.
- **Caption** 0.5–2.0s: Set a search budget
- **Caption** 2.1–5.5s: Max 2 searches · replay
- **Caption** 5.8–8.1s: Committed with the cap in place
- **Caption** 8.2–9.5s: Cap 2 · 1 search · none wasted

## STRESS  (123.5s – 137.0s)

- **Narration** @0.5s: We attacked our own agent with thousands of tricky requests.
- **Narration** @4.7s: We fixed every gap.
- **Narration** @6.9s: Accuracy rose from eighty eight to ninety nine and a half percent, with no new wrong commits.

## BENCH  (136.5s – 151.4s)

- **Narration** @0.5s: Five different benchmarks.
- **Narration** @2.7s: Forty seven point three on the official dev set.
- **Narration** @6.4s: Between forty two and forty five on every harder set we threw at it,
- **Narration** @11.1s: with zero wrong commits on four of the five.

## BUILT  (150.9s – 166.5s)

- **Narration** @0.5s: All three must-haves from the brief.
- **Narration** @3.2s: All three stretch goals: Hinglish, voice, and a tunable search limit.
- **Narration** @8.9s: Plus failure injection, five benchmarks, a live API, and a hundred seventy eight tests.

## CLOSE  (166.0s – 178.5s)

- **Narration** @0.5s: We're upfront about the limits: a correction after a finished request can't be foreseen, so Nexora holds rather than gambles.
- **Narration** @8.9s: Nexora. Commerce that thinks ahead.
