"""Lead scoring for livestream and event opportunities."""

from __future__ import annotations

import re
from typing import Any


MAX_SCORES = {
    "industry_fit": 25,
    "target_customer_fit": 25,
    "audience_scale_score": 15,
    "organizer_speaker_quality": 10,
    "interaction_opportunity": 10,
    "region_fit": 10,
    "follow_up_potential": 5,
}


CUSTOMER_SIGNAL_WORDS = [
    "founder",
    "ceo",
    "cfo",
    "cmo",
    "director",
    "manager",
    "leader",
    "investor",
    "asset manager",
    "donor",
    "fundraiser",
    "nonprofit",
    "enterprise",
    "institutional",
    "bank",
    "fintech",
    "operator",
    "partnership",
    "business",
]

HIGH_AUDIENCE_SIGNAL_WORDS = [
    "large",
    "global",
    "summit",
    "conference",
    "festival",
    "expo",
    "world",
    "major",
    "famous",
    "popular",
    "thousand",
    "million",
    "livestream marathon",
]


def score_event(
    event: dict[str, Any],
    selected_industry: str = "",
    selected_region: str = "",
) -> dict[str, Any]:
    """Add component scores, total lead score, priority, and score reason."""

    scored = event.copy()
    scored["industry_fit"] = _score_industry_fit(scored, selected_industry)
    scored["target_customer_fit"] = _score_target_customer_fit(scored)
    scored["audience_scale_score"] = _score_audience_scale(scored)
    scored["organizer_speaker_quality"] = _score_organizer_speaker(scored)
    scored["interaction_opportunity"] = _score_interaction_opportunity(scored)
    scored["region_fit"] = _score_region_fit(scored, selected_region)
    scored["follow_up_potential"] = _score_follow_up_potential(scored)

    # The component maximums total 100, so the lead score is a weighted sum.
    lead_score = sum(int(scored[field]) for field in MAX_SCORES)
    scored["lead_score"] = max(0, min(100, lead_score))
    scored["priority"] = priority_from_score(scored["lead_score"])
    scored["reason_for_score"] = _build_reason(scored)
    return scored


def priority_from_score(score: int | float) -> str:
    if score >= 80:
        return "A"
    if score >= 60:
        return "B"
    if score >= 40:
        return "C"
    return "D"


def passes_high_audience_requirement(
    event: dict[str, Any],
    min_view_threshold: int = 500,
) -> tuple[bool, str]:
    """Return whether an event has enough public audience/view signal.

    Known YouTube view/current-viewer numbers are treated strictly. If no
    numeric view signal is public, the event needs a strong scale signal such as
    summit, conference, global, large, or a high audience score.
    """

    numeric_signal = _audience_number(event)
    if numeric_signal is not None:
        if numeric_signal >= min_view_threshold:
            return True, f"audience/view signal {numeric_signal:,} >= {min_view_threshold:,}"
        return False, f"low public view signal {numeric_signal:,} < {min_view_threshold:,}"

    platform = str(event.get("platform", "")).lower()
    status = str(event.get("status", "")).lower()
    text = _combined_text(event)
    scale = str(event.get("estimated_scale", "")).lower()
    audience_score = int(event.get("audience_scale_score") or 0)
    has_non_numeric_scale_signal = audience_score >= 15 or any(
        word in f"{text} {scale}" for word in HIGH_AUDIENCE_SIGNAL_WORDS
    )

    if "youtube" in platform:
        if status == "upcoming" and has_non_numeric_scale_signal:
            return True, "upcoming YouTube event with strong scale signal"
        return False, "missing public YouTube view/current-viewer signal"

    if has_non_numeric_scale_signal:
        return True, "strong non-numeric audience signal"

    return False, "missing strong public audience/view signal"


def _score_industry_fit(event: dict[str, Any], selected_industry: str) -> int:
    industry = str(event.get("industry", "")).lower()
    topic_text = _combined_text(event)
    preferred = selected_industry.lower().strip()

    if preferred and preferred != "custom":
        if preferred in industry or preferred in topic_text:
            return 25
        return 12 if industry and industry != "unknown" else 8

    return 22 if industry and industry != "unknown" else 10


