import json
import os
import random
import socket
import sys
import statistics
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nexora import candidates as cand
import evaluate
from nexora.agent import Agent
from nexora.config import AgentConfig
from app import openapi
from app.faults import MODES, make_tools

HERE = Path(__file__).resolve().parent
MAX_SESSIONS = 200
SESSION_TTL = 900.0
MAX_WORD_CHARS = 200
MAX_BODY_BYTES = 65536
MAX_DRAIN_BYTES = 1 << 20
MAX_WORDS = 200
MAX_JOBS = 8
LOCK = threading.RLock()
PAGE_PATH = HERE / "ui.html"
WEB_DIST = HERE.parent / "web" / "dist"
SWAGGER_DIR = HERE / "swagger"
SWAGGER_FILES = {"swagger-ui.css": "text/css; charset=utf-8", "swagger-ui-bundle.js": "text/javascript; charset=utf-8",
                 "favicon-32x32.png": "image/png"}
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".json": "application/json", ".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg",
        ".svg": "image/svg+xml", ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8"}
CATALOGUE = None
CATALOGUE_LIST = None

# The sets the Benchmark tab can score. Each must have words and a target per request.
DATASETS = {
    "dev": ("dev.jsonl", "Official dev set", "The organisers' 300 requests. Same file evaluate.py scores by default."),
    "handwritten": ("holdout/data/handwritten.jsonl", "Hand-authored set", "500 templated requests written by one author, none from dev."),
    "adversarial": ("holdout/data/adversarial.jsonl", "Adversarial corrections", "120 tricky corrections: new cues, reversals, negate-then-replace, Hinglish."),
    "cues": ("holdout/data/cues_C.jsonl", "Unseen correction cues", "360 requests with correction phrases the parser was not written for."),
    "fresh": ("holdout/data/fresh_D.jsonl", "Fresh generator D", "720 requests from a generator written after the agent was frozen."),
}


def page():
    # Read on every request so edits to ui.html show without a restart.
    return PAGE_PATH.read_bytes()


def catalogue():
    global CATALOGUE, CATALOGUE_LIST
    if CATALOGUE is None:
        from search import load_catalogue
        CATALOGUE_LIST = load_catalogue()
        CATALOGUE = {p["product_id"]: p for p in CATALOGUE_LIST}
    return CATALOGUE


def title_of(pid):
    p = catalogue().get(pid)
    return f"{p['title']} | size {p['size'] or '-'} | Rs {p['price']}" if p else None


def matching_ids(filters, excluded, category_any=None):
    """Every catalogue product that passes the filters and exclusions, cheapest first. For display only."""
    if not filters and not excluded and not category_any:
        return None
    catalogue()
    hits = [p for p in CATALOGUE_LIST if cand.matches(p, filters)]
    hits = cand.within_options(cand.apply_exclusions(hits, excluded), category_any)
    hits.sort(key=lambda p: (p["price"], p["product_id"]))
    return [p["product_id"] for p in hits]


def final_check(agent, final):
    """Which of the shopper's final filters the final answer breaks (empty when it satisfies all)."""
    st = agent.parser.final_state()
    filters = st.filters()
    p = catalogue().get(final)
    broken = [k for k, v in filters.items() if p is not None and not cand.matches(p, {k: v})]
    if st.category_options and p is not None and not cand.within_options([p], st.category_options):
        broken.append("category")
    filters = dict(filters)
    if st.category_options:
        filters["category"] = " or ".join(st.category_options)
    return {"final_filters": filters, "final_excluded": {k: sorted(v) for k, v in st.excluded.items()},
            "mismatch": broken}


def run(text, inject="none", words=None, max_searches=None):
    tools = make_tools(inject)
    agent = Agent(tools, **({"max_searches": max_searches} if max_searches else {}))
    agent.start("ui")
    steps, first = [], None
    words = words if words is not None else text.split()
    for i, word in enumerate(words, 1):
        out = agent.observe(word) or {}
        commit = out.get("commit")
        if commit and first is None:
            first = i
        steps.append(step_of(agent, word, out))
    final = agent.finish()
    n = len(steps)
    out = {"steps": steps, "final": final, "final_title": title_of(final), "searches": tools.searches,
           "words": n, "first_commit": first, "words_saved": (n - first) if first else 0,
           "inject": inject, "injected": getattr(tools, "injected", 0), "report": agent.report(),
           "max_searches": agent.cfg.max_searches}
    out.update(final_check(agent, final))
    return out


SESSIONS = {}


def _evict(now):
    expired = [k for k, v in SESSIONS.items() if now - v[2] > SESSION_TTL]
    for k in expired:
        del SESSIONS[k]
    while len(SESSIONS) >= MAX_SESSIONS:
        oldest = min(SESSIONS, key=lambda k: SESSIONS[k][2])
        del SESSIONS[oldest]


