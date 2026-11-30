"""Learn the situation table that lets the agent commit earlier, from data other than dev.

    python scripts/build_situations.py --train A,B,C,D,HW,ADV,pool2000,category   # writes nexora/situations.json
    python scripts/build_situations.py --loso  --train A,B,C,D,HW,ADV,pool2000,category   # leave one set out and score it

Each moment where our rule gate says "wait" but exactly one product is left is a sample: the situation (see gate.situation_key)
and whether committing right then would have been right. A situation is marked safe only if its wrong-commit rate is low with
statistical confidence (Wilson upper bound) and it has enough samples. Dev is never used unless you ask for it.
"""
import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "stress"))
import evaluate as ev  # noqa: E402
import regress  # noqa: E402
from nexora.agent import Agent  # noqa: E402
from nexora.gate import TableGate, situation_key  # noqa: E402


def wilson_upper(wrong, n, z=1.96):
    if n == 0:
        return 1.0
    p = wrong / n
    d = 1 + z * z / n
    return (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def collect(names):
    """[(set, situation, correct)] for every moment the rule gate waited on although one product was left."""
    rows = []
    for name in names:
        reqs = regress.load(regress.SETS[name])
        agent = Agent(ev.Tools(), situation_table=False)
        for req in reqs:
            rec = []
            agent.commit.recorder = rec
            agent.start(req["id"])
            for w in req["words"]:
                agent.observe(w)
            for _, pid, feats in rec:
                if not feats["rule_ok"] and not feats["ambiguous"]:
                    rows.append((name, situation_key(feats), pid == req["target"]))
    return rows


def build(rows, tau, n_min, zero_n=10 ** 9):
    stats = defaultdict(lambda: [0, 0])
    for _, key, ok in rows:
        stats[key][0] += 1
        stats[key][1] += 0 if ok else 1
    return {k: {"n": n, "wrong": w, "upper": round(wilson_upper(w, n), 4), "safe": bool((n >= n_min and wilson_upper(w, n) <= tau) or (w == 0 and n >= zero_n))}
            for k, (n, w) in sorted(stats.items())}


def score(table, names):
    out = {}
    for name in names:
        reqs = regress.load(regress.SETS[name])
        base, _ = ev.run(Agent, reqs) if False else ev.run(lambda t: Agent(t, situation_table=False), reqs)
        new, _ = ev.run(lambda t: Agent(t, policy=TableGate({k: v["safe"] for k, v in table.items()})), reqs)
        a, b = ev.summarise(base), ev.summarise(new)
        out[name] = (a, b)
    return out


def show(out):
    print(f"{'set':10}{'wrong commits':>16}{'earliness':>20}{'score':>18}")
    for name, (a, b) in out.items():
        print(f"{name:10}{a['wrong_commits']:>7} -> {b['wrong_commits']:<6}{100 * a['early_share']:>10.1f}% -> {100 * b['early_share']:<6.1f}%{a['score']:>9.1f} -> {b['score']:<6.1f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default="A,B,C,D,HW,ADV,pool2000,category")
    ap.add_argument("--tau", type=float, default=0.02)
    ap.add_argument("--nmin", type=int, default=30)
    ap.add_argument("--zero_n", type=int, default=10 ** 9, help="also safe: no wrong commit at all in at least this many samples")
    ap.add_argument("--loso", action="store_true")
    ap.add_argument("--late_extra", default="", help="extra sets used ONLY for situations that follow an afterthought opener (late)")
    ap.add_argument("--late_tau", type=float, default=0.04)
    ap.add_argument("--keep", default="", help="regex: only situations whose key matches can be safe (use it to allow only situations with a clear logic)")
    ap.add_argument("--eval", default="dev")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    names = a.train.split(",")
    rows = collect(names)
    extra = collect([n for n in a.late_extra.split(",") if n]) if a.late_extra else []

    def make(held=None):
        main = [r for r in rows if r[0] != held and "/late/" not in r[1]]
        late = [r for r in rows + extra if r[0] != held and "/late/" in r[1]]
        table = build(main, a.tau, a.nmin, a.zero_n)
        table.update(build(late, a.late_tau, a.nmin))
        if a.keep:
            import re
            for k, v in table.items():
                v["safe"] = bool(v["safe"] and re.search(a.keep, k))
        return table
    print(f"{len(rows)} samples from {names}")
    if a.loso:
        res = {}
        for held in names:
            res.update(score(make(held), [held]))
        show(res)
    else:
        table = make()
        safe = [k for k, v in table.items() if v["safe"]]
        print(f"{len(table)} situations seen, {len(safe)} safe (tau={a.tau}, n>={a.nmin})")
        for k, v in table.items():
            if v["safe"]:
                print(f"  SAFE {k:80} n={v['n']:4} wrong={v['wrong']:3} upper={v['upper']}")
        show(score(table, a.eval.split(",")))
        if a.write:
            (ROOT / "nexora" / "situations.json").write_text(json.dumps({"meta": {"train": names, "tau": a.tau, "n_min": a.nmin, "zero_n": a.zero_n, "late_extra": a.late_extra, "late_tau": a.late_tau, "keep": a.keep, "dev_used": "dev" in names}, "table": table}, indent=1), encoding="utf-8")
            print("wrote nexora/situations.json")
