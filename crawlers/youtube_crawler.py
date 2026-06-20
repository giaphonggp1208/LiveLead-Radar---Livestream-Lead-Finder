"""YouTube livestream/event search.

If YOUTUBE_API_KEY is set, this module queries the YouTube Data API. Without a
key, it returns local sample data so the MVP remains usable.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Any

import requests

from core.classifier import normalize_event


YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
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


def search_youtube_events(
    keyword: str,
    region: str = "Global",
    max_results: int = 10,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Search YouTube or return mock data when no API key is configured."""

    warnings: list[str] = []
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        warnings.append("YOUTUBE_API_KEY is not set. Showing mock/sample results.")
        return _mock_events(keyword, region, max_results), warnings

    try:
        events = _search_youtube_api(api_key, keyword, region, max_results)
    except requests.RequestException as error:
        warnings.append(
            f"YouTube API request failed ({error.__class__.__name__}). Showing mock/sample results."
        )
        return _mock_events(keyword, region, max_results), warnings

    if not events:
        warnings.append("YouTube API returned no results. Showing mock/sample results.")
        return _mock_events(keyword, region, max_results), warnings

    return events[:max_results], warnings


def _search_youtube_api(
    api_key: str,
    keyword: str,
    region: str,
    max_results: int,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    event_types = ["live", "upcoming", "completed"]
    per_type = max(1, min(50, max_results // len(event_types) + 2))

    for event_type in event_types:
        params = {
            "key": api_key,
            "part": "snippet",
            "q": keyword,
            "type": "video",
            "eventType": event_type,
            "maxResults": per_type,
            "order": "date",
        }
        response = requests.get(YOUTUBE_SEARCH_URL, params=params, timeout=20)
        response.raise_for_status()
        payload = response.json()

        for item in payload.get("items", []):
            snippet = item.get("snippet", {})
            video_id = item.get("id", {}).get("videoId", "")
            published_at = snippet.get("publishedAt", "")
            live_hint = snippet.get("liveBroadcastContent") or event_type
            title = snippet.get("title", "YouTube livestream")

            events.append(
                normalize_event(
                    {
                        "id": f"youtube-{video_id}",
                        "event_name": title,
                        "url": f"https://www.youtube.com/watch?v={video_id}",
                        "platform": "YouTube",
                        "status": _youtube_status(live_hint),
                        "date": published_at[:10],
                        "time": published_at[11:16] if len(published_at) >= 16 else "",
                        "location": "YouTube",
                        "online_offline_hybrid": "Online",
                        "organizer": snippet.get("channelTitle", ""),
                        "speaker": "",
                        "topic": title,
                        "description": snippet.get("description", ""),
                        "target_audience": "",
                        "estimated_scale": "Unknown",
                        "interaction_method": "YouTube live chat/comment + follow-up research",
                        "region": region or "Global",
                        "language": "Unknown",
                        "source": "YouTube Data API",
                    }
                )
            )
    return events


def _youtube_status(live_hint: str) -> str:
    hint = str(live_hint).lower()
    if hint == "live":
        return "Live"
    if hint == "upcoming":
        return "Upcoming"
    if hint == "completed" or hint == "none":
        return "Past"
    return "Unknown"


def _mock_events(keyword: str, region: str, max_results: int) -> list[dict[str, Any]]:
    rows = _read_sample_rows()
    filtered = _filter_rows(rows, keyword, region)
    if not filtered:
        filtered = rows

    events = []
    for row in filtered[:max_results]:
        row = dict(row)
        row["platform"] = "YouTube" if not row.get("platform") else row["platform"]
        row["source"] = "Mock sample data"
        row["interaction_method"] = row.get("interaction_method") or "Comment + follow-up DM"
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
