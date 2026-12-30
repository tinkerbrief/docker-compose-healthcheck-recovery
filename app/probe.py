"""Container-local probe and fault injection client."""
import argparse
import json
import urllib.error
import urllib.request

def request(url, method="GET"):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=2) as r:
            return r.status
    except urllib.error.HTTPError as exc:
        try:
            return exc.code
        finally:
            exc.close()
    except (OSError, urllib.error.URLError):
        return 0

def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["health", "work", "fail", "recover", "exit"])
    args = p.parse_args()
    if args.action in ("health", "work"):
        path = "healthz" if args.action == "health" else "work"
        status = request("http://127.0.0.1:8000/" + path)
    else:
        status = request("http://127.0.0.1:8001/" + args.action, "POST")
    print(json.dumps({"action": args.action, "status": status}))
    return 0 if status in (200, 202) else 1

if __name__ == "__main__":
    raise SystemExit(main())
