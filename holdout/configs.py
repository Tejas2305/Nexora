import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import run as R

CONFIGS = [("default", {}), ("lenient clean-word rule (STRICT_CLEAN off)", {"STRICT_CLEAN": False}), ("progressive search", {"SEARCH_MODE": "progressive"}),
           ("commit threshold 0.97", {"COMMIT_THRESHOLD": 0.97}), ("commit threshold 0.99", {"COMMIT_THRESHOLD": 0.99})]


def metrics(reqs, rows, events, per_word):
    uniq = [r for r in rows if r["truth"] == "unique"]
    wrong = [e for e in events if not e["satisfies_final"]]
    brief = [e for e in events if e["kind"] in R.BRIEF_LIKE]
    brief_wrong = [e for e in brief if not e["satisfies_final"]]
    ms = sorted(per_word)
    return {"requests": len(rows), "commits": len(events), "wrong_commits": len(wrong),
            "requests_with_wrong_commit": len({e["id"] for e in wrong}),
            "brief_like_commits": len(brief), "brief_like_wrong": len(brief_wrong),
            "wrong_provisional": sum(r["wrong_provisional"] for r in rows),
            "unique_n": len(uniq), "unique_correct": sum(r["correct"] for r in uniq),
            "unique_score": 100 * sum(r["score"] for r in uniq) / len(uniq),
            "unique_earliness": statistics.mean(r["early_share"] for r in uniq),
            "unique_searches": statistics.mean(r["searches"] for r in uniq),
            "unique_wasted": statistics.mean(max(0, r["searches"] - 1) for r in uniq),
            "ms_mean": 1000 * statistics.mean(per_word), "ms_p95": 1000 * ms[int(.95 * (len(ms) - 1))],
            "unique_scores": [r["score"] for r in uniq]}


def main():
    path, label = Path(sys.argv[1]), sys.argv[2]
    reqs = R.load(path)
    out = {}
    for name, ov in CONFIGS:
        rows, events, pw = R.run_set(reqs, ov)
        out[name] = metrics(reqs, rows, events, pw)
    dest = HERE.parent.parent / "reports" / "holdout" if HERE.parent.name == "candidate" else HERE.parent / "reports" / "holdout"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{path.stem}_{label}_configs.json").write_text(json.dumps(out), encoding="utf-8")
    print(label, path.stem, {k: (v["wrong_commits"], round(v["unique_score"], 1)) for k, v in out.items()})


if __name__ == "__main__":
    main()
