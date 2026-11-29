import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import results_table as T
import run as R
import sweep as S

NAMES = ["HW", "HWfit", "HWtest"]
OUT = HERE.parent / "reports"


def failures(name, settings):
    reqs = S.load_set(name)
    rows, events, _ = R.run_set(reqs, settings)
    bad = []
    for r in rows:
        if not r["correct"] or r["wrong_commits"]:
            bad.append({"id": r["id"], "final_correct": bool(r["correct"]), "wrong_commits": r["wrong_commits"]})
    return bad


def snapshot():
    out = {}
    for name in NAMES:
        for label, settings in (("strict", {}), ("lenient", {"strict_clean": False})):
            m = T.measure(name, settings)
            m.pop("scores")
            m["failures"] = failures(name, settings)
            out[f"{name}/{label}"] = m
    return out


def describe():
    import collections
    import evaluate
    from search import search
    import handwritten_split
    rows, _, _ = handwritten_split.load()
    dev = [json.loads(line) for line in open(HERE.parent / "dev.jsonl", encoding="utf-8") if line.strip()]
    tags = collections.Counter(t for r in rows for t in r["tags"])
    unresolved = 0
    for r in rows:
        filters = {k: v for k, v in r["filters"].items() if v is not None}
        if [h["product_id"] for h in search("", filters, k=5000)] != [r["target"]]:
            unresolved += 1
    overlap = len({r["text"] for r in rows} & {r["text"] for r in dev})
    lines = [f"requests {len(rows)}", f"mean words {sum(len(r['words']) for r in rows) / len(rows):.2f} (dev {sum(len(r['words']) for r in dev) / len(dev):.2f})",
             "tags " + ", ".join(f"{k} {v}" for k, v in sorted(tags.items())) + f", untagged {sum(1 for r in rows if not r['tags'])}",
             f"requests whose filters do not resolve to exactly the target: {unresolved}", f"texts shared with dev: {overlap}"]
    text = "\n".join(lines) + "\n"
    (OUT / "handwritten_describe.md").write_text(text, encoding="utf-8")
    print(text)


def main():
    if "--describe" in sys.argv:
        describe()
        return
    if "--save-before" in sys.argv:
        (OUT / "handwritten_before.json").write_text(json.dumps(snapshot(), indent=1), encoding="utf-8")
        print("saved before snapshot")
        return
    before = json.loads((OUT / "handwritten_before.json").read_text(encoding="utf-8"))
    after = snapshot()
    (OUT / "handwritten_after.json").write_text(json.dumps(after, indent=1), encoding="utf-8")
    lines = ["| set | arm | requests | wrong commits | wrong finals | score before | score after | accuracy before | accuracy after |", "|---|---|---|---|---|---|---|---|---|"]
    for key in before:
        b, a = before[key], after[key]
        name, arm = key.split("/")
        lines.append(f"| {name} | {arm} | {a['requests']} | {b['wrong']} to {a['wrong']} | "
                     f"{sum(1 for f in b['failures'] if not f['final_correct'])} to {sum(1 for f in a['failures'] if not f['final_correct'])} | "
                     f"{b['score']:.1f} ({b['score_ci'][0]:.1f} to {b['score_ci'][1]:.1f}) | {a['score']:.1f} ({a['score_ci'][0]:.1f} to {a['score_ci'][1]:.1f}) | "
                     f"{b['accuracy']:.3f} | {a['accuracy']:.3f} |")
    text = "\n".join(lines) + "\n"
    (OUT / "handwritten_split.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
