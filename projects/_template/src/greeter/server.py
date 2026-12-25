"""Intent: Answer web requests with a greeting."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from greeter.greeting import greet


class GreetingHandler(BaseHTTPRequestHandler):
    """Answer `GET /?name=Ada` with a greeting as plain text."""

    def do_GET(self) -> None:
        """Send the greeting for the `name` in the address."""
        query = parse_qs(urlsplit(self.path).query)
        body = greet(query.get("name", [""])[0]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def create_server(host: str, port: int) -> ThreadingHTTPServer:
    """Create the web server; the caller starts it."""
    return ThreadingHTTPServer((host, port), GreetingHandler)
