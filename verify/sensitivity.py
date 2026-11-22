import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE.parent / "reports" / "verify"
sys.path.insert(0, str(HERE.parent / "candidate"))
import evaluate
import agent as A


def load(stem):
    d = json.loads((R / f"candidate_{stem}.json").read_text())
    return d["strict"]["rows"], d["lenient"]["rows"]


def diff(srows, lrows, p):
    d = []
    for s, l in zip(srows, lrows):
        if s["truth"] != "unique":
            continue
        d.append((s["score"] - (p - 1) * s["wrong_commits"]) - (l["score"] - (p - 1) * l["wrong_commits"]))
    return d


def ci(d, n=2000, seed=9):
    rng = random.Random(seed)
    m = len(d)
    means = sorted(100 * sum(d[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    return 100 * sum(d) / m, means[int(.025 * n)], means[int(.975 * n)]


out = ["### Strict minus lenient: official-score change if the wrong-commit penalty were P (paired, 95% CI)", "",
       "The official penalty is P = 1. The README says weights may change, so heavier values are shown for sensitivity only; nothing was tuned.", "",
       "| set | P = 1 (official) | P = 2 | P = 3 | P = 5 |", "|---|---|---|---|---|"]
gain = {}
for stem, name in (("E_corrections", "E: unfamiliar correction structures"), ("F1_ordinary", "F1: ordinary, familiar tails"), ("F2_ordinary_unfamiliar", "F2: ordinary, unfamiliar tails")):
    s, l = load(stem)
    cells = []
    for p in (1, 2, 3, 5):
        m, lo, hi = ci(diff(s, l, p))
        gain[(stem, p)] = m
        cells.append(f"{m:+.2f} ({lo:+.2f} to {hi:+.2f})")
    out.append(f"| {name} | " + " | ".join(cells) + " |")

reqs = [json.loads(l) for l in open(HERE.parent / "dev.jsonl")]
res = {}
for strict in (True, False):
    class T(A.Agent):
        STRICT_CLEAN = strict
    rows, _ = evaluate.run(T, reqs)
    res[strict] = rows
dd = [a["score"] - b["score"] for a, b in zip(res[True], res[False])]
m, lo, hi = ci(dd)
out += ["", f"Real dev requests (official evaluator, 300 requests, no wrong commits either way): strict minus lenient **{m:+.2f}** (95% CI {lo:+.2f} to {hi:+.2f}).", ""]
out += ["### Break-even: what share q of the hidden set must be corrections with unfamiliar structure for strict to win?", "",
        "Model: expected change = q x (gain on set E) + (1 - q) x (average change on F1 and F2). Break-even q = cost / (gain + cost).", "",
        "| penalty P | gain on E-like requests | cost on ordinary requests | break-even q |", "|---|---|---|---|"]
for p in (1, 2, 3, 5):
    g = gain[("E_corrections", p)]
    c = -(gain[("F1_ordinary", p)] + gain[("F2_ordinary_unfamiliar", p)]) / 2
    out.append(f"| {p} | {g:+.2f} | {-c:+.2f} | {100 * c / (g + c):.0f}% |")
out += ["", "In the dev set about 18% of requests contain a correction at all, and every dev correction uses wording the agent already knows."]
(R / "sensitivity.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
