"""P0-I1: the web app container builds and the page loads in Compose.

Needs the stack running (`make up`), which builds the web image and starts it.
If the web app is not running, the test is skipped with a hint. In CI the stack is
always up during tests, and the CI report fails the run if any test is skipped.
"""

import os
from collections.abc import Iterator

import httpx
import pytest

WEB_URL = os.environ.get("WEB_URL", f"http://localhost:{os.environ.get('WEB_HOST_PORT', '5173')}")


@pytest.fixture
def web() -> Iterator[httpx.Client]:
    with httpx.Client(base_url=WEB_URL, timeout=10) as client:
        try:
            client.get("/")
        except httpx.TransportError:
            pytest.skip(f"web app not reachable at {WEB_URL}: run `make up` first")
        yield client


def test_P0_I1_web_page_loads_in_compose(web: httpx.Client) -> None:
    page = web.get("/")

    assert page.status_code == 200
    assert "<title>XHR</title>" in page.text
    assert '<div id="root">' in page.text


def test_P0_I1_web_app_code_compiles_in_container(web: httpx.Client) -> None:
    # The dev server turns TypeScript into JavaScript on request; 200 means it compiled.
    for path in ("/src/main.tsx", "/src/App.tsx", "/src/api.ts"):
        response = web.get(path)
        assert response.status_code == 200, path
        assert "javascript" in response.headers["content-type"], path
