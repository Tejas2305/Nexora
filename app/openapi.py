"""OpenAPI 3 description of the Nexora server, served at /openapi.json and browsable at /docs.

Written by hand, because the server is plain http.server. tests/test_openapi.py checks that every
documented route really exists, so this file cannot silently drift from app/server.py.
"""
from app.faults import MODES

TAG_AGENT = "Agent"
TAG_SESSION = "Streaming session"
TAG_BENCH = "Benchmark"
TAG_DATA = "Catalogue and metadata"

FILTERS_EXAMPLE = {"category": "watches", "colour": "blue", "brand": "Horavo", "max_price": 2300}


def _ref(name):
    return {"$ref": f"#/components/schemas/{name}"}


def _json(schema, example=None):
    body = {"schema": schema}
    if example is not None:
        body["example"] = example
    return {"application/json": body}


def _ok(description, schema):
    return {"description": description, "content": _json(schema)}


ERROR = {"description": "Error", "content": _json(_ref("Error"))}

def documented_routes():
    """(METHOD, path) for every operation in the spec. The tests check each one really exists."""
    return [(method.upper(), path) for path, ops in spec()["paths"].items() for method in ops]


def spec():
    schemas = {
        "Error": {"type": "object", "properties": {"error": {"type": "string"}}, "required": ["error"]},
        "Filters": {
            "type": "object",
            "description": "What the agent understood so far. Only the slots it has are present.",
            "properties": {
                "category": {"type": "string", "example": "running shoes"},
                "colour": {"type": "string", "example": "blue"},
                "brand": {"type": "string", "example": "Kudova"},
                "size": {"type": "string", "example": "9"},
                "max_price": {"type": "integer", "example": 6000},
                "min_price": {"type": "integer", "example": 1000},
            },
            "example": FILTERS_EXAMPLE,
        },
        "Step": {
            "type": "object",
            "description": "The agent's state after one more word.",
            "properties": {
                "i": {"type": "integer", "description": "1-based word number (the agent's version)."},
                "word": {"type": "string"},
                "filters": _ref("Filters"),
                "predicted": {"type": "object", "description": "Likely values for slots not said yet."},
                "excluded": {
                    "type": "object",
                    "additionalProperties": {"type": "array", "items": {"type": "string"}},
                    "description": 'Values the shopper ruled out, e.g. {"colour": ["black"]}.',
                },
                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                "commit": {"type": "string", "nullable": True, "description": "Product id committed on this word."},
                "commit_title": {"type": "string", "nullable": True},
                "version": {"type": "integer"},
                "candidates": {"type": "integer", "nullable": True, "description": "Products still matching."},
                "reason": {
                    "type": "string",
                    "nullable": True,
                    "description": "Why it did or did not commit on this word.",
                    "enum": ["pending", "few_slots", "not_unique", "incomplete_results", "hold", "lag", "ambiguous",
                             "conflict", "unknown_entity", "already_committed", "no_candidates", "committed"],
                },
                "holding": {"type": "boolean"},
                "hold_left": {"type": "integer"},
                "complete": {"type": "boolean", "nullable": True},
                "searches": {"type": "integer", "description": "Searches used so far."},
                "committed": {"type": "string", "nullable": True},
                "category_any": {
                    "type": "array",
                    "nullable": True,
                    "items": {"type": "string"},
                    "description": 'Set when the shopper offered several categories ("jeans or track pants").',
                },
                "ids": {
                    "type": "array",
                    "nullable": True,
                    "items": {"type": "string"},
                    "description": "Every product id that still matches, cheapest first. Null when nothing is filtered yet.",
                },
            },
        },
        "RunRequest": {
            "type": "object",
            "required": ["text"],
            "properties": {
                "text": {"type": "string", "maxLength": 2000, "example": "blue running shoes size nine under 6000"},
                "words": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional. Feed exactly these words instead of splitting text on spaces.",
                },
                "inject": {"type": "string", "enum": list(MODES), "default": "none",
                           "description": "Break the search on purpose to see the agent recover."},
            },
        },
        "RunResult": {
            "type": "object",
            "properties": {
                "steps": {"type": "array", "items": _ref("Step")},
                "final": {"type": "string", "nullable": True, "description": "The product id the agent finishes on."},
                "final_title": {"type": "string", "nullable": True},
                "final_filters": _ref("Filters"),
                "final_excluded": {"type": "object"},
                "mismatch": {"type": "array", "items": {"type": "string"},
                             "description": "Final filters the chosen product does not satisfy (closest match)."},
                "searches": {"type": "integer"},
                "words": {"type": "integer"},
                "first_commit": {"type": "integer", "nullable": True, "description": "Word number of the first commit."},
                "words_saved": {"type": "integer", "description": "Words left when it first committed."},
                "inject": {"type": "string"},
                "injected": {"type": "integer", "description": "Faults actually injected."},
                "report": {"type": "object"},
            },
        },
        "SessionId": {
            "type": "object",
            "properties": {"id": {"type": "string", "example": "3f9c1a7e2b6d4c58"}},
            "required": ["id"],
        },
        "SessionStartRequest": {
            "type": "object",
            "properties": {"inject": {"type": "string", "enum": list(MODES), "default": "none"}},
        },
        "SessionWordRequest": {
            "type": "object",
            "required": ["id", "word", "version"],
            "properties": {
                "id": {"type": "string", "description": "Session id from /session/start."},
                "word": {"type": "string", "description": "One word, no spaces.", "example": "running"},
                "version": {"type": "integer", "description": "Must be the previous version + 1 (starts at 1). A stale value returns 409."},
            },
        },
        "SessionFinishRequest": {
            "type": "object", "required": ["id"], "properties": {"id": {"type": "string"}},
        },
        "SessionFinish": {
            "type": "object",
            "properties": {
                "final": {"type": "string", "nullable": True},
                "final_title": {"type": "string", "nullable": True},
                "searches": {"type": "integer"},
                "words": {"type": "integer"},
                "final_filters": _ref("Filters"),
                "mismatch": {"type": "array", "items": {"type": "string"}},
                "injected": {"type": "integer"},
                "report": {"type": "object"},
            },
        },
        "Scenario": {
            "type": "object",
            "properties": {
                "id": {"type": "string"}, "title": {"type": "string"}, "text": {"type": "string"},
                "target": {"type": "string", "description": "Product id the agent should end on."},
                "target_title": {"type": "string", "nullable": True},
                "inject": {"type": "string", "enum": list(MODES)}, "note": {"type": "string"},
            },
        },
        "Example": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "example": "dev-0001"}, "text": {"type": "string"},
                "words": {"type": "array", "items": {"type": "string"}},
                "target": {"type": "string"}, "target_title": {"type": "string", "nullable": True},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
        },
        "Product": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string", "example": "P0063"}, "title": {"type": "string"},
                "brand": {"type": "string"}, "category": {"type": "string"}, "colour": {"type": "string"},
                "size": {"type": "string"}, "price": {"type": "number"},
            },
        },
        "Meta": {
            "type": "object",
            "properties": {
                "products": {"type": "integer", "example": 1074},
                "categories": {"type": "object", "additionalProperties": {"type": "integer"}},
                "brands": {"type": "object", "additionalProperties": {"type": "integer"}},
                "colours": {"type": "object", "additionalProperties": {"type": "integer"}},
                "datasets": {"type": "array", "items": _ref("Dataset")},
                "scoring": {"type": "object", "description": "W_CORRECT, W_EARLY, P_WRONG, P_WASTE, WASTE_CAP as used by evaluate.py."},
                "config": {"type": "object"},
                "inject_modes": {"type": "array", "items": {"type": "string"}, "example": list(MODES)},
            },
        },
        "Dataset": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "example": "dev"}, "name": {"type": "string"}, "note": {"type": "string"},
                "path": {"type": "string"}, "n": {"type": "integer"},
            },
        },
        "BenchStart": {
            "type": "object",
            "properties": {
                "dataset": {"type": "string", "default": "dev", "description": "A key from /meta datasets."},
                "limit": {"type": "integer", "minimum": 1, "description": "Score only the first N requests."},
            },
        },
        "BenchStarted": {
            "type": "object",
            "properties": {"id": {"type": "string"}, "total": {"type": "integer"}},
        },
        "BenchCancel": {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}},
        "BenchStatus": {
            "type": "object",
            "properties": {
                "id": {"type": "string"}, "dataset": {"type": "string"}, "name": {"type": "string"},
                "total": {"type": "integer"}, "done": {"type": "integer"},
                "status": {"type": "string", "enum": ["running", "baseline", "done", "cancelled", "error"]},
                "summary": {"type": "object", "nullable": True, "description": "Final score, accuracy, earliness, wrong commits, searches."},
                "running": {"type": "object", "nullable": True, "description": "Same numbers so far."},
                "baseline": {"type": "object", "nullable": True},
                "by_tag": {"type": "array", "nullable": True, "items": {"type": "object"}},
                "baseline_by_tag": {"type": "array", "nullable": True, "items": {"type": "object"}},
                "filter_accuracy": {"type": "object", "nullable": True},
                "latency": {"type": "object", "nullable": True},
                "error": {"type": "string", "nullable": True},
                "rows": {"type": "array", "items": {"type": "object"}, "description": "Newly scored requests since `since`."},
                "elapsed": {"type": "number"},
            },
        },
    }

    def post(tag, summary, description, req_schema, ok, example=None, errors=("400",), op="", ok_code="200"):
        responses = {ok_code: ok}
        for code in errors:
            responses[code] = ERROR
        return {
            "tags": [tag], "summary": summary, "description": description, "operationId": op,
            "requestBody": {"required": True, "content": _json(req_schema, example)},
            "responses": responses,
        }

    paths = {
        "/meta": {"get": {
            "tags": [TAG_DATA], "summary": "Catalogue counts, datasets, scoring weights and fault modes",
            "operationId": "meta", "responses": {"200": _ok("Metadata", _ref("Meta"))}}},
        "/scenarios": {"get": {
            "tags": [TAG_DATA], "summary": "The example scenarios shown in the Test Lab",
            "operationId": "scenarios",
            "responses": {"200": _ok("Scenarios", {"type": "array", "items": _ref("Scenario")})}}},
        "/example": {"get": {
            "tags": [TAG_DATA], "summary": "A random request from the dev set, with its target product",
            "operationId": "example", "responses": {"200": _ok("A dev request", _ref("Example"))}}},
        "/catalogue": {"get": {
            "tags": [TAG_DATA], "summary": "Every product in catalogue.csv", "operationId": "catalogue",
            "responses": {"200": _ok("Products", {"type": "array", "items": _ref("Product")})}}},
        "/run": {"post": post(
            TAG_AGENT, "Run a whole request through the agent, one word at a time",
            "Replays the request word by word with a fresh agent and returns the state after every word, "
            "then the final answer. Optionally breaks the search on purpose with `inject`.",
            _ref("RunRequest"), _ok("The trace and the final answer", _ref("RunResult")),
            {"text": "I'm looking for blue Horavo wrist watch max twenty three hundred need it this week", "inject": "none"},
            op="run")},
        "/session/start": {"post": post(
            TAG_SESSION, "Start a streaming session",
            "Creates an agent you can feed one word at a time with /session/word. Idle sessions expire.",
            _ref("SessionStartRequest"), _ok("The new session", _ref("SessionId")), {"inject": "none"},
            errors=("400",), op="sessionStart")},
        "/session/word": {"post": post(
            TAG_SESSION, "Send the next word",
            "Returns the agent's state after this word. `version` must be the previous one plus one.",
            _ref("SessionWordRequest"), _ok("State after the word", _ref("Step")),
            {"id": "<id from /session/start>", "word": "blue", "version": 1},
            errors=("400", "404", "409"), op="sessionWord")},
        "/session/finish": {"post": post(
            TAG_SESSION, "End the request and get the final product",
            "Call when the shopper has finished speaking or typing.",
            _ref("SessionFinishRequest"), _ok("Final answer", _ref("SessionFinish")),
            {"id": "<id from /session/start>"}, errors=("404",), op="sessionFinish")},
        "/bench/start": {"post": post(
            TAG_BENCH, "Start a benchmark job",
            "Scores a whole request set with the same arithmetic as evaluate.py. Poll /bench/status for progress.",
            _ref("BenchStart"), _ok("Job started", _ref("BenchStarted")), {"dataset": "dev", "limit": 50},
            op="benchStart")},
        "/bench/cancel": {"post": post(
            TAG_BENCH, "Stop a running benchmark job", "", _ref("BenchCancel"),
            _ok("Whether the job existed", {"type": "object", "properties": {"ok": {"type": "boolean"}}}),
            {"id": "<job id>"}, errors=(), op="benchCancel")},
        "/bench/status": {"get": {
            "tags": [TAG_BENCH], "summary": "Poll a benchmark job", "operationId": "benchStatus",
            "description": "Pass `since` (rows already received) to get only the newly scored requests.",
            "parameters": [
                {"name": "id", "in": "query", "required": True, "schema": {"type": "string"}},
                {"name": "since", "in": "query", "required": False, "schema": {"type": "integer", "default": 0}},
            ],
            "responses": {"200": _ok("Job status", _ref("BenchStatus")), "404": ERROR}}},
    }

    return {
        "openapi": "3.0.3",
        "info": {
            "title": "Nexora: Anticipatory Commerce Agent API",
            "version": "1.0.0",
            "description": (
                "The agent reads a shopping request one word at a time and commits to a product as early as "
                "it safely can. Use **/run** to replay a whole request, or the **/session** routes to stream "
                "words. **/bench** scores a full request set. Every path is also available under the `/api` prefix."
            ),
        },
        "servers": [{"url": "/", "description": "This server"}, {"url": "/api", "description": "Same routes under /api"}],
        "tags": [{"name": TAG_AGENT}, {"name": TAG_SESSION}, {"name": TAG_BENCH}, {"name": TAG_DATA}],
        "paths": paths,
        "components": {"schemas": schemas},
    }


DOCS_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Nexora API docs</title>
  <link rel="icon" type="image/png" href="/docs/favicon-32x32.png">
  <link rel="stylesheet" href="/docs/swagger-ui.css">
  <style>body { margin: 0; background: #fafafa; }</style>
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="/docs/swagger-ui-bundle.js"></script>
  <script>
    window.ui = SwaggerUIBundle({
      url: "/openapi.json",
      dom_id: "#swagger-ui",
      deepLinking: true,
      tryItOutEnabled: true,
      displayRequestDuration: true,
      docExpansion: "list",
    });
  </script>
</body>
</html>
"""
