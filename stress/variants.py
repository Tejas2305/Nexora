import json, sys, itertools
sys.path.insert(0, ".")
import evaluate as ev
from nexora.agent import Agent
SETS = {"dev": "dev.jsonl", "A": "holdout/data/diag_A.jsonl", "B": "holdout/data/final_B.jsonl",
        "C": "holdout/data/cues_C.jsonl", "D": "holdout/data/fresh_D.jsonl", "ADV": "holdout/data/adversarial.jsonl",
        "HW": "holdout/data/handwritten.jsonl", "pool": "stress/pool_2000.jsonl"}
def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
VARIANTS = {
  "free_on": {"free_slots": True},
  "default": {},
  "fast+size": {"fast_slots": ("max_price", "category", "size")},
  "fast+all": {"fast_slots": ("max_price", "category", "size", "colour", "brand")},
  "lag0": {"lag_words": 0},
}
want = sys.argv[1:] or list(VARIANTS)
data = {k: load(p) for k, p in SETS.items()}
print(f"{'variant':12}", *[f"{k:>14}" for k in SETS])
for name in want:
    ov = VARIANTS[name]
    cells = []
    for k, reqs in data.items():
        if k in ("A","B","C","D","ADV","HW") and len(reqs) > 800:
            reqs = reqs[:800]
        res, _ = ev.run(lambda tools, ov=ov: Agent(tools, **ov), reqs)
        s = ev.summarise(res)
        cells.append(f"{s['wrong_commits']:>3}w {s['early_share']*100:4.1f}% {s['score']:4.1f}")
    print(f"{name:12}", *[f"{c:>14}" for c in cells])
