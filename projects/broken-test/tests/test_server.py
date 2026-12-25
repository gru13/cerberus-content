"""Intent: Test the web server with real requests."""

from collections.abc import Iterator
from threading import Thread
from urllib.request import urlopen

import pytest

from greeter.server import create_server


@pytest.fixture
def base_url() -> Iterator[str]:
    server = create_server("127.0.0.1", 0)  # port 0 lets the system pick a free port
    Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_greets_the_name_in_the_address(base_url: str) -> None:
    with urlopen(f"{base_url}/?name=Ada") as response:
        assert response.read() == b"Hello, Ada!"


def test_address_without_a_name_greets_the_world(base_url: str) -> None:
    with urlopen(base_url) as response:
        assert response.read() == b"Hello, world!"
