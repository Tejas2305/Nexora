import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
code = Path(sys.argv[1]).resolve()
label = sys.argv[2]
sys.path.insert(0, str(code))
import agent as A
import evaluate
from nlu import Lexicon, parse

LEX = Lexicon()
CASES = [
    ("contradictory", "Red shoes, but not red."),
    ("contradictory", "red running shoes but not red size 9"),
    ("contradictory", "Under 1000 and above 5000 black Pacevo sneakers size 9"),
    ("contradictory", "black Pacevo sneakers size 9 under 1000 and above 5000"),
    ("contradictory", "Nike, but no Nike."),
    ("contradictory", "Pacevo sneakers but no Pacevo size 9 black"),
    ("contradictory", "black white Pacevo sneakers size 9 under 4000"),
    ("contradictory", "black Pacevo Urbanyx sneakers size 9 under 4000"),
    ("contradictory", "black Pacevo sneakers size 9 size 10 under 4000"),
    ("contradictory", "Pacevo running shoes and sandals black size 9 under 4000"),
    ("no such brand", "Nike running shoes black size 9"),
    ("no such brand", "black running shoes by Adidas size 9 under 4000"),
    ("no such brand", "I want Puma hoodie grey size M"),
    ("no such brand", "black Reebok sneakers size 9"),
    ("no such brand", "from Zara black dress size M under 3000"),
    ("no such brand", "Levis blue jeans waist 32 under 3000"),
    ("no such category", "black Pacevo umbrella under 1000"),
    ("no such category", "Pacevo laptop black"),
    ("no such category", "black Pacevo perfume under 2000"),
    ("no such category", "red Urbanyx socks size M under 500"),
    ("no such category", "blue Mehrin saree size M under 3000"),
    ("no such category", "black Pacevo belt under 1000"),
    ("unsatisfiable budget", "black Pacevo running shoes size 9 under 50"),
    ("unsatisfiable budget", "Mehrin yellow dress size L under 100"),
    ("unsatisfiable budget", "Tanaro red dress size M under 10 rupees"),
    ("unsatisfiable budget", "Urbanyx olive jacket size L below 200"),
    ("no such size", "black Pacevo running shoes size 14 under 4000"),
    ("no such size", "black Pacevo sneakers size 2 under 4000"),
    ("no such size", "Urbanyx jeans waist 44"),
]


def controls():
    import json
    out = []
    for line in open(code / "dev.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r["tags"]:
            continue
        commits, _, _ = run(" ".join(r["words"]))
        if commits and commits[0][0] < len(r["words"]):
            out.append(("CONTROL (real dev request, should commit)", " ".join(r["words"])))
        if len(out) == 4:
            break
    return out


def run(text):
    tools = evaluate.Tools()
    a = A.Agent(tools)
    a.start("x")
    commits = []
    for i, w in enumerate(text.split(), 1):
        o = a.observe(w) or {}
        if o.get("commit"):
            commits.append((i, o["commit"]))
    final = a.finish()
    return commits, final, parse(text.split(), LEX)


CASES = CASES + controls()
rows = []
for group, text in CASES:
    commits, final, st = run(text)
    control = group.startswith("CONTROL")
    ok = bool(commits) if control else not commits
    rows.append((group, text, commits, final, st, ok))
print(f"## {label}")
print("| group | request | commits emitted | final answer returned | parsed constraints | result |")
print("|---|---|---|---|---|---|")
for group, text, commits, final, st, ok in rows:
    f = dict(st.filters())
    if st.excluded:
        f["excluded"] = {k: sorted(v) for k, v in st.excluded.items()}
    print(f"| {group} | {text} | {commits[0][1] + ' @' + str(commits[0][0]) if commits else 'none'} | {final or 'none'} | {f} | {'ok' if ok else '**FAIL**'} |")
bad = [r for r in rows if not r[5] and not r[0].startswith("CONTROL")]
ctrl_bad = [r for r in rows if not r[5] and r[0].startswith("CONTROL")]
n = len([r for r in rows if not r[0].startswith("CONTROL")])
near = sum(1 for r in rows if not r[0].startswith("CONTROL") and r[3])
print(f"\nImpossible or contradictory requests that still produced a commit: {len(bad)} of {n}. Final answer still returned (near-match): {near} of {n}. Controls that failed to commit: {len(ctrl_bad)} of 4.")