def step_of(agent, word, out):
    commit = out.get("commit")
    filters = out.get("filters", {})
    excluded = out.get("excluded", {})
    any_cat = out.get("category_any")
    shown = dict(filters)
    if any_cat:
        shown["category"] = " or ".join(any_cat)
    return {"i": agent.version, "word": word, "filters": shown,
            "predicted": out.get("predicted", {}), "excluded": excluded,
            "confidence": out.get("confidence", 0), "commit": commit,
            "commit_title": title_of(commit) if commit else None, "version": agent.version,
            "candidates": out.get("candidates"), "reason": out.get("reason"), "holding": out.get("holding", False),
            "hold_left": out.get("hold_left", 0), "complete": out.get("complete"),
            "searches": agent.tools.searches, "committed": agent.committed,
            "category_any": out.get("category_any"),
            "ids": matching_ids(filters, excluded, out.get("category_any"))}


def session_start(inject="none"):
    with LOCK:
        now = time.monotonic()
        _evict(now)
        sid = uuid.uuid4().hex[:16]
        tools = make_tools(inject)
        agent = Agent(tools)
        agent.start(sid)
        SESSIONS[sid] = [agent, tools, now]
        return {"id": sid}


def _get(body):
    sid = body.get("id")
    item = SESSIONS.get(sid) if isinstance(sid, str) else None
    if item:
        item[2] = time.monotonic()
    return item


def session_word(body):
    with LOCK:
        item = _get(body)
        if not item:
            return 404, {"error": "unknown session"}
        agent, tools, _ = item
        word = body.get("word")
        version = body.get("version")
        if not isinstance(word, str) or not word.strip() or len(word) > MAX_WORD_CHARS or " " in word.strip():
            return 400, {"error": "word must be one non-empty string"}
        if not isinstance(version, int) or isinstance(version, bool):
            return 400, {"error": "version must be an integer"}
        expected = agent.version + 1
        if version != expected:
            return 409, {"error": "stale", "expected": expected}
        if expected > MAX_WORDS:
            return 400, {"error": "request too long"}
        out = agent.observe(word) or {}
        return 200, step_of(agent, word, out)


def session_finish(body):
    with LOCK:
        item = _get(body)
        if not item:
            return 404, {"error": "unknown session"}
        agent, tools, _ = item
        final = agent.finish()
        out = {"final": final, "final_title": title_of(final), "searches": tools.searches,
               "words": len(agent.words), "report": agent.report(), "injected": getattr(tools, "injected", 0)}
        out.update(final_check(agent, final))
        return 200, out


def scenarios():
    rows = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))
    for row in rows:
        row["target_title"] = title_of(row["target"])
    return rows


def load_dataset(key):
    path = ROOT / DATASETS[key][0]
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    return [r for r in rows if r.get("words") and r.get("target")]


def dev_example():
    r = random.choice(load_dataset("dev"))
    return {"id": r["id"], "text": r["text"], "words": r["words"], "target": r["target"],
            "target_title": title_of(r["target"]), "tags": r["tags"]}


def meta():
    cat = catalogue()
    cats, brands, colours = {}, {}, {}
    for p in cat.values():
        cats[p["category"]] = cats.get(p["category"], 0) + 1
        brands[p["brand"]] = brands.get(p["brand"], 0) + 1
        colours[p["colour"]] = colours.get(p["colour"], 0) + 1
    sets = []
    for key, (path, name, note) in DATASETS.items():
        if (ROOT / path).exists():
            sets.append({"key": key, "name": name, "note": note, "path": path, "n": len(load_dataset(key))})
    cfg = AgentConfig()
    return {"products": len(cat), "categories": cats, "brands": brands, "colours": colours, "datasets": sets,
            "scoring": {"W_CORRECT": evaluate.W_CORRECT, "W_EARLY": evaluate.W_EARLY,
                        "P_WRONG": evaluate.P_WRONG, "P_WASTE": evaluate.P_WASTE, "WASTE_CAP": 10},
            "config": {"max_searches": cfg.max_searches, "candidate_limit": cfg.candidate_limit,
                       "min_slots_to_search": cfg.min_slots_to_search, "cue_hold_words": cfg.cue_hold_words,
                       "strict_clean": cfg.strict_clean},
            "inject_modes": list(MODES)}


def catalogue_rows():
    return [{k: p[k] for k in ("product_id", "title", "brand", "category", "colour", "size", "price")}
            for p in catalogue().values()]


# ---------- benchmark jobs ----------
JOBS = {}


