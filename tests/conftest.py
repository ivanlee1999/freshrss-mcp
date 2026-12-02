"""Shared fixtures: a FreshRSSClient wired to a respx-mocked Google Reader API."""

import httpx
import pytest
import respx

from freshrss_mcp import server
from freshrss_mcp.client import FreshRSSClient

BASE = "http://frss.test"
API = BASE + "/api/greader.php"
R = "/reader/api/0/"


def make_item(n, feed=20, feed_title="Feed Twenty", href=None, alternate_type=None,
              read=False, summary="x" * 50):
    """An item as FreshRSS returns it from stream/contents (compat mode: no alternate type)."""
    href = href or f"https://example.org/post/{n}"
    alt = {"href": href}
    if alternate_type:
        alt["type"] = alternate_type
    cats = ["user/-/state/com.google/reading-list"]
    if read:
        cats.append("user/-/state/com.google/read")
    return {
        "id": f"tag:google.com,2005:reader/item/{n:016x}",
        "crawlTimeMsec": "1796248478784",
        "timestampUsec": "1796248478784963",
        "published": 1796248478,
        "title": f"Title {n}",
        "canonical": [{"href": href}],
        "alternate": [alt],
        "categories": cats,
        "origin": {"streamId": f"feed/{feed}", "title": feed_title},
        "summary": {"content": summary},
    }


def sub(feed_id, title, folder, url=None):
    return {
        "id": f"feed/{feed_id}",
        "title": title,
        "categories": [{"id": f"user/-/label/{folder}", "label": folder}],
        "url": url or f"https://example.org/{feed_id}.xml",
        "htmlUrl": "https://example.org/",
        "iconUrl": "",
    }


@pytest.fixture
def api():
    with respx.mock(base_url=API, assert_all_called=False) as router:
        yield router


@pytest.fixture
async def srv(monkeypatch):
    """The server module with a ready (authenticated) client."""
    client = FreshRSSClient(BASE, "u", "p")
    client.auth_token = "tok"
    client.edit_token = "T0"
    monkeypatch.setattr(server, "client", client)
    yield server
    await client.close()
