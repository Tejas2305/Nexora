import json
import os
import urllib.error
import urllib.request
from collections import Counter

from .normalise import norm_size, parse_price

API = os.environ.get("REZOLVE_API", "https://api.rezolvelabs.com/api/v1")
PRODUCT_FIELDS = ("title", "brand", "category", "colour", "size", "price")
MAX_CONSECUTIVE_FAILURES = 3
TRANSPORT_ERRORS = (OSError, ValueError)


class RezolveError(Exception):
    pass


class RezolveSchemaError(RezolveError, ValueError):
    pass


def _text(value):
    return "" if value is None else str(value).strip()


class HitList(list):
    has_more = False


def parse_search_response(data):
    if not isinstance(data, dict) or not isinstance(data.get("data"), dict):
        raise RezolveSchemaError("response has no 'data' object")
    body = data["data"]
    results = body.get("results")
    if not isinstance(results, list):
        raise RezolveSchemaError("'data.results' is not a list")
    has_more = body.get("hasMore")
    if not isinstance(has_more, bool):
        raise RezolveSchemaError("'data.hasMore' is missing or not a boolean")
    out = HitList()
    out.has_more = has_more
    for index, item in enumerate(results):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise RezolveSchemaError(f"result {index} has no string 'id'")
        meta = item.get("metadata")
        if not isinstance(meta, dict):
            raise RezolveSchemaError(f"result {index} has no 'metadata' object")
        missing = [f for f in PRODUCT_FIELDS if f not in meta]
        if missing:
            raise RezolveSchemaError(f"result {index} metadata lacks {missing}")
        out.append({
            "product_id": item["id"],
            "title": _text(meta["title"]),
            "brand": _text(meta["brand"]),
            "category": _text(meta["category"]),
            "colour": _text(meta["colour"]),
            "size": norm_size(meta["size"]),
            "price": parse_price(meta["price"]),
        })
    return out


class RezolveSearch:
    def __init__(self, tools, key, kb_id, api=None, timeout=15):
        self.tools = tools
        self.key = key
        self.kb_id = kb_id
        self.api = api or API
        self.timeout = timeout
        self.stats = Counter()
        self.consecutive_failures = 0
        self.verified = False
        self.disabled_reason = None
        self.last_error = None

    @classmethod
    def from_env(cls, tools):
        key = os.environ.get("REZOLVE_API_KEY")
        kb = os.environ.get("REZOLVE_KB_ID")
        if not key or not kb:
            return None
        return cls(tools, key, kb)

    @property
    def available(self):
        return self.disabled_reason is None

    def status(self):
        if self.disabled_reason:
            return f"Rezolve: fallback ({self.disabled_reason})"
        if self.verified:
            return "Rezolve: live"
        return "Rezolve: fallback (configured, no successful call yet)"

    def probe(self):
        try:
            self.search("", {}, 1)
        except RezolveError as exc:
            return exc
        except TRANSPORT_ERRORS as exc:
            return exc
        return None

    def _post(self, path, body):
        req = urllib.request.Request(
            self.api + path, data=json.dumps(body).encode(),
            headers={"X-API-KEY": self.key, "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode())

    def search(self, query, filters, k):
        body = {"knowledgeBaseId": self.kb_id, "query": query or self._query(filters), "limit": k,
                "filters": self._filters(filters)}
        self.tools.record_search(1)
        self.stats["calls"] += 1
        try:
            hits = parse_search_response(self._post("/product-discovery/search", body))
        except RezolveSchemaError as exc:
            self._failed("schema_errors", exc)
            raise
        except urllib.error.HTTPError as exc:
            exc.close()
            self._failed("http_errors", exc)
            raise
        except TRANSPORT_ERRORS as exc:
            self._failed("transport_errors", exc)
            raise
        self.consecutive_failures = 0
        self.verified = True
        if hits.has_more:
            self.stats["truncations"] += 1
        return hits

    def _failed(self, kind, exc):
        self.stats[kind] += 1
        self.stats["errors"] += 1
        self.consecutive_failures += 1
        self.last_error = f"{type(exc).__name__}: {exc}"
        if self.consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
            self.disabled_reason = f"{self.consecutive_failures} consecutive failures, last {self.last_error}"

    @staticmethod
    def _filters(filters):
        out = {}
        for k, v in (filters or {}).items():
            if k == "max_price":
                out["price_lte"] = v
            elif k == "min_price":
                out["price_gte"] = v
            else:
                out[k] = v
        return out

    @staticmethod
    def _query(filters):
        return " ".join(str(v) for k, v in (filters or {}).items() if k not in ("max_price", "min_price"))
