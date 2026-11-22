import json
import unittest
from pathlib import Path

import agent as agent_mod
import evaluate
import gate
import gate_train as G

ROOT = Path(__file__).resolve().parent.parent


def dev_requests(limit):
    rows = []
    for line in open(ROOT / "dev.jsonl", encoding="utf-8"):
        if line.strip():
            rows.append(json.loads(line))
    return rows[:limit]


class BreakEven(unittest.TestCase):
    def test_matches_the_formula(self):
        got = gate.break_even(0.6, 1.0, 14.0, 1.5)
        gain = 0.6 / 14.0
        want = (1.0 + gain * 1.5) / (1.0 + gain * 2.5)
        self.assertAlmostEqual(got, want, places=12)
        self.assertGreater(got, 0.95)
        self.assertLess(got, 1.0)

    def test_heavier_penalty_raises_the_bar(self):
        low = gate.break_even(0.6, 0.5, 14.0, 1.5)
        high = gate.break_even(0.6, 2.0, 14.0, 1.5)
        self.assertLess(low, high)

    def test_bigger_earliness_reward_lowers_the_bar(self):
        small = gate.break_even(0.3, 1.0, 14.0, 1.5)
        large = gate.break_even(1.2, 1.0, 14.0, 1.5)
        self.assertGreater(small, large)

    def test_shipped_calibration_uses_the_scoring_constants(self):
        data = json.loads((ROOT / "calibration.json").read_text(encoding="utf-8"))
        self.assertEqual(data["w_early"], evaluate.W_EARLY)
        self.assertEqual(data["p_wrong"], evaluate.P_WRONG)
        want = gate.break_even(evaluate.W_EARLY, evaluate.P_WRONG, data["mean_words"], data["mean_early_words"])
        self.assertAlmostEqual(data["p_star"], want, places=6)


class ReplayMatchesTheAgent(unittest.TestCase):
    def test_rule_gate_replay_equals_a_real_run(self):
        reqs = dev_requests(40)
        tools = evaluate.Tools()
        live = agent_mod.Agent(tools)
        saved = (agent_mod.Agent.POLICY, agent_mod.Agent.RECORDER)
        try:
            agent_mod.Agent.POLICY = G.Never()
            agent_mod.Agent.RECORDER = []
            recorder = agent_mod.Agent(evaluate.Tools())
            for req in reqs:
                live.start(req["id"])
                actual = []
                for t, word in enumerate(req["words"], 1):
                    out = live.observe(word) or {}
                    if out.get("commit"):
                        actual.append((t, out["commit"]))
                recorder.start(req["id"])
                agent_mod.Agent.RECORDER.clear()
                for word in req["words"]:
                    recorder.observe(word)
                request = {"id": req["id"], "kind": "plain", "truth": "multi", "n": len(req["words"]),
                           "moments": [(t, pid, True, dict(f)) for t, pid, f in agent_mod.Agent.RECORDER]}
                replayed = G.replay_probs(request, G.probs_for([request], gate.RuleGate())[0], 0.5)["commit_list"]
                self.assertEqual(actual, replayed, msg=req["id"])
        finally:
            agent_mod.Agent.POLICY, agent_mod.Agent.RECORDER = saved


class Models(unittest.TestCase):
    NAMES = ["signal", "noise"]

    def data(self):
        rows = []
        for signal in (0.0, 1.0):
            for noise in (0.0, 1.0):
                total = 200
                positives = 190 if signal else 20
                rows.append(((signal, noise), total, positives))
        return rows

    def test_logistic_learns_the_predictive_feature(self):
        spec = G.fit_logistic(self.data(), self.NAMES)
        weights = dict(zip(spec["names"], spec["weights"]))
        self.assertGreater(weights["signal"], 1.0)
        self.assertLess(abs(weights["noise"]), 0.05)
        model = gate.LogisticGate.from_dict(spec, 0.5)
        self.assertGreater(model.probability({"signal": 1.0, "noise": 0.0}), 0.9)
        self.assertLess(model.probability({"signal": 0.0, "noise": 0.0}), 0.2)

    def test_stumps_learn_the_predictive_feature(self):
        spec = G.fit_stumps(self.data(), self.NAMES, rounds=10)
        model = gate.StumpGate.from_dict(spec, 0.5)
        self.assertGreater(model.probability({"signal": 1.0, "noise": 0.0}), 0.8)
        self.assertLess(model.probability({"signal": 0.0, "noise": 1.0}), 0.3)
        self.assertEqual({s[0] for s in spec["stumps"]}, {"signal"})

    def test_require_rule_forces_zero_when_the_rule_fails(self):
        spec = G.fit_logistic(self.data(), self.NAMES)
        model = gate.LogisticGate.from_dict(spec, 0.5, require_rule=True)
        self.assertEqual(model.probability({"signal": 1.0, "noise": 0.0, "rule_ok": 0.0}), 0.0)

    def test_gate_round_trips_through_the_calibration_file(self):
        for which in ("logistic", "stumps"):
            model = gate.load_gate(ROOT / "calibration.json", which, 0.96)
            f = {n: 0.0 for n in json.loads((ROOT / "calibration.json").read_text(encoding="utf-8"))["features"]}
            f["rule_ok"] = 1.0
            self.assertTrue(0.0 <= model.probability(f) <= 1.0)


class AgentWithLearnedGate(unittest.TestCase):
    def run_dev(self, policy, limit=60):
        tools = evaluate.Tools()
        agent = agent_mod.Agent(tools, policy=policy)
        commits = 0
        for req in dev_requests(limit):
            agent.start(req["id"])
            for word in req["words"]:
                out = agent.observe(word) or {}
                commits += 1 if out.get("commit") else 0
            agent.finish()
        return commits

    def test_unreachable_threshold_blocks_every_commit(self):
        model = gate.load_gate(ROOT / "calibration.json", "logistic", 1.01)
        self.assertEqual(self.run_dev(model), 0)

    def test_learned_gate_commits_through_the_agent(self):
        p_star = json.loads((ROOT / "calibration.json").read_text(encoding="utf-8"))["p_star"]
        model = gate.load_gate(ROOT / "calibration.json", "logistic", p_star)
        self.assertGreater(self.run_dev(model), 0)


if __name__ == "__main__":
    unittest.main()
