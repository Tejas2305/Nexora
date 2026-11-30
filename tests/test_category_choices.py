import unittest

from nexora.nlu import Lexicon, parse


def state(text):
    return parse(text.split(), Lexicon())


class CategoryChoiceTests(unittest.TestCase):
    def test_or_and_and_offer_both_categories(self):
        for text in ("i want track pant or jeans", "i want track pant and jeans", "jeans aur track pant"):
            st = state(text)
            self.assertEqual(len(st.category_options), 2, text)
            self.assertNotIn("category", st.filters(), text)

    def test_instead_of_and_rather_than_exclude_the_second(self):
        for text in ("i want track pant instead of jeans", "track pant rather than jeans"):
            st = state(text)
            self.assertEqual(st.category, "track pants", text)
            self.assertEqual(st.excluded, {"category": {"jeans"}}, text)
            self.assertEqual(st.category_options, [], text)

    def test_correction_replaces_instead_of_joining(self):
        st = state("track pant sorry jeanns will be better")
        self.assertEqual(st.category, "jeans")
        self.assertEqual(st.category_options, [])

    def test_correction_then_rather_than_keeps_the_correction(self):
        st = state("track pant sorry jeanns will be better rather than track pants")
        self.assertEqual(st.category, "jeans")
        self.assertEqual(st.excluded, {"category": {"track pants"}})

    def test_instead_of_colour(self):
        st = state("blue jeans instead of black")
        self.assertEqual(st.colour, "blue")
        self.assertEqual(st.excluded, {"colour": {"black"}})

    def test_trailing_or_waits_for_the_second_choice(self):
        self.assertTrue(state("track pant or").pending)


class PriceCapTests(unittest.TestCase):
    CAPS_AS_PRICE = (
        "olive jacket XXL urbanyx 1600 cap",
        "olive jacket 2k cap",
        "olive jacket 1,600 cap",
        "olive jacket price cap 1600",
        "olive jacket cap at 1600",
        "olive jacket, cap of 1600",
        "olive jacket with a cap of ₹1,600",
        "olive jacket cap 1600",
        "cap at 1600 olive jacket",
        "capped at 1600 olive jacket",
        "olive jacket cap of twenty five hundred",
        "olive jacket max cap 1600",
        "olive jacket cap on budget 1600",
    )

    def test_a_price_cap_is_not_a_hat(self):
        for text in self.CAPS_AS_PRICE:
            st = state(text)
            self.assertEqual(st.category, "jackets", text)
            self.assertNotIn("caps", st.category_options, text)

    def test_a_price_cap_still_sets_the_budget(self):
        self.assertEqual(state("olive jacket cap at 1600").max_price, 1600)
        self.assertEqual(state("olive jacket XXL urbanyx 1600 cap").max_price, 1600)

    def test_a_budget_word_alone_is_enough(self):
        st = state("price cap 1600")
        self.assertIsNone(st.category)
        self.assertEqual(st.max_price, 1600)

    def test_real_caps_are_still_caps(self):
        for text in ("white Pacevo cap", "black cap under 400", "get me 2 caps", "navy cap",
                     "black cap at 400", "red Pacevo cap 400 rupees", "get me a cap"):
            self.assertEqual(state(text).category, "caps", text)


if __name__ == "__main__":
    unittest.main()
