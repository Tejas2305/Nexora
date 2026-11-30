import functools
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import evaluate
from app import server
from nexora.agent import Agent
from nexora.nlu import Lexicon, parse
from search import search

LEX = Lexicon()


def filters(text):
    return parse(text.split(), LEX).filters()


def run_words(text, agent_cls=Agent):
    tools = evaluate.Tools()
    a = agent_cls(tools)
    a.start("t")
    outs = [a.observe(w) for w in text.split()]
    return a, tools, outs


class NegationTests(unittest.TestCase):
    def test_negated_value_is_not_a_positive_filter(self):
        self.assertNotIn("colour", filters("not red Pacevo sneakers size 9"))
        self.assertNotIn("colour", filters("Pacevo sneakers size 9 but not black"))

    def test_negation_recorded_as_exclusion(self):
        st = parse("Pacevo sneakers size 9 but not black".split(), LEX)
        self.assertEqual(st.excluded.get("colour"), {"black"})

    def test_positive_after_negated_category_wins(self):
        f = filters("not running shoes, casual shoes Pacevo black size 9")
        self.assertEqual(f["category"], "sneakers")

    def test_price_not_more_than_is_not_negation(self):
        st = parse("black Pacevo sneakers not more than 4000".split(), LEX)
        self.assertEqual(st.max_price, 4000)
        self.assertFalse(st.excluded)

    def test_never_commits_to_excluded_colour(self):
        text = "Pacevo sneakers size 9 not black for me"
        a, _, outs = run_words(text)
        final = a.finish()
        for o in outs:
            if o.get("commit"):
                hit = [p for p in search("", {"brand": "Pacevo"}, k=2000) if p["product_id"] == o["commit"]][0]
                self.assertNotEqual(hit["colour"], "black")
        if final:
            hit = [p for p in search("", {}, k=2000) if p["product_id"] == final][0]
            self.assertNotEqual(hit["colour"], "black")


class SearchCapTests(unittest.TestCase):
    def test_cap_one_keeps_accuracy_and_hard_constraints(self):
        with open(ROOT / "dev.jsonl", encoding="utf-8") as fh:
            reqs = [json.loads(line) for line in fh]
        results, _ = evaluate.run(functools.partial(Agent, max_searches=1), reqs)
        s = evaluate.summarise(results)
        self.assertEqual(s["accuracy"], 1.0)
        self.assertLessEqual(max(r["searches"] for r in results), 2)

    def test_truncated_cache_does_not_repeat_identical_search(self):
        a, tools, _ = run_words("black Pacevo running shoes size nine under four thousand for my brother",
                                functools.partial(Agent, candidate_limit=3))
        a.finish()
        self.assertLessEqual(tools.searches, 5)


class ServerHardeningTests(unittest.TestCase):
    def test_non_string_word_rejected(self):
        sid = server.session_start()["id"]
        code, body = server.session_word({"id": sid, "version": 1, "word": None})
        self.assertEqual(code, 400)

    def test_oversized_word_rejected(self):
        sid = server.session_start()["id"]
        code, _ = server.session_word({"id": sid, "version": 1, "word": "x" * 5000})
        self.assertEqual(code, 400)

    def test_session_table_is_bounded(self):
        for _ in range(server.MAX_SESSIONS + 20):
            server.session_start()
        self.assertLessEqual(len(server.SESSIONS), server.MAX_SESSIONS)

    def test_duplicate_and_out_of_order_updates_rejected(self):
        sid = server.session_start()["id"]
        self.assertEqual(server.session_word({"id": sid, "version": 1, "word": "black"})[0], 200)
        self.assertEqual(server.session_word({"id": sid, "version": 1, "word": "black"})[0], 409)
        self.assertEqual(server.session_word({"id": sid, "version": 5, "word": "x"})[0], 409)

    def test_repeated_request_ids_do_not_leak_state(self):
        a, _, _ = run_words("black Pacevo sneakers")
        a.start("t")
        self.assertEqual(a.words, [])
        self.assertIsNone(a.committed)


class BareSizeTests(unittest.TestCase):
    def test_bare_shoe_size_after_category(self):
        self.assertEqual(filters("Pacevo black sneakers 9").get("size"), "9")

    def test_price_digits_are_not_sizes(self):
        self.assertNotIn("size", filters("Pacevo black sneakers 4000"))


if __name__ == "__main__":
    unittest.main()


