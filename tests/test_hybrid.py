"""The two things borrowed from the PredictX analysis: the cheapest-of-its-kind deduction and the learned situation table."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evaluate  # noqa: E402
from nexora import candidates as cand  # noqa: E402
from nexora.agent import Agent, SITUATIONS  # noqa: E402
from nexora.gate import RuleGate, TableGate, situation_key  # noqa: E402


def p(price, **kw):
    base = {"product_id": f"P{price}", "category": "caps", "colour": "red", "brand": "Wavlo", "size": "", "price": price}
    base.update(kw)
    return base


class CheapestOfKind(unittest.TestCase):
    def test_alike_products_leave_only_the_cheapest(self):
        self.assertEqual(cand.cheapest_of_kind([p(900), p(400), p(700)])["price"], 400)

    def test_any_difference_in_category_colour_size_or_brand_blocks_it(self):
        for other in (p(500, colour="blue"), p(500, brand="Urbanyx"), p(500, size="M"), p(500, category="wallets")):
            self.assertIsNone(cand.cheapest_of_kind([p(400), other]))

    def test_a_price_tie_blocks_it(self):
        self.assertIsNone(cand.cheapest_of_kind([p(400), p(400, product_id="PX"), p(900)]))

    def test_the_agent_commits_before_the_budget_is_spoken(self):
        a = Agent(evaluate.Tools(), deduce_cheapest=True, situation_table=False)
        b = Agent(evaluate.Tools(), deduce_cheapest=False, situation_table=False)
        first = {}
        for name, ag in (("on", a), ("off", b)):
            ag.start("t")
            for i, w in enumerate("I'm looking for blue Horavo wrist watch max twenty three hundred need it this week".split(), 1):
                if (ag.observe(w) or {}).get("commit"):
                    first[name] = i
                    break
        self.assertLess(first["on"], first["off"])

    def test_a_lower_price_bound_switches_the_deduction_off(self):
        a = Agent(evaluate.Tools(), situation_table=False)
        a.start("t")
        out = {}
        for w in "grey Packwise rucksack above 500 less than 1000 please".split():
            out = a.observe(w) or out
            self.assertFalse(out.get("deduced") and a.parser.last_state.min_price)


class SituationTable(unittest.TestCase):
    def test_the_table_is_built_and_never_uses_dev_unless_told(self):
        import json
        data = json.loads(SITUATIONS.read_text(encoding="utf-8"))
        self.assertNotIn("dev", data["meta"]["train"])
        self.assertTrue(any(v["safe"] for v in data["table"].values()))

    def test_the_table_can_only_commit_earlier_and_never_on_a_generic_noun(self):
        f = {"deduced": 0, "budget": 1, "corrected": 1, "hold_left": 0, "kind_cue": 0, "kind_event": 1, "last_max_price": 0, "late": 0,
             "comma": 0, "period": 0, "clean_words": 0, "rule_ok": 0.0, "ambiguous": 0.0}
        gate = TableGate({situation_key(f): True})
        self.assertEqual(gate.probability(f), 1.0)
        self.assertEqual(gate.probability(dict(f, ambiguous=1.0)), 0.0)
        self.assertEqual(gate.probability(dict(f, rule_ok=1.0)), RuleGate().probability(dict(f, rule_ok=1.0)))
        self.assertEqual(TableGate({}).probability(f), 0.0)


if __name__ == "__main__":
    unittest.main()
