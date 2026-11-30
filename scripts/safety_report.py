import json
import math
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nexora import agent as agent_mod
from scripts import benchmark
import evaluate

HERE = Path(__file__).resolve().parent


def wilson_upper(k, n, z=1.96):
    if n == 0:
        return 1.0
    p = k / n
    d = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre + margin) / d


def analyse(name, reqs):
    rows, _ = benchmark.run_instrumented(agent_mod.Agent, reqs)
    by_id = {r["id"]: r for r in reqs}
    attempts = correct = wrong = reversals = premature = no_commit = unnecessary_requests = 0
    wait_words = Counter()
    blocked = Counter()
    for row in rows:
        req = by_id[row["id"]]
        assert len(row["reasons"]) == len(req["words"]), "every word must record a reason"
        attempts += len(row["commits"])
        for _, pid in row["commits"]:
            if pid == row["target"]:
                correct += 1
            else:
                wrong += 1
        if len(row["commits"]) > 1:
            reversals += 1
        blocked.update(row["reasons"])
        if "earliest" in req and name == "dev":
            oracle = req["earliest"]
            first = row["commit_word"]
            if first is not None and first < oracle:
                premature += 1
            end = first if first is not None else len(req["words"])
            if end > oracle:
                unnecessary_requests += 1
                for idx in range(oracle, end):
                    wait_words[row["reasons"][idx - 1]] += 1
        if row["commit_word"] is None:
            no_commit += 1
    return {"set": name, "requests": len(rows), "commit_attempts": attempts, "correct_commits": correct,
            "wrong_commits": wrong, "wrong_rate_upper95": wilson_upper(wrong, attempts), "requests_with_reversal": reversals,
            "premature_vs_oracle": premature if name == "dev" else None, "requests_with_no_early_commit": no_commit,
            "requests_waiting_past_oracle": unnecessary_requests if name == "dev" else None,
            "word_reasons": dict(blocked.most_common()), "wait_past_oracle_by_reason": dict(wait_words.most_common())}


def main():
    dev = benchmark.load(ROOT / "dev.jsonl")
    with tempfile.TemporaryDirectory() as tmp:
        syn = benchmark.heldout_synthetic(tmp)
    results = [analyse("dev", dev), analyse("synthetic_heldout", syn)]
    (ROOT / "reports" / "commit_safety.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    lines = ["# Commit safety report", "", "Default configuration. Reasons are the per-word state of the commit engine.", ""]
    for r in results:
        lines += [f"## {r['set']} ({r['requests']} requests)", "",
                  f"- commit attempts (emitted commits): {r['commit_attempts']}",
                  f"- correct: {r['correct_commits']}, wrong: {r['wrong_commits']}",
                  f"- wrong-commit rate, 95% upper bound: {100 * r['wrong_rate_upper95']:.3f}% per commit",
                  f"- requests with a commit reversal (second commit): {r['requests_with_reversal']}",
                  f"- requests with no early commit: {r['requests_with_no_early_commit']}"]
        if r["premature_vs_oracle"] is not None:
            lines += [f"- commits earlier than the oracle point: {r['premature_vs_oracle']}",
                      f"- requests that waited past the oracle point: {r['requests_waiting_past_oracle']}"]
            lines += ["- words waited past the oracle point, by reason: " + json.dumps(r["wait_past_oracle_by_reason"])]
        lines += ["- all words by commit-engine state: " + json.dumps(r["word_reasons"]), ""]
    (ROOT / "reports" / "commit_safety.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
