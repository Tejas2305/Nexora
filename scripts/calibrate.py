import json
import math
import random
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import evaluate
from nexora import gate
from scripts import gate_train as G

CALIBRATION = ROOT / "nexora" / "calibration.json"
REPORTS = ROOT / "reports"
THRESHOLDS = [0.5, 0.7, 0.8, 0.9, 0.95, 0.96, 0.97, 0.98, 0.99, 0.995, 0.999]
CHECK_TOLERANCE = 1e-6
CRITERIA = {"dev_tolerance": 0.2, "extra_wrong": 1, "macro_gain": 0.5}


def feature_names(data):
    return sorted(k for k in data["dev"][0]["moments"][0][3] if k != "rule_ok")


def pool(data, groups):
    return [r for g in groups for r in data[g]]


def break_even_for(train, rule):
    base = G.evaluate_policy(train, rule)
    value = gate.break_even(evaluate.W_EARLY, evaluate.P_WRONG, base["mean_words"], base["mean_early_words"])
    return value, base["mean_words"], base["mean_early_words"]


def fit_models(train, names):
    vecs = G.vectors(train, names)
    return {"logistic": G.fit_logistic(vecs, names), "stumps": G.fit_stumps(vecs, names)}


def mixed_probs(requests, spec, mode):
    model = G.model_from(spec, 0.5, False)
    out = []
    for req in requests:
        row = []
        for _, _, _, f in req["moments"]:
            p = model.probability(f)
            ok = f["rule_ok"]
            row.append(p if mode == "model" else (p if ok else 0.0) if mode == "and" else (1.0 if ok else p))
        out.append(row)
    return out


