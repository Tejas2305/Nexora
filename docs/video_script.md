# Three-minute demo video script

Total 3:00. Numbers on screen come from `docs/RESULTS.md` and the live Benchmark page.

**Before recording.** Stop any old server (`netstat -ano | findstr :8000`, then `taskkill /PID <pid> /F`), start `python -m app.server`, open http://localhost:8000 in Chrome or Edge (the microphone needs one of them), and allow the microphone once. Open the Test Lab once so the four scenario checks have run. Run the Benchmark once on the dev set so the page is warm.

**0:00 to 0:20, the problem (Shop).**
Type slowly in the big search box: "blue running shoes size nine under six thousand". Point at the word strip lighting up one word at a time (COLOUR, CATEGORY, SIZE, budget) and the product grid shrinking. Say: a request arrives one word at a time. A good assistant is already walking to the shelf halfway through. Our agent searches early and commits only when it is safe.

**0:20 to 0:45, why it is careful (Benchmark, "How each request is scored").**
Show the scoring lines. Say: one word earlier is worth about 0.04. One wrong commit costs 1.0. So a commit only pays when we are more than 96 percent sure, and we derived that number from the scorer's own constants. That is why the agent is a strict rule gate and not a clever guess.

**0:45 to 1:10, early commit (Test Lab).**
Click "Clean early commit", then Replay. Watch the chips fill in and the dark PICKED chip land at word 11 of 15, four words before the end. Point at "Matches ground truth".

**1:10 to 1:40, correction held (the hero shot).**
Click "Correction held" and Replay. At "XL." one product already fits, so a naive agent would commit. Show the amber HOLDING chips. The shopper says "sorry, I meant M", and the agent commits the right dress at word 15. Say: any word the agent cannot recognise as harmless holds the commit, because it may start a correction.

**1:40 to 2:00, Hinglish and voice.**
Click the microphone and say: "ek Carrafel navy blue backpack below fifteen hundred chahiye". Show the words appearing live and the match. Say: Hindi-English requests and a voice demo with the browser's speech-to-text.

**2:00 to 2:20, failure injection.**
Select "Search failure injected" and Replay. Show "2 injected faults survived" and the same product at the same word. Then show the Test Lab line "4 of 4 scenarios correct". Say: a failed search never turns into a wrong commit.

**2:20 to 2:50, the real benchmark (Benchmark tab).**
Press Run on the official dev set. Show the score 46.0 against the baseline's 20.0, accuracy 100%, wrong commits 0, earliness 1.41 words. Show the "How early it picked" counts and the by-type table (corrections, late constraints, Hinglish all 100%). Say: the numbers equal what evaluate.py prints.

**2:50 to 3:00, honest limits.**
Say: dev is 300 requests and every other set was written by us, so the hidden set may behave differently. Two wrong commits remain on our adversarial set. We kept a learned gate that scored higher on our own data and lost on the real dev set. Flash http://localhost:8000/docs for the API. End on the repository name.
