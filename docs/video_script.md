# Three-minute demo video script

Record with `python3 app/server.py` open in the browser and a terminal ready. Total 3:00. Numbers on screen come from docs/RESULTS.md.

**0:00 to 0:25, the problem.**
Show the tester UI with an empty request. Say: a shopper's request arrives one word at a time. We must show the right product as early as we safely can. Every wrong product costs a full point, so guessing is punished. Type the first scenario text slowly to show words arriving.

**0:25 to 1:00, the 4% break-even.**
Show the scoring lines from `evaluate.py` on screen. Say: one word earlier is worth about 0.04. One wrong commit costs 1.0. So a commit only pays when we are more than about 96% sure. Show `gate.break_even` and the value 0.9612 derived from the scorer's own constants. Say: that is why we use a strict gate, not a clever guess.

**1:00 to 1:25, live early commit.**
Click the "Clean early commit" scenario. Watch the candidate count fall from 3 to 1 and the badge turn to COMMITTED at word 11 of 15, four words before the end. Point at the ground-truth line: matches.

**1:25 to 1:55, correction held (the hero shot).**
Click "Correction held". Run it slowly. At "XL." the candidate count is already 1, so a naive agent would commit now. Show the amber badge: HOLDING, correction detected. The shopper says "sorry, I meant M". The agent waits and commits the right dress at word 15. Say: here the full stop after XL and the word sorry both trigger the hold. For correction phrases the agent has never seen, the strict gate holds on any word it does not recognise as harmless, which is what cut wrong commits from 27 of 60 to 0 of 18 on unseen cues.

**1:55 to 2:20, failure injection.**
Select "Search failure injected" (or choose the fault menu: search raises). Run it. Show that two searches fail, the counter reads search_errors 2, and the agent still commits the right product at the same word. Then switch the fault to "results truncated" and show that it refuses to commit on incomplete results but the final answer is still right. Say: a failed search never turns into a wrong commit.

**2:20 to 2:45, results with confidence intervals.**
Show RESULTS.md. Dev score 46.0, bootstrap 45.2 to 46.9, against the baseline's 20.0, 0 wrong commits in 219. Then the strict against lenient table: on unseen correction wording the lenient version made 27 wrong commits in 60 and 14 in 83, the strict one 0 in 18 and 2 in 58. Show the learned-gate table: learned gates won on our synthetic sets but lost 1.94 points on real dev data, so the rules stay.

**2:45 to 3:00, honest limits.**
Say: dev is 300 requests; every other set is from our own generators, so out-of-sample means out of group. The Rezolve integration is tested against a stub and was never run live. We cut the LLM because we could not measure it. Strict costs 0.09 points on dev. Two wrong commits remain on our adversarial set. End on the repository name.
