"""General category understanding: synonyms, generic family words, and the guards that keep ordinary words safe."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evaluate import Tools  # noqa: E402
from nexora.agent import Agent  # noqa: E402
from nexora.nlu import Lexicon, parse  # noqa: E402

LEX = Lexicon()


def state(text):
    return parse(text.split(), LEX)


class Synonyms(unittest.TestCase):
    def test_every_category_has_several_names(self):
        cases = {"windcheater": "jackets", "windbreaker": "jackets", "coat": "jackets", "frock": "dresses", "earbuds": "headphones",
                 "billfold": "wallets", "timepiece": "watches", "smartwatch": "watches", "hat": "caps", "rucksack": "backpacks",
                 "sweatpants": "track pants", "chappals": "sandals", "kicks": "sneakers", "denims": "jeans", "pullover": "hoodies"}
        for word, cat in cases.items():
            self.assertEqual(state(f"black {word}").category, cat, word)

    def test_two_word_names(self):
        self.assertEqual(state("blue marathon shoes").category, "running shoes")
        self.assertEqual(state("red canvas shoes").category, "sneakers")
        self.assertEqual(state("black card holder").category, "wallets")
        self.assertEqual(state("a smart watch").category, "watches")


class Families(unittest.TestCase):
    def test_generic_words_narrow_to_a_family(self):
        for text, expect in [("blue shoes", {"sneakers", "running shoes", "sandals"}), ("black pants", {"jeans", "track pants"}),
                             ("grey outerwear", {"jackets", "hoodies"}), ("navy accessories", {"caps", "wallets", "watches", "backpacks", "headphones"}),
                             ("black electronics", {"headphones", "watches"}), ("white ethnic wear", {"kurtas", "dresses"}),
                             ("something warm in black", {"jackets", "hoodies"}), ("blue clothes", {"t-shirts", "shirts", "hoodies", "jeans", "track pants", "kurtas", "dresses", "jackets"})]:
            st = state(text)
            self.assertTrue(st.soft_options, text)
            self.assertEqual(set(st.category_options), expect, text)
            self.assertIsNone(st.category, text)

    def test_an_explicit_category_wins(self):
        st = state("blue running shoes")
        self.assertEqual(st.category, "running shoes")
        self.assertFalse(st.category_options)

    def test_a_family_never_causes_an_early_commit(self):
        agent = Agent(Tools())
        agent.start("t")
        for w in "Pacevo shoes size 8 in blue".split():
            out = agent.observe(w)
            self.assertNotIn("commit", out)

    def test_the_final_answer_stays_inside_the_family(self):
        agent = Agent(Tools())
        agent.start("t")
        for w in "so I want blue colour shoes".split():
            agent.observe(w)
        final = next(p for p in Tools().search("", {}, k=2000) if p["product_id"] == agent.finish())
        self.assertIn(final["category"], {"sneakers", "running shoes", "sandals"})
        self.assertEqual(final["colour"], "blue")


class OrdinaryWordsStaySafe(unittest.TestCase):
    def test_everyday_words_are_not_read_as_products_or_colours(self):
        for text in ["grab me a hoodie", "my fingers slipped hoodie", "lower than 2000 shirt", "tank top black", "ten shirts", "track the order shirt"]:
            st = state(text)
            self.assertNotIn("colour", st.filters() if "black" not in text else {}, text)
        self.assertEqual(state("grab me a hoodie").filters(), {"category": "hoodies"})
        self.assertEqual(state("lower than 2000 shirt").filters(), {"category": "shirts", "max_price": 2000})
        self.assertEqual(state("my fingers slipped hoodie").filters(), {"category": "hoodies"})


class Typos(unittest.TestCase):
    def test_short_colours_and_two_word_brands(self):
        self.assertEqual(state("rad hoodie").colour, "red")
        self.assertEqual(state("tann wallet").colour, "tan")
        self.assertEqual(state("Kesra Loom kurta").brand, "Kesar Loom")


if __name__ == "__main__":
    unittest.main()
