import json
import math
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE.parent / "reports" / "verify"


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0, (c - m) / d), min(1, (c + m) / d)


def pct(x):
    return f"{100 * x:.1f}%"


def load(code, stem):
    return json.loads((R / f"{code}_{stem}.json").read_text())


def summary(rows):
    uniq = [r for r in rows if r["truth"] == "unique"]
    commits = sum(r["n_commits"] for r in rows)
    wrong = sum(r["wrong_commits"] for r in rows)
    firsts = [r["first_commit"] for r in rows if r["first_commit"]]
    return {"n": len(rows), "commits": commits, "wrong": wrong, "wrong_req": sum(1 for r in rows if r["wrong_commits"]),
            "uniq": len(uniq), "acc": sum(r["correct"] for r in uniq) / max(1, len(uniq)),
            "score": 100 * sum(r["score"] for r in uniq) / max(1, len(uniq)),
            "early": statistics.mean(r["early_share"] for r in uniq) if uniq else 0,
            "commit_word": statistics.mean(firsts) if firsts else 0, "commit_rate": len(firsts) / len(rows),
            "searches": statistics.mean(r["searches"] for r in uniq), "wasted": statistics.mean(max(0, r["searches"] - 1) for r in uniq)}


def paired(a_rows, b_rows, n=2000, seed=4):
    pairs = [(a["score"], b["score"]) for a, b in zip(a_rows, b_rows) if a["truth"] == "unique"]
    d = [x - y for x, y in pairs]
    rng = random.Random(seed)
    m = len(d)
    means = sorted(100 * sum(d[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    return 100 * sum(d) / m, means[int(.025 * n)], means[int(.975 * n)]


def waited(strict, lenient):
    cnt = delay = never = 0
    for s, l in zip(strict, lenient):
        if l["first_commit"] and l["first_commit_ok"]:
            if not s["first_commit"]:
                cnt += 1
                never += 1
                delay += l["n_words"] - l["first_commit"]
            elif s["first_commit"] > l["first_commit"]:
                cnt += 1
                delay += s["first_commit"] - l["first_commit"]
    return cnt, never, (delay / cnt if cnt else 0)


def table(stem, title, include_frozen=True):
    cand, froz = load("candidate", stem), load("frozen", stem)
    cfgs = [("candidate strict (proposed default)", cand["strict"]["rows"]), ("candidate lenient", cand["lenient"]["rows"]),
            ("candidate strict, fast path off (informational)", cand["strict_nofast"]["rows"]),
            ("candidate lenient, fast path off (informational)", cand["lenient_nofast"]["rows"])]
    if include_frozen:
        cfgs.append(("frozen implementation", froz["default"]["rows"]))
    lines = [f"### {title}", "", "| config | requests / unique | commits | wrong commits (95% CI) | requests with wrong commit | unique accuracy | official score | earliness | avg first-commit word | requests with an early commit | searches (wasted) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, rows in cfgs:
        s = summary(rows)
        lo, hi = wilson(s["wrong"], s["commits"])
        lines.append(f"| {name} | {s['n']} / {s['uniq']} | {s['commits']} | {s['wrong']} ({pct(s['wrong'] / max(1, s['commits']))}; {pct(lo)} to {pct(hi)}) | {s['wrong_req']} | {pct(s['acc'])} | {s['score']:.1f} | {pct(s['early'])} | {s['commit_word']:.1f} | {pct(s['commit_rate'])} | {s['searches']:.2f} ({s['wasted']:.2f}) |")
    st, le, nf = cand["strict"]["rows"], cand["lenient"]["rows"], cand["strict_nofast"]["rows"]
    d, lo, hi = paired(st, le)
    c, nev, dl = waited(st, le)
    lines += ["", f"- strict minus lenient, official score, paired on the same unique-target requests: **{d:+.2f}** (95% CI {lo:+.2f} to {hi:+.2f})",
              f"- wrong commits strict vs lenient: {sum(r['wrong_commits'] for r in st)} vs {sum(r['wrong_commits'] for r in le)}",
              f"- strict waited longer than lenient on {c} requests where lenient's first commit was correct ({nev} of them never committed early under strict); average extra wait {dl:.1f} words",
              f"- informational: strict with the fast path off minus strict, paired score: {paired(nf, st)[0]:+.2f} (95% CI {paired(nf, st)[1]:+.2f} to {paired(nf, st)[2]:+.2f})", ""]
    return lines


def family_table():
    cand, froz = load("candidate", "E_corrections"), load("frozen", "E_corrections")
    fams = sorted({r["kind"] for r in cand["strict"]["rows"]})
    lines = ["### Correction structures (set E): wrong commits / commits by family", "",
             "| family | frozen | candidate lenient | candidate strict | strict, fast path off (informational) |", "|---|---|---|---|---|"]
    for f in fams:
        cells = []
        for rows in (froz["default"]["rows"], cand["lenient"]["rows"], cand["strict"]["rows"], cand["strict_nofast"]["rows"]):
            sub = [r for r in rows if r["kind"] == f]
            cells.append(f"{sum(r['wrong_commits'] for r in sub)} / {sum(r['n_commits'] for r in sub)}")
        lines.append(f"| {f} | " + " | ".join(cells) + " |")
    return lines + [""]


if __name__ == "__main__":
    out = []
    out += table("E_corrections", "Set E: 1,200 correction-heavy requests with unfamiliar structures")
    out += family_table()
    out += table("F1_ordinary", "Set F1: 600 ordinary requests, familiar tails")
    out += table("F2_ordinary_unfamiliar", "Set F2: 600 ordinary requests, unfamiliar tails")
    (R / "strict_vs_lenient.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
