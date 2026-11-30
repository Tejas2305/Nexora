import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nexora.agent import Agent
from app.faults import MODES, make_tools

HERE = Path(__file__).resolve().parent
WHY = {"pending": "waiting for the value to finish", "few_slots": "too few filters", "not_unique": "several products match",
       "incomplete_results": "results incomplete, will not commit", "hold": "HOLDING: correction detected",
       "lag": "waiting for a clean word", "ambiguous": "category ambiguous", "conflict": "conflicting filters",
       "unknown_entity": "unknown brand", "already_committed": "committed", "no_candidates": "search budget used",
       "committed": "COMMIT"}


def load_scenarios():
    return json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))


def title_of(pid):
    from search import load_catalogue
    for p in load_catalogue():
        if p["product_id"] == pid:
            return f"{p['title']} | size {p['size'] or '-'} | Rs {p['price']}"
    return ""


def play(text, inject="none", target=None, delay=0.0, out=sys.stdout):
    tools = make_tools(inject)
    agent = Agent(tools)
    agent.start("demo")
    first = None
    words = text.split()
    for i, word in enumerate(words, 1):
        step = agent.observe(word) or {}
        status = WHY.get(step.get("reason"), step.get("reason") or "")
        cands = step.get("candidates")
        line = f"{i:>2}  {word:<14} candidates {cands if cands is not None else '-':>4}   {status}"
        if step.get("commit"):
            first = first or i
            line += f"   >>> {step['commit']}  {title_of(step['commit'])}"
        print(line, file=out, flush=True)
        if delay:
            time.sleep(delay)
    final = agent.finish()
    verdict = ""
    if target is not None:
        verdict = "   MATCHES ground truth" if final == target else f"   DOES NOT MATCH ground truth {target}"
    early = f"first commit at word {first} of {len(words)}" if first else "no early commit"
    print(f"\nfinal {final}  {title_of(final)}{verdict}", file=out)
    print(f"{early}   searches {tools.searches}   {agent.report()['rezolve']}   counters {agent.report()['counters'] or 'none'}"
          + (f"   injected faults {tools.injected}" if inject != "none" else ""), file=out)
    return {"final": final, "first": first, "words": len(words), "searches": tools.searches, "report": agent.report()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="*")
    ap.add_argument("--scenario", help="id from scenarios.json")
    ap.add_argument("--inject", choices=MODES, default="none")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args()
    delay = 0.0 if args.fast else 0.35
    if args.text:
        play(" ".join(args.text), args.inject, None, delay)
        return
    scenarios = load_scenarios()
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] == args.scenario]
        if not scenarios:
            sys.exit("unknown scenario")
    for n, s in enumerate(scenarios, 1):
        print(f"\n=== {n}. {s['title']}" + (f"  [fault: {s['inject']}]" if s["inject"] != "none" else ""))
        print(f"    {s['note']}")
        print(f"    \"{s['text']}\"\n")
        play(s["text"], s["inject"], s["target"], delay)


if __name__ == "__main__":
    main()
