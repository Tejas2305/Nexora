import sys
import time

from agent import Agent
from evaluate import Tools


def main():
    text = " ".join(sys.argv[1:]) or "hi, I want black Pacevo running shoes size nine under four thousand please"
    delay = 0.35
    tools = Tools()
    agent = Agent(tools)
    agent.start("demo")
    shown = None
    for i, word in enumerate(text.split(), 1):
        out = agent.observe(word) or {}
        line = f"{i:>2}  {word:<14} filters={out.get('filters')}  conf={out.get('confidence', 0):.2f}"
        if out.get("commit"):
            shown = out["commit"]
            line += f"   >>> COMMIT {shown}"
        print(line)
        time.sleep(delay)
    final = agent.finish()
    print(f"\nfinal answer {final}   searches {tools.searches}   early commit {'yes' if shown == final else 'no'}")
    print(agent.report())


if __name__ == "__main__":
    main()
