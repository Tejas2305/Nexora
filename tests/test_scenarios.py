import io
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from app import demo
from app import faults
from app import server
from nexora.agent import Agent


def trace(text, mode="none"):
    tools = faults.make_tools(mode)
    agent = Agent(tools)
    agent.start("t")
    steps = [agent.observe(w) or {} for w in text.split()]
    return agent, tools, steps


class Scenarios(unittest.TestCase):
    def test_file_lists_the_four_curated_scenarios(self):
        ids = [s["id"] for s in demo.load_scenarios()]
        self.assertEqual(ids, ["clean_early", "held_correction", "hinglish", "injected_failure"])

    def test_every_scenario_ends_on_the_ground_truth(self):
        for s in demo.load_scenarios():
            with self.subTest(scenario=s["id"]):
                agent, _, _ = trace(s["text"], s["inject"])
                self.assertEqual(agent.finish(), s["target"])

    def test_clean_scenario_commits_before_the_end(self):
        s = demo.load_scenarios()[0]
        _, _, steps = trace(s["text"])
        commit_at = next(i for i, o in enumerate(steps, 1) if o.get("commit"))
        self.assertLess(commit_at, len(steps) - 2)

    def test_held_scenario_shows_the_holding_state_and_never_commits_the_wrong_product(self):
        s = demo.load_scenarios()[1]
        _, _, steps = trace(s["text"])
        self.assertTrue(any(o.get("holding") for o in steps))
        commits = [o["commit"] for o in steps if o.get("commit")]
        self.assertEqual(set(commits), {s["target"]})
        first = next(i for i, o in enumerate(steps) if o.get("commit"))
        self.assertGreater(first, max(i for i, o in enumerate(steps) if o.get("holding")))

    def test_injected_failure_is_counted_and_survived(self):
        s = demo.load_scenarios()[3]
        agent, tools, steps = trace(s["text"], s["inject"])
        self.assertEqual(agent.report()["counters"]["search_errors"], faults.FAULTY_CALLS)
        self.assertEqual(tools.injected, faults.FAULTY_CALLS)
        self.assertEqual({o["commit"] for o in steps if o.get("commit")}, {s["target"]})

    def test_timeout_is_survived_too(self):
        s = demo.load_scenarios()[0]
        agent, _, steps = trace(s["text"], "timeout")
        self.assertEqual(agent.report()["counters"]["search_errors"], faults.FAULTY_CALLS)
        self.assertEqual(agent.finish(), s["target"])

    def test_truncated_results_never_trigger_a_commit(self):
        s = demo.load_scenarios()[0]
        agent, _, steps = trace(s["text"], "truncated")
        self.assertFalse(any(o.get("commit") for o in steps))
        self.assertIn("incomplete_results", agent.word_reason)
        self.assertEqual(agent.finish(), s["target"])

    def test_unknown_fault_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            faults.FaultyTools("bogus")

    def test_demo_prints_a_verdict_for_every_scenario(self):
        for s in demo.load_scenarios():
            buf = io.StringIO()
            result = demo.play(s["text"], s["inject"], s["target"], 0.0, buf)
            self.assertIn("MATCHES ground truth", buf.getvalue())
            self.assertEqual(result["final"], s["target"])


class ServerEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            payload = e.read()
            e.close()
            return e.code, json.loads(payload)

    def test_scenarios_endpoint(self):
        code, rows = self.call("GET", "/scenarios")
        self.assertEqual(code, 200)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r["target_title"] for r in rows))

    def test_run_reports_candidates_hold_state_and_counters(self):
        s = demo.load_scenarios()[1]
        code, r = self.call("POST", "/run", {"text": s["text"]})
        self.assertEqual(code, 200)
        self.assertTrue(any(step["holding"] for step in r["steps"]))
        self.assertTrue(any(step["candidates"] == 1 for step in r["steps"]))
        self.assertEqual(r["final"], s["target"])
        self.assertIn("rezolve", r["report"])

    def test_run_with_an_injected_fault(self):
        s = demo.load_scenarios()[3]
        code, r = self.call("POST", "/run", {"text": s["text"], "inject": "search_error"})
        self.assertEqual(code, 200)
        self.assertEqual(r["injected"], faults.FAULTY_CALLS)
        self.assertEqual(r["report"]["counters"]["search_errors"], faults.FAULTY_CALLS)
        self.assertEqual(r["final"], s["target"])

    def test_bad_inject_value_is_rejected(self):
        self.assertEqual(self.call("POST", "/run", {"text": "black shirt", "inject": "boom"})[0], 400)
        self.assertEqual(self.call("POST", "/session/start", {"inject": "boom"})[0], 400)

    def test_live_session_accepts_a_fault_mode(self):
        code, start = self.call("POST", "/session/start", {"inject": "truncated"})
        self.assertEqual(code, 200)
        code, step = self.call("POST", "/session/word", {"id": start["id"], "version": 1, "word": "black"})
        self.assertEqual(code, 200)
        self.assertIn("candidates", step)


if __name__ == "__main__":
    unittest.main()
