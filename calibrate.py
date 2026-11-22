import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import agent as agent_mod
from evaluate import Tools

HERE = Path(__file__).resolve().parent
SEEDS = list(range(21, 31))


def load(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def collect(requests, table):
    cls = agent_mod.Agent
    saved = (cls.COMMIT_THRESHOLD, cls.COLLECT)
    try:
        cls.COMMIT_THRESHOLD = 0.0
        cls.COLLECT = []
        tools = Tools()
        a = cls(tools)
        a.calibration = {}
        for req in requests:
            cls.COLLECT.clear()
            a.start(req["id"])
            for word in req["words"]:
                a.observe(word)
            for feat, pid in cls.COLLECT:
                row = table[feat]
                row[1] += 1
                row[0] += int(pid == req["target"])
    finally:
        cls.COMMIT_THRESHOLD, cls.COLLECT = saved


def main():
    table = defaultdict(lambda: [0, 0])
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            out = Path(tmp) / f"s{seed}.jsonl"
            subprocess.run([sys.executable, str(HERE / "synth.py"), str(seed), str(out)], check=True)
            collect(load(out), table)
    with open(HERE / "calibration.json", "w", encoding="utf-8") as fh:
        json.dump(table, fh, indent=1, sort_keys=True)
    print(f"{'bucket':34} right/total  calibrated p")
    for feat, (r, t) in sorted(table.items(), key=lambda kv: -kv[1][1]):
        print(f"{feat:34} {r:>5}/{t:<6} {(r + 1) / (t + 2):.4f}")


if __name__ == "__main__":
    main()
