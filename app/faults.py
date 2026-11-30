import evaluate
from nexora.rezolve import HitList

MODES = ("none", "search_error", "timeout", "truncated")
FAULTY_CALLS = 2


class Failing(evaluate.Tools):
    def __init__(self, every):
        super().__init__()
        self.every = every
        self.calls = 0

    def search(self, query="", filters=None, k=10):
        self.calls += 1
        if self.calls % self.every == 0:
            self.searches += 1
            raise RuntimeError("backend error")
        return super().search(query, filters, k)


class FaultyTools(evaluate.Tools):
    def __init__(self, mode="none", faulty_calls=FAULTY_CALLS):
        super().__init__()
        if mode not in MODES:
            raise ValueError(f"unknown fault mode {mode!r}")
        self.mode = mode
        self.faulty_calls = faulty_calls
        self.calls = 0
        self.injected = 0

    def search(self, query="", filters=None, k=10):
        self.calls += 1
        if self.mode == "search_error" and self.calls <= self.faulty_calls:
            self.searches += 1
            self.injected += 1
            raise RuntimeError("injected search failure")
        if self.mode == "timeout" and self.calls <= self.faulty_calls:
            self.searches += 1
            self.injected += 1
            raise TimeoutError("injected search timeout")
        hits = super().search(query, filters, k)
        if self.mode == "truncated":
            self.injected += 1
            out = HitList(hits[:1])
            out.has_more = True
            return out
        return hits


def make_tools(mode="none"):
    return evaluate.Tools() if mode == "none" else FaultyTools(mode)
