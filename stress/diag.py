"""Where does the final parse disagree with the gold filters?   python stress/diag.py stress/pool_2000.jsonl"""
import collections, json, sys
sys.path.insert(0, ".")
from nexora.agent import Agent
from evaluate import Tools

rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
ag = Agent(Tools())
miss = collections.Counter(); ex = collections.defaultdict(list)
for r in rows:
    ag.start(r["id"])
    for w in r["words"]:
        ag.observe(w)
    st = ag.parser.final_state()
    f = st.filters()
    g = {k: v for k, v in r["filters"].items() if v is not None}
    for k in set(f) | set(g):
        if str(f.get(k)).lower() != str(g.get(k)).lower():
            for t in (r["tags"] or ["plain"]):
                miss[(k, t)] += 1
            ex[k].append((r["text"], f.get(k), g.get(k)))
    gx = {k: set(v) for k, v in (r.get("excluded") or {}).items()}
    sx = {k: {x.lower() for x in v} for k, v in st.excluded.items()}
    if gx != sx:
        miss[("excluded", "any")] += 1
        ex["excluded"].append((r["text"], sx, gx))
tot = collections.Counter()
for (k, t), c in miss.items():
    tot[k] += c
print("slot mismatches (counts per tag-occurrence):", dict(tot))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
for k, lst in ex.items():
    print(f"\n== {k}: {len(lst)}")
    for t in lst[:n]:
        print("  ", t)
