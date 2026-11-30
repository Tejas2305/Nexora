import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import sweep as S
from nexora import agent as agent_mod
import evaluate

NAMES = ["dev", "A", "B", "C", "D", "ADV", "HWfit", "HWtest"]


def fingerprint(agent_factory=None):
    out = {}
    for name in NAMES:
        reqs = S.load_set(name)
        tools = evaluate.Tools()
        agent = (agent_factory or agent_mod.Agent)(tools)
        digest = hashlib.sha256()
        commits = wrong = 0
        for req in reqs:
            tools.searches = 0
            agent.start(req["id"])
            sat = set(req["satisfying"])
            got = []
            for t, word in enumerate(req["words"], 1):
                o = agent.observe(word) or {}
                if o.get("commit"):
                    got.append((t, o["commit"]))
            final = agent.finish()
            commits += len(got)
            wrong += sum(1 for _, p in got if p not in sat)
            digest.update(json.dumps([req["id"], got, final, tools.searches]).encode())
        out[name] = {"requests": len(reqs), "commits": commits, "wrong": wrong, "digest": digest.hexdigest()[:16]}
    return out


if __name__ == "__main__":
    result = fingerprint()
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if len(sys.argv) > 1 and sys.argv[1] == "save":
        target.write_text(json.dumps(result, indent=1), encoding="utf-8")
        print("saved", {k: (v["commits"], v["wrong"], v["digest"]) for k, v in result.items()})
    elif len(sys.argv) > 1 and sys.argv[1] == "compare":
        base = json.loads(target.read_text(encoding="utf-8"))
        shared = [k for k in NAMES if k in base]
        bad = [k for k in shared if base[k] != result[k]]
        print(f"IDENTICAL on all {len(shared)} groups in the baseline ({', '.join(shared)})" if not bad
              else f"DIFFERENT on {bad}: {[(k, base[k], result[k]) for k in bad]}")
        sys.exit(1 if bad else 0)
    else:
        print(json.dumps(result, indent=1))
