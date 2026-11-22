import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import evaluate
from agent import Agent
from nlu import Lexicon, parse

LEX = Lexicon()


def st(text):
    return parse(text.split(), LEX)


def commits_of(text):
    a = Agent(evaluate.Tools())
    a.start("t")
    out = []
    for i, w in enumerate(text.split(), 1):
        o = a.observe(w) or {}
        if o.get("commit"):
            out.append((i, o["commit"]))
    return out, a


class NotAboveIsMaximum(unittest.TestCase):
    def test_not_above_is_max_price(self):
        s = st("show me headset not above 4000 blue from Audora please")
        self.assertEqual(s.max_price, 4000)
        self.assertIsNone(s.min_price)

    def test_not_over_and_never_above(self):
        self.assertEqual(st("shirt not over 1500").max_price, 1500)
        self.assertEqual(st("shirt never above 1500").max_price, 1500)

    def test_plain_above_is_still_a_minimum(self):
        s = st("shirt above 1500")
        self.assertEqual(s.min_price, 1500)
        self.assertIsNone(s.max_price)


class ButNegation(unittest.TestCase):
    def test_any_colour_but(self):
        s = st("need small any colour but maroon dress by Loomsy")
        self.assertIsNone(s.colour)
        self.assertEqual(s.excluded.get("colour"), {"maroon"})

    def test_anything_but(self):
        s = st("anything but black sneakers Pacevo")
        self.assertEqual(s.excluded.get("colour"), {"black"})

    def test_ordinary_but_is_not_negation(self):
        s = st("black sneakers but in size 9")
        self.assertEqual(s.colour, "black")
        self.assertFalse(s.excluded)


class UnknownCueWording(unittest.TestCase):
    TEXT = "any chance you have jacket olive green below 2000 by Northweft size XL, on second thought, medium"

    def test_no_commit_before_the_correction_word(self):
        commits, _ = commits_of(self.TEXT)
        words = self.TEXT.split()
        self.assertTrue(all(t >= len(words) - 1 or t > words.index("medium") for t, _ in commits) or not commits,
                        f"committed early: {commits}")

    def test_final_uses_corrected_size(self):
        _, a = commits_of(self.TEXT)
        self.assertEqual(parse(self.TEXT.split(), LEX).size, "M")


class GhostBrand(unittest.TestCase):
    def test_unknown_brand_blocks_commit(self):
        commits, _ = commits_of("yo find me below 1000 from Zara black joggers 2XL for a trip")
        self.assertEqual(commits, [])

    def test_known_brand_still_commits(self):
        commits, _ = commits_of("black Pacevo running shoes size nine under four thousand for my brother")
        self.assertTrue(commits)

    def test_by_tomorrow_is_not_a_brand(self):
        commits, _ = commits_of("black Pacevo running shoes size nine under four thousand by tomorrow")
        self.assertTrue(commits)


class CuelessOverride(unittest.TestCase):
    def test_two_colours_without_cue_block_commit(self):
        commits, _ = commits_of("navy Urbanyx cap up to 500 red for a trip")
        self.assertEqual(commits, [])


if __name__ == "__main__":
    unittest.main()


class ColourAbbreviations(unittest.TestCase):
    def test_common_abbreviations(self):
        for abbr, colour in (("blk", "black"), ("wht", "white"), ("gry", "grey"), ("nvy", "navy"), ("grn", "green"), ("mrn", "maroon")):
            self.assertEqual(st(f"{abbr} Pacevo sneakers").colour, colour, abbr)

    def test_abbreviation_does_not_hijack_words(self):
        self.assertIsNone(st("please show sneakers").colour)


class SearchFailureIsContained(unittest.TestCase):
    def test_failing_search_does_not_crash_the_harness(self):
        class Boom(evaluate.Tools):
            def search(self, *a, **k):
                raise RuntimeError("search backend down")
        a = Agent(Boom())
        a.start("t")
        for w in "black Pacevo running shoes size nine under four thousand".split():
            self.assertNotIn("commit", a.observe(w) or {})
        self.assertIsNone(a.finish())
        self.assertGreaterEqual(a.metrics["search_errors"], 1)


class StrictCleanHoldsOnUnknownWords(unittest.TestCase):
    CASES = [
        "looking to buy size M gray hoodie Loomsy brand, uh-huh no, from Urbanyx",
        "pls show backpack 1500 tak gray Packwise, on reflection, Zentrail brand",
        "I would love budget 1000 white kurta Kesar Loom size M, pardon me, extra large",
        "want to order no more than 1000 cap navy Strydo brand. let me fix that, by Loomsy",
    ]

    def test_strict_is_the_default(self):
        self.assertTrue(Agent.STRICT_CLEAN)

    def run_with(self, text, strict):
        class A(Agent):
            STRICT_CLEAN = strict
        a = A(evaluate.Tools())
        a.start("t")
        words = text.split()
        return [(i, o["commit"]) for i, w in enumerate(words, 1) for o in [a.observe(w) or {}] if o.get("commit")], words

    def test_strict_mode_never_commits_inside_an_unknown_cue(self):
        for text in self.CASES:
            commits, words = self.run_with(text, True)
            correction_start = min(i for i, w in enumerate(words, 1) if w.strip(",.:") in ("uh-huh", "on", "pardon", "let"))
            for t, _ in commits:
                self.assertGreater(t, len(words) - 2, f"committed at {t} before the correction finished: {text}")

    def test_strict_mode_still_commits_on_a_known_tail(self):
        commits, _ = self.run_with("black Pacevo running shoes size nine under four thousand for my brother", True)
        self.assertTrue(commits)


class StrictCleanEnvSwitch(unittest.TestCase):
    def test_env_var_turns_strict_mode_off(self):
        import subprocess
        code = "import agent; print(agent.Agent.STRICT_CLEAN)"
        env = dict(__import__("os").environ, AGENT_STRICT_CLEAN="0")
        out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env, capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, "False")
        out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, "True")


class AdversarialCorrections(unittest.TestCase):
    CASES = [
        "pull up budget 1500 denims gray from Urbanyx, haan woh nahi, by Tanaro waist 32",
        "pull up tshirt by Loomsy, scratch that, Pacevo brand, nvm, Northweft under 2000 black extra small",
        "could you locate track pants size L no more than 700, swap it out for 1500 tak gray from Pacevo for the weekend",
    ]

    def test_never_commits_before_the_final_value_arrives(self):
        for text in self.CASES:
            words = text.split()
            commits, _ = commits_of(text)
            final_value_index = max(i for i, w in enumerate(words, 1) if w.strip(",.").lower() in
                                    {"tanaro", "northweft", "pacevo", "32", "1500"})
            for index, _ in commits:
                self.assertGreaterEqual(index, final_value_index, msg=text)
