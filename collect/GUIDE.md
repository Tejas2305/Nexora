# Collecting real shopping requests

**Why.** Every test set so far was written by the project author or by scripts. The hidden test set will contain wording from other people. Real requests from people who have never seen the catalogue are the most useful data we can add. Please do not edit, tidy or fix what your friends say.

**What each friend does (about 20 minutes).** Each friend gets one cards file (`cards/cards_A.txt`, `cards_B.txt`, `cards_C.txt`), 30 cards. A card says what to ask for, for example: `A05  Ask for: jackets | colour brown | brand Urbanyx | size XXL | budget up to Rs 1600`. The friend says or types the request in their own words, as if to a shop assistant.

## Message to send each friend

> Hi! I need 30 short shopping requests for a school project. Attached is a list of 30 cards. For each card, say or type what you would actually say to a shop assistant to get that item, in your own words, mixing Hindi and English if that is natural. One request per line, starting with the card number, like `A05 I want a brown Urbanyx jacket in XXL, sorry navy, no, brown, under 1600`.
> Rules: use the exact numbers and names on the card; do not copy the card's sentence; do not look anything up or at any product list; do not fix typos; do not put names, phone numbers or addresses in. Voice dictation is fine, just paste what it typed.
> Cards with an extra line (change your mind, add something at the end, mix Hindi) are meant to be followed. Send me the lines back as plain text.

## What you do with the replies

1. Paste each friend's lines into a text file, for example `collect/raw_A.txt`. One request per line, starting with the card number. Blank lines and lines starting with `#` are ignored.
2. Convert and check:
   `python3 collect/to_jsonl.py collect/raw_A.txt collect/raw_B.txt collect/raw_C.txt`
   This writes `collect/real.jsonl` in the dev format (id, text, words, filters, target, earliest, tags, plus a `source`) and `collect/real_report.txt`.
3. Read the report. A line is excluded (and listed) when it has no valid card number, is empty or under three words, repeats a card or another request, looks like it contains personal data (a long number, an email, a link), does not name the card's brand, or its card does not resolve to exactly one product in the catalogue. Fix the line and run again.
4. A second list, "parser and card disagree", is kept in the file. Those are either a friend who deviated from the card or a genuine mistake by the agent. Look at them, but never delete them: removing the agent's mistakes would make the score look better than it is.
5. Before anything is tuned, put a third of the requests aside untouched with a fixed rule (for example the parity of a hash of the id, as in `holdout/handwritten_split.py`) and only look at that third once, at the end.
6. Score: `python3 evaluate.py --agent agent.py --data collect/real.jsonl`

## Limits to say out loud
The ground truth comes from the card, so a friend who changes a number or brand makes a wrong label; the report catches missing brands but not changed prices. The agent's parser is used only to flag disagreements and to estimate `earliest` (analysis only, never in the score). With 90 requests, confidence intervals are wide, so report them.

To make fresh cards: `python3 collect/make_cards.py --contributors A,B,C --per 30 --seed <any number>`.
