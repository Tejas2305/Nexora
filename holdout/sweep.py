import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import run as R

SETS = {
    "dev": None,
    "A": HERE / "data" / "diag_A.jsonl",
    "B": HERE / "data" / "final_B.jsonl",
    "C": HERE / "data" / "cues_C.jsonl",
    "D": HERE / "data" / "fresh_D.jsonl",
    "ADV": HERE / "data" / "adversarial.jsonl",
}


def load_dev():
    out = []
    for line in open(HERE.parent / "dev.jsonl", encoding="utf-8"):
        if not line.strip():
            continue
        d = json.loads(line)
        out.append({"id": d["id"], "kind": "plain", "text": d["text"], "words": d["words"], "seed": 0,
                    "constraints": d["filters"], "satisfying": [d["target"]], "n_satisfying": 1, "indeterminate": False,
                    "target": d["target"], "edit_start": None, "note": "", "tags": d["tags"]})
    return out


def as_record(d):
    return {"id": d["id"], "kind": "plain", "text": d["text"], "words": d["words"], "seed": 0,
            "constraints": d["filters"], "satisfying": [d["target"]], "n_satisfying": 1, "indeterminate": False,
            "target": d["target"], "edit_start": None, "note": "", "tags": d["tags"]}


def load_set(name):
    if name in ("HW", "HWfit", "HWtest"):
        import handwritten_split as H
        everything, fit, test = H.load()
        return [as_record(d) for d in {"HW": everything, "HWfit": fit, "HWtest": test}[name]]
    return load_dev() if name == "dev" else R.load(SETS[name])


def measure(reqs, overrides, brief_only):
    rows, events, _ = R.run_set(reqs, overrides)
    scope = [e for e in events if e["kind"] in R.BRIEF_LIKE] if brief_only else events
    wrong = [e for e in scope if not e["satisfies_final"]]
    uniq = [r for r in rows if r["truth"] == "unique"]
    by_kind = {}
    for kind in sorted({r["kind"] for r in rows}):
        ke = [e for e in scope if e["kind"] == kind]
        by_kind[kind] = [sum(1 for e in ke if not e["satisfies_final"]), len(ke)]
    return {
        "requests": len(rows), "commits": len(scope), "wrong": len(wrong),
        "wrong_rate": len(wrong) / max(1, len(scope)),
        "score": 100 * sum(r["score"] for r in uniq) / len(uniq) if uniq else None,
        "accuracy": sum(r["correct"] for r in uniq) / len(uniq) if uniq else None,
        "earliness": statistics.mean(r["early_share"] for r in uniq) if uniq else None,
        "by_kind": by_kind,
    }


def configs():
    return [("strict + lexicon (default)", {}),
            ("lenient + lexicon", {"strict_clean": False}),
            ("strict, no lexicon", {"cue_lexicon": False}),
            ("lenient, no lexicon", {"strict_clean": False, "cue_lexicon": False})]


def main():
    names = sys.argv[1].split(",") if len(sys.argv) > 1 else list(SETS)
    data = {n: load_set(n) for n in names}
    results = []
    for label, ov in configs():
        row = {"config": label, "overrides": ov}
        for n, reqs in data.items():
            row[n] = measure(reqs, ov, n in ("A", "B"))
        results.append(row)
        print(label, {n: (row[n]["wrong"], row[n]["commits"], round(row[n]["score"], 1)) for n in names}, flush=True)
    out = HERE.parent / "reports" / "correction_ablation.json"
    out.write_text(json.dumps(results, indent=1), encoding="utf-8")
    lines = ["| config | " + " | ".join(f"{n}: wrong/commits, score" for n in names) + " |",
             "|---|" + "---|" * len(names)]
    for row in results:
        cells = [f"{row[n]['wrong']}/{row[n]['commits']}, {row[n]['score']:.1f}" for n in names]
        lines.append(f"| {row['config']} | " + " | ".join(cells) + " |")
    (HERE.parent / "reports" / "correction_ablation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
