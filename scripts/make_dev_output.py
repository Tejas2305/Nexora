"""Write results/dev_output.txt: official scorer summary plus one readable line per dev request.
    python scripts/make_dev_output.py"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
log = ROOT / "results_dev.jsonl"
run = subprocess.run([sys.executable, "evaluate.py", "--agent", "agent.py", "--log", str(log)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
reqs = {}
for line in open(ROOT / "dev.jsonl", encoding="utf-8"):
    r = json.loads(line)
    reqs[r["id"]] = r
out = ["NEXORA: output on the public dev set (dev.jsonl, 300 requests)",
       "Reproduce: python3 evaluate.py --agent agent.py --log results_dev.jsonl", "", "=== Official scorer output ===", run.stdout.strip(), "",
       "=== Per request ===  id | words | commit word (of n) | words early | product | right? | wrong commits | score", ""]
for line in open(log, encoding="utf-8"):
    r = json.loads(line)
    n = r["words"]
    commits = r.get("commits") or []
    first = commits[0] if commits else None
    when = f"word {first[0]} of {n}" if first else "no early commit"
    pid = commits[-1][1] if commits else r.get("final", "")
    out.append(f"{r['id']} | {' '.join(reqs[r['id']]['words'])} | {when} | early {r.get('early_words', 0)} | {pid} | {'right' if r.get('correct') else 'WRONG'} | wrong commits {r.get('wrong_commits', 0)} | {r.get('score', 0):.3f}")
(ROOT / "results" / "dev_output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("wrote results/dev_output.txt", len(out), "lines")
