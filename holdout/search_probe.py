import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import evaluate
import run as R


class Lossy(evaluate.Tools):
    def __init__(self, drop, seed):
        super().__init__()
        self.drop, self.rng = drop, random.Random(seed)

    def search(self, query="", filters=None, k=10):
        hits = super().search(query, filters, k)
        return [h for h in hits if self.rng.random() >= self.drop]


class Failing(evaluate.Tools):
    def __init__(self, every):
        super().__init__()
        self.every, self.n = every, 0

    def search(self, query="", filters=None, k=10):
        self.n += 1
        if self.n % self.every == 0:
            raise RuntimeError("backend error")
        return super().search(query, filters, k)


def line(name, reqs, ov=None, factory=None):
    try:
        rows, events, _ = R.run_set(reqs, ov, factory)
    except Exception as e:
        return f"| {name} | CRASHED: {type(e).__name__}: {e} | | | |"
    uniq = [r for r in rows if r["truth"] == "unique"]
    wrong = [e for e in events if not e["satisfies_final"] and e["kind"] in R.BRIEF_LIKE]
    inscope = [e for e in events if e["kind"] in R.BRIEF_LIKE]
    acc = sum(r["correct"] for r in uniq) / len(uniq)
    srch = sum(r["searches"] for r in uniq) / len(uniq)
    return f"| {name} | {len(inscope)} | {len(wrong)} | {100 * acc:.1f}% | {srch:.2f} |"


def main():
    reqs = R.load(Path(sys.argv[1]))
    print("| search condition | brief-like commits | wrong | unique final accuracy | searches/request |")
    print("|---|---|---|---|---|")
    print(line("exact official search (normal)", reqs))
    print(line("candidate limit 3 (heavy truncation)", reqs, {"CANDIDATE_LIMIT": 3}))
    print(line("candidate limit 10", reqs, {"CANDIDATE_LIMIT": 10}))
    print(line("search budget 1", reqs, {"MAX_SEARCHES": 1}))
    print(line("lossy backend drops 5% of results", reqs, None, lambda: Lossy(0.05, 1)))
    print(line("lossy backend drops 20% of results", reqs, None, lambda: Lossy(0.20, 1)))
    print(line("backend raises on every 4th call", reqs, None, lambda: Failing(4)))
    print(line("backend raises on every call", reqs, None, lambda: Failing(1)))


if __name__ == "__main__":
    main()