def final_fit(data):
    names = feature_names(data)
    train = pool(data, G.GROUPS)
    rule = gate.RuleGate()
    p_star, mean_words, mean_early = break_even_for(train, rule)
    models = fit_models(train, names)
    return {
        "features": names, "p_star": round(p_star, 8), "mean_words": round(mean_words, 6),
        "mean_early_words": round(mean_early, 6), "w_early": evaluate.W_EARLY, "p_wrong": evaluate.P_WRONG,
        "groups": list(G.GROUPS), "models": models,
    }


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for k in sorted(value):
            yield from flatten(value[k], f"{prefix}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from flatten(v, f"{prefix}[{i}]")
    else:
        yield prefix, value


def check(data):
    fresh = dict(flatten(final_fit(data)))
    saved = dict(flatten(json.loads(CALIBRATION.read_text(encoding="utf-8"))))
    if fresh.keys() != saved.keys():
        print("calibration.json structure differs from a fresh fit")
        return 1
    worst = 0.0
    for key, value in fresh.items():
        other = saved[key]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            worst = max(worst, abs(value - other))
        elif value != other:
            print(f"calibration.json differs at {key}")
            return 1
    print(f"calibration.json reproduces, max abs difference {worst:.2e}")
    return 0 if worst <= CHECK_TOLERANCE else 1


def paired_ci(a_rows, b_rows, seed=11, draws=2000):
    diffs = [x["score"] - y["score"] for x, y in zip(a_rows, b_rows) if "score" in x]
    rng = random.Random(seed)
    boots = sorted(100 * sum(diffs[rng.randrange(len(diffs))] for _ in diffs) / len(diffs) for _ in range(draws))
    return 100 * sum(diffs) / len(diffs), boots[int(0.025 * draws)], boots[int(0.975 * draws)]


def logo(data):
    names = feature_names(data)
    rule = gate.RuleGate()
    folds = {}
    for held in G.GROUPS:
        train = pool(data, [g for g in G.GROUPS if g != held])
        p_star, mean_words, mean_early = break_even_for(train, rule)
        models = fit_models(train, names)
        bucket = G.fit_bucket(train)
        folds[held] = {"p_star": p_star, "models": models, "bucket": bucket, "train": train}
    return names, folds


def policy_probs(requests, fold, kind):
    if kind == "rule":
        return G.probs_for(requests, gate.RuleGate())
    if kind == "bucket&rule":
        return G.probs_for(requests, G.Bucket(fold["bucket"], 0.5))
    spec = fold["models"]["logistic" if kind.startswith("LR") else "stumps"]
    mode = "and" if kind.endswith("&rule") else "or" if kind.endswith("|rule") else "model"
    return mixed_probs(requests, spec, mode)


POLICIES = ["rule", "bucket&rule", "LR", "LR&rule", "stumps", "stumps&rule"]


def run_logo(data, folds):
    table = {}
    for held in G.GROUPS:
        fold = folds[held]
        row = {}
        for kind in POLICIES:
            probs = policy_probs(data[held], fold, kind)
            thr = 0.5 if kind == "rule" else fold["p_star"]
            row[kind] = G.summarise(data[held], probs, thr)
        table[held] = row
    return table


def sweep(data, folds):
    kinds = ["LR", "LR&rule", "stumps", "stumps|rule"]
    cache = {(g, k): policy_probs(data[g], folds[g], k) for g in G.GROUPS for k in kinds}
    rule = {g: G.evaluate_policy(data[g], gate.RuleGate()) for g in G.GROUPS}
    rule_macro = statistics.mean(rule[g]["score"] for g in G.GROUPS)
    rule_wrong = sum(rule[g]["wrong"] for g in G.GROUPS)
    out = {"rule": {"dev": rule["dev"]["score"], "macro": rule_macro, "wrong": rule_wrong}, "curves": {}}
    for kind in kinds:
        points = []
        for t in THRESHOLDS:
            res = {g: G.summarise(data[g], cache[(g, kind)], t) for g in G.GROUPS}
            macro = statistics.mean(res[g]["score"] for g in G.GROUPS)
            wrong = sum(res[g]["wrong"] for g in G.GROUPS)
            dev = res["dev"]["score"]
            passes = (dev >= rule["dev"]["score"] - CRITERIA["dev_tolerance"] and wrong <= rule_wrong + CRITERIA["extra_wrong"]
                      and macro >= rule_macro + CRITERIA["macro_gain"])
            points.append({"threshold": t, "dev": dev, "macro": macro, "wrong": wrong, "passes": passes,
                           "per_group": {g: res[g]["score"] for g in G.GROUPS}})
        out["curves"][kind] = points
    return out


def quality(data, folds, final_models):
    rows = {}
    for key, kind in (("logistic", "LR"), ("stumps", "stumps")):
        in_model = G.model_from(final_models[key], 0.5, False)
        ins = {"se": 0.0, "ll": 0.0, "n": 0}
        outs = {"se": 0.0, "ll": 0.0, "n": 0}
        for g in G.GROUPS:
            out_model = G.model_from(folds[g]["models"][key], 0.5, False)
            for target, model in ((ins, in_model), (outs, out_model)):
                for req in data[g]:
                    if req["truth"] not in ("unique", "multi"):
                        continue
                    for _, _, label, f in req["moments"]:
                        p = min(max(model.probability(f), 1e-6), 1 - 1e-6)
                        y = 1.0 if label else 0.0
                        target["se"] += (p - y) ** 2
                        target["ll"] += -(y * math.log(p) + (1 - y) * math.log(1 - p))
                        target["n"] += 1
        rows[key] = {"in_sample": {"brier": ins["se"] / ins["n"], "log_loss": ins["ll"] / ins["n"]},
                     "out_of_sample": {"brier": outs["se"] / outs["n"], "log_loss": outs["ll"] / outs["n"]}, "moments": ins["n"]}
    return rows


def realised(data, folds):
    rows = {}
    for kind in ("LR", "stumps"):
        wrong = total = 0
        for g in G.GROUPS:
            probs = policy_probs(data[g], folds[g], kind)
            thr = folds[g]["p_star"]
            for req, ps in zip(data[g], probs):
                if req["truth"] not in ("unique", "multi"):
                    continue
                for (_, _, label, _), p in zip(req["moments"], ps):
                    if p >= thr:
                        total += 1
                        wrong += 0 if label else 1
        rows[kind] = {"moments_above_threshold": total, "wrong": wrong, "wrong_rate": wrong / max(total, 1)}
    return rows


def render_svg(sweep_data, p_star, path):
    w, h = 980, 460
    ml, mr, mt, mb = 70, 30, 58, 60
    pw, ph = (w - ml - mr - 40) / 2, h - mt - mb
    colours = {"LR": "#1f77b4", "LR&rule": "#2ca02c", "stumps": "#d62728", "stumps|rule": "#9467bd"}
    labels = {"LR": "logistic alone", "LR&rule": "logistic AND rule", "stumps": "stumps alone", "stumps|rule": "stumps OR rule"}
    panels = [("six-group mean score (out-of-sample)", "macro"), ("dev score (out-of-sample)", "dev")]
    steps = len(THRESHOLDS) - 1

    def tx(t, x0):
        return x0 + (THRESHOLDS.index(t) if t in THRESHOLDS else min(range(len(THRESHOLDS)), key=lambda i: abs(THRESHOLDS[i] - t))) / steps * pw
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             '<text x="490" y="20" font-family="Helvetica,Arial,sans-serif" font-size="16" text-anchor="middle" font-weight="bold">'
             'Score against commit threshold, models trained without the scored group</text>']
    for idx, (title, key) in enumerate(panels):
        x0 = ml + idx * (pw + 40)
        values = [p[key] for k in sweep_data["curves"] for p in sweep_data["curves"][k]] + [sweep_data["rule"][key]]
        lo, hi = min(values) - 0.5, max(values) + 0.5

        def ty(v):
            return mt + ph - (v - lo) / (hi - lo) * ph
        parts.append(f'<text x="{x0 + pw / 2}" y="{mt - 8}" font-family="Helvetica,Arial,sans-serif" font-size="13" text-anchor="middle">{title}</text>')
        parts.append(f'<rect x="{x0}" y="{mt}" width="{pw}" height="{ph}" fill="none" stroke="#999"/>')
        for g in range(5):
            v = lo + (hi - lo) * g / 4
            parts.append(f'<line x1="{x0}" y1="{ty(v)}" x2="{x0 + pw}" y2="{ty(v)}" stroke="#eee"/>')
            parts.append(f'<text x="{x0 - 6}" y="{ty(v) + 4}" font-family="Helvetica,Arial,sans-serif" font-size="11" text-anchor="end">{v:.1f}</text>')
        for t in THRESHOLDS:
            parts.append(f'<text x="{tx(t, x0)}" y="{mt + ph + 16}" font-family="Helvetica,Arial,sans-serif" font-size="10" text-anchor="middle">{t}</text>')
        parts.append(f'<text x="{x0 + pw / 2}" y="{mt + ph + 36}" font-family="Helvetica,Arial,sans-serif" font-size="12" text-anchor="middle">commit threshold on P(correct)</text>')
        parts.append(f'<line x1="{x0}" y1="{ty(sweep_data["rule"][key])}" x2="{x0 + pw}" y2="{ty(sweep_data["rule"][key])}" stroke="black" stroke-dasharray="6 4" stroke-width="2"/>')
        parts.append(f'<line x1="{tx(p_star, x0)}" y1="{mt}" x2="{tx(p_star, x0)}" y2="{mt + ph}" stroke="#ff7f0e" stroke-dasharray="2 3" stroke-width="2"/>')
        for kind, pts in sweep_data["curves"].items():
            line = " ".join(f"{tx(p['threshold'], x0):.1f},{ty(p[key]):.1f}" for p in pts)
            parts.append(f'<polyline points="{line}" fill="none" stroke="{colours[kind]}" stroke-width="2.5"/>')
            for p in pts:
                parts.append(f'<circle cx="{tx(p["threshold"], x0):.1f}" cy="{ty(p[key]):.1f}" r="3" fill="{colours[kind]}"/>')
    ly = h - 14
    items = [("rule gate (current default)", "black", True)] + [(labels[k], colours[k], False) for k in sweep_data["curves"]] + \
            [(f"break-even {p_star:.3f}", "#ff7f0e", True)]
    x = 20
    for text, colour, dashed in items:
        dash = ' stroke-dasharray="4 3"' if dashed else ""
        parts.append(f'<line x1="{x}" y1="{ly - 4}" x2="{x + 22}" y2="{ly - 4}" stroke="{colour}" stroke-width="3"{dash}/>')
        parts.append(f'<text x="{x + 28}" y="{ly}" font-family="Helvetica,Arial,sans-serif" font-size="11">{text}</text>')
        x += 28 + 7 * len(text) + 14
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def to_png(svg, png):
    try:
        subprocess.run(["rsvg-convert", "-w", "1960", str(svg), "-o", str(png)], check=True)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def fmt(r):
    return f"{r['wrong']}/{r['commits']}, {r['score']:.1f}"


