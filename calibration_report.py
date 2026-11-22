import json
import math
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import agent as agent_mod
import benchmark
import evaluate
from safety_report import wilson_upper

HERE = Path(__file__).resolve().parent
FIT_SEEDS = tuple(range(21, 31))


def commits_of(requests):
    cls = agent_mod.Agent
    saved = (cls.COMMIT_THRESHOLD, cls.COLLECT)
    out = []
    try:
        cls.COMMIT_THRESHOLD = 0.0
        cls.COLLECT = []
        a = cls(evaluate.Tools())
        a.calibration = {}
        for req in requests:
            cls.COLLECT.clear()
            a.start(req["id"])
            for word in req["words"]:
                a.observe(word)
            for feat, pid in cls.COLLECT:
                out.append({"feat": feat, "ok": pid == req["target"],
                            "category": (req.get("filters") or {}).get("category"), "text": req["text"], "seed": req.get("seed")})
    finally:
        cls.COMMIT_THRESHOLD, cls.COLLECT = saved
    return out


def synth(seeds, tmp):
    reqs = []
    for seed in seeds:
        path = Path(tmp) / f"s{seed}.jsonl"
        subprocess.run([sys.executable, str(HERE / "synth.py"), str(seed), str(path)], check=True)
        for r in benchmark.load(path):
            r["seed"] = seed
            reqs.append(r)
    return reqs


def fit(rows):
    table = defaultdict(lambda: [0, 0])
    for r in rows:
        table[r["feat"]][1] += 1
        table[r["feat"]][0] += int(r["ok"])
    return table


def p_of(table, feat):
    right, total = table.get(feat, [0, 0])
    return (right + 1) / (total + 2)


def metrics(table, rows):
    if not rows:
        return {}
    brier = sum((p_of(table, r["feat"]) - int(r["ok"])) ** 2 for r in rows) / len(rows)
    edges = [0, 0.5, 0.9, 0.95, 0.99, 1.0001]
    bins = defaultdict(lambda: [0, 0.0, 0])
    for r in rows:
        p = p_of(table, r["feat"])
        b = max(i for i, e in enumerate(edges[:-1]) if p >= e)
        bins[b][0] += 1
        bins[b][1] += p
        bins[b][2] += int(r["ok"])
    n = len(rows)
    ece = sum(abs(v[1] / v[0] - v[2] / v[0]) * v[0] / n for v in bins.values())
    rel = [{"bin": f"[{edges[b]:.2f},{min(edges[b + 1], 1):.2f})", "n": v[0], "mean_confidence": v[1] / v[0],
            "observed_accuracy": v[2] / v[0]} for b, v in sorted(bins.items())]
    return {"n": n, "brier": brier, "ece": ece, "reliability": rel,
            "error_upper95": wilson_upper(sum(1 for r in rows if not r["ok"]), n)}


def main():
    dev = benchmark.load(HERE / "dev.jsonl")
    with tempfile.TemporaryDirectory() as tmp:
        fit_reqs = synth(FIT_SEEDS, tmp)
        test_reqs = synth(benchmark.HELDOUT_SEEDS, tmp)
    fit_rows = commits_of(fit_reqs)
    table = fit(fit_rows)
    result = {"fit": {"requests": len(fit_reqs), "unique_texts": len({r["text"] for r in fit_reqs}), "commits": len(fit_rows),
                      "buckets": {k: {"right": v[0], "total": v[1]} for k, v in sorted(table.items(), key=lambda kv: -kv[1][1])}}}
    sets = {"dev (never used for fitting)": commits_of(dev), "synthetic held-out seeds": commits_of(test_reqs)}
    for name, rows in sets.items():
        result[name] = metrics(table, rows)
        result[name]["per_category_accuracy"] = {}
        by = defaultdict(lambda: [0, 0])
        for r in rows:
            by[r["category"]][1] += 1
            by[r["category"]][0] += int(r["ok"])
        result[name]["per_category_accuracy"] = {k: f"{v[0]}/{v[1]}" for k, v in sorted(by.items(), key=lambda kv: str(kv[0]))}
    loso = []
    for seed in FIT_SEEDS:
        train = fit([r for r in fit_rows if r["seed"] != seed])
        held = [r for r in fit_rows if r["seed"] == seed]
        loso.append(metrics(train, held)["brier"])
    result["leave_one_seed_out_brier"] = {"mean": sum(loso) / len(loso), "min": min(loso), "max": max(loso)}
    (HERE / "reports" / "calibration.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    lines = ["# Confidence calibration audit", "",
             "Fit: synthetic seeds 21-30 only. Evaluated on dev and on synthetic seeds 201-205, neither used for fitting.", "",
             f"Fit data: {result['fit']['requests']} requests, {result['fit']['unique_texts']} unique texts, {result['fit']['commits']} commits.", ""]
    for name in sets:
        m = result[name]
        lines += [f"## {name}", "", f"- commits: {m['n']}, Brier {m['brier']:.5f}, ECE {m['ece']:.5f}, error-rate 95% upper bound {100 * m['error_upper95']:.2f}%", "",
                  "| confidence bin | n | mean confidence | observed accuracy |", "|---|---|---|---|"]
        for b in m["reliability"]:
            lines.append(f"| {b['bin']} | {b['n']} | {b['mean_confidence']:.4f} | {b['observed_accuracy']:.4f} |")
        lines.append("")
    lines += ["## Bucket support (fit set)", "", "| bucket | right | total |", "|---|---|---|"]
    for k, v in result["fit"]["buckets"].items():
        lines.append(f"| {k} | {v['right']} | {v['total']} |")
    lines += ["", f"Leave-one-seed-out Brier: mean {result['leave_one_seed_out_brier']['mean']:.5f} "
              f"(min {result['leave_one_seed_out_brier']['min']:.5f}, max {result['leave_one_seed_out_brier']['max']:.5f}).", "",
              "## Interpretation", "",
              "- Every observed commit is correct, so observed accuracy is 1.0 in every bin and the table can only measure how much evidence",
              "  each situation has. The confidence is a smoothed evidence count, **not** a calibrated probability of a wrong commit.",
              "- Synthetic requests are drawn from the same 1,074-product catalogue with a correction rate chosen by us; they are not independent",
              "  of each other and do not match the hidden set's distribution.",
              "- Decision: keep `COMMIT_THRESHOLD = 0`. A threshold here would only cost earliness (see benchmark.md) without a measured safety gain."]
    (HERE / "reports" / "calibration.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
