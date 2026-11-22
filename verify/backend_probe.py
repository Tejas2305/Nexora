import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
code = Path(sys.argv[1]).resolve()
label = sys.argv[2]
sys.path.insert(0, str(code))
sys.path.insert(0, str(code / "holdout"))
import evaluate
import run as R

REQS = R.load(HERE / "F1_ordinary.jsonl")


class Base(evaluate.Tools):
    def __init__(self, seed=1):
        super().__init__()
        self.rng = random.Random(seed)
        self.calls = 0

    def real(self, query, filters, k):
        return super().search(query, filters, k)


class Timeout(Base):
    def search(self, query="", filters=None, k=10):
        self.calls += 1
        raise TimeoutError("search timed out")


class Exception_(Base):
    def search(self, query="", filters=None, k=10):
        self.calls += 1
        if self.calls % 3 == 0:
            raise RuntimeError("backend error")
        return self.real(query, filters, k)


class Empty(Base):
    def search(self, query="", filters=None, k=10):
        self.counted = True
        self.searches += 1
        return []


class Partial(Base):
    def search(self, query="", filters=None, k=10):
        return [h for h in self.real(query, filters, k) if self.rng.random() > 0.2]


class Duplicate(Base):
    def search(self, query="", filters=None, k=10):
        return [h for hit in self.real(query, filters, k) for h in (hit, dict(hit))]


class Malformed(Base):
    def search(self, query="", filters=None, k=10):
        out = []
        for h in self.real(query, filters, k):
            r = self.rng.random()
            if r < 0.1:
                h = {kk: vv for kk, vv in h.items() if kk != "price"}
            elif r < 0.2:
                h = dict(h, price="abc")
            elif r < 0.3:
                h = dict(h, price=None)
            out.append(h)
        return out


class Delayed(Base):
    def search(self, query="", filters=None, k=10):
        time.sleep(0.01)
        return self.real(query, filters, k)


class OutOfOrder(Base):
    def __init__(self):
        super().__init__()
        self.prev = []

    def search(self, query="", filters=None, k=10):
        fresh = self.real(query, filters, k)
        stale, self.prev = self.prev, fresh
        return stale if self.searches > 1 and self.rng.random() < 0.5 else fresh


class FewerThanExpected(Base):
    def search(self, query="", filters=None, k=10):
        return self.real(query, filters, k)[:2]


class LimitSignalled(Base):
    def search(self, query="", filters=None, k=10):
        hits = self.real(query, filters, k)[:3]
        out = type("Hits", (list,), {"has_more": True})(hits)
        return out


CONDITIONS = [("normal (exact official search)", Base), ("timeout on every call", Timeout), ("exception on every 3rd call", Exception_),
              ("empty result on every call", Empty), ("partial: 20% of hits silently missing", Partial),
              ("duplicate hits", Duplicate), ("malformed products (10% no price, 10% 'abc', 10% None)", Malformed),
              ("delayed: 10 ms per search", Delayed), ("out-of-order: stale result 50% of the time", OutOfOrder),
              ("silently returns only the first 2 matches", FewerThanExpected),
              ("returns only 3 matches AND signals has_more", LimitSignalled)]

print(f"## {label}")
print("| backend condition | crashed | commits | wrong commits | unique-target accuracy | searches/request | ms/request |")
print("|---|---|---|---|---|---|---|")
for name, factory in CONDITIONS:
    t0 = time.perf_counter()
    try:
        rows, events, _ = R.run_set(REQS, None, factory)
    except Exception as e:
        print(f"| {name} | **YES: {type(e).__name__}: {str(e)[:50]}** | | | | | |")
        continue
    el = 1000 * (time.perf_counter() - t0) / len(REQS)
    uniq = [r for r in rows if r["truth"] == "unique"]
    wrong = sum(1 for e in events if not e["satisfies_final"])
    acc = sum(r["correct"] for r in uniq) / len(uniq)
    print(f"| {name} | no | {len(events)} | {wrong} | {100 * acc:.1f}% | {sum(r['searches'] for r in rows) / len(rows):.2f} | {el:.1f} |")