def write_reports(data, table, sweep_data, qual, real, final, folds):
    REPORTS.mkdir(exist_ok=True)
    macro = {k: statistics.mean(table[g][k]["score"] for g in G.GROUPS) for k in POLICIES}
    wrong = {k: sum(table[g][k]["wrong"] for g in G.GROUPS) for k in POLICIES}
    lines = ["# Commit gate comparison, leave-one-group-out", "",
             "Each held-out group is scored by models trained on the other five groups. Groups: dev (official), A, B, C, D, ADV (synthetic). "
             "A and B are limited to brief-like kinds. Cells are wrong commits / commits, then the unique-target official score.", "",
             "Break-even per fold: `p* = (P + w*r/n) / (P + w*(r+1)/n)` with P = wrong-commit penalty, w = earliness weight, n = mean request words, "
             "r = mean words still to come at commit under the rule gate, all measured on the training groups. "
             f"P = {evaluate.P_WRONG}, w = {evaluate.W_EARLY} are read from `evaluate.py`. Final fit: n = {final['mean_words']:.2f}, "
             f"r = {final['mean_early_words']:.2f}, p* = {final['p_star']:.4f}.", "",
             "| policy | " + " | ".join(G.GROUPS) + " | mean score | total wrong |", "|---|" + "---|" * (len(G.GROUPS) + 2)]
    for k in POLICIES:
        lines.append(f"| {k} | " + " | ".join(fmt(table[g][k]) for g in G.GROUPS) + f" | {macro[k]:.2f} | {wrong[k]} |")
    lines += ["", "## Paired dev difference against the rule gate (95% bootstrap, 2000 draws)", "",
              "| policy | dev score difference | 95% CI |", "|---|---|---|"]
    for k in POLICIES[1:]:
        d, lo, hi = paired_ci(table["dev"][k]["rows"], table["dev"]["rule"]["rows"])
        lines.append(f"| {k} | {d:+.2f} | {lo:+.2f} to {hi:+.2f} |")
    lines += ["", "## Calibration quality, in-sample against out-of-sample", "",
              "| model | Brier in-sample | Brier out-of-sample | log loss in-sample | log loss out-of-sample | moments |", "|---|---|---|---|---|---|"]
    for k, v in qual.items():
        lines.append(f"| {k} | {v['in_sample']['brier']:.4f} | {v['out_of_sample']['brier']:.4f} | {v['in_sample']['log_loss']:.4f} | "
                     f"{v['out_of_sample']['log_loss']:.4f} | {v['moments']} |")
    lines += ["", "Realised wrong rate among out-of-sample moments the model rated at or above p*:", ""]
    for k, v in real.items():
        lines.append(f"- {k}: {v['wrong']} wrong of {v['moments_above_threshold']} = {100 * v['wrong_rate']:.2f}% (p* implies a marginal rate near {100 * (1 - final['p_star']):.1f}%)")
    lines += ["", "## Threshold sweep", "",
              f"Selection rule fixed before the sweep was read: adopt a learned gate only if out-of-sample dev score is within {CRITERIA['dev_tolerance']} of the rule gate, "
              f"total wrong commits across the six groups are at most the rule gate's plus {CRITERIA['extra_wrong']}, and the six-group mean score improves by at least {CRITERIA['macro_gain']}.", "",
              f"Rule gate: dev {sweep_data['rule']['dev']:.2f}, mean {sweep_data['rule']['macro']:.2f}, wrong {sweep_data['rule']['wrong']}.", "",
              "| gate | threshold | dev | mean of six | total wrong | meets rule |", "|---|---|---|---|---|---|"]
    passing = []
    for kind, pts in sweep_data["curves"].items():
        for p in pts:
            lines.append(f"| {kind} | {p['threshold']} | {p['dev']:.2f} | {p['macro']:.2f} | {p['wrong']} | {'yes' if p['passes'] else 'no'} |")
            if p["passes"]:
                passing.append((kind, p))
    lines += ["", "Gates meeting the selection rule: " + (", ".join(f"{k} at {p['threshold']}" for k, p in passing) if passing else "none"), "",
              "![score against threshold](threshold_sweep.png)"]
    (REPORTS / "gate_comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    serial = {"final": {k: final[k] for k in ("p_star", "mean_words", "mean_early_words")}, "criteria": CRITERIA,
              "table": {g: {k: {x: table[g][k][x] for x in ("requests", "commits", "wrong", "score", "early_share")} for k in POLICIES} for g in G.GROUPS},
              "fold_p_star": {g: folds[g]["p_star"] for g in G.GROUPS}, "quality": qual, "realised": real,
              "sweep": sweep_data, "passing": [[k, p["threshold"]] for k, p in passing]}
    (REPORTS / "gate_comparison.json").write_text(json.dumps(serial, indent=1), encoding="utf-8")
    svg = REPORTS / "threshold_sweep.svg"
    render_svg(sweep_data, final["p_star"], svg)
    if to_png(svg, REPORTS / "threshold_sweep.png"):
        svg.unlink()
    return passing


def main():
    data = G.prepare()
    if "--check" in sys.argv:
        sys.exit(check(data))
    final = final_fit(data)
    _, folds = logo(data)
    table = run_logo(data, folds)
    sweep_data = sweep(data, folds)
    qual = quality(data, folds, final["models"])
    real = realised(data, folds)
    passing = write_reports(data, table, sweep_data, qual, real, final, folds)
    CALIBRATION.write_text(json.dumps(final, indent=1, sort_keys=True), encoding="utf-8")
    print("p_star", final["p_star"], "gates meeting the selection rule:", passing and [(k, p["threshold"]) for k, p in passing] or "none")


if __name__ == "__main__":
    main()
