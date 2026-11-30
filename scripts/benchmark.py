import csv
import json
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nexora import agent as agent_mod
import functools

import evaluate

HERE = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
HELDOUT_SEEDS = (201, 202, 203, 204, 205)

CONFIGS = [
    ("default", {}),
    ("ambiguity gate off", {"ambiguity_gate": False}),
    ("progressive search", {"search_mode": "progressive"}),
    ("candidate limit 10", {"candidate_limit": 10}),
    ("candidate limit 30", {"candidate_limit": 30}),
    ("candidate limit 200", {"candidate_limit": 200}),
    ("search budget 1", {"max_searches": 1}),
    ("search budget 2", {"max_searches": 2}),
    ("search budget 3", {"max_searches": 3}),
    ("fast path off", {"fast_slots": ()}),
    ("lag 0, fast path off", {"lag_words": 0, "fast_slots": ()}),
    ("lag 2", {"lag_words": 2}),
]


def load(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def heldout_synthetic(tmp):
    reqs = []
    for seed in HELDOUT_SEEDS:
        path = Path(tmp) / f"s{seed}.jsonl"
        subprocess.run([sys.executable, str(HERE / "synth.py"), str(seed), str(path)], check=True)
        for r in load(path):
            r["id"] = f"{seed}-{r['id']}"
            reqs.append(r)
    return reqs


def run_instrumented(cls, requests):
    tools = evaluate.Tools()
    agent = cls(tools)
    rows, per_word = [], []
    for req in requests:
        tools.searches = 0
        agent.start(req["id"])
        agent.metrics.clear()
        commits, current, reported, elapsed, commit_ms = [], None, None, 0.0, None
        for t, word in enumerate(req["words"], 1):
            t0 = time.perf_counter()
            out = agent.observe(word)
            dt = time.perf_counter() - t0
            per_word.append(dt)
            elapsed += dt
            if out is None:
                continue
            if isinstance(out, str):
                out = {"commit": out}
            if out.get("commit") and out["commit"] != current:
                current = out["commit"]
                commits.append((t, current))
                if commit_ms is None:
                    commit_ms = 1000 * elapsed
            if out.get("filters") is not None:
                reported = out["filters"]
        final = agent.finish() or current
        row = evaluate.score_one(req, commits, final, tools.searches, reported)
        row["commit_word"] = commits[0][0] if commits else None
        row["commit_ms"] = commit_ms
        row["category"] = (req.get("filters") or {}).get("category")
        row["reasons"] = list(agent.word_reason)
        rows.append(row)
    return rows, per_word


def bootstrap_ci(scores, n=1000, seed=7):
    rng = random.Random(seed)
    m = len(scores)
    means = sorted(100 * sum(scores[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def evaluate_config(overrides, requests):
    rows, per_word = run_instrumented(functools.partial(agent_mod.Agent, **{k.lower(): v for k, v in overrides.items()}), requests)
    s = evaluate.summarise(rows)
    lo, hi = bootstrap_ci([r["score"] for r in rows])
    ms = sorted(per_word)
    s.update(ci_low=lo, ci_high=hi, ms_mean=1000 * statistics.mean(per_word), ms_p95=1000 * ms[int(.95 * (len(ms) - 1))],
             commit_word_mean=statistics.mean([r["commit_word"] for r in rows if r["commit_word"]] or [0]),
             commit_ms_mean=statistics.mean([r["commit_ms"] for r in rows if r["commit_ms"] is not None] or [0]),
             n=len(rows))
    return s, rows


def dimension_rows(name, rows):
    out = []
    tags = sorted({t for r in rows for t in r["tags"]}) + ["plain"]
    for tag in tags:
        sub = [r for r in rows if tag in r["tags"] or (tag == "plain" and not r["tags"])]
        if sub:
            out.append(("tag", tag, name, sub))
    for cat in sorted({r["category"] for r in rows if r["category"]}):
        out.append(("category", cat, name, [r for r in rows if r["category"] == cat]))
    return out


def md_table(title, results):
    lines = [f"### {title}", "", "| config | score (95% CI) | accuracy | wrong | earliness | searches/req | wasted | ms/word | commit word |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, s in results:
        lines.append(f"| {name} | {s['score']:.1f} ({s['ci_low']:.1f}-{s['ci_high']:.1f}) | {s['accuracy']:.3f} | "
                     f"{s['wrong_commits']} | {100 * s['early_share']:.1f}% | {s['searches']:.2f} | {s['wasted']:.2f} | "
                     f"{s['ms_mean']:.3f} | {s['commit_word_mean']:.1f} |")
    return lines


def main():
    REPORTS.mkdir(exist_ok=True)
    dev = load(ROOT / "dev.jsonl")
    official_rows, _ = evaluate.run(agent_mod.Agent, dev)
    official = evaluate.summarise(official_rows)
    default_s, _ = evaluate_config({}, dev)
    assert abs(official["score"] - default_s["score"]) < 1e-9, "runner disagrees with official evaluate.run"

    with tempfile.TemporaryDirectory() as tmp:
        syn = heldout_synthetic(tmp)
    sets = {"dev": dev, "synthetic_heldout": syn}
    report = {"official_dev_score": official["score"], "sets": {}}
    md = ["# Benchmark report", "",
          "Generated by `python3 benchmark.py`. Scoring uses `evaluate.score_one` and `evaluate.summarise` unchanged.",
          "Dev is the public development set. Synthetic sets come from `synth.py` (seeds 201-205, not used for calibration or tuning)",
          "and are **not** official results.", ""]
    dim_csv = []
    latency = {}
    for set_name, reqs in sets.items():
        base = evaluate.summarise(evaluate.run(evaluate.BaselineAgent, reqs)[0])
        lo, hi = bootstrap_ci([r["score"] for r in evaluate.run(evaluate.BaselineAgent, reqs)[0]])
        base.update(ci_low=lo, ci_high=hi, ms_mean=0, commit_word_mean=0)
        results = [("baseline (official, waits for full request)", base)]
        default_rows = None
        for name, overrides in CONFIGS:
            s, rows = evaluate_config(overrides, reqs)
            results.append((name, s))
            if name == "default":
                default_rows = rows
                latency[set_name] = {"ms_per_word_mean": s["ms_mean"], "ms_per_word_p95": s["ms_p95"],
                                     "ms_to_first_commit_mean": s["commit_ms_mean"]}
        report["sets"][set_name] = {name: {k: v for k, v in s.items()} for name, s in results}
        md += md_table(f"{set_name} ({len(reqs)} requests)", results) + [""]
        for dim, label, _, sub in dimension_rows(set_name, default_rows):
            t = evaluate.summarise(sub)
            dim_csv.append([set_name, dim, label, t["requests"], round(t["accuracy"], 4), t["wrong_commits"],
                            round(100 * t["early_share"], 2), round(t["searches"], 3), round(t["score"], 2)])
        gaps = sorted([r for r in default_rows if r["commit_word"] and r["oracle_share"] is not None],
                      key=lambda r: r["commit_word"] - (r["words"] - round(r["oracle_share"] * r["words"])))
        slow = gaps[-5:]
        if set_name == "dev":
            md += ["Slowest commits versus the oracle point on dev (default config):", ""]
            for r in reversed(slow):
                oracle_word = r["words"] - round(r["oracle_share"] * r["words"])
                md.append(f"- `{r['id']}` committed at word {r['commit_word']} of {r['words']}, oracle word {oracle_word}, tags {r['tags']}")
            md.append("")
    md += ["", "Search budget note: the budget limits early searches. `finish()` may add one exact verification search when the cache cannot answer."]
    (REPORTS / "benchmark.md").write_text("\n".join(md), encoding="utf-8")
    (REPORTS / "benchmark.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    (REPORTS / "latency.json").write_text(json.dumps(latency, indent=1), encoding="utf-8")
    with open(REPORTS / "per_tag.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["set", "dimension", "value", "n", "accuracy", "wrong_commits", "earliness_pct", "searches_per_req", "score"])
        w.writerows(dim_csv)
    print("\n".join(md))


if __name__ == "__main__":
    main()
