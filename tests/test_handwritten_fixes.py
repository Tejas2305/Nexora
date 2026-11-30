import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "holdout"))

import handwritten_split as H
from nexora.nlu import Lexicon, parse

LEX = Lexicon()


def filters(text):
    return parse(text.split(), LEX).filters()


class Split(unittest.TestCase):
    def test_split_sizes_and_disjointness(self):
        everything, fit, test = H.load()
        self.assertEqual((len(everything), len(fit), len(test)), (500, 259, 241))
        self.assertEqual({r["id"] for r in fit} & {r["id"] for r in test}, set())

    def test_side_is_a_pure_function_of_the_id(self):
        self.assertEqual(H.side("hw-0027"), H.side("hw-0027"))
        self.assertIn(H.side("hw-0027"), (0, 1))

    def test_fit_half_contains_the_three_examples_the_fixes_came_from(self):
        _, fit, _ = H.load()
        ids = {r["id"] for r in fit}
        self.assertTrue({"hw-0027", "hw-0031", "hw-0033"} <= ids)

    def test_a_changed_file_is_refused(self):
        original = H.EXPECTED_HASH_PREFIX
        H.EXPECTED_HASH_PREFIX = "00000000"
        try:
            with self.assertRaises(ValueError):
                H.load()
        finally:
            H.EXPECTED_HASH_PREFIX = original


class BareSpelledSize(unittest.TestCase):
    def test_spelled_out_size_after_a_sized_category(self):
        self.assertEqual(filters("Strydo olive sandals, nine, 750 tops")["size"], "9")

    def test_digit_form_still_works(self):
        self.assertEqual(filters("Strydo olive sandals, 9, 750 tops")["size"], "9")

    def test_spelled_out_number_is_not_a_size_without_a_sized_category(self):
        self.assertNotIn("size", filters("Pacevo cap nine hundred"))

    def test_price_words_are_not_read_as_a_size(self):
        f = filters("navy Pacevo sandals under nine hundred")
        self.assertNotIn("size", f)
        self.assertEqual(f["max_price"], 900)


class BudgetCap(unittest.TestCase):
    def test_price_cap_is_not_a_category(self):
        f = filters("grey t-shirt L Pacevo, price cap 1300 is what I have")
        self.assertEqual(f["category"], "t-shirts")
        self.assertEqual(f["max_price"], 1300)

    def test_budget_cap_is_not_a_category(self):
        self.assertEqual(filters("black hoodie XL budget cap 2000")["category"], "hoodies")

    def test_cap_the_product_is_still_a_category(self):
        self.assertEqual(filters("navy Urbanyx cap up to 500")["category"], "caps")


class TrailingSizeCorrection(unittest.TestCase):
    def test_bare_size_right_after_a_size_replaces_it(self):
        f = filters("Strydo olive sandals size 9... 8 sorry, under 750")
        self.assertEqual(f["size"], "8")
        self.assertEqual(f["max_price"], 750)

    def test_a_price_after_a_size_is_not_read_as_a_size(self):
        f = filters("Strydo olive sandals size 9 under 750")
        self.assertEqual(f["size"], "9")


if __name__ == "__main__":
    unittest.main()
