import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from nexora.nlu import Lexicon, parse
from search import search

LINE = re.compile(r"^\s*([A-Z]\d{2})\s*[:.)\-]?\s*(.*?)\s*$")
KEYS = ("category", "colour", "size", "brand", "max_price")
LONG_DIGITS = re.compile(r"\d{8,}")
EMAIL_OR_URL = re.compile(r"(@|https?://|www\.)")


def resolve(filters):
    clean = {k: v for k, v in filters.items() if v is not None}
    return [h["product_id"] for h in search("", clean, k=5000)]


def brand_in_text(brand, words):
    tokens = [w.strip(".,;:!?\"'()").lower() for w in words]
    parts = brand.lower().split()
    return all(difflib.get_close_matches(p, tokens, n=1, cutoff=0.8) for p in parts)


def earliest_for(words, target, lex):
    n = len(words)
    pinned = [resolve(parse(words[:t], lex).filters()) == [target] if parse(words[:t], lex).filters() else False for t in range(1, n + 1)]
    for t in range(1, n + 1):
        if all(pinned[t - 1:]):
            return t
    return n


def read_lines(paths):
    for path in paths:
        for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            yield path, number, raw


def convert(paths, cards):
    by_id = {c["id"]: c for c in cards}
    lex = Lexicon()
    records, hard, soft = [], [], []
    seen_cards, seen_texts = set(), {}
    for path, number, raw in read_lines(paths):
        where = f"{Path(path).name}:{number}"
        m = LINE.match(raw)
        if not m:
            hard.append((where, "NO_CARD_ID", raw[:60]))
            continue
        cid, text = m.group(1), m.group(2)
        card = by_id.get(cid)
        if card is None:
            hard.append((where, "UNKNOWN_CARD", cid))
            continue
        words = text.split()
        if not words:
            hard.append((where, "EMPTY_TEXT", cid))
            continue
        if len(words) < 3:
            hard.append((where, "TOO_SHORT", f"{cid}: {text}"))
            continue
        if LONG_DIGITS.search(text) or EMAIL_OR_URL.search(text):
            hard.append((where, "LOOKS_PERSONAL", cid))
            continue
        if cid in seen_cards:
            hard.append((where, "DUPLICATE_CARD", cid))
            continue
        key = " ".join(w.lower() for w in words)
        if key in seen_texts:
            hard.append((where, "DUPLICATE_TEXT", f"{cid} same as {seen_texts[key]}"))
            continue
        hits = resolve(card["filters"])
        if hits != [card["target"]]:
            hard.append((where, "NOT_EXACTLY_ONE_PRODUCT", f"{cid}: card filters resolve to {len(hits)} products {hits[:3]}"))
            continue
        if not brand_in_text(card["filters"]["brand"], words):
            hard.append((where, "BRAND_MISSING", f"{cid}: '{card['filters']['brand']}' not in: {text}"))
            continue
        seen_cards.add(cid)
        seen_texts[key] = cid
        parsed = parse(words, lex).filters()
        gold = {k: card["filters"].get(k) for k in KEYS}
        diff = {k: (parsed.get(k), gold[k]) for k in KEYS if str(parsed.get(k)).lower() != str(gold[k]).lower() and gold[k] is not None}
        if diff:
            soft.append((where, "PARSER_DISAGREES", f"{cid}: {diff}"))
        records.append({"id": f"real-{cid}", "text": text, "words": words, "filters": gold, "target": card["target"],
                        "earliest": earliest_for(words, card["target"], lex), "tags": card["tags"], "source": f"real:{cid[0]}"})
    return records, hard, soft


def report(records, hard, soft):
    lines = [f"kept {len(records)} requests; excluded {len(hard)} (hard flags); {len(soft)} kept but flagged for a look", ""]
    lines.append("tags kept: " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(t for r in records for t in r["tags"] or ["plain"]).items())))
    lines.append("per contributor: " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(r["source"] for r in records).items())))
    if hard:
        lines += ["", "EXCLUDED (fix the line and run again):"] + [f"  {w}  {code}  {detail}" for w, code, detail in hard]
    if soft:
        lines += ["", "KEPT, parser and card disagree (either the friend deviated from the card, or the agent got it wrong; do not drop these):"] \
            + [f"  {w}  {detail}" for w, _, detail in soft]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw", nargs="+")
    ap.add_argument("--cards", default=str(HERE / "cards" / "cards.json"))
    ap.add_argument("--out", default=str(HERE / "real.jsonl"))
    ap.add_argument("--report", default=str(HERE / "real_report.txt"))
    args = ap.parse_args()
    cards = json.loads(Path(args.cards).read_text(encoding="utf-8"))
    records, hard, soft = convert(args.raw, cards)
    Path(args.out).write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    text = report(records, hard, soft)
    Path(args.report).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
