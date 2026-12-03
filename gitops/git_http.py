"""Serve read-only Git upload-pack within the k3d lab bridge."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import subprocess
from urllib.parse import urlsplit


class GitHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.serve_git()

    def do_POST(self):
        self.serve_git()

    def serve_git(self):
        url = urlsplit(self.path)
        route = (self.command, url.path, url.query)
        if route not in {
            ("GET", "/integration.git/info/refs", "service=git-upload-pack"),
            ("POST", "/integration.git/git-upload-pack", ""),
        }:
            self.send_error(404)
            return
        size = int(self.headers.get("Content-Length", 0))
        if size < 0 or size > 1_000_000:
            self.send_error(413)
            return
        env = dict(os.environ, GIT_PROJECT_ROOT=self.server.project_root, GIT_HTTP_EXPORT_ALL="1",
                   REQUEST_METHOD=self.command, PATH_INFO=url.path, QUERY_STRING=url.query,
                   CONTENT_TYPE=self.headers.get("Content-Type", ""), CONTENT_LENGTH=str(size),
                   HTTP_GIT_PROTOCOL=self.headers.get("Git-Protocol", ""))
        reply = subprocess.run(["git", "http-backend"], env=env, input=self.rfile.read(size),
                               capture_output=True, timeout=20, check=False)
        headers, separator, body = reply.stdout.partition(b"\r\n\r\n")
        if not separator:
            self.send_error(502)
            return
        entries = [line.split(":", 1) for line in headers.decode("ascii").splitlines()]
        status = next((value.strip() for key, value in entries if key.lower() == "status"), "200")
        self.send_response(int(status.split()[0]))
        for key, value in entries:
            if key.lower() not in {"status", "content-length"}:
                self.send_header(key, value.strip())
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--root", required=True)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.bind, args.port), GitHandler)
    server.project_root = args.root
    server.serve_forever()
