import sys
import threading
import trace
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODULES = ["nexora/agent.py", "nexora/word_parser.py", "nexora/candidates.py", "nexora/policy.py", "nexora/gate.py", "nexora/nlu.py",
           "nexora/normalise.py", "nexora/rezolve.py", "app/server.py"]


def main():
    sys.path.insert(0, str(ROOT))
    tracer = trace.Trace(count=1, trace=0, ignoredirs=[sys.prefix, sys.exec_prefix])
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    threading.settrace(tracer.globaltrace)
    result = tracer.runfunc(lambda: unittest.TextTestRunner(verbosity=0).run(suite))
    counts = tracer.results().counts
    lines = ["# Test coverage (line coverage via the standard-library trace module)", "",
             f"Tests run: {result.testsRun}, failures: {len(result.failures)}, errors: {len(result.errors)}", "",
             "| module | executable lines | executed | coverage |", "|---|---|---|---|"]
    for name in MODULES:
        path = str(ROOT / name)
        executable = set(trace._find_executable_linenos(path))
        hit = {ln for (fn, ln), n in counts.items() if fn == path and n}
        covered = len(executable & hit)
        lines.append(f"| {name} | {len(executable)} | {covered} | {100 * covered / max(1, len(executable)):.0f}% |")
    (ROOT / "reports" / "coverage.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
