"""Live TMDB enrichment: search, posters and India watch providers.

Everything here is optional. Without ``TMDB_API_KEY`` the API reports
``connected: False`` and the frontend keeps its demo catalogue, generated
poster cards and labelled where-to-watch placeholder. With a key set, the
movie modal shows the real TMDB poster/overview/rating and the streaming,
rent and buy providers TMDB lists for India (region ``IN``).

The key is read from settings on every call (so tests can monkeypatch it),
is only ever sent to api.themoviedb.org, and is never logged or returned:
TMDB/httpx error strings can embed the request URL (and therefore the
``api_key`` query parameter), so failures return a fixed message instead.
Both TMDB credential styles work: a v3 API key (sent as ``api_key``) and a
v4 read access token (a JWT, sent as a Bearer header).
"""
from __future__ import annotations

import logging
import re

import httpx

from .config import settings

log = logging.getLogger("cinemind.tmdb")

API_BASE = "https://api.themoviedb.org/3"
IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
REGION = "IN"
TIMEOUT_SECONDS = 8.0

NOT_CONNECTED_MESSAGE = (
    "Set TMDB_API_KEY to enable live TMDB posters, search and "
    "where-to-watch; demo catalogue is active."
)
UNAVAILABLE_MESSAGE = "TMDB enrichment is unavailable right now; showing demo catalogue data."

# Tests inject an httpx.MockTransport here; production leaves it None.
TRANSPORT: httpx.BaseTransport | None = None

# In-memory cache of successful enrichments, keyed by (title, year).
# Serverless instances are short-lived, so this is a best-effort warm cache.
_cache: dict[tuple[str, int | None], dict] = {}


def clear_cache() -> None:
    _cache.clear()


def is_connected() -> bool:
    return bool(settings.tmdb_api_key)


def _get(path: str, params: dict | None = None) -> dict:
    """GET a TMDB endpoint. Raises httpx.HTTPError on any failure."""
    key = settings.tmdb_api_key
    params = dict(params or {})
    headers = {"Accept": "application/json"}
    if key.startswith("eyJ"):  # v4 read access token (JWT)
        headers["Authorization"] = f"Bearer {key}"
    else:  # v3 API key
        params["api_key"] = key
    with httpx.Client(transport=TRANSPORT, timeout=TIMEOUT_SECONDS) as client:
        resp = client.get(f"{API_BASE}{path}", params=params, headers=headers)
    resp.raise_for_status()
    return resp.json()


def _year_of(raw: dict) -> int | None:
    date = raw.get("release_date") or ""
    return int(date[:4]) if len(date) >= 4 and date[:4].isdigit() else None


def normalize_movie(raw: dict) -> dict:
    poster_path = raw.get("poster_path")
    rating = raw.get("vote_average")
    return {
        "tmdb_id": raw.get("id"),
        "title": raw.get("title") or raw.get("original_title") or "",
        "year": _year_of(raw),
        "overview": raw.get("overview") or None,
        "rating": round(float(rating), 1) if rating is not None else None,
        "poster_url": f"{IMAGE_BASE}{poster_path}" if poster_path else None,
        "backdrop_url": f"https://image.tmdb.org/t/p/w1280{raw['backdrop_path']}" if raw.get("backdrop_path") else None,
        "language": raw.get("original_language") or None,
    }


def search_movies(query: str, limit: int = 10) -> dict:
    """Normalized TMDB movie search; never raises, never leaks the key."""
    if not is_connected():
        return {"connected": False, "available": False,
                "message": NOT_CONNECTED_MESSAGE, "results": []}
    if not query.strip():
        return {"connected": True, "available": True, "message": None, "results": []}
    try:
        data = _get("/search/movie", {"query": query, "include_adult": "false", "page": 1})
    except Exception:  # timeout, DNS, 401/429/5xx — degrade, don't 500
        log.warning("TMDB search failed (details withheld: may contain credentials)")
        return {"connected": True, "available": False,
                "message": UNAVAILABLE_MESSAGE, "results": []}
    results = [normalize_movie(r) for r in data.get("results", [])[:limit]]
    return {"connected": True, "available": True, "message": None, "results": results}


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def _best_match(raw_results: list[dict], title: str, year: int | None) -> dict | None:
    """Pick the TMDB result that best matches a catalogue title + year."""
    wanted = _norm_title(title)
    best, best_score = None, float("-inf")
    for raw in raw_results:
        score = 0.0
        titles = {_norm_title(raw.get("title") or ""), _norm_title(raw.get("original_title") or "")}
        if wanted in titles:
            score += 100
        elif any(wanted in t or t in wanted for t in titles if t):
            score += 40
        candidate_year = _year_of(raw)
        if year is not None and candidate_year is not None:
            diff = abs(candidate_year - year)
            score += 50 if diff == 0 else max(0, 20 - diff * 5)
        # Popularity only breaks ties between same-title/same-year results.
        score += min(float(raw.get("popularity") or 0), 50) / 100
        if score > best_score:
            best, best_score = raw, score
    # Require at least a plausible title match; a wrong poster is worse than none.
    return best if best_score >= 40 else None


