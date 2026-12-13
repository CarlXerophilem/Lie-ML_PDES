"""Loopback-only HTTP with one short-lived numerical iterator per playback."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from pathlib import Path
from threading import Lock
import webbrowser

from .live import frames, measured, radial
from .quotient import radial_operator, time_operator

WEB = Path(__file__).with_name("web")
FILES = {
    "/logo.svg": ("logo.svg", "image/svg+xml"),
    "/": ("index.html", "text/html"),
    "/main.js": ("main.js", "text/javascript"),
    "/plots.js": ("plots.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def encode(payload):
    return json.dumps(payload, separators=(",", ":"), allow_nan=False).encode() + b"\n"


class LocalServer(ThreadingHTTPServer):
    def __init__(self, port, offline):
        super().__init__(("127.0.0.1", port), Request)
        self.address = f"127.0.0.1:{self.server_port}"
        self.origin = "http://" + self.address
        self.offline = offline
        self.lock = Lock()
        self.data_lock = Lock()
        self.streams = 0


class Request(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def headers_for(self, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store, private")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

    def reply(self, payload, status=200):
        raw = encode(payload)
        self.headers_for("application/json", status)
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address:
            return self.reply({"error": "local access only"}, 403)
        if self.path == "/status":
            return self.reply({"streams": self.server.streams, "offline": self.server.offline})
        if self.path not in FILES:
            return self.reply({"error": "unknown resource"}, 404)
        filename, mime = FILES[self.path]
        raw = (WEB / filename).read_bytes()
        self.headers_for(mime)
        self.wfile.write(raw)

    def do_POST(self):
        if (
            self.headers.get("Host") != self.server.address
            or self.headers.get("Origin") != self.server.origin
            or self.headers.get_content_type() != "application/json"
        ):
            return self.reply({"error": "local JSON request required"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048:
                raise ValueError("invalid request size")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object")
            if self.path == "/dual":
                return self.stream(data)
            if self.path == "/radial":
                return self.reply(radial(data))
            if self.path == "/measured":
                # Range downloads write a shared observation cache. Serialize cold starts.
                with self.server.data_lock:
                    result = measured(data, self.server.offline)
                return self.reply(result)
            self.reply({"error": "unknown operation"}, 404)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except (ValueError, TypeError, KeyError, ArithmeticError, RuntimeError, OSError) as exc:
            logging.warning("%s failed (%s): %s", self.path, type(exc).__name__, exc)
            self.reply({"error": f"{type(exc).__name__}: {exc}"}, 422)

    def stream(self, data):
        iterator = frames(data)
        first = next(iterator)
        with self.server.lock:
            self.server.streams += 1
        try:
            self.headers_for("application/x-ndjson")
            self.wfile.write(encode(first))
            del first
            for frame in iterator:
                self.wfile.write(encode(frame))
                self.wfile.flush()
        except (ArithmeticError, ValueError, RuntimeError) as exc:
            logging.warning("playback stopped (%s): %s", type(exc).__name__, exc)
            self.wfile.write(encode({"error": f"{type(exc).__name__}: {exc}"}))
        finally:
            iterator.close()
            with self.server.lock:
                self.server.streams -= 1


def serve(port, offline=False, launch=True):
    print("Checking the Lie generators and compiling both numerical charts...", flush=True)
    time_operator()
    radial_operator()
    with LocalServer(port, offline) as server:
        print(f"Open {server.origin}/  |  Ctrl+C to stop", flush=True)
        if launch:
            webbrowser.open(server.origin + "/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Local demo stopped.")