def by_tag(results):
    tags = sorted({t for r in results for t in r["tags"]}) + ["plain"]
    out = []
    for tag in tags:
        rows = [r for r in results if (tag in r["tags"]) or (tag == "plain" and not r["tags"])]
        if rows:
            out.append(dict(evaluate.summarise(rows), tag=tag))
    return out


def bench_worker(job, requests):
    """Mirrors evaluate.run line for line, so every number equals what evaluate.py prints."""
    try:
        tools = evaluate.Tools()
        agent = Agent(tools)
        per_word = []
        for req in requests:
            if job["cancel"]:
                job["status"] = "cancelled"
                return
            tools.searches = 0
            agent.start(req["id"])
            commits, current, reported = [], None, None
            for t, word in enumerate(req["words"], 1):
                t0 = time.perf_counter()
                out = agent.observe(word)
                per_word.append(time.perf_counter() - t0)
                if out is None:
                    continue
                if isinstance(out, str):
                    out = {"commit": out}
                if out.get("commit") and out["commit"] != current:
                    current = out["commit"]
                    commits.append((t, current))
                if out.get("filters") is not None:
                    reported = out["filters"]
            final = agent.finish() or current
            row = evaluate.score_one(req, commits, final, tools.searches, reported)
            row["text"] = req["text"]
            row["word_list"] = req["words"]
            row["final_title"] = title_of(final)
            row["target_title"] = title_of(req["target"])
            row["first_commit"] = commits[0][0] if commits else None
            job["rows"].append(row)
        ms = sorted(per_word)
        job["latency"] = {"mean_ms": 1000 * statistics.mean(ms), "p95_ms": 1000 * ms[int(.95 * (len(ms) - 1))],
                          "words": len(ms)}
        job["summary"] = evaluate.summarise(job["rows"])
        job["by_tag"] = by_tag(job["rows"])
        fa = evaluate.filter_accuracy(job["rows"])
        job["filter_accuracy"] = {"n": fa[0], "acc": fa[1]} if fa else None
        job["status"] = "baseline"
        base_rows = evaluate.run(evaluate.BaselineAgent, requests)[0]
        job["baseline"] = evaluate.summarise(base_rows)
        job["baseline_by_tag"] = by_tag(base_rows)
        job["status"] = "done"
    except Exception as exc:  # surfaced to the UI instead of a silent hang
        job["status"] = "error"
        job["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        job["finished"] = time.time()


def bench_start(body):
    key = body.get("dataset", "dev")
    if key not in DATASETS or not (ROOT / DATASETS[key][0]).exists():
        return 400, {"error": "unknown dataset"}
    limit = body.get("limit")
    requests = load_dataset(key)
    if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0:
        requests = requests[:limit]
    with LOCK:
        for old in sorted(JOBS, key=lambda k: JOBS[k]["started"])[:max(0, len(JOBS) - MAX_JOBS + 1)]:
            JOBS[old]["cancel"] = True
            del JOBS[old]
        jid = uuid.uuid4().hex[:12]
        job = {"id": jid, "dataset": key, "name": DATASETS[key][1], "total": len(requests), "rows": [],
               "status": "running", "cancel": False, "started": time.time(), "finished": None,
               "summary": None, "baseline": None, "by_tag": None, "baseline_by_tag": None,
               "filter_accuracy": None, "latency": None, "error": None}
        JOBS[jid] = job
    threading.Thread(target=bench_worker, args=(job, requests), daemon=True).start()
    return 200, {"id": jid, "total": len(requests)}


def bench_status(query):
    jid = (query.get("id") or [""])[0]
    job = JOBS.get(jid)
    if not job:
        return 404, {"error": "unknown job"}
    try:
        since = max(0, int((query.get("since") or ["0"])[0]))
    except ValueError:
        since = 0
    rows = job["rows"]
    done = len(rows)
    out = {k: job[k] for k in ("id", "dataset", "name", "total", "status", "summary", "baseline", "by_tag",
                               "baseline_by_tag", "filter_accuracy", "latency", "error", "started", "finished")}
    out["done"] = done
    out["rows"] = rows[since:done]
    out["running"] = evaluate.summarise(rows[:done]) if done else None
    out["elapsed"] = (job["finished"] or time.time()) - job["started"]
    return 200, out


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, payload):
        return self._send(code, json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def _static(self, path):
        """Serve the built storefront (web/dist). Only files that exist; anything else is a 404."""
        if not WEB_DIST.is_dir():
            return False
        rel = path.lstrip("/") or "index.html"
        target = (WEB_DIST / rel).resolve()
        if WEB_DIST.resolve() not in target.parents and target != WEB_DIST.resolve():
            return False
        if not target.is_file():
            return False
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", MIME.get(target.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        hashed = target.parent.name == "assets" and target.suffix in (".js", ".css")
        self.send_header("Cache-Control", "public, max-age=31536000, immutable" if hashed
                         else "public, max-age=3600" if target.suffix in (".webp", ".png") else "no-cache")
        self.end_headers()
        self.wfile.write(body)
        return True

    def do_GET(self):
        url = urlparse(self.path)
        if url.path.startswith("/api/"):
            url = url._replace(path=url.path[4:])
        if url.path == "/scenarios":
            return self._json(200, scenarios())
        if url.path == "/example":
            return self._json(200, dev_example())
        if url.path == "/meta":
            return self._json(200, meta())
        if url.path == "/catalogue":
            return self._json(200, catalogue_rows())
        if url.path == "/bench/status":
            code, payload = bench_status(parse_qs(url.query))
            return self._json(code, payload)
        if url.path == "/openapi.json":
            return self._json(200, openapi.spec())
        if url.path in ("/docs", "/docs/"):
            return self._send(200, openapi.DOCS_HTML.encode("utf-8"), "text/html; charset=utf-8")
        if url.path.startswith("/docs/") and url.path[6:] in SWAGGER_FILES:
            name = url.path[6:]
            return self._send(200, (SWAGGER_DIR / name).read_bytes(), SWAGGER_FILES[name])
        if url.path == "/classic":
            return self._send(200, page(), "text/html; charset=utf-8")
        if self._static(url.path):
            return
        if url.path in ("/", "/index.html"):
            return self._send(200, page(), "text/html; charset=utf-8")
        self._send(404, b"{}")

    def do_POST(self):
        if self.path.startswith("/api/"):
            self.path = self.path[4:]
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return self._send(400, b'{"error": "bad length"}')
        if length > MAX_BODY_BYTES:
            # Drain what was sent (up to a cap) so the client reads the 413 instead of a reset connection.
            self.rfile.read(min(length, MAX_DRAIN_BYTES))
            self.close_connection = True
            return self._send(413, b'{"error": "body too large"}')
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self._send(400, b'{"error": "invalid json"}')
        if self.path == "/run":
            text = body.get("text")
            if not isinstance(text, str) or not text.strip() or len(text) > 2000:
                return self._send(400, b'{"error": "text must be a non-empty string up to 2000 chars"}')
            inject = body.get("inject", "none")
            if inject not in MODES:
                return self._send(400, b'{"error": "unknown inject mode"}')
            words = body.get("words")
            if words is not None and not (isinstance(words, list) and 0 < len(words) <= MAX_WORDS
                                          and all(isinstance(w, str) and w and len(w) <= MAX_WORD_CHARS for w in words)):
                return self._send(400, b'{"error": "words must be a list of non-empty strings"}')
            budget = body.get("max_searches")
            if budget is not None and not (isinstance(budget, int) and not isinstance(budget, bool) and 1 <= budget <= 7):
                return self._send(400, b'{"error": "max_searches must be an integer from 1 to 7"}')
            with LOCK:
                return self._json(200, run(text.strip(), inject, words, budget))
        if self.path == "/session/start":
            inject = body.get("inject", "none")
            if inject not in MODES:
                return self._send(400, b'{"error": "unknown inject mode"}')
            return self._json(200, session_start(inject))
        if self.path == "/session/word":
            code, payload = session_word(body)
            return self._json(code, payload)
        if self.path == "/session/finish":
            code, payload = session_finish(body)
            return self._json(code, payload)
        if self.path == "/bench/start":
            code, payload = bench_start(body)
            return self._json(code, payload)
        if self.path == "/bench/cancel":
            job = JOBS.get(body.get("id"))
            if job:
                job["cancel"] = True
            return self._json(200, {"ok": bool(job)})
        self._send(404, b"{}")

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    """One server per port. On Windows the stock server sets SO_REUSEADDR, which lets a second copy bind the
    same port without any error, so an old copy keeps answering after you stop the new one. Bind exclusively."""

    daemon_threads = True  # worker threads never keep the process alive after Ctrl+C
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def main(port):
    try:
        httpd = Server(("127.0.0.1", port), Handler)
    except OSError:
        print(f"Port {port} is already in use, so another copy of this server is probably still running.", file=sys.stderr)
        print(f"  Find it:  netstat -ano | findstr :{port}", file=sys.stderr)
        print("  Stop it:  taskkill /PID <pid> /F", file=sys.stderr)
        print(f"  Or use another port:  python -m app.server {port + 1}", file=sys.stderr)
        return 1
    print(f"open http://localhost:{port}   (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print()
        print("stopping...")
    finally:
        for job in JOBS.values():
            job["cancel"] = True  # let a running benchmark end instead of working on after the server is gone
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 8000))
