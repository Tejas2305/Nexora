import unittest

import evaluate
from nexora.agent import MAX_FINISH_SEARCHES, Agent

TEXT = "black Pacevo running shoes size nine under four thousand for my brother".split()


class Empty(evaluate.Tools):
    def search(self, query="", filters=None, k=10):
        self.searches += 1
        return []


class Everything(evaluate.Tools):
    def search(self, query="", filters=None, k=10):
        self.searches += 1
        return evaluate.search("", {}, k)


def finish_cost(tools):
    agent = Agent(tools)
    agent.start("t")
    for word in TEXT:
        agent.observe(word)
    before = tools.searches
    agent.finish()
    return tools.searches - before


class FinishIsBounded(unittest.TestCase):
    def test_bound_is_seven(self):
        self.assertEqual(MAX_FINISH_SEARCHES, 7)

    def test_empty_backend_stays_within_the_bound(self):
        self.assertLessEqual(finish_cost(Empty()), MAX_FINISH_SEARCHES)

    def test_unfiltered_backend_stays_within_the_bound(self):
        self.assertLessEqual(finish_cost(Everything()), MAX_FINISH_SEARCHES)

    def test_normal_request_needs_no_extra_search(self):
        self.assertEqual(finish_cost(evaluate.Tools()), 0)

    def test_observe_phase_respects_the_search_budget(self):
        tools = Empty()
        agent = Agent(tools)
        agent.start("t")
        for word in TEXT * 3:
            agent.observe(word)
        self.assertLessEqual(tools.searches, agent.cfg.max_searches)


if __name__ == "__main__":
    unittest.main()