def _watch_providers(tmdb_id: int) -> tuple[list[dict], str | None]:
    """India flatrate/rent/buy provider names for a TMDB movie id."""
    data = _get(f"/movie/{tmdb_id}/watch/providers")
    india = (data.get("results") or {}).get(REGION) or {}
    providers, seen = [], set()
    for kind in ("flatrate", "rent", "buy"):
        for entry in india.get(kind) or []:
            name = entry.get("provider_name")
            if name and (name, kind) not in seen:
                seen.add((name, kind))
                providers.append({"name": name, "type": kind})
    return providers, india.get("link")


def _empty_enrichment(title: str, year: int | None, *, connected: bool, message: str) -> dict:
    return {"connected": connected, "available": False, "message": message,
            "title": title, "year": year, "tmdb_id": None, "poster_url": None,
            "overview": None, "rating": None, "language": None,
            "where_to_watch": [], "region": REGION, "watch_link": None}


def enrich_movie(title: str, year: int | None = None) -> dict:
    """Poster/overview/rating + India providers for one catalogue movie.

    Never raises: no key -> ``connected: False``; TMDB failure or no match ->
    ``connected: True, available: False`` with a plain message, so the
    frontend simply keeps its demo presentation.
    """
    if not is_connected():
        return _empty_enrichment(title, year, connected=False, message=NOT_CONNECTED_MESSAGE)
    cache_key = (title.lower().strip(), year)
    if cache_key in _cache:
        return _cache[cache_key]
    try:
        data = _get("/search/movie", {"query": title, "include_adult": "false", "page": 1})
    except Exception:
        log.warning("TMDB enrich search failed (details withheld: may contain credentials)")
        return _empty_enrichment(title, year, connected=True, message=UNAVAILABLE_MESSAGE)
    match = _best_match(data.get("results", []), title, year)
    if match is None:
        return _empty_enrichment(
            title, year, connected=True,
            message=f"No TMDB match found for “{title}”; showing demo catalogue data.")
    result = normalize_movie(match)
    providers, watch_link, message = [], None, None
    try:
        providers, watch_link = _watch_providers(result["tmdb_id"])
    except Exception:
        # Poster/overview are still useful even if providers fail.
        log.warning("TMDB watch-provider lookup failed (details withheld)")
        message = "TMDB poster loaded, but where-to-watch is unavailable right now."
    enrichment = {
        "connected": True, "available": True, "message": message,
        "title": result["title"], "year": result["year"],
        "tmdb_id": result["tmdb_id"], "poster_url": result["poster_url"],
        "overview": result["overview"], "rating": result["rating"],
        "language": result["language"], "where_to_watch": providers,
        "region": REGION, "watch_link": watch_link,
    }
    _cache[cache_key] = enrichment
    return enrichment


def home_rows(limit: int = 18) -> dict:
    """Trending + Indian-cinema rows for the Netflix-style home page."""
    if not is_connected():
        return {"connected": False, "available": False,
                "message": NOT_CONNECTED_MESSAGE, "trending": [], "indian": []}
    try:
        trending = _get("/trending/movie/week", {"page": 1})
        indian = _get("/discover/movie", {
            "sort_by": "popularity.desc", "include_adult": "false", "page": 1,
            "with_original_language": "hi|ta|te|ml|kn|mr", "region": "IN",
            "vote_count.gte": 50})
    except Exception:
        log.warning("TMDB home rows failed (details withheld: may contain credentials)")
        return {"connected": True, "available": False,
                "message": UNAVAILABLE_MESSAGE, "trending": [], "indian": []}
    norm = lambda rows: [normalize_movie(r) for r in rows[:limit] if r.get("poster_path")]
    return {"connected": True, "available": True, "message": None,
            "trending": norm(trending.get("results", [])),
            "indian": norm(indian.get("results", []))}
