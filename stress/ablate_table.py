"""What does each part of the situation table contribute?   python stress/ablate_table.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import evaluate as ev  # noqa: E402
import regress  # noqa: E402
from nexora.agent import Agent, SITUATIONS  # noqa: E402
from nexora.gate import TableGate  # noqa: E402

table = {k: v["safe"] for k, v in json.loads(SITUATIONS.read_text(encoding="utf-8"))["table"].items()}
safe = [k for k, v in table.items() if v]
VARIANTS = {"no table": None,
            "late only": {k: True for k in safe if "/late/" in k},
            "after-correction only": {k: True for k in safe if "/late/" not in k},
            "both (current)": {k: True for k in safe}}
SETS = sys.argv[1].split(",") if len(sys.argv) > 1 else list(regress.SETS)
print(f"safe situations: {len(safe)}")
print(f"{'variant':24}" + "".join(f"{s:>14}" for s in SETS))
for name, tab in VARIANTS.items():
    cells = []
    for s in SETS:
        reqs = regress.load(regress.SETS[s])
        make = (lambda t: Agent(t, situation_table=False)) if tab is None else (lambda t, tab=tab: Agent(t, policy=TableGate(tab)))
        res, _ = ev.run(make, reqs)
        sm = ev.summarise(res)
        cells.append(f"{sm['score']:5.1f}/{sm['wrong_commits']:>3}w")
    print(f"{name:24}" + "".join(f"{c:>14}" for c in cells))
