"""Score every evaluation set with the current agent and compare with a saved run.

    python stress/regress.py save before     # run everything, store stress/regress_before.json
    python stress/regress.py compare before  # run everything, print the change against that file
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import evaluate as ev  # noqa: E402
from nexora.agent import Agent  # noqa: E402

SETS = {"dev": "dev.jsonl", "A": "holdout/data/diag_A.jsonl", "B": "holdout/data/final_B.jsonl", "C": "holdout/data/cues_C.jsonl",
        "D": "holdout/data/fresh_D.jsonl", "ADV": "holdout/data/adversarial.jsonl", "HW": "holdout/data/handwritten.jsonl",
        "pool2000": "stress/pool_2000.jsonl", "hard500": "stress/hard_500.jsonl", "category": "stress/category_E.jsonl"}


def load(p):
    rows = [json.loads(line) for line in open(ROOT / p, encoding="utf-8") if line.strip()]
    return [r for r in rows if r.get("target")]          # unique-target requests only, as in docs/RESULTS.md


def run_all():
    out = {}
    for name, p in SETS.items():
        if not (ROOT / p).exists():
            continue
        reqs = load(p)
        res, _ = ev.run(lambda tools: Agent(tools, **json.loads(os.environ.get("NEXORA_OVERRIDES", "{}"))), reqs)
        s = ev.summarise(res)
        out[name] = {"n": s["requests"], "accuracy": round(s["accuracy"], 4), "wrong": s["wrong_commits"], "early": round(100 * s["early_share"], 2),
                     "score": round(s["score"], 2), "wrong_final": sum(1 for r in res if not r["correct"])}
    return out


def show(cur, ref=None):
    print(f"{'set':10}{'n':>6}{'accuracy':>10}{'wrong final':>13}{'wrong commits':>15}{'earliness':>11}{'score':>8}")
    for k, v in cur.items():
        line = f"{k:10}{v['n']:>6}{v['accuracy']:>10.3f}{v['wrong_final']:>13}{v['wrong']:>15}{v['early']:>10.1f}%{v['score']:>8.1f}"
        if ref and k in ref:
            r = ref[k]
            line += f"   | was acc {r['accuracy']:.3f}, wrong-final {r['wrong_final']}, wrong-commits {r['wrong']}, score {r['score']:.1f}"
        print(line)


if __name__ == "__main__":
    mode, tag = sys.argv[1], sys.argv[2]
    cur = run_all()
    f = HERE / f"regress_{tag}.json"
    if mode == "save":
        f.write_text(json.dumps(cur, indent=1), encoding="utf-8")
        show(cur)
    else:
        show(cur, json.loads(f.read_text(encoding="utf-8")))
