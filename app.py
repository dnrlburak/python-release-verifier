"""Serve the verification demo on the local computer."""
import argparse
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from verifier import Verifier

ROOT = Path(__file__).resolve().parent / "web"
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/style.css": ("style.css", "text/css")}


def handler(engine):
    class Demo(BaseHTTPRequestHandler):
        def respond(self, status, body, media):
            self.send_response(status)
            self.send_header("Content-Type", media + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, status, data):
            self.respond(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json")

        def do_GET(self):
            if self.path not in FILES:
                self.send_json(404, {"error":"Unknown route."})
                return
            name, media = FILES[self.path]
            self.respond(200, (ROOT / name).read_bytes(), media)

        def do_POST(self):
            if self.path != "/api/verify":
                self.send_json(404, {"error":"Unknown route."})
                return
            if self.headers.get_content_type() != "application/json":
                self.send_json(415, {"error":"Use application/json."})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 4096:
                    raise ValueError("Provide a JSON object of up to 4 KB.")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Provide a JSON object.")
                result = engine.verify(data.get("feature"), data.get("version"), data.get("mode", "corrective"))
            except (ValueError, UnicodeError) as error:
                self.send_json(400, {"error":str(error)})
                return
            self.send_json(200, asdict(result))
    return Demo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    opts = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", opts.port), handler(Verifier())) as server:
        print(f"Open http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
