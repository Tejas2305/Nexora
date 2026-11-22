import json
import math
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import agent as agent_mod
import evaluate


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - m) / d), min(1.0, (c + m) / d)


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def truth_class(r):
    if r["indeterminate"]:
        return "indeterminate"
    return "none" if r["n_satisfying"] == 0 else "unique" if r["n_satisfying"] == 1 else "multi"


class Overrides:
    def __init__(self, values):
        self.values, self.saved = values, {}

    def __enter__(self):
        for k, v in self.values.items():
            self.saved[k] = getattr(agent_mod.Agent, k)
            setattr(agent_mod.Agent, k, v)

    def __exit__(self, *a):
        for k, v in self.saved.items():
            setattr(agent_mod.Agent, k, v)


def run_set(reqs, overrides=None, tools_factory=None):
    events, rows, per_word = [], [], []
    with Overrides(overrides or {}):
        tools = (tools_factory or evaluate.Tools)()
        agent = agent_mod.Agent(tools)
        for req in reqs:
            tools.searches = 0
            agent.start(req["id"])
            agent.metrics.clear()
            sat = set(req["satisfying"])
            commits, current, prov_seen = [], None, {}
            for t, word in enumerate(req["words"], 1):
                t0 = time.perf_counter()
                out = agent.observe(word) or {}
                per_word.append(time.perf_counter() - t0)
                if out.get("commit") and out["commit"] != current:
                    current = out["commit"]
                    commits.append((t, current))
                    st = agent.last_state
                    events.append({"id": req["id"], "kind": req["kind"], "truth": truth_class(req), "t": t,
                                   "n_words": len(req["words"]), "prefix": " ".join(req["words"][:t]), "product": current,
                                   "active": {"filters": st.filters(), "excluded": {k: sorted(v) for k, v in st.excluded.items()}},
                                   "satisfies_final": current in sat, "edit_start": req["edit_start"],
                                   "invalidated_by_later_text": (current not in sat) and req["kind"] in CORRECTION_KINDS, "final_commit": True})
                elif agent.unique_since and agent.unique_since[0] != agent.committed:
                    pid = agent.unique_since[0]
                    prov_seen.setdefault(pid, t)
            final = agent.finish() or current
            wrong = [c for c in commits if c[1] not in sat]
            row = {"id": req["id"], "kind": req["kind"], "truth": truth_class(req), "n_words": len(req["words"]),
                   "commits": commits, "wrong_commits": len(wrong), "final": final, "searches": tools.searches,
                   "final_valid": (final in sat) if final else False, "final_returned": final is not None,
                   "tags": req["tags"], "wrong_provisional": sum(1 for p in prov_seen if p not in sat),
                   "provisional_total": len(prov_seen), "first_commit": commits[0][0] if commits else None}
            if row["truth"] == "unique":
                official = evaluate.score_one({"id": req["id"], "words": req["words"], "target": req["target"], "tags": req["tags"],
                                               "earliest": len(req["words"])}, commits, final, tools.searches, None)
                row["score"] = official["score"]
                row["early_share"] = official["early_share"]
                row["correct"] = official["correct"]
            rows.append(row)
    return rows, events, per_word


CORRECTION_KINDS = {"brand_correction", "size_correction", "budget_correction", "last_moment"}
BRIEF_LIKE = {"plain", "hinglish", "brand_correction", "size_correction", "budget_correction", "late_category", "last_moment"}


def pct(x):
    return f"{100 * x:.2f}%"


