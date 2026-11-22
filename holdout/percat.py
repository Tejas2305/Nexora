import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import run as R

reqs = R.load(Path(sys.argv[1]))
by = {r["id"]: r for r in reqs}
rows, events, _ = R.run_set(reqs)
cat = defaultdict(lambda: {"uniq": 0, "correct": 0, "commits": 0, "wrong": 0})
for row in rows:
    c = by[row["id"]]["constraints"].get("category") or "(ambiguous or none)"
    if row["truth"] == "unique":
        cat[c]["uniq"] += 1
        cat[c]["correct"] += int(row["correct"])
for e in events:
    c = by[e["id"]]["constraints"].get("category") or "(ambiguous or none)"
    cat[c]["commits"] += 1
    cat[c]["wrong"] += int(not e["satisfies_final"] and e["kind"] in R.BRIEF_LIKE)
dest = HERE.parent.parent / "reports" / "holdout" if HERE.parent.name == "candidate" else HERE.parent / "reports" / "holdout"
(dest / f"{Path(sys.argv[1]).stem}_{sys.argv[2]}_bycat.json").write_text(json.dumps(cat), encoding="utf-8")
