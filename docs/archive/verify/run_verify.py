import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
code = Path(sys.argv[1]).resolve()
label = sys.argv[2]
sys.path.insert(0, str(code))
sys.path.insert(0, str(code / "holdout"))
import agent as A
import run as R

OUT = HERE.parent / "reports" / "verify"
OUT.mkdir(parents=True, exist_ok=True)


def configs():
    if hasattr(A.Agent, "STRICT_CLEAN"):
        return [("strict", {"STRICT_CLEAN": True}), ("lenient", {"STRICT_CLEAN": False}),
                ("strict_nofast", {"STRICT_CLEAN": True, "FAST_SLOTS": ()}), ("lenient_nofast", {"STRICT_CLEAN": False, "FAST_SLOTS": ()})]
    return [("default", {})]


def per_request(reqs, rows, events):
    by_req = {}
    for e in events:
        by_req.setdefault(e["id"], []).append(e)
    out = []
    for req, row in zip(reqs, rows):
        ev = by_req.get(req["id"], [])
        out.append({"id": req["id"], "kind": req["kind"], "truth": row["truth"], "n_words": row["n_words"],
                    "first_commit": row["first_commit"], "n_commits": len(ev),
                    "wrong_commits": sum(1 for e in ev if not e["satisfies_final"]),
                    "first_commit_ok": bool(ev and ev[0]["satisfies_final"]),
                    "final_valid": row["final_valid"], "searches": row["searches"],
                    "score": row.get("score"), "early_share": row.get("early_share"), "correct": row.get("correct")})
    return out


for path in sys.argv[3:]:
    reqs = R.load(Path(path))
    result = {}
    for name, ov in configs():
        rows, events, pw = R.run_set(reqs, ov)
        ms = sorted(pw)
        result[name] = {"rows": per_request(reqs, rows, events), "ms_mean": 1000 * sum(pw) / len(pw), "ms_p95": 1000 * ms[int(.95 * (len(ms) - 1))]}
    stem = Path(path).stem
    (OUT / f"{label}_{stem}.json").write_text(json.dumps(result), encoding="utf-8")
    print(label, stem, {k: sum(r["wrong_commits"] for r in v["rows"]) for k, v in result.items()}, "wrong commits")
