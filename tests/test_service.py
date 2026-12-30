import threading
import unittest
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer
from app.probe import request
from app.server import State, make_handler

def status(url, method="GET"):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=2) as r:
            return r.status
    except urllib.error.HTTPError as e:
        try:
            return e.code
        finally:
            e.close()

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.state = State()
        self.servers = []
        self.public = self.start(make_handler(self.state))
        self.admin = self.start(make_handler(self.state, control=True))

    def start(self, handler):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.servers.append((server, thread))
        return f"http://127.0.0.1:{server.server_port}"

    def tearDown(self):
        for server, thread in self.servers:
            server.shutdown()
            thread.join(timeout=2)
            server.server_close()

    def test_fail_and_recover(self):
        self.assertEqual(status(self.public+"/healthz"), 200)
        self.assertEqual(status(self.admin+"/fail", "POST"), 200)
        self.assertEqual(status(self.public+"/work"), 503)
        self.assertEqual(request(self.public+"/work"), 503)
        self.assertEqual(status(self.admin+"/recover", "POST"), 200)
        self.assertEqual(status(self.public+"/work"), 200)
    def test_no_control_on_service(self):
        self.assertEqual(status(self.public+"/fail", "POST"), 404)
        self.assertEqual(status(self.public+"/work"), 200)
    def test_dependency(self):
        other = State()
        dependency = self.start(make_handler(other))
        child = self.start(make_handler(self.state, dependency+"/healthz"))
        self.assertEqual(status(child+"/work"), 200)
        other.set_failed(True)
        self.assertEqual(status(child+"/work"), 503)
        other.set_failed(False)
        self.assertEqual(status(child+"/work"), 200)
