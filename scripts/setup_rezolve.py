import json
import os
import sys
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path

API = os.environ.get("REZOLVE_API", "https://api.rezolvelabs.com/api/v1")
KEY = os.environ.get("REZOLVE_API_KEY")
CATALOGUE = Path(__file__).resolve().parent.parent / "catalogue.csv"


def call(method, path, body=None, headers=None, raw=None):
    h = {"X-API-KEY": KEY}
    h.update(headers or {})
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if body is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        status = exc.code
        exc.close()
        sys.exit(f"{method} {path} failed with HTTP {status}")
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        sys.exit(f"{method} {path} failed: {type(exc).__name__}")


def multipart(path):
    boundary = uuid.uuid4().hex
    content = path.read_bytes()
    head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\n"
            f"Content-Type: text/csv\r\n\r\n").encode()
    tail = f"\r\n--{boundary}--\r\n".encode()
    return head + content + tail, {"Content-Type": f"multipart/form-data; boundary={boundary}"}


def main():
    if not KEY:
        sys.exit("set REZOLVE_API_KEY first")
    kb = call("POST", "/developer-platform/knowledge-bases", {"name": "PS1 catalogue"})["data"]["id"]
    raw, headers = multipart(CATALOGUE)
    doc = call("POST", f"/developer-platform/knowledge-bases/{kb}/documents", headers=headers, raw=raw)["data"]["id"]
    for _ in range(60):
        info = call("GET", f"/developer-platform/knowledge-bases/{kb}/documents/{doc}")["data"]
        if info.get("status") == "ready":
            print("ready; availableFilters:", info.get("availableFilters"))
            break
        time.sleep(2)
    else:
        sys.exit("document did not become ready")
    print(f"export REZOLVE_API_KEY=... REZOLVE_KB_ID={kb}")


if __name__ == "__main__":
    main()
