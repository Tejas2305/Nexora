import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from nexora import agent as A
import evaluate
import sweep as S


def main():
    lines = ["| group | finish() searches, max | finish() searches, mean | per-request searches, max | per-request searches, mean |", "|---|---|---|---|---|",]
    for name in ["dev", "A", "B", "C", "D", "ADV"]:
        tools = evaluate.Tools()
        agent = A.Agent(tools)
        fin, tot = [], []
        for req in S.load_set(name):
            tools.searches = 0
            agent.start(req["id"])
            for word in req["words"]:
                agent.observe(word)
            before = tools.searches
            agent.finish()
            fin.append(tools.searches - before)
            tot.append(tools.searches)
        lines.append(f"| {name} | {max(fin)} | {sum(fin) / len(fin):.3f} | {max(tot)} | {sum(tot) / len(tot):.3f} |")
    text = "\n".join(lines) + f"\n\nProven upper bound for finish(): {A.MAX_FINISH_SEARCHES} searches.\n"
    (HERE.parent / "reports" / "finish_cost.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
