import functools
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import evaluate
from nexora import agent as A
import run as R


def official_dev(strict):
    reqs = [json.loads(l) for l in open(HERE.parent / "dev.jsonl")]
    res, _ = evaluate.run(functools.partial(A.Agent, strict_clean=strict), reqs)
    s = evaluate.summarise(res)
    return s


def on_set(path, strict):
    reqs = R.load(path)
    rows, events, _ = R.run_set(reqs, {"strict_clean": strict})
    uniq = [r for r in rows if r["truth"] == "unique"]
    wrong = [e for e in events if not e["satisfies_final"]]
    brief = [e for e in events if e["kind"] in R.BRIEF_LIKE]
    bwrong = [e for e in brief if not e["satisfies_final"]]
    lo, hi = R.wilson(len(bwrong), len(brief))
    return (f"commits {len(events)}, wrong {len(wrong)}, brief-like wrong {len(bwrong)}/{len(brief)} ({R.pct(lo)} to {R.pct(hi)}), "
            f"unique score {100 * sum(r['score'] for r in uniq) / len(uniq):.1f}, accuracy {sum(r['correct'] for r in uniq)}/{len(uniq)}, "
            f"earliness {R.pct(statistics.mean(r['early_share'] for r in uniq))}")


if __name__ == "__main__":
    for strict in (False, True):
        d = official_dev(strict)
        print(f"STRICT={strict}  DEV official: score {d['score']:.1f}, accuracy {d['accuracy']:.3f}, wrong {d['wrong_commits']}, earliness {100 * d['early_share']:.1f}%")
    for p in sys.argv[1:]:
        for strict in (False, True):
            print(f"STRICT={strict}  {Path(p).stem}: {on_set(Path(p), strict)}")
