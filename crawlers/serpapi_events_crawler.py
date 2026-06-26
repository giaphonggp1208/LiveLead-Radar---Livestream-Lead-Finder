"""SerpAPI event search.

When SERPAPI_API_KEY is unavailable, this module returns local sample data. That
keeps the app useful for manual testing and demos.
"""

from __future__ import annotations

import csv
import os
import re
from pathlib import Path
from typing import Any

import requests

from core.classifier import normalize_event


SERPAPI_URL = "https://serpapi.com/search.json"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DATA_PATH = PROJECT_ROOT / "data" / "sample_events.csv"
GENERIC_SEARCH_TERMS = {
    "event",
    "events",
    "livestream",
    "live",
    "online",
    "summit",
    "webinar",
    "conference",
}
BROAD_REGIONS = {
    "global",
    "any",
    "online",
    "asia",
    "europe",
    "north america",
    "south america",
    "middle east",
    "africa",
    "apac",
    "emea",
    "worldwide",
}


def search_serpapi_events(
    keyword: str,
    region: str = "Global",
    max_results: int = 10,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Search Google Events through SerpAPI or return mock data."""

    warnings: list[str] = []
    api_key = os.getenv("SERPAPI_API_KEY", "").strip()
    if not api_key:
        warnings.append("SERPAPI_API_KEY is not set. Showing mock/sample results.")
        return _mock_events(keyword, region, max_results), warnings

    try:
        events = _search_serpapi(api_key, keyword, region, max_results)
    except requests.RequestException as error:
        warnings.append(
            f"SerpAPI request failed ({error.__class__.__name__}). Showing mock/sample results."
        )
        return _mock_events(keyword, region, max_results), warnings

    if not events:
        warnings.append("SerpAPI returned no event results. Showing mock/sample results.")
        return _mock_events(keyword, region, max_results), warnings

    return events[:max_results], warnings


def _search_serpapi(
    api_key: str,
    keyword: str,
    region: str,
    max_results: int,
) -> list[dict[str, Any]]:
    try:
        events = _search_google_events(api_key, keyword, region, max_results)
    except requests.RequestException:
        events = []

    if events:
        return events
    return _search_google_search(api_key, keyword, region, max_results)


def _search_google_events(
    api_key: str,
    keyword: str,
    region: str,
    max_results: int,
) -> list[dict[str, Any]]:
    params = {
        "engine": "google_events",
        "q": keyword,
        "api_key": api_key,
        "hl": "en",
    }
    if _should_send_location(region):
        params["location"] = region

    response = requests.get(SERPAPI_URL, params=params, timeout=25)
    response.raise_for_status()
    payload = response.json()

    events = []
    for item in payload.get("events_results", [])[:max_results]:
        date_info = item.get("date", {}) or {}
        venue = item.get("venue", {}) or {}
        address = venue.get("address")
        if isinstance(address, list):
            address_text = ", ".join(address)
        else:
            address_text = address or item.get("address", "")

        events.append(
            normalize_event(
                {
                    "event_name": item.get("title", "Google event"),
                    "url": item.get("link") or item.get("event_location_map", {}).get("link", ""),
                    "platform": "Google Events",
                    "status": "Unknown",
                    "date": date_info.get("start_date", ""),
                    "time": date_info.get("when", ""),
                    "location": venue.get("name") or address_text or "Online",
                    "online_offline_hybrid": _mode_from_location(address_text),
                    "organizer": item.get("organizer", ""),
                    "speaker": "",
                    "topic": item.get("title", ""),
                    "description": item.get("description", ""),
                    "target_audience": "",
                    "estimated_scale": "Unknown",
                    "interaction_method": "Event page comment/contact + follow-up research",
                    "region": region or "Global",
                    "language": "Unknown",
                    "source": "SerpAPI Google Events",
                }
            )
        )
    return events


def _search_google_search(
    api_key: str,
    keyword: str,
    region: str,
    max_results: int,
) -> list[dict[str, Any]]:
    query = keyword
    helper_terms = ["event", "livestream", "webinar", "summit"]
    if not any(term in keyword.lower() for term in helper_terms):
        query = f"{keyword} event livestream webinar summit"

    params = {
        "engine": "google",
        "q": query,
        "api_key": api_key,
        "hl": "en",
        "num": max_results,
    }
    if _should_send_location(region):
        params["location"] = region

    response = requests.get(SERPAPI_URL, params=params, timeout=25)
    response.raise_for_status()
    payload = response.json()

    events = []
    for item in payload.get("organic_results", [])[:max_results]:
        title = item.get("title", "Google search result")
        snippet = item.get("snippet", "")
        date_text = _extract_date_from_text(f"{title} {snippet}")
        source = item.get("source", "Google Search")
        link = item.get("link", "")

        events.append(
            normalize_event(
                {
                    "event_name": title,
                    "url": link,
                    "platform": "Google Search",
                    "status": "Unknown",
                    "date": date_text,
                    "time": "",
                    "location": "Search result",
                    "online_offline_hybrid": "Unknown",
                    "organizer": source,
                    "speaker": "",
                    "topic": title,
                    "description": snippet,
                    "target_audience": "",
                    "estimated_scale": "Unknown",
                    "interaction_method": "Review result page, then comment/contact manually where appropriate",
                    "region": region or "Global",
                    "language": "Unknown",
                    "source": "SerpAPI Google Search fallback",
                    "notes": "Google Events returned no structured event results, so this row came from organic Google Search.",
                }
            )
        )
    return events


def _extract_date_from_text(text: str) -> str:
    patterns = [
        r"\d{4}-\d{2}-\d{2}",
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\s*[-\u2013]\s*\d{1,2},?\s+20\d{2}",
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+20\d{2}",
        r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+20\d{2}",
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\s*[-\u2013]\s*\d{1,2}",
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}",
        r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(0)
    return ""


def _mode_from_location(location: str) -> str:
    text = str(location).lower()
    if "online" in text or "virtual" in text or "webinar" in text:
        return "Online"
    return "Offline"


def _should_send_location(region: str) -> bool:
    """SerpAPI location works best with city/country names, not broad regions."""

    return bool(region and region.lower().strip() not in BROAD_REGIONS)


def _mock_events(keyword: str, region: str, max_results: int) -> list[dict[str, Any]]:
    rows = _read_sample_rows()
    filtered = _filter_rows(rows, keyword, region)
    if not filtered:
        filtered = rows

    events = []
    for row in filtered[:max_results]:
        row = dict(row)
        row["platform"] = row.get("platform") or "Google Events"
        row["source"] = "Mock sample data"
        row["interaction_method"] = row.get("interaction_method") or "Event page comment/contact + follow-up research"
        events.append(normalize_event(row))
    return events


def _read_sample_rows() -> list[dict[str, Any]]:
    if not SAMPLE_DATA_PATH.exists():
        return []
    with SAMPLE_DATA_PATH.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def _filter_rows(
    rows: list[dict[str, Any]],
    keyword: str,
    region: str,
) -> list[dict[str, Any]]:
    keyword_terms = [term.lower() for term in keyword.split() if term.strip()]
    meaningful_terms = [
        term for term in keyword_terms if term not in GENERIC_SEARCH_TERMS and len(term) > 2
    ]
    terms_to_match = meaningful_terms or keyword_terms
    region_text = region.lower().strip()

    scored_matches = []
    for row in rows:
        text = " ".join(str(value).lower() for value in row.values())
        match_count = sum(1 for term in terms_to_match if term in text)
        if not terms_to_match or match_count > 0:
            scored_matches.append((match_count, row))

    scored_matches.sort(key=lambda item: item[0], reverse=True)
    keyword_matches = [row for _, row in scored_matches]

    if not region_text or region_text in {"global", "any"}:
        return keyword_matches

    region_matches = [
        row
        for row in keyword_matches
        if region_text in str(row.get("region", "")).lower()
        or "global" in str(row.get("region", "")).lower()
    ]
    return region_matches or keyword_matches
