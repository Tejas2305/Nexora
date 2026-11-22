import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import wilson, pct

R = HERE.parent / "reports" / "holdout"
frozen = json.loads((R / "final_B_frozen_configs.json").read_text())
cand = json.loads((R / "final_B_candidate_configs.json").read_text())


def paired(a, b, n=2000, seed=3):
    rng = random.Random(seed)
    d = [x - y for x, y in zip(a, b)]
    m = len(d)
    means = sorted(100 * sum(d[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    return 100 * sum(d) / m, means[int(0.025 * n)], means[int(0.975 * n)]


def block(title, data, base):
    lines = [f"### {title}", "", "| config | wrong commits / commits (95% CI) | brief-like wrong / commits (95% CI) | wrong provisional held | unique final accuracy (95% CI) | official score on unique targets | score change vs default (paired 95% CI) | earliness | searches (wasted) | ms/word avg, p95 |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name, m in data.items():
        w_lo, w_hi = wilson(m["wrong_commits"], m["commits"])
        b_lo, b_hi = wilson(m["brief_like_wrong"], m["brief_like_commits"])
        a_lo, a_hi = wilson(m["unique_correct"], m["unique_n"])
        d, d_lo, d_hi = paired(m["unique_scores"], base["unique_scores"])
        chg = "-" if name == "default" else f"{d:+.2f} ({d_lo:+.2f} to {d_hi:+.2f})"
        lines.append(f"| {name} | {m['wrong_commits']} / {m['commits']} = {pct(m['wrong_commits'] / m['commits'])} ({pct(w_lo)} to {pct(w_hi)}) | "
                     f"{m['brief_like_wrong']} / {m['brief_like_commits']} ({pct(b_lo)} to {pct(b_hi)}) | {m['wrong_provisional']} | "
                     f"{m['unique_correct']}/{m['unique_n']} = {pct(m['unique_correct'] / m['unique_n'])} ({pct(a_lo)} to {pct(a_hi)}) | "
                     f"{m['unique_score']:.1f} | {chg} | {pct(m['unique_earliness'])} | {m['unique_searches']:.2f} ({m['unique_wasted']:.2f}) | "
                     f"{m['ms_mean']:.3f}, {m['ms_p95']:.3f} |")
    return lines


out = ["# Final holdout comparison (set B, 1,476 requests, run once, never used for tuning)", "",
       "Set B generator: `holdout/gen.py B` (seed base 90, per-kind seeds 9000-9014). SHA-256 of the file: 68996c675fa6f4ccbcc35bda626cee2c3728610cf9f38b2a79e4af319b368317.",
       "Truth for every request is the set of catalogue products that satisfy its final constraints. A commit is wrong if its product is not in that set.",
       "\"Brief-like\" kinds are plain, Hinglish, brand/size/budget corrections, late category and last-moment changes. Official score uses `evaluate.score_one` on the 574 requests with exactly one valid product.", ""]
out += block("Frozen code (the implementation reviewed before this task)", frozen, frozen["default"]) + [""]
out += block("Candidate code (proposed fixes on the `candidate/` branch)", cand, cand["default"]) + [""]
d, lo, hi = paired(cand["default"]["unique_scores"], frozen["default"]["unique_scores"])
out += [f"Candidate versus frozen, default config, paired on the same 574 unique-target requests: score change {d:+.2f} (95% CI {lo:+.2f} to {hi:+.2f}).", ""]
dconf = json.loads((R / "fresh_D_candidate_configs.json").read_text())
out += block("Candidate code on fresh set D (720 requests, new openers, tails and correction cues; used only to decide the strict clean-word rule)", dconf, dconf["default"]) + [""]
for label, f in (("frozen", "final_B_frozen_bycat.json"), ("candidate", "final_B_candidate_bycat.json")):
    cat = json.loads((R / f).read_text())
    out += [f"### Per product category, {label} code (unique-target final accuracy; brief-like wrong commits)", "", "| category | unique requests | final correct | brief-like commits | wrong |", "|---|---|---|---|---|"]
    for k, v in sorted(cat.items()):
        out.append(f"| {k} | {v['uniq']} | {v['correct']} | {v['commits']} | {v['wrong']} |")
    out.append("")
(R / "FINAL_COMPARISON.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out[:24]))
