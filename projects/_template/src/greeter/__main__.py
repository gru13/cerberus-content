"""Intent: Start the web server from the command line."""

from greeter.server import create_server

if __name__ == "__main__":
    # 0.0.0.0 lets the preview reach the server from outside the container.
    create_server("0.0.0.0", 8000).serve_forever()
