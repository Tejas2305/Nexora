import json
import os
import urllib.request

class HitList(list):
    has_more = False


API = os.environ.get("REZOLVE_API", "https://api.rezolvelabs.com/api/v1")


class RezolveSearch:
    def __init__(self, tools, key, kb_id):
        self.tools = tools
        self.key = key
        self.kb_id = kb_id

    @classmethod
    def from_env(cls, tools):
        key = os.environ.get("REZOLVE_API_KEY")
        kb = os.environ.get("REZOLVE_KB_ID")
        if not key or not kb:
            return None
        return cls(tools, key, kb)

    def search(self, query, filters, k):
        body = {"knowledgeBaseId": self.kb_id, "query": query or self._query(filters), "limit": k,
                "filters": self._filters(filters)}
        req = urllib.request.Request(
            API + "/product-discovery/search", data=json.dumps(body).encode(),
            headers={"X-API-KEY": self.key, "Content-Type": "application/json"}, method="POST")
        self.tools.record_search(1)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        results = data.get("data", {}).get("results") or data.get("results") or data.get("data") or []
        if isinstance(results, dict):
            results = results.get("items") or results.get("results") or []
        has_more = False
        for holder in (data, data.get("data") if isinstance(data.get("data"), dict) else {}):
            if holder.get("hasMore") or holder.get("has_more"):
                has_more = True
        out = HitList()
        out.has_more = has_more
        for r in results:
            meta = r.get("metadata") or r
            pid = r.get("id") or meta.get("product_id")
            out.append({"product_id": pid, "title": meta.get("title", ""), "brand": meta.get("brand", ""),
                        "category": meta.get("category", ""), "colour": meta.get("colour", ""),
                        "size": str(meta.get("size", "")), "price": int(float(meta.get("price", 0) or 0))})
        return out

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
        return " ".join(str(v) for k, v in (filters or {}).items() if k != "max_price")
