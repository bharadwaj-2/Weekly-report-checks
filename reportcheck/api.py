import argparse
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .core import InputError, validate


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/validate":
            return self.reply(404, {"error": "Unknown endpoint"})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Expected application/json"})
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            if size < 0:
                return self.reply(411, {"error": "Content-Length required"})
            if size > 2 * 1024 * 1024:
                return self.reply(413, {"error": "Request exceeds 2 MiB"})
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("csv"), str):
                raise InputError("Expected a csv string and a rules array")
            result = validate(io.StringIO(payload["csv"], newline=""), {"rules": payload.get("rules")})
        except (ValueError, RecursionError) as exc:
            return self.reply(400, {"error": str(exc)})
        self.reply(200, result)


def main():
    parser = argparse.ArgumentParser(description="Start the local CSV validation API")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
