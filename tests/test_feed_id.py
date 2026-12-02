"""Feed references: numeric id, feed/N and feed URL all name the same stream."""

import httpx
import pytest

from tests.conftest import R, make_item, sub
from freshrss_mcp.client import FreshRSSError, numeric_feed_id, stream_path
from freshrss_mcp.server import GetArticlesParams


@pytest.mark.parametrize("ref,expected", [
    ("20", "20"), ("feed/20", "20"), (" 20 ", "20"),
    ("feed/feed/20", None), ("https://e.org/a.xml", None), ("", None),
])
def test_numeric_feed_id(ref, expected):
    assert numeric_feed_id(ref) == expected


def test_stream_path_keeps_fixed_prefix_literal():
    assert stream_path("feed/20") == "feed/20"
    assert stream_path("user/-/label/España") == "user/-/label/Espa%C3%B1a"
    assert stream_path("user/-/label/a b") == "user/-/label/a%20b"
    assert stream_path("user/-/state/com.google/reading-list") == "user/-/state/com.google/reading-list"


@pytest.mark.parametrize("kw", [{"feed_id": "20"}, {"feed_id": "feed/20"},
                                {"feed_url": "20"}, {"feed_url": "feed/20"}])
async def test_get_articles_by_feed_id_does_not_double_prefix(srv, api, kw):
    route = api.get(R + "stream/contents/feed/20").mock(
        return_value=httpx.Response(200, json={"id": "x", "items": [make_item(1)]}))
    out = await srv.freshrss_get_articles(GetArticlesParams(**kw))
    assert out["success"] and out["count"] == 1
    assert route.called


async def test_get_articles_by_feed_url_resolves_the_id(srv, api):
    api.get(R + "subscription/list").mock(return_value=httpx.Response(200, json={"subscriptions": [
        sub(7, "Seven", "x", url="https://e.org/seven.xml"),
        sub(20, "Twenty", "y", url="https://e.org/twenty.xml")]}))
    route = api.get(R + "stream/contents/feed/20").mock(
        return_value=httpx.Response(200, json={"id": "x", "items": [make_item(1)]}))
    out = await srv.freshrss_get_articles(GetArticlesParams(feed_id="https://e.org/twenty.xml/"))
    assert out["success"] and route.called


async def test_unknown_feed_url_is_an_error_not_an_empty_list(srv, api):
    api.get(R + "subscription/list").mock(return_value=httpx.Response(200, json={"subscriptions": [
        sub(7, "Seven", "x")]}))
    out = await srv.freshrss_get_articles(GetArticlesParams(feed_id="https://nope.example/feed"))
    assert out["success"] is False and "No subscription matches" in out["error"]


async def test_subscriptions_and_unread_expose_feed_id(srv, api):
    api.get(R + "subscription/list").mock(return_value=httpx.Response(200, json={"subscriptions": [
        sub(7, "Seven", "x", url="https://e.org/seven.xml")]}))
    api.get(R + "unread-count").mock(return_value=httpx.Response(200, json={"unreadcounts": [
        {"id": "feed/7", "count": 3}, {"id": "user/-/label/x", "count": 3}]}))
    subs = await srv.freshrss_list_subscriptions()
    assert subs["subscriptions"][0]["feed_id"] == "7"
    assert subs["subscriptions"][0]["url"] == "https://e.org/seven.xml"
    unread = await srv.freshrss_get_unread_count()
    assert unread["feeds"] == [{"feed_url": "7", "feed_id": "7", "count": 3}]
