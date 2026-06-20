"""Rule-based classification and normalization helpers."""

from __future__ import annotations

from datetime import date, datetime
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

    hint = f"{status_hint} {platform_hint}".lower()
    if "live" in hint and "not live" not in hint:
        return "Live"
    if "upcoming" in hint or "scheduled" in hint:
        return "Upcoming"
    if "completed" in hint or "past" in hint:
        return "Past"

    parsed_date = parse_event_date(date_value)
    if not parsed_date:
        return "Unknown"

    today = date.today()
    if parsed_date > today:
        return "Upcoming"
    if parsed_date < today:
        return "Past"
    return "Live"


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


def _make_event_id(event: dict[str, Any]) -> str:
    base = f"{event.get('platform', '')}-{event.get('event_name', '')}-{event.get('date', '')}"
    clean = "".join(char.lower() if char.isalnum() else "-" for char in base)
    clean = "-".join(part for part in clean.split("-") if part)
    return clean[:80] or "event"
