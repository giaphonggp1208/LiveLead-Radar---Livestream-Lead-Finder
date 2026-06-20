"""Manual input helpers.

LinkedIn is intentionally manual-only for this MVP. The app stores and analyzes
the URL/details the user provides, but it does not scrape LinkedIn.
"""

from __future__ import annotations

from typing import Any

from core.classifier import normalize_event


def build_manual_linkedin_event(
    linkedin_url: str,
    event_name: str = "",
    description: str = "",
    event_date: str = "",
    event_time: str = "",
    organizer: str = "",
    speaker: str = "",
    region: str = "Global",
    language: str = "English",
) -> dict[str, Any]:
    """Create an event record from a manually pasted LinkedIn URL."""

    return normalize_event(
        {
            "event_name": event_name or "Manual LinkedIn opportunity",
            "url": linkedin_url,
            "platform": "LinkedIn",
            "status": "Unknown",
            "date": event_date,
            "time": event_time,
            "location": "LinkedIn",
            "online_offline_hybrid": "Online",
            "organizer": organizer,
            "speaker": speaker,
            "topic": event_name or "LinkedIn event or post",
            "description": description,
            "target_audience": "",
            "estimated_scale": "Manual review needed",
            "interaction_method": "Manual comment + manual follow-up DM",
            "region": region or "Global",
            "language": language or "English",
            "source": "Manual LinkedIn input",
            "notes": "LinkedIn URL was manually entered. No automated scraping was used.",
        }
    )


def build_manual_event(
    event_name: str,
    url: str = "",
    platform: str = "Manual Entry",
    description: str = "",
    event_date: str = "",
    event_time: str = "",
    location: str = "",
    online_offline_hybrid: str = "Online",
    organizer: str = "",
    speaker: str = "",
    topic: str = "",
    target_audience: str = "",
    estimated_scale: str = "Manual review needed",
    region: str = "Global",
    language: str = "English",
) -> dict[str, Any]:
    """Create an event record from a user's manual form input."""

    return normalize_event(
        {
            "event_name": event_name or "Manual event",
            "url": url,
            "platform": platform or "Manual Entry",
            "status": "Unknown",
            "date": event_date,
            "time": event_time,
            "location": location,
            "online_offline_hybrid": online_offline_hybrid,
            "organizer": organizer,
            "speaker": speaker,
            "topic": topic or event_name,
            "description": description,
            "target_audience": target_audience,
            "estimated_scale": estimated_scale,
            "interaction_method": "Manual comment + manual follow-up DM",
            "region": region or "Global",
            "language": language or "English",
            "source": "Manual input",
        }
    )

