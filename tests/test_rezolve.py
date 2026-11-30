import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import evaluate
from nexora import rezolve
from nexora.agent import Agent
from nexora.normalise import norm_size, norm_text, parse_price
from nexora.rezolve import RezolveSchemaError, RezolveSearch, parse_search_response

GOOD_META = {"title": "t", "brand": "Pacevo", "category": "running shoes", "colour": "black", "size": "9", "price": "3899"}


def envelope(results, has_more=False):
    return {"data": {"results": results, "hasMore": has_more, "hitCount": len(results)}}


class Stub:
    def __init__(self):
        self.requests = []
        self.script = []
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                stub.requests.append({"path": self.path, "key": self.headers.get("X-API-KEY"),
                                      "body": json.loads(self.rfile.read(length).decode())})
                code, payload = stub.script.pop(0) if stub.script else (200, envelope([]))
                raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class StubCase(unittest.TestCase):
    def setUp(self):
        self.stub = Stub()
        self.addCleanup(self.stub.close)
        self.tools = evaluate.Tools()
        self.client = RezolveSearch(self.tools, "secret-key", "kb1", api=self.stub.url, timeout=3)


class SchemaTests(unittest.TestCase):
    def test_valid_response(self):
        hits = parse_search_response(envelope([{"id": "P1", "metadata": GOOD_META}]))
        self.assertEqual(hits[0]["product_id"], "P1")
        self.assertEqual(hits[0]["price"], 3899)
        self.assertFalse(hits.has_more)

    def test_mismatches_fail_loudly(self):
        bad = [
            [],
            {"results": []},
            {"data": []},
            {"data": {"results": {}, "hasMore": False}},
            {"data": {"results": []}},
            {"data": {"results": [], "hasMore": "yes"}},
            envelope([{"metadata": GOOD_META}]),
            envelope([{"id": "", "metadata": GOOD_META}]),
            envelope([{"id": 5, "metadata": GOOD_META}]),
            envelope([{"id": "P1"}]),
            envelope([{"id": "P1", "metadata": {k: v for k, v in GOOD_META.items() if k != "price"}}]),
            envelope(["P1"]),
        ]
        for payload in bad:
            with self.assertRaises(RezolveSchemaError, msg=str(payload)):
                parse_search_response(payload)

    def test_catalogue_quirks(self):
        meta = dict(GOOD_META, price="₹1,299.00", size=None, colour=None)
        hit = parse_search_response(envelope([{"id": "P1", "metadata": meta}]))[0]
        self.assertEqual(hit["price"], 1299)
        self.assertEqual(hit["size"], "")
        self.assertEqual(hit["colour"], "")
        hit = parse_search_response(envelope([{"id": "P1", "metadata": dict(GOOD_META, price=None, size=9.0)}]))[0]
        self.assertIsNone(hit["price"])
        self.assertEqual(hit["size"], "9")


class NormaliseTests(unittest.TestCase):
    def test_parse_price(self):
        cases = {3899: 3899, "3899": 3899, " 3,899 ": 3899, "Rs. 1500": 1500, "₹ 700": 700, "999.6": 1000, 450.0: 450,
                 None: None, "": None, "free": None, "-5": None, -5: None, True: None, float("nan"): None,
                 float("inf"): None, "12abc": None, "1e3": None}
        for raw, want in cases.items():
            self.assertEqual(parse_price(raw), want, msg=repr(raw))

    def test_norm_size(self):
        cases = {"9": "9", " 9 ": "9", "9.0": "9", 9.0: "9", 9: "9", "xl": "XL", "Xs": "XS", None: "", "": "", "32": "32",
                 float("nan"): "", True: "", "9.5": "9.5"}
        for raw, want in cases.items():
            self.assertEqual(norm_size(raw), want, msg=repr(raw))

    def test_norm_text(self):
        self.assertEqual(norm_text(" Black "), "black")
        self.assertEqual(norm_text(None), "")


