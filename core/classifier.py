"""Rule-based classification and normalization helpers."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any


EVENT_FIELDS = [
    "id",
    "event_name",
    "url",
    "platform",
    "status",
    "date",
    "time",
    "location",
    "online_offline_hybrid",
    "organizer",
    "speaker",
    "industry",
    "sub_industry",
    "topic",
    "description",
    "target_audience",
    "estimated_scale",
    "current_viewers",
    "view_count",
    "audience_signal",
    "interaction_method",
    "region",
    "language",
    "source",
    "industry_fit",
    "target_customer_fit",
    "audience_scale_score",
    "organizer_speaker_quality",
    "interaction_opportunity",
    "region_fit",
    "follow_up_potential",
    "lead_score",
    "priority",
    "reason_for_score",
    "pre_event_comment",
    "live_event_comment",
    "post_event_comment",
    "follow_up_dm",
    "lead_generation_angle",
    "status_interaction_strategy",
    "multi_platform_interaction_plan",
    "genai_used",
    "genai_customer_presence",
    "genai_sales_reasoning",
    "genai_best_channels",
    "genai_search_queries",
    "genai_confidence_score",
    "next_action",
    "work_status",
    "notes",
]


DEFAULT_EVENT = {
    "id": "",
    "event_name": "",
    "url": "",
    "platform": "",
    "status": "Unknown",
    "date": "",
    "time": "",
    "location": "",
    "online_offline_hybrid": "Online",
    "organizer": "",
    "speaker": "",
    "industry": "Unknown",
    "sub_industry": "Unknown",
    "topic": "",
    "description": "",
    "target_audience": "",
    "estimated_scale": "Unknown",
    "current_viewers": "",
    "view_count": "",
    "audience_signal": "",
    "interaction_method": "Comment + follow-up DM",
    "region": "Global",
    "language": "English",
    "source": "",
    "industry_fit": 0,
    "target_customer_fit": 0,
    "audience_scale_score": 0,
    "organizer_speaker_quality": 0,
    "interaction_opportunity": 0,
    "region_fit": 0,
    "follow_up_potential": 0,
    "lead_score": 0,
    "priority": "D",
    "reason_for_score": "",
    "pre_event_comment": "",
    "live_event_comment": "",
    "post_event_comment": "",
    "follow_up_dm": "",
    "lead_generation_angle": "",
    "status_interaction_strategy": "",
    "multi_platform_interaction_plan": "",
    "genai_used": "No",
    "genai_customer_presence": "",
    "genai_sales_reasoning": "",
    "genai_best_channels": "",
    "genai_search_queries": "",
    "genai_confidence_score": "",
    "next_action": "",
    "work_status": "Not Started",
    "notes": "",
}


INDUSTRY_RULES = [
    {
        "industry": "Charity",
        "sub_industry": "Nonprofit",
        "target_audience": "Nonprofit leaders, fundraisers, donors, CSR teams",
        "keywords": [
            "nonprofit",
            "non-profit",
            "fundraising",
            "fundraiser",
            "donor",
            "donation",
            "philanthropy",
            "charity",
            "foundation",
            "ngo",
            "impact",
        ],
    },
    {
        "industry": "Tokenization",
        "sub_industry": "Web3 Finance",
        "target_audience": (
            "Asset managers, fintech teams, compliance teams, Web3 founders"
        ),
        "keywords": [
            "tokenization",
            "tokenisation",
            "rwa",
            "real-world asset",
            "real world asset",
            "stablecoin",
            "defi",
            "digital asset",
            "onchain",
            "web3",
            "blockchain",
        ],
    },
    {
        "industry": "Fintech",
        "sub_industry": "Payments",
        "target_audience": "Fintech founders, payment companies, banks, merchants",
        "keywords": [
            "payment",
            "payments",
            "cross-border",
            "cross border",
            "remittance",
            "embedded finance",
            "banking",
            "wallet",
            "merchant",
        ],
    },
    {
        "industry": "Headhunt",
        "sub_industry": "HR Tech",
        "target_audience": "Recruiters, HR leaders, talent teams, founders hiring",
        "keywords": [
            "recruiting",
            "recruitment",
            "hr",
            "human resources",
            "talent acquisition",
            "headhunt",
            "headhunting",
            "hiring",
            "workforce",
        ],
    },
    {
        "industry": "Marketing",
        "sub_industry": "Growth and Demand Generation",
        "target_audience": "CMOs, growth teams, agencies, sales leaders",
        "keywords": [
            "marketing",
            "demand generation",
            "growth",
            "brand",
            "creator",
            "content strategy",
            "lead generation",
        ],
    },
    {
        "industry": "Law",
        "sub_industry": "Legal Services",
        "target_audience": "Law firms, compliance teams, legal operations leaders",
        "keywords": [
            "law",
            "legal",
            "compliance",
            "regulation",
            "regulatory",
            "contract",
            "policy",
        ],
    },
    {
        "industry": "Data",
        "sub_industry": "Analytics and AI",
        "target_audience": "Data leaders, AI teams, analysts, operations leaders",
        "keywords": [
            "data",
            "analytics",
            "ai",
            "artificial intelligence",
            "machine learning",
            "insight",
            "dashboard",
        ],
    },
]


def normalize_event(event: dict[str, Any]) -> dict[str, Any]:
    """Return a complete event dictionary with every expected field present."""

    normalized = DEFAULT_EVENT.copy()
    normalized.update({key: value for key, value in event.items() if key in EVENT_FIELDS})

    if not normalized["event_name"]:
        normalized["event_name"] = "Untitled event"

    if not normalized["topic"]:
        normalized["topic"] = normalized["event_name"]

    normalized["date"] = _clean_value(normalized["date"])
    normalized["time"] = _clean_value(normalized["time"])
    normalized["id"] = normalized["id"] or _make_event_id(normalized)
    return normalized


def classify_event(
    event: dict[str, Any],
    preferred_industry: str = "",
    preferred_region: str = "",
) -> dict[str, Any]:
    """Classify industry, audience, and status with simple keyword rules."""

    classified = normalize_event(event)
    haystack = _event_text(classified)

    matched_rule = _find_industry_rule(haystack, preferred_industry)
    if matched_rule:
        classified["industry"] = matched_rule["industry"]
        classified["sub_industry"] = matched_rule["sub_industry"]
        if not classified["target_audience"]:
            classified["target_audience"] = matched_rule["target_audience"]
    elif preferred_industry and preferred_industry != "Custom":
        classified["industry"] = preferred_industry
        classified["sub_industry"] = "General"
        if not classified["target_audience"]:
            classified["target_audience"] = "Professionals and decision-makers"

    if preferred_region and not classified["region"]:
        classified["region"] = preferred_region

    classified["status"] = classify_status(
        date_value=classified.get("date", ""),
        status_hint=classified.get("status", ""),
        platform_hint=classified.get("platform", ""),
    )
    return classified


def classify_status(
    date_value: Any = "",
    status_hint: str = "",
    platform_hint: str = "",
) -> str:
    """Classify Past, Live, Upcoming, or Unknown using hints and event date."""

    date_range = parse_event_date_range(date_value)
    if date_range:
        start_date, end_date = date_range
        today = date.today()
        if start_date <= today <= end_date:
            return "Live"
        if start_date > today:
            return "Upcoming"
        if end_date < today:
            return "Past"

    hint = f"{status_hint} {platform_hint}".lower()
    if "completed" in hint or "past" in hint:
        return "Past"
    if "upcoming" in hint or "scheduled" in hint:
        return "Upcoming"
    if "live" in hint and "not live" not in hint:
        return "Live"
    return "Unknown"


def is_current_or_upcoming_event(event: dict[str, Any]) -> bool:
    """Return True when event date overlaps today or is in the future.

    Date wins over status. A row dated 2025 is filtered out even if a platform
    labels it as Live. Rows without a readable date are filtered out.
    """

    date_range = parse_event_date_range(event.get("date", ""))
    if not date_range:
        return False

    _, end_date = date_range
    return end_date >= date.today()


def parse_event_date(value: Any) -> date | None:
    """Parse common date values without forcing users into one format."""

    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    text = str(value).strip()
    if not text:
        return None

    # Keep parsing conservative and dependency-free for a local MVP.
    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d %b %Y",
        "%d %B %Y",
        "%b %d %Y",
        "%B %d %Y",
        "%b %d, %Y",
        "%B %d, %Y",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%fZ",
    ]
    for date_format in formats:
        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            continue

    inferred = _parse_date_without_year(text)
    if inferred:
        return inferred
    return None


def parse_event_date_range(value: Any) -> tuple[date, date] | None:
    """Parse a single date or a simple date range.

    Examples supported:
    - 2026-06-22
    - 2026-06-22 to 2026-06-26
    - June 22-26, 2026
    - Jun 22 - Jun 26, 2026
    """

    if value is None:
        return None
    if isinstance(value, datetime):
        parsed = value.date()
        return parsed, parsed
    if isinstance(value, date):
        return value, value

    text = str(value).strip()
    if not text:
        return None

    iso_dates = re.findall(r"\d{4}-\d{2}-\d{2}", text)
    if len(iso_dates) >= 2:
        start = parse_event_date(iso_dates[0])
        end = parse_event_date(iso_dates[1])
        if start and end:
            return min(start, end), max(start, end)

    month_range = re.search(
        r"([A-Za-z]+)\s+(\d{1,2})\s*[-\u2013]\s*(\d{1,2}),?\s*(\d{4})",
        text,
    )
    if month_range:
        month, start_day, end_day, year = month_range.groups()
        start = _parse_month_day_year(month, start_day, year)
        end = _parse_month_day_year(month, end_day, year)
        if start and end:
            return min(start, end), max(start, end)

    month_range_without_year = re.search(
        r"([A-Za-z]+)\s+(\d{1,2})\s*[-\u2013]\s*(\d{1,2})(?!,?\s*\d{4})",
        text,
    )
    if month_range_without_year:
        month, start_day, end_day = month_range_without_year.groups()
        year = _infer_year_for_month_day(month, start_day)
        start = _parse_month_day_year(month, start_day, str(year))
        end = _parse_month_day_year(month, end_day, str(year))
        if start and end:
            if end < start:
                end = date(end.year + 1, end.month, end.day)
            return min(start, end), max(start, end)

    cross_month_range = re.search(
        r"([A-Za-z]+)\s+(\d{1,2})\s*[-\u2013]\s*([A-Za-z]+)\s+(\d{1,2}),?\s*(\d{4})",
        text,
    )
    if cross_month_range:
        start_month, start_day, end_month, end_day, year = cross_month_range.groups()
        start = _parse_month_day_year(start_month, start_day, year)
        end = _parse_month_day_year(end_month, end_day, year)
        if start and end:
            return min(start, end), max(start, end)

    cross_month_range_without_year = re.search(
        r"([A-Za-z]+)\s+(\d{1,2})\s*[-\u2013]\s*([A-Za-z]+)\s+(\d{1,2})(?!,?\s*\d{4})",
        text,
    )
    if cross_month_range_without_year:
        start_month, start_day, end_month, end_day = cross_month_range_without_year.groups()
        year = _infer_year_for_month_day(start_month, start_day)
        start = _parse_month_day_year(start_month, start_day, str(year))
        end = _parse_month_day_year(end_month, end_day, str(year))
        if start and end:
            if end < start:
                end = date(end.year + 1, end.month, end.day)
            return min(start, end), max(start, end)

    parsed = parse_event_date(text)
    if parsed:
        return parsed, parsed
    return None


def _find_industry_rule(haystack: str, preferred_industry: str) -> dict[str, Any] | None:
    if preferred_industry and preferred_industry != "Custom":
        for rule in INDUSTRY_RULES:
            if rule["industry"].lower() == preferred_industry.lower():
                if _contains_keyword(haystack, rule["keywords"]):
                    return rule

    for rule in INDUSTRY_RULES:
        if _contains_keyword(haystack, rule["keywords"]):
            return rule
    return None


def _contains_keyword(haystack: str, keywords: list[str]) -> bool:
    return any(keyword.lower() in haystack for keyword in keywords)


def _event_text(event: dict[str, Any]) -> str:
    parts = [
        event.get("event_name", ""),
        event.get("topic", ""),
        event.get("description", ""),
        event.get("target_audience", ""),
        event.get("organizer", ""),
        event.get("speaker", ""),
    ]
    return " ".join(str(part).lower() for part in parts if part)


def _clean_value(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _parse_month_day_year(month: str, day: str, year: str) -> date | None:
    try:
        month_number = datetime.strptime(month[:3], "%b").month
        return date(int(year), month_number, int(day))
    except ValueError:
        return None


def _parse_date_without_year(text: str) -> date | None:
    patterns = [
        r"^([A-Za-z]+)\s+(\d{1,2})$",
        r"^(\d{1,2})\s+([A-Za-z]+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, text.strip())
        if not match:
            continue
        first, second = match.groups()
        if first.isdigit():
            day, month = first, second
        else:
            month, day = first, second
        year = _infer_year_for_month_day(month, day)
        return _parse_month_day_year(month, day, str(year))
    return None


def _infer_year_for_month_day(month: str, day: str) -> int:
    today = date.today()
    candidate = _parse_month_day_year(month, day, str(today.year))
    if not candidate:
        return today.year

    # Date-only search results usually refer to the next occurrence. If the
    # month/day is far in the past, assume next year; if it was just yesterday
    # or earlier this week, keep this year so current multi-day events survive.
    if candidate < today - timedelta(days=7):
        return today.year + 1
    return today.year


def _make_event_id(event: dict[str, Any]) -> str:
    base = f"{event.get('platform', '')}-{event.get('event_name', '')}-{event.get('date', '')}"
    clean = "".join(char.lower() if char.isalnum() else "-" for char in base)
    clean = "-".join(part for part in clean.split("-") if part)
    return clean[:80] or "event"
