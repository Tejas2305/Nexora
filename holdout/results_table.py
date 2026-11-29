import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import run as R
import sweep as S

NAMES = ["dev", "A", "B", "C", "D", "ADV"]
DRAWS = 2000


def scores(rows):
    return [r["score"] for r in rows if r["truth"] == "unique"]


def boot_mean(values, seed):
    rng = random.Random(seed)
    n = len(values)
    means = sorted(100 * sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(DRAWS))
    return means[int(0.025 * DRAWS)], means[int(0.975 * DRAWS)]


def boot_diff(a, b, seed):
    rng = random.Random(seed)
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    means = sorted(100 * sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(DRAWS))
    return 100 * sum(diffs) / n, means[int(0.025 * DRAWS)], means[int(0.975 * DRAWS)]


def measure(name, settings):
    reqs = S.load_set(name)
    rows, events, _ = R.run_set(reqs, settings)
    scope = [e for e in events if e["kind"] in R.BRIEF_LIKE] if name in ("A", "B") else events
    if name in ("A", "B"):
        keep = {r["id"] for r in reqs if r["kind"] in R.BRIEF_LIKE}
        rows = [r for r in rows if r["id"] in keep]
    wrong = [e for e in scope if not e["satisfies_final"]]
    uniq = [r for r in rows if r["truth"] == "unique"]
    lo, hi = R.wilson(len(wrong), len(scope))
    sc = scores(rows)
    return {
        "requests": len(rows), "unique_targets": len(uniq), "commits": len(scope), "wrong": len(wrong),
        "wrong_rate": len(wrong) / max(1, len(scope)), "wrong_ci": [lo, hi],
        "score": 100 * sum(sc) / len(sc), "score_ci": list(boot_mean(sc, 3)),
        "accuracy": sum(r["correct"] for r in uniq) / len(uniq),
        "earliness": statistics.mean(r["early_share"] for r in uniq),
        "scores": sc,
    }


def main():
    strict = {n: measure(n, {}) for n in NAMES}
    lenient = {n: measure(n, {"strict_clean": False}) for n in NAMES}
    out = {"strict": {}, "lenient": {}, "paired": {}}
    for n in NAMES:
        for label, table in (("strict", strict), ("lenient", lenient)):
            out[label][n] = {k: v for k, v in table[n].items() if k != "scores"}
        d, lo, hi = boot_diff(strict[n]["scores"], lenient[n]["scores"], 5)
        out["paired"][n] = {"strict_minus_lenient": d, "ci": [lo, hi]}
    (HERE.parent / "reports" / "results_ci.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    lines = ["| group | requests | unique targets | commits | wrong commits (95% Wilson) | score (95% bootstrap) | accuracy | earliness |",
             "|---|---|---|---|---|---|---|---|"]
    for label, table in (("strict (default)", strict), ("lenient (previous default)", lenient)):
        lines.append(f"| **{label}** | | | | | | | |")
        for n in NAMES:
            t = table[n]
            lines.append(f"| {n} | {t['requests']} | {t['unique_targets']} | {t['commits']} | {t['wrong']} ({100 * t['wrong_ci'][0]:.1f}% to {100 * t['wrong_ci'][1]:.1f}%) | "
                         f"{t['score']:.1f} ({t['score_ci'][0]:.1f} to {t['score_ci'][1]:.1f}) | {t['accuracy']:.3f} | {100 * t['earliness']:.1f}% |")
    lines += ["", "| group | strict minus lenient score | 95% paired bootstrap |", "|---|---|---|"]
    for n in NAMES:
        p = out["paired"][n]
        lines.append(f"| {n} | {p['strict_minus_lenient']:+.2f} | {p['ci'][0]:+.2f} to {p['ci'][1]:+.2f} |")
    text = "\n".join(lines) + "\n"
    (HERE.parent / "reports" / "results_ci.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
