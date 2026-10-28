import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

try:
    from opentax_axi.prose_local import chat
except ImportError:
    chat = None


class LocalTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(chat, "bounded loopback inference missing")

    def test_remote_proxy_credentials_and_wrong_paths_are_refused(self):
        for endpoint in [
            "https://example.com/v1/chat/completions",
            "http://localhost:8081/v1/chat/completions",
            "http://user@127.0.0.1:8081/v1/chat/completions",
            "http://127.0.0.1:8081/other",
        ]:
            with self.assertRaises(ValueError):
                chat(endpoint, "test", [])

    def serve(self, payload, redirect=False):
        calls = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                calls.append(1)
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(302 if redirect else 200)
                if redirect:
                    self.send_header("Location", "http://example.com/")
                self.end_headers()
                self.wfile.write(payload)

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join()))
        return f"http://127.0.0.1:{server.server_port}/v1/chat/completions", calls

    def test_raw_text_is_not_rewritten(self):
        endpoint, _ = self.serve(
            json.dumps(
                {
                    "choices": [
                        {"finish_reason": "stop", "message": {"content": "Exact raw sentence.\n"}}
                    ]
                }
            ).encode()
        )
        r = chat(endpoint, "test", [])
        self.assertEqual(r["status"], "completed")
        self.assertEqual(r["raw_text"], "Exact raw sentence.\n")

    def test_truncation_and_redirect_are_incomplete_not_passes(self):
        endpoint, _ = self.serve(
            json.dumps(
                {"choices": [{"finish_reason": "length", "message": {"content": "Partial"}}]}
            ).encode()
        )
        r = chat(endpoint, "test", [])
        self.assertEqual(r["status"], "harness_error")
        self.assertEqual(r["raw_text"], "Partial")
        endpoint, calls = self.serve(b"", redirect=True)
        r = chat(endpoint, "test", [])
        self.assertEqual(r["status"], "harness_error")
        self.assertEqual(len(calls), 1)

    def test_oversized_response_bounded(self):
        endpoint, _ = self.serve(b"x" * 140000)
        r = chat(endpoint, "test", [])
        self.assertEqual(r["status"], "harness_error")
        self.assertEqual(r["error_code"], "RESPONSE_TOO_LARGE")


if __name__ == "__main__":
    unittest.main()
