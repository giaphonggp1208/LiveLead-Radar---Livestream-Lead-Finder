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
YOUTUBE_VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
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
    include_completed: bool = True,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Search YouTube or return mock data when no API key is configured."""

    warnings: list[str] = []
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        warnings.append("YOUTUBE_API_KEY is not set. Showing mock/sample results.")
        return _mock_events(keyword, region, max_results), warnings

    try:
        events = _search_youtube_api(api_key, keyword, region, max_results, include_completed)
    except requests.RequestException as error:
        warnings.append(
            f"YouTube API request failed ({error.__class__.__name__}). Showing mock/sample results."
        )
        return _mock_events(keyword, region, max_results), warnings

    if not events:
        if include_completed:
            warnings.append(
                "YouTube API is connected, but no matching YouTube results were found. "
                "Showing mock/sample results."
            )
        else:
            warnings.append(
                "YouTube API is connected, but no matching live/upcoming broadcasts "
                "were found for this keyword. Showing mock/sample results."
            )
        return _mock_events(keyword, region, max_results), warnings

    return events[:max_results], warnings


def _search_youtube_api(
    api_key: str,
    keyword: str,
    region: str,
    max_results: int,
    include_completed: bool,
) -> list[dict[str, Any]]:
    raw_items: list[dict[str, Any]] = []
    event_types = ["live", "upcoming"]
    if include_completed:
        event_types.append("completed")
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
        raw_items.extend(payload.get("items", []))

    return _normalize_youtube_items(api_key, raw_items, region)[:max_results]


def _normalize_youtube_items(
    api_key: str,
    items: list[dict[str, Any]],
    region: str,
) -> list[dict[str, Any]]:
    unique_items: dict[str, dict[str, Any]] = {}
    for item in items:
        video_id = item.get("id", {}).get("videoId", "")
        if video_id and video_id not in unique_items:
            unique_items[video_id] = item

    video_details = _fetch_video_details(api_key, list(unique_items))

    events: list[dict[str, Any]] = []
    for video_id, item in unique_items.items():
        snippet = item.get("snippet", {})
        details = video_details.get(video_id, {})
        details_snippet = details.get("snippet", {})
        live_details = details.get("liveStreamingDetails", {}) or {}
        statistics = details.get("statistics", {}) or {}
        title = details_snippet.get("title") or snippet.get("title", "YouTube livestream")
        date_text, time_text = _live_date_time(snippet, live_details)
        status = _youtube_status_from_details(snippet, live_details)
        estimated_scale = _estimated_scale_from_details(live_details, statistics)
        current_viewers = _safe_int(live_details.get("concurrentViewers"))
        view_count = _safe_int(statistics.get("viewCount"))

        events.append(
            normalize_event(
                {
                    "id": f"youtube-{video_id}",
                    "event_name": title,
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "platform": "YouTube",
                    "status": status,
                    "date": date_text,
                    "time": time_text,
                    "location": "YouTube",
                    "online_offline_hybrid": "Online",
                    "organizer": details_snippet.get("channelTitle")
                    or snippet.get("channelTitle", ""),
                    "speaker": "",
                    "topic": title,
                    "description": details_snippet.get("description")
                    or snippet.get("description", ""),
                    "target_audience": "",
                    "estimated_scale": estimated_scale,
                    "current_viewers": current_viewers or "",
                    "view_count": view_count or "",
                    "audience_signal": _audience_signal(current_viewers, view_count),
                    "interaction_method": "YouTube live chat/comment + follow-up research",
                    "region": region or "Global",
                    "language": "Unknown",
                    "source": "YouTube Data API",
                }
            )
        )
    return events


def _fetch_video_details(api_key: str, video_ids: list[str]) -> dict[str, dict[str, Any]]:
    details: dict[str, dict[str, Any]] = {}
    for start in range(0, len(video_ids), 50):
        chunk = video_ids[start : start + 50]
        if not chunk:
            continue
        params = {
            "key": api_key,
            "part": "snippet,liveStreamingDetails,statistics",
            "id": ",".join(chunk),
            "maxResults": len(chunk),
        }
        response = requests.get(YOUTUBE_VIDEOS_URL, params=params, timeout=20)
        response.raise_for_status()
        payload = response.json()
        for item in payload.get("items", []):
            video_id = item.get("id", "")
            if video_id:
                details[video_id] = item
    return details


def _live_date_time(
    search_snippet: dict[str, Any],
    live_details: dict[str, Any],
) -> tuple[str, str]:
    start_time = (
        live_details.get("scheduledStartTime")
        or live_details.get("actualStartTime")
        or live_details.get("actualEndTime")
        or search_snippet.get("publishedAt", "")
    )
    return start_time[:10], start_time[11:16] if len(start_time) >= 16 else ""


def _youtube_status_from_details(
    search_snippet: dict[str, Any],
    live_details: dict[str, Any],
) -> str:
    if live_details.get("actualEndTime"):
        return "Past"
    if live_details.get("actualStartTime"):
        return "Live"
    if live_details.get("scheduledStartTime"):
        return "Upcoming"

    hint = str(search_snippet.get("liveBroadcastContent", "")).lower()
    if hint == "live":
        return "Live"
    if hint == "upcoming":
        return "Upcoming"
    if hint == "completed" or hint == "none":
        return "Past"
    return "Unknown"


def _estimated_scale_from_details(
    live_details: dict[str, Any],
    statistics: dict[str, Any],
) -> str:
    current_viewers = _safe_int(live_details.get("concurrentViewers"))
    if current_viewers:
        return f"{current_viewers:,} current viewers"

    view_count = _safe_int(statistics.get("viewCount"))
    if view_count:
        return f"{view_count:,} views"

    return "Unknown"


def _audience_signal(current_viewers: int, view_count: int) -> str:
    if current_viewers:
        return f"{current_viewers:,} current viewers on YouTube"
    if view_count:
        return f"{view_count:,} YouTube views"
    return "No public view signal"


def _safe_int(value: Any) -> int:
    try:
        return int(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return 0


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
