import json
import unittest
from pathlib import Path

from nexora import wordlists
from nexora.config import AgentConfig
from nexora.nlu import parse
from nexora.word_parser import Parser

ROOT = Path(__file__).resolve().parent.parent


def kind_of(word, strict=True):
    parser = Parser(AgentConfig(strict_clean=strict))
    parser.words = ["black", word]
    state = parse(["black"], parser.lex)
    return parser.classify(word, state, state)


class FileShape(unittest.TestCase):
    def test_file_has_exactly_the_expected_lists(self):
        raw = json.loads((ROOT / "nexora" / "wordlists.json").read_text(encoding="utf-8"))
        self.assertEqual(set(raw), set(wordlists.LISTS))

    def test_every_entry_is_a_clean_lowercase_token(self):
        for name, entries in wordlists.WORDS.items():
            for entry in entries:
                with self.subTest(list=name, entry=entry):
                    self.assertEqual(entry, entry.strip().lower())
                    self.assertTrue(entry)
                    self.assertNotIn(" ", entry)
                    self.assertNotIn("_", entry)

    def test_lists_are_sorted_and_unique_in_the_file(self):
        raw = json.loads((ROOT / "nexora" / "wordlists.json").read_text(encoding="utf-8"))
        for name, entries in raw.items():
            with self.subTest(list=name):
                self.assertEqual(entries, sorted(set(entries)))

    def test_junk_token_is_gone(self):
        self.assertNotIn("nahi_hai", wordlists.BENIGN_TAIL)

    def test_missing_list_is_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.json"
            path.write_text(json.dumps({"connectors": ["and"]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                wordlists.load(path)


class EntryBehaviour(unittest.TestCase):
    def test_every_cue_word_is_classified_as_a_cue(self):
        for word in wordlists.CUE_WORDS:
            with self.subTest(word=word):
                self.assertEqual(kind_of(word), "cue")

    def test_every_connector_is_neutral(self):
        for word in wordlists.CONNECTORS - wordlists.CUE_WORDS:
            with self.subTest(word=word):
                self.assertEqual(kind_of(word), "connector")

    def test_every_clause_starter_and_unit_is_neutral(self):
        for word in (wordlists.CLAUSE_STARTERS | wordlists.UNITS) - wordlists.CUE_WORDS - wordlists.CONNECTORS:
            with self.subTest(word=word):
                self.assertEqual(kind_of(word), "starter")

    def test_every_benign_tail_word_keeps_the_commit_path_open(self):
        taken = wordlists.CUE_WORDS | wordlists.CONNECTORS | wordlists.CLAUSE_STARTERS | wordlists.UNITS
        for word in wordlists.BENIGN_TAIL - taken:
            with self.subTest(word=word):
                self.assertEqual(kind_of(word), "clean")

    def test_unlisted_words_block_in_strict_mode_only(self):
        self.assertEqual(kind_of("zebra"), "unknown")
        self.assertEqual(kind_of("zebra", strict=False), "clean")

    def test_every_ambiguous_noun_is_flagged_when_no_category_is_known(self):
        parser = Parser(AgentConfig())
        for noun in wordlists.AMBIGUOUS_NOUNS:
            with self.subTest(noun=noun):
                parser.words = [noun]
                self.assertTrue(parser.ambiguous(parse([noun], parser.lex)))


class MultiWordValues(unittest.TestCase):
    def test_second_word_of_a_colour_is_neutral_not_blocking(self):
        for first, second in (("navy", "blue"), ("olive", "green")):
            with self.subTest(colour=first):
                parser = Parser(AgentConfig())
                parser.step(first)
                self.assertEqual(parser.step(second).kind, "starter")


if __name__ == "__main__":
    unittest.main()
