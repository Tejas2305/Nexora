import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import evaluate
import llm
from agent import Agent
from nlu import Lexicon, parse

LEX = Lexicon()


def filters(text):
    return parse(text.split(), LEX).filters()


class ParserTests(unittest.TestCase):
    def test_basic(self):
        f = filters("black Pacevo running shoes size nine under four thousand")
        self.assertEqual(f, {"category": "running shoes", "colour": "black", "brand": "Pacevo", "size": "9",
                             "max_price": 4000})

    def test_correction_last_mention_wins(self):
        self.assertEqual(filters("show me black no wait white Pacevo sneakers")["colour"], "white")
        self.assertEqual(filters("Pacevo navy tshirt medium. no, change that to large")["size"], "L")

    def test_hindi(self):
        f = filters("mujhe kaala Urbanyx jacket budget saadhe teen hazaar M size milega")
        self.assertEqual((f["colour"], f["max_price"], f["size"]), ("black", 3500, "M"))

    def test_number_words(self):
        self.assertEqual(filters("shirt under forty five hundred")["max_price"], 4500)
        self.assertEqual(filters("shirt under one thousand five hundred")["max_price"], 1500)
        self.assertEqual(filters("shirt under 0.8k")["max_price"], 800)

    def test_ranges(self):
        f = filters("shirt between two thousand and three thousand")
        self.assertEqual((f["min_price"], f["max_price"]), (2000, 3000))

    def test_typos(self):
        f = filters("blck Pacvo sneekers size 9")
        self.assertEqual((f["colour"], f["brand"], f["category"]), ("black", "Pacevo", "sneakers"))

    def test_pending_number(self):
        self.assertTrue(parse("shirt under twenty".split(), LEX).pending)
        self.assertFalse(parse("shirt under twenty five hundred".split(), LEX).pending)


class AgentTests(unittest.TestCase):
    def run_request(self, req):
        results, _ = evaluate.run(Agent, [req])
        return results[0]

    def test_dev_has_no_wrong_commits(self):
        with open(ROOT / "dev.jsonl", encoding="utf-8") as fh:
            reqs = [json.loads(line) for line in fh]
        results, _ = evaluate.run(Agent, reqs)
        summary = evaluate.summarise(results)
        self.assertEqual(summary["wrong_commits"], 0)
        self.assertEqual(summary["accuracy"], 1.0)
        self.assertLessEqual(summary["searches"], 1.2)

    def test_never_commits_before_correction(self):
        text = "Pacevo navy tshirt medium, below eight hundred. no, change that to large"
        req = {"id": "t", "text": text, "words": text.split(), "target": "P0278", "tags": ["correction"]}
        r = self.run_request(req)
        self.assertEqual(r["wrong_commits"], 0)
        self.assertTrue(r["correct"])


class ModeTests(unittest.TestCase):
    TEXT = "show me black Pacevo running shoes size nine under four thousand for my brother"

    def trace(self, agent_cls=Agent):
        tools = evaluate.Tools()
        a = agent_cls(tools)
        a.start("t")
        outs = [a.observe(w) for w in self.TEXT.split()]
        return a, tools, outs

    def test_predicted_is_separate_from_explicit(self):
        _, _, outs = self.trace()
        step = outs[3]
        self.assertNotIn("size", step["filters"])
        self.assertIn("size", step["predicted"])
        self.assertTrue(all("value" in h and "p" in h for h in step["predicted"]["size"]))

    def test_commit_reports_policy_probability(self):
        _, _, outs = self.trace()
        committed = [o for o in outs if o.get("commit")]
        self.assertEqual(len(committed), 1)
        self.assertEqual(committed[0]["confidence"], 1.0)

    def test_policy_threshold_can_block_commit(self):
        class Timid:
            threshold = 0.96

            def probability(self, f):
                return 0.5

            def reason(self, f):
                return "below_threshold"

        class Blocked(Agent):
            POLICY = Timid()
        _, _, outs = self.trace(Blocked)
        self.assertFalse(any(o.get("commit") for o in outs))

    def test_progressive_mode_searches_more(self):
        class Progressive(Agent):
            SEARCH_MODE = "progressive"
        _, lean, _ = self.trace()
        _, prog, _ = self.trace(Progressive)
        self.assertGreater(prog.searches, lean.searches)

    def test_llm_veto_blocks_commit_on_conflict(self):
        class Vetoing(Agent):
            LLM_MODE = "veto"
        real_enabled, real_extract = llm.enabled, llm.extract
        llm.enabled = lambda: True
        llm.extract = lambda text, lex, post=None: {"colour": "white"}
        try:
            a, _, outs = self.trace(Vetoing)
        finally:
            llm.enabled, llm.extract = real_enabled, real_extract
        self.assertFalse(any(o.get("commit") for o in outs))
        self.assertGreater(a.metrics["llm_vetoes"], 0)

    def test_llm_veto_allows_agreement(self):
        class Vetoing(Agent):
            LLM_MODE = "veto"
        real_enabled, real_extract = llm.enabled, llm.extract
        llm.enabled = lambda: True
        llm.extract = lambda text, lex, post=None: {"colour": "black", "brand": "Pacevo"}
        try:
            _, _, outs = self.trace(Vetoing)
        finally:
            llm.enabled, llm.extract = real_enabled, real_extract
        self.assertTrue(any(o.get("commit") for o in outs))

    def test_stale_session_update_is_rejected(self):
        import server
        sid = server.session_start()["id"]
        self.assertEqual(server.session_word({"id": sid, "version": 1, "word": "black"})[0], 200)
        code, body = server.session_word({"id": sid, "version": 1, "word": "late"})
        self.assertEqual((code, body["error"]), (409, "stale"))


class LlmTests(unittest.TestCase):
    def test_extract_validates_against_catalogue(self):
        def fake(payload):
            body = json.dumps({"category": "sneakers", "colour": "mauve", "brand": "pacevo", "size": "9",
                               "max_price": 3500})
            return {"content": [{"type": "text", "text": "ok " + body}]}

        out = llm.extract("pacevo sneakers size 9 under 3500", LEX, post=fake)
        self.assertEqual(out, {"category": "sneakers", "brand": "Pacevo", "size": "9", "max_price": 3500})

    def test_disabled_without_key(self):
        old = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            self.assertFalse(llm.enabled())
        finally:
            if old:
                os.environ["ANTHROPIC_API_KEY"] = old


if __name__ == "__main__":
    unittest.main()
