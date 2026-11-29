import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen

NEW_CUES = ["um no,", "wait wait,", "let me fix that,", "I typed that wrong,", "strike that,", "erm no,", "ooh sorry,",
            "whoa wrong one,", "change of plan,", "forget that one,", "different one:", "no scratch that,", "better yet,",
            "swap that for", "hmm change it to", "oh dear, I mean", "uh-huh no,", "belay that,", "on reflection,", "pardon me,"]
NEW_HI = ["arre nahi,", "ek minute,", "chhodo,", "dobara bolta hu,", "oho,"]
gen.CUES = NEW_CUES
gen.HI_CUES = NEW_HI
KINDS = {"brand_correction": 90, "size_correction": 90, "budget_correction": 90, "last_moment": 90}
rows = []
for ki, (kind, n) in enumerate(KINDS.items()):
    g = gen.G(7000 + ki)
    i = 0
    guard = 0
    while sum(1 for x in rows if x["kind"] == kind) < n and guard < n * 50:
        guard += 1
        rec = gen.gen_kind(g, kind, i, 7000 + ki)
        if rec:
            rec["id"] = "c" + rec["id"]
            rows.append(rec)
            i += 1
with open(HERE / "data" / "cues_C.jsonl", "w", encoding="utf-8") as fh:
    for r in rows:
        fh.write(json.dumps(r) + "\n")
print(len(rows), "requests; cue phrases used:", len(NEW_CUES) + len(NEW_HI))
