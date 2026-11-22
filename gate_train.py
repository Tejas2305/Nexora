import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "holdout"))

import agent as agent_mod
import evaluate
import gate
import run as R

SET_FILES = {
    "A": HERE / "holdout" / "diag_A.jsonl",
    "B": HERE / "holdout" / "final_B.jsonl",
    "C": HERE / "holdout" / "cues_C.jsonl",
    "D": HERE / "holdout" / "fresh_D.jsonl",
    "ADV": HERE / "holdout" / "adversarial.jsonl",
}
GROUPS = ("dev", "A", "B", "C", "D", "ADV")
BRIEF_ONLY = ("A", "B")
FEATURE_NAMES = None


class Never:
    threshold = 1.0

    def probability(self, f):
        return 0.0

    def reason(self, f):
        return "recording"


def load_group(name):
    if name == "dev":
        out = []
        for line in open(HERE / "dev.jsonl", encoding="utf-8"):
            if line.strip():
                d = json.loads(line)
                out.append({"id": d["id"], "kind": "plain", "words": d["words"], "satisfying": [d["target"]],
                            "indeterminate": False, "n_satisfying": 1, "target": d["target"]})
        return out
    reqs = R.load(SET_FILES[name])
    if name in BRIEF_ONLY:
        reqs = [r for r in reqs if r["kind"] in R.BRIEF_LIKE]
    return reqs


def record_group(name):
    reqs = load_group(name)
    tools = evaluate.Tools()
    saved = (agent_mod.Agent.POLICY, agent_mod.Agent.RECORDER)
    out = []
    try:
        agent_mod.Agent.POLICY = Never()
        agent_mod.Agent.RECORDER = []
        agent = agent_mod.Agent(tools)
        for req in reqs:
            tools.searches = 0
            agent.start(req["id"])
            agent_mod.Agent.RECORDER.clear()
            for word in req["words"]:
                agent.observe(word)
            final = agent.finish()
            sat = set(req["satisfying"])
            truth = R.truth_class(req)
            out.append({
                "group": name, "id": req["id"], "kind": req["kind"], "truth": truth, "n": len(req["words"]),
                "final_correct": final is not None and final in sat and truth == "unique" and final == req["target"],
                "final_valid": final in sat if final else False,
                "searches": tools.searches,
                "moments": [(t, pid, pid in sat, dict(f)) for t, pid, f in agent_mod.Agent.RECORDER],
            })
    finally:
        agent_mod.Agent.POLICY, agent_mod.Agent.RECORDER = saved
    return out


def replay_probs(req, probs, threshold):
    committed = None
    commits = []
    pids = []
    for (t, pid, label, _), p in zip(req["moments"], probs):
        if pid == committed:
            continue
        if p >= threshold:
            committed = pid
            commits.append((t, label))
            pids.append((t, pid))
    wrong = sum(1 for _, label in commits if not label)
    row = {"commits": len(commits), "wrong": wrong, "id": req["id"], "kind": req["kind"], "truth": req["truth"],
           "commit_list": pids}
    if req["truth"] == "unique":
        n = req["n"]
        first_right = next((t for t, label in commits if label), None)
        correct = req["final_correct"]
        early = n - first_right if correct and not wrong and first_right else 0
        wasted = max(0, req["searches"] - 1)
        score = ((evaluate.W_CORRECT + evaluate.W_EARLY * early / n) if correct else 0) - evaluate.P_WRONG * wrong \
            - evaluate.P_WASTE * min(wasted, 10)
        row.update(score=score, early=early, correct=correct, early_share=early / n)
    return row


def probs_for(requests, model):
    return [[model.probability(f) for _, _, _, f in r["moments"]] for r in requests]


def summarise(requests, probs, threshold):
    rows = [replay_probs(r, p, threshold) for r, p in zip(requests, probs)]
    uniq = [r for r in rows if "score" in r]
    return {
        "requests": len(rows), "commits": sum(r["commits"] for r in rows), "wrong": sum(r["wrong"] for r in rows),
        "score": 100 * sum(r["score"] for r in uniq) / len(uniq) if uniq else None,
        "early_share": statistics.mean(r["early_share"] for r in uniq) if uniq else None,
        "mean_early_words": statistics.mean(r["early"] for r in uniq) if uniq else None,
        "mean_words": statistics.mean(q["n"] for q in requests),
        "rows": rows,
    }


def evaluate_policy(requests, policy):
    return summarise(requests, probs_for(requests, policy), policy.threshold)


def vectors(requests, names):
    table = defaultdict(lambda: [0, 0])
    for req in requests:
        if req["truth"] not in ("unique", "multi"):
            continue
        for _, _, label, f in req["moments"]:
            key = tuple(f[n] for n in names)
            table[key][0] += 1
            table[key][1] += 1 if label else 0
    return [(k, v[0], v[1]) for k, v in sorted(table.items())]


