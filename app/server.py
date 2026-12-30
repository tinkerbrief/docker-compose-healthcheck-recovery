"""Synthetic HTTP service. Fault control is bound to container loopback."""
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class State:
    def __init__(self):
        self._lock = threading.Lock()
        self._failed = False

    def set_failed(self, failed):
        with self._lock:
            self._failed = failed

    def healthy(self):
        with self._lock:
            return not self._failed

def dependency_healthy(url):
    if not url:
        return True
    try:
        with urllib.request.urlopen(url, timeout=0.5) as response:
            return response.status == 200
    except urllib.error.HTTPError as exc:
        exc.close()
        return False
    except (OSError, urllib.error.URLError):
        return False

def make_handler(state, dependency="", control=False):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, data):
            body = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if control or self.path not in ("/healthz", "/work"):
                self.send_json(404, {"error": "not found"})
                return
            ok = state.healthy() and dependency_healthy(dependency)
            self.send_json(200 if ok else 503, {"healthy": ok})

        def do_POST(self):
            if not control or self.path not in ("/fail", "/recover", "/exit"):
                self.send_json(404, {"error": "not found"})
                return
            if self.path == "/exit":
                self.send_json(202, {"action": "internal process exit"})
                self.wfile.flush()
                timer = threading.Timer(0.25, os._exit, args=(42,))
                timer.daemon = True
                timer.start()
            else:
                state.set_failed(self.path == "/fail")
                self.send_json(200, {"failed": not state.healthy()})

    return Handler

def main():
    state = State()
    admin = ThreadingHTTPServer(("127.0.0.1", 8001), make_handler(state, control=True))
    thread = threading.Thread(target=admin.serve_forever, daemon=True)
    thread.start()
    server = ThreadingHTTPServer(("0.0.0.0", 8000),
                                 make_handler(state, os.environ.get("DEPENDENCY_URL", "")))
    server.serve_forever()

if __name__ == "__main__":
    main()
