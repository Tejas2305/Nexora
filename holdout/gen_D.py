import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen

gen.OPEN = ["kindly find", "could you pull up", "i am after", "wanna grab", "help me get", "do you stock", "any luck with",
            "would like", "be a dear and find"]
gen.TAIL = ["", "", "whenever you get a chance", "no rush at all", "just browsing really", "it is a surprise", "my budget is tight",
            "do let me know", "kindly confirm stock", "for tonight's party", "mujhe jaldi chahiye", "bas yehi chahiye",
            "any discount available", "cash on delivery", "deliver to Pune"]
gen.CUES = ["oh shoot,", "no hang on,", "back up,", "disregard that,", "let me reword,", "my fingers slipped,", "fix that:",
            "rewind,", "I take that back,", "nope,", "erase that,", "bad typing,", "ignore the last bit,", "mind change,"]
gen.HI_CUES = ["arre galti se,", "nahin yaar,", "ruko ruko,", "chod do,"]
KINDS = {"plain": 300, "late_category": 100, "brand_correction": 60, "size_correction": 60, "budget_correction": 60, "last_moment": 60, "hinglish": 80}
rows = []
for ki, (kind, n) in enumerate(KINDS.items()):
    g = gen.G(6000 + ki)
    i = 0
    guard = 0
    while sum(1 for x in rows if x["kind"] == kind) < n and guard < n * 50:
        guard += 1
        rec = gen.gen_kind(g, kind, i, 6000 + ki)
        if rec:
            rec["id"] = "d" + rec["id"]
            rows.append(rec)
            i += 1
with open(HERE / "data" / "fresh_D.jsonl", "w", encoding="utf-8") as fh:
    for r in rows:
        fh.write(json.dumps(r) + "\n")
print(len(rows), "requests")
