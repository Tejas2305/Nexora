import unittest

from aage.nlu import Lexicon, parse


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


if __name__ == "__main__":
    unittest.main()
