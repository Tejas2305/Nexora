import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collect"))

import evaluate
import make_cards
import to_jsonl
from search import search

CARDS = make_cards.make(["A", "B", "C"], 30, 20261122)
FIRST = CARDS[0]


def line_for(card, text=None):
    f = card["filters"]
    return f"{card['id']} " + (text or f"I want {f['colour']} {f['brand']} {f['category']} under {f['max_price']}")


def convert(lines, cards=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "raw.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return to_jsonl.convert([path], cards or CARDS)


class Cards(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(CARDS, make_cards.make(["A", "B", "C"], 30, 20261122))

    def test_ninety_cards_with_the_planned_mix(self):
        self.assertEqual(len(CARDS), 90)
        for name in "ABC":
            kinds = Counter(c["kind"] for c in CARDS if c["id"].startswith(name))
            self.assertEqual(dict(kinds), make_cards.MIX)

    def test_every_card_resolves_to_exactly_its_target(self):
        for card in CARDS:
            hits = [h["product_id"] for h in search("", card["filters"], k=5000)]
            self.assertEqual(hits, [card["target"]], card["id"])

    def test_ids_are_unique(self):
        self.assertEqual(len({c["id"] for c in CARDS}), len(CARDS))

    def test_correction_cards_name_a_different_first_value(self):
        for card in CARDS:
            if card["kind"] == "correction":
                self.assertIn("then change your mind", card["extra"])


class Converter(unittest.TestCase):
    def test_a_good_line_becomes_a_dev_format_record(self):
        records, hard, soft = convert([line_for(FIRST)])
        self.assertEqual((len(records), hard), (1, []))
        rec = records[0]
        self.assertEqual(set(rec), {"id", "text", "words", "filters", "target", "earliest", "tags", "source"})
        self.assertEqual(rec["target"], FIRST["target"])
        self.assertEqual(rec["id"], f"real-{FIRST['id']}")
        self.assertEqual(rec["words"], rec["text"].split())
        self.assertEqual(set(rec["filters"]), set(to_jsonl.KEYS))
        self.assertTrue(1 <= rec["earliest"] <= len(rec["words"]))

    def test_output_is_accepted_by_the_official_evaluator(self):
        records, _, _ = convert([line_for(c) for c in CARDS[:10]])
        results, _ = evaluate.run(evaluate.BaselineAgent, records)
        self.assertEqual(len(results), len(records))

    def test_flags(self):
        cases = {
            "NO_CARD_ID": "just some words here",
            "UNKNOWN_CARD": "Z99 black shoes under 2000",
            "EMPTY_TEXT": f"{FIRST['id']}",
            "TOO_SHORT": f"{FIRST['id']} hello there",
            "LOOKS_PERSONAL": line_for(FIRST, f"call me on 9876543210 for {FIRST['filters']['brand']} please"),
            "BRAND_MISSING": line_for(FIRST, "I want a nice thing under budget please"),
        }
        for code, line in cases.items():
            with self.subTest(code=code):
                records, hard, _ = convert([line])
                self.assertEqual(records, [])
                self.assertEqual([h[1] for h in hard], [code])

    def test_duplicates_are_excluded(self):
        good = line_for(FIRST)
        _, hard, _ = convert([good, good])
        self.assertEqual([h[1] for h in hard], ["DUPLICATE_CARD"])
        other = CARDS[1]
        same_text = f"{other['id']} " + good.split(" ", 1)[1]
        _, hard, _ = convert([good, same_text])
        self.assertEqual([h[1] for h in hard], ["DUPLICATE_TEXT"])

    def test_a_card_that_does_not_resolve_uniquely_is_excluded(self):
        broken = json.loads(json.dumps(FIRST))
        broken["filters"].pop("size", None)
        broken["filters"].pop("max_price", None)
        broken["filters"].pop("colour", None)
        records, hard, _ = convert([line_for(FIRST)], [broken])
        self.assertEqual(records, [])
        self.assertEqual([h[1] for h in hard], ["NOT_EXACTLY_ONE_PRODUCT"])

    def test_parser_disagreement_is_kept_not_dropped(self):
        f = FIRST["filters"]
        text = f"{f['brand']} {f['category']} in some shade, a mystery size, cheap"
        records, hard, soft = convert([line_for(FIRST, text)])
        self.assertEqual((len(records), hard), (1, []))
        self.assertEqual([s[1] for s in soft], ["PARSER_DISAGREES"])

    def test_blank_and_comment_lines_are_ignored(self):
        records, hard, _ = convert(["", "# note", line_for(FIRST)])
        self.assertEqual((len(records), hard), (1, []))

    def test_a_small_typo_in_the_brand_is_tolerated(self):
        f = FIRST["filters"]
        typo = f["brand"][:-1] + ("x" if f["brand"][-1] != "x" else "y")
        records, hard, _ = convert([line_for(FIRST, f"{f['colour']} {typo} {f['category']} under {f['max_price']}")])
        self.assertEqual((len(records), hard), (1, []))


if __name__ == "__main__":
    unittest.main()
