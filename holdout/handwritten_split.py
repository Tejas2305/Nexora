import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATH = HERE / "data" / "handwritten.jsonl"
EXPECTED_HASH_PREFIX = "45e80f07"


def side(request_id):
    return int(hashlib.sha256(request_id.encode()).hexdigest()[:8], 16) % 2


def load():
    raw = PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest()[:8] != EXPECTED_HASH_PREFIX:
        raise ValueError("handwritten.jsonl is not the file the split was defined for")
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    return rows, [r for r in rows if side(r["id"]) == 0], [r for r in rows if side(r["id"]) == 1]