def _solve(a, b):
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        div = m[col][col] or 1e-12
        for r in range(col + 1, n):
            factor = m[r][col] / div
            if factor:
                for c in range(col, n + 1):
                    m[r][c] -= factor * m[col][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / (m[i][i] or 1e-12)
    return x


def fit_logistic(data, names, l2=1.0, iterations=25):
    total = sum(t for _, t, _ in data)
    means = [sum(v[i] * t for v, t, _ in data) / total for i in range(len(names))]
    scales = []
    for i in range(len(names)):
        var = sum(t * (v[i] - means[i]) ** 2 for v, t, _ in data) / total
        scales.append(math.sqrt(var) if var > 1e-12 else 1.0)
    xs = [[1.0] + [(v[i] - means[i]) / scales[i] for i in range(len(names))] for v, _, _ in data]
    w = [0.0] * (len(names) + 1)
    pos = sum(p for _, _, p in data)
    w[0] = math.log(max(pos, 0.5) / max(total - pos, 0.5))
    for _ in range(iterations):
        grad = [0.0] * len(w)
        hess = [[0.0] * len(w) for _ in w]
        for x, (_, t, p) in zip(xs, data):
            z = sum(a * b for a, b in zip(w, x))
            prob = gate._sigmoid(z)
            err = t * prob - p
            curv = t * prob * (1 - prob) + 1e-9
            for i, xi in enumerate(x):
                grad[i] += err * xi
                if xi:
                    for j in range(i, len(x)):
                        hess[i][j] += curv * xi * x[j]
        for i in range(len(w)):
            for j in range(i):
                hess[i][j] = hess[j][i]
            if i:
                hess[i][i] += l2
                grad[i] += l2 * w[i]
        step = _solve(hess, grad)
        w = [a - b for a, b in zip(w, step)]
        if max(abs(s) for s in step) < 1e-7:
            break
    return {"names": list(names), "means": [round(m, 8) for m in means], "scales": [round(s, 8) for s in scales],
            "weights": [round(v, 8) for v in w[1:]], "bias": round(w[0], 8), "kind": "logistic"}


def fit_stumps(data, names, rounds=120, rate=0.25, l2=1.0, min_weight=5):
    total = sum(t for _, t, _ in data)
    pos = sum(p for _, _, p in data)
    base = math.log(max(pos, 0.5) / max(total - pos, 0.5))
    z = [base] * len(data)
    stumps = []
    cuts = []
    for i in range(len(names)):
        vals = sorted({v[i] for v, _, _ in data})
        cuts.append([(a + b) / 2 for a, b in zip(vals, vals[1:])])
    for _ in range(rounds):
        g = []
        h = []
        for zi, (_, t, p) in zip(z, data):
            prob = gate._sigmoid(zi)
            g.append(t * prob - p)
            h.append(t * prob * (1 - prob) + 1e-9)
        G, H = sum(g), sum(h)
        best = None
        for i, name in enumerate(names):
            if not cuts[i]:
                continue
            order = sorted(range(len(data)), key=lambda k: data[k][0][i])
            gl = hl = 0.0
            wl = 0
            idx = 0
            for cut in cuts[i]:
                while idx < len(order) and data[order[idx]][0][i] <= cut:
                    k = order[idx]
                    gl += g[k]
                    hl += h[k]
                    wl += data[k][1]
                    idx += 1
                if wl < min_weight or total - wl < min_weight:
                    continue
                gr, hr = G - gl, H - hl
                gain = gl * gl / (hl + l2) + gr * gr / (hr + l2) - G * G / (H + l2)
                if best is None or gain > best[0]:
                    best = (gain, i, cut, -gl / (hl + l2), -gr / (hr + l2))
        if best is None or best[0] < 1e-9:
            break
        _, i, cut, lv, rv = best
        stumps.append([names[i], round(cut, 6), round(lv, 6), round(rv, 6)])
        for k, (v, _, _) in enumerate(data):
            z[k] += rate * (lv if v[i] <= cut else rv)
    return {"kind": "stumps", "base": round(base, 8), "stumps": stumps, "rate": rate}


class Bucket:
    def __init__(self, table, threshold, require_rule=True):
        self.table = table
        self.threshold = threshold
        self.require_rule = require_rule

    @staticmethod
    def key(f):
        last = next((s for s in gate.SLOTS + ("none",) if f["last_" + s]), "none")
        punct = "." if f["period"] else "," if f["comma"] else "n"
        return f"{int(f['fast'])}|{last}|{punct}|{int(f['cue_seen'])}"

    def probability(self, f):
        if self.require_rule and not f["rule_ok"]:
            return 0.0
        right, total = self.table.get(self.key(f), (0, 0))
        return (right + 1) / (total + 2)

    def reason(self, f):
        return "below_threshold"


def fit_bucket(requests):
    table = defaultdict(lambda: [0, 0])
    for req in requests:
        if req["truth"] not in ("unique", "multi"):
            continue
        for _, _, label, f in req["moments"]:
            row = table[Bucket.key(f)]
            row[1] += 1
            row[0] += 1 if label else 0
    return {k: tuple(v) for k, v in table.items()}


def model_from(spec, threshold, require_rule):
    cls = gate.LogisticGate if spec["kind"] == "logistic" else gate.StumpGate
    return cls.from_dict(spec, threshold, require_rule)


def brier(requests, spec):
    model = model_from(spec, 0.5, False)
    se = n = 0
    ll = 0.0
    for req in requests:
        if req["truth"] not in ("unique", "multi"):
            continue
        for _, _, label, f in req["moments"]:
            p = min(max(model.probability(f), 1e-6), 1 - 1e-6)
            y = 1.0 if label else 0.0
            se += (p - y) ** 2
            ll += -(y * math.log(p) + (1 - y) * math.log(1 - p))
            n += 1
    return {"brier": se / max(n, 1), "log_loss": ll / max(n, 1), "moments": n}


def prepare():
    return {name: record_group(name) for name in GROUPS}
