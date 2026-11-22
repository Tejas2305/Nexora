import json
import random
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agent import Agent
from evaluate import Tools

HERE = Path(__file__).resolve().parent
MAX_SESSIONS = 200
SESSION_TTL = 900.0
MAX_WORD_CHARS = 200
MAX_BODY_BYTES = 65536
MAX_WORDS = 200
LOCK = threading.RLock()
PAGE = (HERE / "ui.html").read_bytes()
CATALOGUE = None


def title_of(pid):
    global CATALOGUE
    if CATALOGUE is None:
        from search import load_catalogue
        CATALOGUE = {p["product_id"]: p for p in load_catalogue()}
    p = CATALOGUE.get(pid)
    return f"{p['title']} | size {p['size'] or '-'} | Rs {p['price']}" if p else None


def run(text):
    tools = Tools()
    agent = Agent(tools)
    agent.start("ui")
    steps, first = [], None
    for i, word in enumerate(text.split(), 1):
        out = agent.observe(word) or {}
        commit = out.get("commit")
        if commit and first is None:
            first = i
        steps.append({"i": i, "word": word, "filters": out.get("filters", {}),
                      "predicted": out.get("predicted", {}), "confidence": out.get("confidence", 0), "commit": commit,
                      "commit_title": title_of(commit) if commit else None})
    final = agent.finish()
    n = len(steps)
    return {"steps": steps, "final": final, "final_title": title_of(final), "searches": tools.searches,
            "words": n, "first_commit": first, "words_saved": (n - first) if first else 0}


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
    return {"i": agent.version, "word": word, "filters": out.get("filters", {}),
            "predicted": out.get("predicted", {}), "excluded": out.get("excluded", {}),
            "confidence": out.get("confidence", 0), "commit": commit,
            "commit_title": title_of(commit) if commit else None, "version": agent.version}


def session_start():
    with LOCK:
        now = time.monotonic()
        _evict(now)
        sid = uuid.uuid4().hex[:16]
        tools = Tools()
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
        return 200, {"final": final, "final_title": title_of(final), "searches": tools.searches,
                     "words": len(agent.words)}


def dev_example():
    rows = [json.loads(line) for line in open(HERE / "dev.jsonl", encoding="utf-8")]
    r = random.choice(rows)
    return {"text": r["text"], "target": r["target"], "target_title": title_of(r["target"]), "tags": r["tags"]}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/example":
            return self._send(200, json.dumps(dev_example()).encode())
        if self.path in ("/", "/index.html"):
            return self._send(200, PAGE, "text/html; charset=utf-8")
        self._send(404, b"{}")

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return self._send(400, b'{"error": "bad length"}')
        if length > MAX_BODY_BYTES:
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
            with LOCK:
                return self._send(200, json.dumps(run(text.strip())).encode())
        if self.path == "/session/start":
            return self._send(200, json.dumps(session_start()).encode())
        if self.path == "/session/word":
            code, payload = session_word(body)
            return self._send(code, json.dumps(payload).encode())
        if self.path == "/session/finish":
            code, payload = session_finish(body)
            return self._send(code, json.dumps(payload).encode())
        self._send(404, b"{}")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("open http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
