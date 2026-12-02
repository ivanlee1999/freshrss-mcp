"""Article.url must come from the alternate/canonical href, not require type=text/html."""

import httpx

from tests.conftest import R, make_item
from freshrss_mcp.models import Article
from freshrss_mcp.server import GetArticlesParams


def _article(**kw):
    base = dict(id="a", title="t", published="2026-01-01T00:00:00")
    base.update(kw)
    return Article(**base)


def test_url_from_alternate_without_type():
    assert _article(alternate=[{"href": "https://e.org/1"}]).url == "https://e.org/1"


def test_url_prefers_text_html_declared_type():
    a = _article(alternate=[{"href": "https://e.org/pdf", "type": "application/pdf"},
                            {"href": "https://e.org/html", "type": "text/html"}])
    assert a.url == "https://e.org/html"


def test_url_falls_back_to_canonical():
    a = _article(alternate=[], canonical=[{"href": "https://e.org/c"}])
    assert a.url == "https://e.org/c"


def test_url_none_when_no_links():
    assert _article().url is None


async def test_get_articles_returns_non_null_url(srv, api):
    items = [make_item(i) for i in range(1, 4)]
    api.get(R + "stream/contents/user%2F-%2Fstate%2Fcom.google%2Freading-list").mock(
        return_value=httpx.Response(200, json={"id": "x", "items": items}))
    out = await srv.freshrss_get_articles(GetArticlesParams())
    assert out["success"] and out["count"] == 3
    assert [a["url"] for a in out["articles"]] == [f"https://example.org/post/{i}" for i in (1, 2, 3)]
