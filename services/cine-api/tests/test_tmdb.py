"""TMDB enrichment tests with a mocked httpx transport (no network, no key)."""
import httpx
import pytest

from app import tmdb
from app.config import settings

FAKE_KEY = "test-secret-key-123"

SEARCH_RESULTS = [
    {"id": 841, "title": "Dune", "original_title": "Dune", "release_date": "1984-12-14",
     "overview": "Paul Atreides travels to Arrakis (1984).", "vote_average": 6.2,
     "poster_path": None, "original_language": "en", "popularity": 20.0},
    {"id": 438631, "title": "Dune", "original_title": "Dune", "release_date": "2021-09-15",
     "overview": "Paul Atreides journeys to the most dangerous planet in the universe.",
     "vote_average": 7.78, "poster_path": "/dune-2021.jpg",
     "original_language": "en", "popularity": 90.0},
    {"id": 693134, "title": "Dune: Part Two", "original_title": "Dune: Part Two",
     "release_date": "2024-02-27", "overview": "Paul unites with the Fremen.",
     "vote_average": 8.16, "poster_path": "/dune-2.jpg",
     "original_language": "en", "popularity": 120.0},
]

PROVIDERS = {"results": {
    "IN": {"link": "https://www.themoviedb.org/movie/438631/watch?locale=IN",
           "flatrate": [{"provider_name": "Netflix"}, {"provider_name": "JioHotstar"}],
           "rent": [{"provider_name": "Amazon Video"}],
           "buy": [{"provider_name": "Apple TV"}, {"provider_name": "Amazon Video"}]},
    "US": {"flatrate": [{"provider_name": "Max"}]},
}}


def make_handler(calls, *, fail=False):
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if fail:
            return httpx.Response(500, json={"status_message": "boom"})
        if request.url.path == "/3/search/movie":
            return httpx.Response(200, json={"results": SEARCH_RESULTS})
        if request.url.path == "/3/movie/438631/watch/providers":
            return httpx.Response(200, json=PROVIDERS)
        return httpx.Response(404, json={})
    return handler


@pytest.fixture
def tmdb_calls(monkeypatch):
    calls = []
    monkeypatch.setattr(settings, "tmdb_api_key", FAKE_KEY)
    monkeypatch.setattr(tmdb, "TRANSPORT", httpx.MockTransport(make_handler(calls)))
    tmdb.clear_cache()
    yield calls
    tmdb.clear_cache()


def test_search_without_key(client):
    r = client.get("/api/tmdb/search", params={"q": "Dune"})
    assert r.status_code == 200
    assert r.json()["connected"] is False and r.json()["results"] == []


def test_enrich_without_key(client):
    r = client.get("/api/movies/dune/enrich")
    assert r.status_code == 200
    body = r.json()
    assert body["connected"] is False and body["poster_url"] is None
    assert body["where_to_watch"] == [] and body["region"] == "IN"


def test_search_normalizes_results(client, tmdb_calls):
    r = client.get("/api/tmdb/search", params={"q": "Dune"})
    assert r.status_code == 200 and FAKE_KEY not in r.text
    body = r.json()
    assert body["connected"] is True and len(body["results"]) == 3
    dune_2021 = next(m for m in body["results"] if m["tmdb_id"] == 438631)
    assert dune_2021 == {
        "tmdb_id": 438631, "title": "Dune", "year": 2021,
        "overview": "Paul Atreides journeys to the most dangerous planet in the universe.",
        "rating": 7.8, "poster_url": "https://image.tmdb.org/t/p/w500/dune-2021.jpg",
        "language": "en",
    }
    dune_1984 = next(m for m in body["results"] if m["tmdb_id"] == 841)
    assert dune_1984["poster_url"] is None and dune_1984["year"] == 1984
    # v3 key goes to TMDB as api_key, and only there.
    assert tmdb_calls[0].url.params["api_key"] == FAKE_KEY


def test_enrich_picks_title_and_year_match_with_india_providers(client, tmdb_calls):
    r = client.get("/api/movies/dune/enrich")  # catalogue: Dune (2021)
    assert r.status_code == 200 and FAKE_KEY not in r.text
    body = r.json()
    assert body["connected"] is True and body["available"] is True
    assert body["tmdb_id"] == 438631 and body["year"] == 2021  # not 1984, not Part Two
    assert body["poster_url"] == "https://image.tmdb.org/t/p/w500/dune-2021.jpg"
    assert body["rating"] == 7.8 and "Arrakis" not in body["overview"]
    assert body["where_to_watch"] == [
        {"name": "Netflix", "type": "flatrate"},
        {"name": "JioHotstar", "type": "flatrate"},
        {"name": "Amazon Video", "type": "rent"},
        {"name": "Apple TV", "type": "buy"},
        {"name": "Amazon Video", "type": "buy"},
    ]  # US-only "Max" excluded
    assert body["region"] == "IN" and body["watch_link"].endswith("locale=IN")

    # Second call is served from the in-memory cache (no new TMDB requests).
    calls_before = len(tmdb_calls)
    again = client.get("/api/tmdb/enrich", params={"title": "Dune", "year": 2021})
    assert again.json()["tmdb_id"] == 438631 and len(tmdb_calls) == calls_before


def test_enrich_unknown_catalogue_movie_404(client):
    assert client.get("/api/movies/not-a-movie/enrich").status_code == 404


def test_tmdb_failure_is_graceful_and_never_leaks_key(client, monkeypatch):
    calls = []
    monkeypatch.setattr(settings, "tmdb_api_key", FAKE_KEY)
    monkeypatch.setattr(tmdb, "TRANSPORT", httpx.MockTransport(make_handler(calls, fail=True)))
    tmdb.clear_cache()
    for path, params in [("/api/tmdb/search", {"q": "Dune"}),
                         ("/api/tmdb/enrich", {"title": "Dune", "year": 2021})]:
        r = client.get(path, params=params)
        assert r.status_code == 200  # degraded, never a 500
        assert r.json()["connected"] is True and r.json()["available"] is False
        assert "unavailable" in r.json()["message"]
        assert FAKE_KEY not in r.text


def test_tmdb_timeout_is_graceful(client, monkeypatch):
    def handler(request):
        raise httpx.ConnectTimeout("timed out", request=request)
    monkeypatch.setattr(settings, "tmdb_api_key", FAKE_KEY)
    monkeypatch.setattr(tmdb, "TRANSPORT", httpx.MockTransport(handler))
    tmdb.clear_cache()
    r = client.get("/api/tmdb/enrich", params={"title": "Dune", "year": 2021})
    assert r.status_code == 200 and r.json()["available"] is False
    assert FAKE_KEY not in r.text


def test_v4_bearer_token_sent_as_header_not_query(client, monkeypatch):
    calls = []
    token = "eyJhbGciOiJIUzI1NiJ9.fake.payload"
    monkeypatch.setattr(settings, "tmdb_api_key", token)
    monkeypatch.setattr(tmdb, "TRANSPORT", httpx.MockTransport(make_handler(calls)))
    r = client.get("/api/tmdb/search", params={"q": "Dune"})
    assert r.status_code == 200 and token not in r.text
    assert calls[0].headers["Authorization"] == f"Bearer {token}"
    assert "api_key" not in calls[0].url.params