def _score_target_customer_fit(event: dict[str, Any]) -> int:
    text = _combined_text(event)
    matches = sum(1 for word in CUSTOMER_SIGNAL_WORDS if word in text)
    if matches >= 5:
        return 25
    if matches >= 3:
        return 20
    if matches >= 1:
        return 15
    if event.get("target_audience"):
        return 12
    return 6


def _score_audience_scale(event: dict[str, Any]) -> int:
    scale = str(event.get("estimated_scale", "")).lower()
    largest = _audience_number(event) or 0

    if largest >= 1000 or any(word in scale for word in ["global", "large", "summit"]):
        return 15
    if largest >= 250 or any(word in scale for word in ["medium", "regional", "conference"]):
        return 11
    if largest >= 50 or "small" in scale:
        return 7
    return 5


def _audience_number(event: dict[str, Any]) -> int | None:
    numeric_fields = [
        event.get("current_viewers"),
        event.get("view_count"),
    ]
    for value in numeric_fields:
        number = _safe_int(value)
        if number is not None:
            return number

    scale = str(event.get("estimated_scale", ""))
    numbers = [int(number.replace(",", "")) for number in re.findall(r"\d[\d,]*", scale)]
    if numbers:
        return max(numbers)
    return None


def _safe_int(value: Any) -> int | None:
    if value in {None, ""}:
        return None
    try:
        return int(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _score_organizer_speaker(event: dict[str, Any]) -> int:
    organizer = str(event.get("organizer", "")).strip()
    speaker = str(event.get("speaker", "")).strip()
    text = f"{organizer} {speaker}".lower()

    score = 0
    if organizer:
        score += 5
    if speaker:
        score += 3
    if any(word in text for word in ["summit", "association", "foundation", "institute", "global"]):
        score += 2
    return min(10, score)


def _score_interaction_opportunity(event: dict[str, Any]) -> int:
    status = str(event.get("status", "")).lower()
    platform = str(event.get("platform", "")).lower()
    mode = str(event.get("online_offline_hybrid", "")).lower()

    score = 4
    if status in {"live", "upcoming"}:
        score += 3
    if any(word in platform for word in ["youtube", "linkedin", "event", "webinar"]):
        score += 2
    if any(word in mode for word in ["online", "hybrid"]):
        score += 1
    return min(10, score)


def _score_region_fit(event: dict[str, Any], selected_region: str) -> int:
    event_region = str(event.get("region", "")).lower()
    selected = selected_region.lower().strip()

    if not selected or selected in {"global", "any"}:
        return 8 if event_region else 6
    if selected in event_region:
        return 10
    if any(word in event_region for word in ["global", "online", "virtual", "worldwide"]):
        return 8
    return 4


def _score_follow_up_potential(event: dict[str, Any]) -> int:
    score = 1
    if event.get("url"):
        score += 1
    if event.get("organizer"):
        score += 1
    if event.get("speaker"):
        score += 1
    if event.get("target_audience"):
        score += 1
    return min(5, score)


def _build_reason(event: dict[str, Any]) -> str:
    signals = []
    if event["industry_fit"] >= 20:
        signals.append("strong industry fit")
    if event["target_customer_fit"] >= 20:
        signals.append("clear target customer signals")
    if event["audience_scale_score"] >= 11:
        signals.append("meaningful audience scale")
    if event["interaction_opportunity"] >= 8:
        signals.append("good comment and follow-up opportunity")
    if event["region_fit"] >= 8:
        signals.append("region is aligned or broadly reachable")

    if not signals:
        return "Limited public signals, so this needs manual review before outreach."
    return "Score driven by " + ", ".join(signals[:4]) + "."


def _combined_text(event: dict[str, Any]) -> str:
    parts = [
        event.get("event_name", ""),
        event.get("industry", ""),
        event.get("sub_industry", ""),
        event.get("topic", ""),
        event.get("description", ""),
        event.get("target_audience", ""),
        event.get("organizer", ""),
        event.get("speaker", ""),
    ]
    return " ".join(str(part).lower() for part in parts if part)
