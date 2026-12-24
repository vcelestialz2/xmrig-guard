"""Run the real HTTP client against an isolated fake XMRig endpoint."""
import errno
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import threading
import unittest

from test_guard import module


class LoopbackTest(unittest.TestCase):
    def test_full_cycle(self):
        actions = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, data):
                if self.headers.get("Authorization") != "Bearer offline":
                    self.send_error(401)
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())

            def do_GET(self):
                if self.path != "/2/summary":
                    return self.send_error(404)
                self.reply({"paused": actions[-1:] == ["pause"]})

            def do_POST(self):
                if self.path != "/json_rpc":
                    return self.send_error(404)
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                actions.append(body["method"])
                self.reply({"id": body["id"], "result": {"status": "OK"}})

        try:
            server = HTTPServer(("127.0.0.1", 0), Handler)
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES) and not os.getenv("REQUIRE_LOOPBACK"):
                self.skipTest("loopback sockets blocked")
            raise
        with server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                miner = module["Miner"](server.server_port, "offline")
                guard = module["Guard"](miner, 75, 65, 30)
                guard.step(75, 0)
                guard.step(65, 5)
                guard.step(65, 34)
                self.assertEqual(actions, ["pause"])
                guard.step(65, 35)
                self.assertEqual(actions, ["pause", "resume"])
                self.assertFalse(miner.paused())
            finally:
                server.shutdown()
                thread.join()