def summarize(name, reqs, rows, events, per_word):
    lines = [f"## {name}", ""]
    cls = Counter(r["truth"] for r in rows)
    lines += [f"Requests: {len(rows)} (unique target {cls['unique']}, several valid products {cls['multi']}, no valid product {cls['none']}, contradictory {cls['indeterminate']}).", ""]
    wrong_ev = [e for e in events if not e["satisfies_final"]]
    lo, hi = wilson(len(wrong_ev), len(events))
    lines += [f"- Commitments emitted (all are final in the harness): {len(events)}",
              f"- Wrong commitments (product violates the final constraints, or none exist): **{len(wrong_ev)}** = {pct(len(wrong_ev) / max(1, len(events)))} per commit, 95% CI {pct(lo)} to {pct(hi)}",
              f"- Requests with at least one wrong commit: {len({e['id'] for e in wrong_ev})} of {len(rows)} = {pct(len({e['id'] for e in wrong_ev}) / len(rows))}",
              f"- Wrong commits later invalidated by a correction in the same request: {sum(1 for e in wrong_ev if e['invalidated_by_later_text'])}",
              f"- Provisional candidates held back (unique but not committed): {sum(r['provisional_total'] for r in rows)}, of which would have been wrong: {sum(r['wrong_provisional'] for r in rows)}"]
    uniq = [r for r in rows if r["truth"] == "unique"]
    if uniq:
        acc = sum(r["correct"] for r in uniq)
        a_lo, a_hi = wilson(acc, len(uniq))
        score = 100 * sum(r["score"] for r in uniq) / len(uniq)
        rng = random.Random(5)
        boots = sorted(100 * sum(uniq[rng.randrange(len(uniq))]["score"] for _ in uniq) / len(uniq) for _ in range(500))
        lines += [f"- Unique-target subset ({len(uniq)}): official score **{score:.1f}** (95% bootstrap {boots[12]:.1f} to {boots[487]:.1f}), "
                  f"final accuracy {acc}/{len(uniq)} = {pct(acc / len(uniq))} (95% CI {pct(a_lo)} to {pct(a_hi)}), "
                  f"earliness {pct(statistics.mean(r['early_share'] for r in uniq))}"]
    multi = [r for r in rows if r["truth"] == "multi"]
    if multi:
        ok = sum(r["final_valid"] for r in multi)
        lines += [f"- Several-valid-products subset ({len(multi)}): final answer valid {ok}/{len(multi)} = {pct(ok / len(multi))}"]
    noans = [r for r in rows if r["truth"] in ("none", "indeterminate")]
    lines += [f"- No-valid-answer requests ({len(noans)}): commits emitted {sum(len(r['commits']) for r in noans)} "
              f"in {sum(1 for r in noans if r['commits'])} requests; a final answer was still returned for {sum(1 for r in noans if r['final_returned'])}"]
    srch = statistics.mean(r["searches"] for r in rows)
    ms = sorted(per_word)
    lines += [f"- Searches per request {srch:.2f}, wasted {statistics.mean(max(0, r['searches'] - 1) for r in rows):.2f}; "
              f"latency {1000 * statistics.mean(per_word):.3f} ms/word, p95 {1000 * ms[int(.95 * (len(ms) - 1))]:.3f} ms", ""]
    for label, kinds_in in (("kinds like the brief (plain, Hinglish, corrections, late constraints)", True), ("stress kinds beyond the brief", False)):
        ev = [e for e in events if (e["kind"] in BRIEF_LIKE) == kinds_in]
        rw = [r for r in rows if (r["kind"] in BRIEF_LIKE) == kinds_in]
        bad = [e for e in ev if not e["satisfies_final"]]
        l3, h3 = wilson(len(bad), len(ev))
        lines.append(f"- Scope, {label}: {len(rw)} requests, {len(ev)} commits, {len(bad)} wrong = {pct(len(bad) / max(1, len(ev)))} (95% CI {pct(l3)} to {pct(h3)})")
    lines += [""]
    lines += ["| kind | requests | commits | wrong commits | wrong rate (95% CI) | requests with wrong commit | unique: final accuracy | unique: score |",
              "|---|---|---|---|---|---|---|---|"]
    for kind in sorted({r["kind"] for r in rows}):
        kr = [r for r in rows if r["kind"] == kind]
        ke = [e for e in events if e["kind"] == kind]
        kw = [e for e in ke if not e["satisfies_final"]]
        l2, h2 = wilson(len(kw), len(ke))
        ku = [r for r in kr if r["truth"] == "unique"]
        acc = f"{sum(r['correct'] for r in ku)}/{len(ku)}" if ku else "-"
        sc = f"{100 * sum(r['score'] for r in ku) / len(ku):.1f}" if ku else "-"
        lines.append(f"| {kind} | {len(kr)} | {len(ke)} | {len(kw)} | {pct(len(kw) / max(1, len(ke)))} ({pct(l2)} to {pct(h2)}) | "
                     f"{len({e['id'] for e in kw})} | {acc} | {sc} |")
    return "\n".join(lines), wrong_ev


def main():
    path = Path(sys.argv[1])
    reqs = load(path)
    rows, events, pw = run_set(reqs)
    md, wrong = summarize(path.stem + " (default configuration)", reqs, rows, events, pw)
    print(md)
    out = HERE.parent / "reports" / "holdout"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{path.stem}_default.md").write_text(md, encoding="utf-8")
    with open(out / f"{path.stem}_commits.jsonl", "w", encoding="utf-8") as fh:
        for e in events:
            fh.write(json.dumps(e) + "\n")
    with open(out / f"{path.stem}_wrong_commits.jsonl", "w", encoding="utf-8") as fh:
        for e in wrong:
            fh.write(json.dumps(e) + "\n")


if __name__ == "__main__":
    main()