class ClientTests(StubCase):
    def test_request_shape_and_counting(self):
        self.stub.script = [(200, envelope([{"id": "P0063", "metadata": GOOD_META}]))]
        hits = self.client.search("", {"category": "running shoes", "max_price": 4000}, 100)
        sent = self.stub.requests[0]
        self.assertEqual(sent["path"], "/product-discovery/search")
        self.assertEqual(sent["key"], "secret-key")
        self.assertEqual(sent["body"]["knowledgeBaseId"], "kb1")
        self.assertEqual(sent["body"]["filters"], {"category": "running shoes", "price_lte": 4000})
        self.assertEqual(sent["body"]["limit"], 100)
        self.assertEqual(hits[0]["product_id"], "P0063")
        self.assertEqual(self.tools.searches, 1)
        self.assertEqual(self.client.stats["calls"], 1)
        self.assertEqual(self.client.status(), "Rezolve: live")

    def test_has_more_is_recorded(self):
        self.stub.script = [(200, envelope([{"id": "P1", "metadata": GOOD_META}], has_more=True))]
        hits = self.client.search("", {"category": "caps"}, 100)
        self.assertTrue(hits.has_more)
        self.assertEqual(self.client.stats["truncations"], 1)

    def test_http_error_is_counted(self):
        self.stub.script = [(500, {"error": "boom"})]
        with self.assertRaises(OSError):
            self.client.search("", {"category": "caps"}, 10)
        self.assertEqual(self.client.stats["http_errors"], 1)
        self.assertEqual(self.client.stats["errors"], 1)
        self.assertEqual(self.tools.searches, 1)

    def test_garbage_body_is_a_transport_error(self):
        self.stub.script = [(200, b"<html>")]
        with self.assertRaises(ValueError):
            self.client.search("", {"category": "caps"}, 10)
        self.assertEqual(self.client.stats["transport_errors"], 1)

    def test_circuit_opens_after_three_failures_and_is_reported(self):
        self.stub.script = [(500, {})] * 3
        for _ in range(3):
            with self.assertRaises(OSError):
                self.client.search("", {"category": "caps"}, 10)
        self.assertFalse(self.client.available)
        self.assertTrue(self.client.status().startswith("Rezolve: fallback (3 consecutive failures"))

    def test_success_resets_the_failure_streak(self):
        self.stub.script = [(500, {}), (500, {}), (200, envelope([])), (500, {}), (500, {})]
        for want_error in (True, True, False, True, True):
            if want_error:
                with self.assertRaises(OSError):
                    self.client.search("", {}, 1)
            else:
                self.client.search("", {}, 1)
        self.assertTrue(self.client.available)

    def test_unreachable_host(self):
        self.stub.close()
        with self.assertRaises(OSError):
            self.client.search("", {}, 1)
        self.assertEqual(self.client.stats["transport_errors"], 1)


class AgentIntegrationTests(StubCase):
    TEXT = "black Pacevo running shoes size nine under four thousand for my brother".split()

    def agent(self):
        tools = evaluate.Tools()
        a = Agent(tools)
        a.rezolve = RezolveSearch(tools, "secret-key", "kb1", api=self.stub.url, timeout=3)
        return a

    def run_text(self, a):
        a.start("t")
        for w in self.TEXT:
            a.observe(w)
        return a.finish()

    def test_status_off_without_credentials(self):
        self.assertEqual(Agent(evaluate.Tools()).rezolve_status(), "Rezolve: off")

    def test_agent_uses_rezolve_when_it_answers(self):
        from search import search
        rows = search("", {"category": "running shoes", "colour": "black", "brand": "Pacevo", "size": "9",
                           "max_price": 4000}, 100)
        results = [{"id": r["product_id"], "metadata": {k: r[k] for k in GOOD_META}} for r in rows]
        self.stub.script = [(200, envelope(results))] * 6
        a = self.agent()
        self.assertEqual(self.run_text(a), "P0063")
        self.assertGreaterEqual(len(self.stub.requests), 1)
        self.assertEqual(a.report()["rezolve"], "Rezolve: live")
        self.assertEqual(a.report()["counters"].get("fallbacks", 0), 0)

    def test_failures_fall_back_to_local_search_and_are_counted(self):
        self.stub.script = [(500, {})] * 20
        a = self.agent()
        self.assertEqual(self.run_text(a), "P0063")
        report = a.report()
        self.assertGreaterEqual(report["counters"]["fallbacks"], 1)
        self.assertGreaterEqual(report["counters"]["rezolve_errors"], 1)
        self.assertTrue(report["rezolve"].startswith("Rezolve: fallback"))

    def test_schema_mismatch_falls_back_and_is_counted(self):
        self.stub.script = [(200, {"unexpected": True})] * 20
        a = self.agent()
        self.assertEqual(self.run_text(a), "P0063")
        self.assertGreaterEqual(a.report()["counters"]["rezolve_schema_errors"], 1)

    def test_truncated_remote_result_is_never_treated_as_complete(self):
        self.stub.script = [(200, envelope([{"id": "P0063", "metadata": GOOD_META}], has_more=True))] * 20
        a = self.agent()
        a.start("t")
        commits = [a.observe(w) for w in self.TEXT]
        self.assertFalse(any(out and out.get("commit") for out in commits))
        self.assertFalse(a.cache_complete)
        self.assertGreaterEqual(a.rezolve.stats["truncations"], 1)
        self.assertIn("incomplete_results", a.word_reason)


class MatchQuirkTests(unittest.TestCase):
    def test_matches_handles_quirky_products(self):
        from nexora.candidates import matches as _matches
        base = {"category": "caps", "colour": " Black ", "brand": "Pacevo", "size": None, "price": "999"}
        self.assertTrue(_matches(base, {"colour": "black", "max_price": 1000}))
        self.assertFalse(_matches(base, {"colour": "black", "max_price": 900}))
        self.assertFalse(_matches(base, {"size": "9"}))
        self.assertTrue(_matches(dict(base, size="9.0"), {"size": "9"}))
        self.assertTrue(_matches(dict(base, size="xl"), {"size": "XL"}))
        self.assertTrue(_matches(dict(base, price=None), {"max_price": 100}))
        self.assertTrue(_matches(dict(base, price="n/a"), {"min_price": 100000}))
        self.assertFalse(_matches(dict(base, price="₹1,500"), {"max_price": 1000}))


if __name__ == "__main__":
    unittest.main()
