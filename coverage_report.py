import sys
import threading
import trace
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULES = ["agent.py", "nlu.py", "llm.py", "server.py", "rezolve.py"]


def main():
    sys.path.insert(0, str(HERE))
    tracer = trace.Trace(count=1, trace=0, ignoredirs=[sys.prefix, sys.exec_prefix])
    suite = unittest.defaultTestLoader.discover(str(HERE / "tests"))
    threading.settrace(tracer.globaltrace)
    result = tracer.runfunc(lambda: unittest.TextTestRunner(verbosity=0).run(suite))
    counts = tracer.results().counts
    lines = ["# Test coverage (line coverage via the standard-library trace module)", "",
             f"Tests run: {result.testsRun}, failures: {len(result.failures)}, errors: {len(result.errors)}", "",
             "| module | executable lines | executed | coverage |", "|---|---|---|---|"]
    for name in MODULES:
        path = str(HERE / name)
        executable = set(trace._find_executable_linenos(path))
        hit = {ln for (fn, ln), n in counts.items() if fn == path and n}
        covered = len(executable & hit)
        lines.append(f"| {name} | {len(executable)} | {covered} | {100 * covered / max(1, len(executable)):.0f}% |")
    (HERE / "reports" / "coverage.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
