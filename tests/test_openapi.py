import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from app import openapi, server


class OpenApiTests(unittest.TestCase):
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
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_spec_is_served_and_well_formed(self):
        code, body = self.call("GET", "/openapi.json")
        self.assertEqual(code, 200)
        doc = json.loads(body)
        self.assertTrue(doc["openapi"].startswith("3."))
        self.assertEqual(self.call("GET", "/api/openapi.json")[0], 200)
        schemas = doc["components"]["schemas"]

        def refs(node):
            if isinstance(node, dict):
                if "$ref" in node:
                    yield node["$ref"]
                for v in node.values():
                    yield from refs(v)
            elif isinstance(node, list):
                for v in node:
                    yield from refs(v)

        for ref in refs(doc):
            self.assertIn(ref.split("/")[-1], schemas, f"dangling reference {ref}")

    def test_docs_page_and_offline_assets(self):
        code, body = self.call("GET", "/docs")
        self.assertEqual(code, 200)
        self.assertIn(b"swagger-ui-bundle.js", body)
        for name in server.SWAGGER_FILES:
            code, body = self.call("GET", f"/docs/{name}")
            self.assertEqual(code, 200, name)
            self.assertGreater(len(body), 100, name)
        self.assertEqual(self.call("GET", "/docs/../server.py")[0], 404)
        self.assertEqual(self.call("GET", "/docs/not-a-file.js")[0], 404)

    def test_every_documented_route_exists(self):
        """A route that is not served answers 404 with a bare {}. Every documented one must not."""
        probes = {
            ("POST", "/run"): {"text": "blue watch"},
            ("POST", "/session/start"): {},
            ("POST", "/session/word"): {"id": "nope", "word": "x", "version": 1},
            ("POST", "/session/finish"): {"id": "nope"},
            ("POST", "/bench/start"): {"dataset": "not-a-set"},
            ("POST", "/bench/cancel"): {"id": "nope"},
            ("GET", "/bench/status?id=nope"): None,
        }
        routes = openapi.documented_routes()
        self.assertGreaterEqual(len(routes), 11)
        for method, path in routes:
            target = path + "?id=nope" if path == "/bench/status" else path
            body = probes.get((method, target))
            for prefix in ("", "/api"):
                code, raw = self.call(method, prefix + target, body)
                self.assertFalse(code == 404 and raw == b"{}", f"{method} {prefix}{target} is documented but not served")

    def test_every_served_route_is_documented(self):
        documented = {path for _, path in openapi.documented_routes()}
        served = {"/meta", "/scenarios", "/example", "/catalogue", "/bench/status", "/run", "/session/start",
                  "/session/word", "/session/finish", "/bench/start", "/bench/cancel"}
        self.assertEqual(served, documented)


if __name__ == "__main__":
    unittest.main()