class DataCaseTests(unittest.TestCase):
    def write_csv(self, text):
        import tempfile
        fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        fh.write(text)
        fh.close()
        return fh.name

    HEADER = "product_id,title,brand,category,colour,size,price,description\n"

    def test_empty_catalogue(self):
        lex = Lexicon(self.write_csv(self.HEADER))
        self.assertEqual(parse("black shirt".split(), lex).filters(), {})

    def test_missing_fields_and_duplicate_ids(self):
        path = self.write_csv(self.HEADER + "P1,x,,shirts,,M,100,d\nP1,dup,Brand,shirts,red,M,200,d\nP2,y,Brand,,red,,,d\n")
        lex = Lexicon(path)
        self.assertEqual(parse("red Brand shirt".split(), lex).filters(),
                         {"category": "shirts", "colour": "red", "brand": "Brand"})

    def test_ragged_row_does_not_crash(self):
        lex = Lexicon(self.write_csv(self.HEADER + "P1,x,B,shirts,red\n"))
        self.assertIn("shirts", lex.categories)


class ConcurrencyTests(unittest.TestCase):
    def test_parallel_sessions_are_isolated(self):
        import threading
        results = {}

        def worker(name, words):
            sid = server.session_start()["id"]
            for i, w in enumerate(words, 1):
                assert server.session_word({"id": sid, "version": i, "word": w})[0] == 200
            results[name] = server.session_finish({"id": sid})[1]["final"]

        a = "black Pacevo running shoes size nine under four thousand".split()
        b = "olive Urbanyx jacket size L within 3000 rupees".split()
        threads = [threading.Thread(target=worker, args=(n, w)) for n, w in (("a", a), ("b", b)) * 5]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results["a"], "P0063")
        self.assertNotEqual(results["a"], results["b"])


class DevParserAccuracyTests(unittest.TestCase):
    def test_final_filters_match_gold_on_dev(self):
        bad = 0
        with open(ROOT / "dev.jsonl", encoding="utf-8") as fh:
            for line in fh:
                x = json.loads(line)
                got = parse(x["words"], LEX).filters()
                gold = {k: v for k, v in x["filters"].items() if v is not None}
                norm = lambda d: {k: (v if k == "max_price" else str(v).lower()) for k, v in d.items()}
                if norm(got) != norm({k: (int(v) if k == "max_price" else v) for k, v in gold.items()}):
                    bad += 1
        self.assertEqual(bad, 0)


class HttpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import threading
        from http.server import ThreadingHTTPServer
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def call(self, method, path, body=None, raw=None):
        import urllib.error
        import urllib.request
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_index_and_example(self):
        code, body = self.call("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn(b"Nexora", body)
        code, body = self.call("GET", "/classic")
        self.assertEqual(code, 200)
        self.assertIn(b"<title>nexora", body)
        self.assertEqual(self.call("GET", "/api/meta")[0], 200)
        code, body = self.call("GET", "/meta")
        self.assertEqual(code, 200)
        self.assertIn("dev", [d["key"] for d in json.loads(body)["datasets"]])
        code, body = self.call("GET", "/example")
        self.assertEqual(code, 200)
        self.assertIn("target", json.loads(body))

    def test_unknown_routes_404(self):
        self.assertEqual(self.call("GET", "/etc/passwd")[0], 404)
        self.assertEqual(self.call("GET", "/../agent.py")[0], 404)
        self.assertEqual(self.call("POST", "/nope", {})[0], 404)

    def test_invalid_json_is_400(self):
        self.assertEqual(self.call("POST", "/run", raw=b"{broken")[0], 400)
        self.assertEqual(self.call("POST", "/run", raw=b"[1]")[0], 400)

    def test_oversized_body_is_413(self):
        self.assertEqual(self.call("POST", "/run", raw=b"{" + b" " * 70000 + b"}")[0], 413)

    def test_run_validation(self):
        self.assertEqual(self.call("POST", "/run", {"text": ""})[0], 400)
        self.assertEqual(self.call("POST", "/run", {"text": 5})[0], 400)

    def test_run_and_session_flow(self):
        code, body = self.call("POST", "/run", {"text": "black Pacevo running shoes size nine under four thousand for my brother"})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["final"], "P0063")
        sid = json.loads(self.call("POST", "/session/start", {})[1])["id"]
        self.assertEqual(self.call("POST", "/session/word", {"id": sid, "version": 1, "word": "black"})[0], 200)
        self.assertEqual(self.call("POST", "/session/word", {"id": sid, "version": 1, "word": "black"})[0], 409)
        code, body = self.call("POST", "/session/finish", {"id": sid})
        self.assertEqual(code, 200)
