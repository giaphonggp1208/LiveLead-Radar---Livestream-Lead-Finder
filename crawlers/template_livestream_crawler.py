"""Crawl event/livestream rows for the user's multi-platform Excel template.

This crawler uses public search APIs only. It does not scrape LinkedIn,
Facebook, Instagram, TikTok, or similar platforms. For those platforms it only
stores public URLs found via search results.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import requests

from core.classifier import is_current_or_upcoming_event, parse_event_date_range


SERPAPI_URL = "https://serpapi.com/search.json"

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

EVENT_WORDS = {
    "conference",
    "summit",
    "event",
    "events",
    "webinar",
    "livestream",
    "live",
    "forum",
    "expo",
    "festival",
    "week",
    "world",
    "newfronts",
    "summit",
}

DIRECTORY_WORDS = {
    "top ",
    "best ",
    "list ",
    "calendar",
    "events to attend",
    "conferences to attend",
    "guide",
}

GENERIC_EVENT_NAMES = {
    "events",
    "events & webinars",
    "webinars",
    "webinars and events",
    "event calendar",
    "marketing events",
    "upcoming events",
    "in-person and online events schedule",
    "events schedule",
}

FAMOUS_MARKETING_EVENT_SEEDS = [
    ("Google Marketing Live 2026", "Google Marketing Live 2026 official"),
    ("Adobe Summit 2026", "Adobe Summit 2026 digital experience conference official"),
    ("Cannes Lions 2026", "Cannes Lions 2026 festival marketing streaming official"),
    ("DMEXCO 2026", "DMEXCO 2026 digital marketing conference official"),
    ("Content Marketing World 2026", "Content Marketing World 2026 official"),
    ("Advertising Week New York 2026", "Advertising Week New York 2026 official"),
    ("MarketingProfs B2B Forum 2026", "MarketingProfs B2B Forum 2026 official"),
    ("IAB NewFronts 2026", "IAB NewFronts 2026 official"),
    ("Social Media Marketing World 2026", "Social Media Marketing World 2026 official"),
    ("UNBOUND 2026 by HubSpot", "UNBOUND HubSpot 2026 marketing event official"),
]

MARKETING_SEED_DETAILS = {
    "Google Marketing Live 2026": {
        "date": "2026-05-20",
        "location": "Online / Google Ads event recap",
    },
    "Adobe Summit 2026": {
        "date": "2026-04-19 to 2026-04-22",
        "location": "Las Vegas, NV, USA / online content available",
    },
    "Cannes Lions 2026": {
        "date": "2026-06-22 to 2026-06-26",
        "location": "Cannes, France / Streaming pass available",
    },
    "DMEXCO 2026": {
        "date": "2026-09-23 to 2026-09-24",
        "location": "Cologne, Germany",
    },
    "Content Marketing World 2026": {
        "date": "2026-10-05 to 2026-10-07",
        "location": "Denver, CO, USA / Digital pass sessions listed",
    },
    "Advertising Week New York 2026": {
        "date": "2026-10-05 to 2026-10-08",
        "location": "New York, NY, USA",
    },
    "MarketingProfs B2B Forum 2026": {
        "date": "2026-11-02 to 2026-11-04",
        "location": "Boston, MA, USA",
    },
    "IAB NewFronts 2026": {
        "date": "2026-03-23 to 2026-03-26",
        "location": "New York City, USA / VOD for registrants",
    },
    "Social Media Marketing World 2026": {
        "date": "2026-04-28 to 2026-04-30",
        "location": "Anaheim, CA, USA",
    },
    "UNBOUND 2026 by HubSpot": {
        "date": "2026-09-16 to 2026-09-18",
        "location": "Boston, MA, USA",
    },
}

TEMPLATE_COLUMNS = [
    "Name Livestream",
    "Date",
    "Location",
    "Content",
    "Ng\u00e0y T\u01b0\u01a1ng t\u00e1c",
    "Ng\u01b0\u1eddi T\u01b0\u01a1ng t\u00e1c",
    "Linkedin",
    "T\u01b0\u01a1ng t\u00e1c Linkedin",
    "Facebook",
    "T\u01b0\u01a1ng t\u00e1c Facebook",
    "Twitter",
    "T\u01b0\u01a1ng t\u00e1c Twitter",
    "Instargram",
    "T\u01b0\u01a1ng t\u00e1c Instagram",
    "Tiktok",
    "T\u01b0\u01a1ng t\u00e1c TikTok",
    "Youtube",
    "T\u01b0\u01a1ng t\u00e1c YouTube",
    "Pinterest",
    "T\u01b0\u01a1ng t\u00e1c Pinterest",
    "Threads",
    "T\u01b0\u01a1ng t\u00e1c Threads",
    "Forum",
    "T\u01b0\u01a1ng t\u00e1c Forum",
    "Discord",
    "T\u01b0\u01a1ng t\u00e1c Discord",
    "Website",
    "T\u01b0\u01a1ng t\u00e1c Website",
    "Email",
    "G\u1eedi Email",
]

PLATFORM_SEARCHES = {
    "Linkedin": ["linkedin.com"],
    "Facebook": ["facebook.com"],
    "Twitter": ["x.com", "twitter.com"],
    "Instargram": ["instagram.com"],
    "Tiktok": ["tiktok.com"],
    "Youtube": ["youtube.com", "youtu.be"],
    "Pinterest": ["pinterest.com"],
    "Threads": ["threads.net"],
    "Forum": ["reddit.com", "forum", "community"],
    "Discord": ["discord.gg", "discord.com", "discord"],
}

PLATFORM_ACTION_COLUMNS = {
    "Linkedin": "T\u01b0\u01a1ng t\u00e1c Linkedin",
    "Facebook": "T\u01b0\u01a1ng t\u00e1c Facebook",
    "Twitter": "T\u01b0\u01a1ng t\u00e1c Twitter",
    "Instargram": "T\u01b0\u01a1ng t\u00e1c Instagram",
    "Tiktok": "T\u01b0\u01a1ng t\u00e1c TikTok",
    "Youtube": "T\u01b0\u01a1ng t\u00e1c YouTube",
    "Pinterest": "T\u01b0\u01a1ng t\u00e1c Pinterest",
    "Threads": "T\u01b0\u01a1ng t\u00e1c Threads",
    "Forum": "T\u01b0\u01a1ng t\u00e1c Forum",
    "Discord": "T\u01b0\u01a1ng t\u00e1c Discord",
    "Website": "T\u01b0\u01a1ng t\u00e1c Website",
}


@dataclass
class CandidateEvent:
    name: str
    url: str
    snippet: str
    source: str
    date: str = ""
    location: str = ""


def crawl_livestream_template(
    industry: str = "Marketing",
    keyword: str = "",
    region: str = "Global",
    max_events: int = 8,
    interaction_owner: str = "TBD - BD/Marketing team",
    only_current_upcoming: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[str]]:
    """Return rows, sources, and warnings for the user's Excel template."""

    api_key = os.getenv("SERPAPI_API_KEY", "").strip()
    if not api_key:
        warning = "SERPAPI_API_KEY is not set. Template crawler cannot run live search."
        return [], [], [warning]

    warnings: list[str] = []
    query_seed = keyword.strip() or f"{industry} livestream marketing events 2026"

    candidate_limit = max_events * 3 if only_current_upcoming else max_events
    candidates = _discover_candidates(
        api_key,
        query_seed,
        industry,
        region,
        candidate_limit,
        warnings,
    )
    rows: list[dict[str, Any]] = []
    sources: list[dict[str, str]] = []
    filtered_count = 0

    for candidate in candidates:
        if len(rows) >= max_events:
            break

        row = _blank_row()
        row["Name Livestream"] = candidate.name
        row["Date"] = candidate.date or _extract_date(candidate.snippet)
        row["Location"] = candidate.location or _extract_location(candidate.snippet, region)
        row["Content"] = _build_content(industry, candidate.snippet)
        row["Ng\u00e0y T\u01b0\u01a1ng t\u00e1c"] = _suggest_interaction_date(row["Date"])
        row["Ng\u01b0\u1eddi T\u01b0\u01a1ng t\u00e1c"] = interaction_owner
        row["Website"] = candidate.url
        row["T\u01b0\u01a1ng t\u00e1c Website"] = _website_action(candidate.name)

        if only_current_upcoming and not is_current_or_upcoming_event(
            {"date": row["Date"], "status": "Unknown"}
        ):
            filtered_count += 1
            continue

        sources.append(
            {
                "Event": candidate.name,
                "Source": candidate.source,
                "URL": candidate.url,
                "Notes": candidate.snippet,
            }
        )

        _enrich_platform_links(api_key, row, candidate, region, sources, warnings)
        _enrich_email(api_key, row, candidate, region, warnings)
        rows.append(row)

    rows = _sort_rows_by_date(rows)

    if filtered_count:
        warnings.append(
            f"Filtered out {filtered_count} past or unknown-date template result(s)."
        )

    return rows, sources, warnings


def _discover_candidates(
    api_key: str,
    query_seed: str,
    industry: str,
    region: str,
    max_events: int,
    warnings: list[str],
) -> list[CandidateEvent]:
    candidates: list[CandidateEvent] = []

    event_query = f"{query_seed} conference summit webinar livestream"

    if industry.lower() == "marketing":
        for canonical_name, query in FAMOUS_MARKETING_EVENT_SEEDS:
            if len(candidates) >= max_events:
                break
            candidate = _discover_seed_candidate(api_key, canonical_name, query, region, warnings)
            if candidate:
                candidates.append(candidate)
        if len(candidates) >= max_events:
            return _dedupe_candidates(candidates)[:max_events]
        search_queries = [
            event_query,
            f"famous {industry} marketing conferences 2026 livestream webinar",
            f"major {industry} marketing events 2026 online summit",
        ]
    else:
        try:
            google_event_results = _google_events(api_key, event_query, region)
            candidates.extend(
                candidate
                for candidate in google_event_results
                if _looks_like_event(candidate.name, candidate.snippet)
            )
        except requests.RequestException:
            warnings.append("Google Events search failed, continuing with Google Search fallback.")
        search_queries = [
            event_query,
            f"famous {industry} conferences 2026 livestream webinar",
            f"major {industry} events 2026 online summit",
        ]

    for query in search_queries:
        if len(candidates) >= max_events * 2:
            break
        try:
            results = _google_search(api_key, query, region, num=10)
        except requests.RequestException:
            warnings.append("A Google Search request failed while discovering events.")
            continue

        for item in results:
            title = item.get("title", "")
            link = item.get("link", "")
            snippet = item.get("snippet", "")
            if not title or not link:
                continue
            name = _clean_event_name(title)
            if not _looks_like_event(name, snippet):
                continue
            candidates.append(
                CandidateEvent(
                    name=name,
                    url=link,
                    snippet=snippet,
                    source=item.get("source", "Google Search"),
                )
            )

    return _dedupe_candidates(candidates)[: max_events * 2]


def _discover_seed_candidate(
    api_key: str,
    canonical_name: str,
    query: str,
    region: str,
    warnings: list[str],
) -> CandidateEvent | None:
    try:
        results = _google_search(api_key, query, region, num=5)
    except requests.RequestException:
        warnings.append(f"Seed search failed for {canonical_name}.")
        return None

    for item in results:
        link = item.get("link", "")
        snippet = item.get("snippet", "")
        title = item.get("title", "")
        if not link:
            continue
        if _is_platform_url(link) and not _looks_like_official_social(title, canonical_name):
            continue
        return CandidateEvent(
            name=canonical_name,
            url=link,
            snippet=snippet or title,
            source=item.get("source", "Google Search"),
            date=_seed_date(canonical_name, f"{title} {snippet}"),
            location=_seed_location(canonical_name, f"{title} {snippet}", region),
        )
    return None


def _google_events(api_key: str, query: str, region: str) -> list[CandidateEvent]:
    params: dict[str, Any] = {
        "engine": "google_events",
        "q": query,
        "api_key": api_key,
        "hl": "en",
    }
    if _should_send_location(region):
        params["location"] = region

    response = requests.get(SERPAPI_URL, params=params, timeout=25)
    response.raise_for_status()
    data = response.json()

    candidates: list[CandidateEvent] = []
    for item in data.get("events_results", []) or []:
        date_info = item.get("date", {}) or {}
        venue = item.get("venue", {}) or {}
        address = venue.get("address", "")
        if isinstance(address, list):
            address = ", ".join(address)
        candidates.append(
            CandidateEvent(
                name=_clean_event_name(item.get("title", "Untitled event")),
                url=item.get("link", ""),
                snippet=item.get("description", "") or date_info.get("when", ""),
                source="SerpAPI Google Events",
                date=date_info.get("when", "") or date_info.get("start_date", ""),
                location=venue.get("name") or address or "",
            )
        )
    return candidates


def _google_search(
    api_key: str,
    query: str,
    region: str,
    num: int = 10,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {
        "engine": "google",
        "q": query,
        "api_key": api_key,
        "hl": "en",
        "num": num,
    }
    if _should_send_location(region):
        params["location"] = region

    response = requests.get(SERPAPI_URL, params=params, timeout=25)
    response.raise_for_status()
    data = response.json()
    return data.get("organic_results", []) or []


def _enrich_platform_links(
    api_key: str,
    row: dict[str, Any],
    candidate: CandidateEvent,
    region: str,
    sources: list[dict[str, str]],
    warnings: list[str],
) -> None:
    for platform, domains in PLATFORM_SEARCHES.items():
        if row.get(platform):
            continue
        link = _find_platform_link(api_key, candidate.name, domains, region, warnings)
        if not link:
            continue
        row[platform] = link
        action_column = PLATFORM_ACTION_COLUMNS[platform]
        row[action_column] = _platform_action(platform, candidate.name)
        sources.append(
            {
                "Event": candidate.name,
                "Source": f"{platform} search result",
                "URL": link,
                "Notes": "Public URL found via search API. No platform scraping was performed.",
            }
        )


def _find_platform_link(
    api_key: str,
    event_name: str,
    domains: list[str],
    region: str,
    warnings: list[str],
) -> str:
    domain_query = " OR ".join(f"site:{domain}" for domain in domains if "." in domain)
    keyword_query = " OR ".join(domain for domain in domains if "." not in domain)
    if domain_query:
        query = f'"{event_name}" ({domain_query})'
    else:
        query = f'"{event_name}" {keyword_query}'

    try:
        results = _google_search(api_key, query, region, num=5)
    except requests.RequestException:
        warnings.append(f"Platform search failed for {event_name}.")
        return ""

    for result in results:
        link = result.get("link", "")
        if _link_matches_domains(link, domains):
            return link
    return ""


def _enrich_email(
    api_key: str,
    row: dict[str, Any],
    candidate: CandidateEvent,
    region: str,
    warnings: list[str],
) -> None:
    try:
        results = _google_search(api_key, f'"{candidate.name}" contact email', region, num=3)
    except requests.RequestException:
        warnings.append(f"Email search failed for {candidate.name}.")
        return

    for result in results:
        text = " ".join(
            str(result.get(key, "")) for key in ("title", "snippet", "displayed_link")
        )
        email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
        if email_match:
            row["Email"] = email_match.group(0)
            row["G\u1eedi Email"] = (
                "G\u1eedi email ng\u1eafn h\u1ecfi th\u00f4ng tin tham d\u1ef1, "
                "speaker/sponsor ho\u1eb7c c\u01a1 h\u1ed9i h\u1ee3p t\u00e1c; "
                "kh\u00f4ng g\u1eedi pitch b\u00e1n h\u00e0ng d\u00e0i."
            )
            return


def _blank_row() -> dict[str, Any]:
    return {column: "" for column in TEMPLATE_COLUMNS}


def _clean_event_name(title: str) -> str:
    cleaned = re.sub(r"\s+", " ", title).strip()
    for separator in [" | ", " - ", " — ", " – "]:
        parts = cleaned.split(separator)
        if len(parts) > 1 and len(parts[0]) >= 8:
            cleaned = parts[0].strip()
            break
    cleaned = re.sub(r"^\d+\s+", "", cleaned)
    return cleaned[:120]


def _looks_like_event(name: str, snippet: str) -> bool:
    text = f"{name} {snippet}".lower()
    normalized_name = name.lower().strip()
    if normalized_name in GENERIC_EVENT_NAMES:
        return False
    if not any(word in text for word in EVENT_WORDS):
        return False
    if any(word in name.lower() for word in DIRECTORY_WORDS):
        return False
    if len(normalized_name) < 8:
        return False
    return True


def _dedupe_candidates(candidates: list[CandidateEvent]) -> list[CandidateEvent]:
    seen: set[str] = set()
    unique: list[CandidateEvent] = []
    for candidate in candidates:
        key = _normalize_key(candidate.name)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(candidate)
    return sorted(unique, key=_candidate_priority, reverse=True)


def _candidate_priority(candidate: CandidateEvent) -> int:
    text = f"{candidate.name} {candidate.snippet}".lower()
    score = 0
    if "2026" in text:
        score += 3
    if any(word in text for word in ["official", "conference", "summit", "world", "festival"]):
        score += 3
    if any(word in text for word in ["livestream", "streaming", "online", "webinar", "vod"]):
        score += 2
    if not _is_platform_url(candidate.url):
        score += 1
    return score


def _normalize_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def _is_platform_url(url: str) -> bool:
    domain = urlparse(url).netloc.lower()
    return any(
        platform in domain
        for platform in [
            "linkedin.com",
            "facebook.com",
            "instagram.com",
            "youtube.com",
            "youtu.be",
            "x.com",
            "twitter.com",
            "tiktok.com",
            "reddit.com",
        ]
    )


def _looks_like_official_social(title: str, canonical_name: str) -> bool:
    title_key = _normalize_key(title)
    canonical_words = [
        word for word in re.findall(r"[A-Za-z0-9]+", canonical_name.lower()) if len(word) > 2
    ]
    return sum(1 for word in canonical_words if word in title_key) >= 2


def _link_matches_domains(link: str, domains: list[str]) -> bool:
    domain = urlparse(link).netloc.lower()
    full_link = link.lower()
    for expected in domains:
        expected_lower = expected.lower()
        if "." in expected_lower and expected_lower in domain:
            return True
        if "." not in expected_lower and expected_lower in full_link:
            return True
    return False


def _extract_date(text: str) -> str:
    patterns = [
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:\s*[-\u2013]\s*\d{1,2})?,?\s+20\d{2}",
        r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+20\d{2}",
        r"20\d{2}-\d{2}-\d{2}",
        r"\d{1,2}/\d{1,2}/20\d{2}",
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:\s*[-\u2013]\s*\d{1,2})?",
        r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(0)
    return ""


def _extract_location(text: str, region: str) -> str:
    lowered = text.lower()
    if any(word in lowered for word in ["online", "virtual", "webinar", "livestream"]):
        return "Online"
    cities = [
        "New York",
        "Boston",
        "San Francisco",
        "Los Angeles",
        "Las Vegas",
        "Chicago",
        "Miami",
        "Denver",
        "London",
        "Paris",
        "Cannes",
        "Cologne",
        "Singapore",
        "Hong Kong",
        "Dubai",
        "Bangkok",
    ]
    for city in cities:
        if city.lower() in lowered:
            return city
    return region if region and region.lower() not in BROAD_REGIONS else ""


def _seed_date(canonical_name: str, text: str) -> str:
    return MARKETING_SEED_DETAILS.get(canonical_name, {}).get("date", "") or _extract_date(text)


def _seed_location(canonical_name: str, text: str, region: str) -> str:
    return (
        MARKETING_SEED_DETAILS.get(canonical_name, {}).get("location", "")
        or _extract_location(text, region)
    )


def _sort_rows_by_date(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def sort_key(row: dict[str, Any]) -> tuple[int, str]:
        date_range = parse_event_date_range(row.get("Date", ""))
        if not date_range:
            return (99999999, str(row.get("Name Livestream", "")))
        return (int(date_range[0].strftime("%Y%m%d")), str(row.get("Name Livestream", "")))

    return sorted(rows, key=sort_key)


def _build_content(industry: str, snippet: str) -> str:
    audience = _target_audience(industry)
    snippet_text = snippet.strip() or "Public search result did not include a detailed description."
    return (
        "Quy m\u00f4: \u01b0u ti\u00ean s\u1ef1 ki\u1ec7n/livestream c\u00f4ng khai c\u00f3 "
        "t\u00edn hi\u1ec7u audience l\u1edbn; "
        f"\u0110\u1ed1i t\u01b0\u1ee3ng: {audience}; "
        f"N\u1ed9i dung: {snippet_text}"
    )


def _target_audience(industry: str) -> str:
    if industry.lower() == "marketing":
        return "CMO, brand marketers, agencies, media buyers, creators, growth and demand generation teams"
    return f"{industry} buyers, decision-makers, partners, agencies, and community members"


def _suggest_interaction_date(date_text: str) -> str:
    # MVP keeps this simple because scraped dates can be partial ranges.
    if date_text:
        return "Tr\u01b0\u1edbc/sau ng\u00e0y s\u1ef1 ki\u1ec7n"
    return "TBD"


def _platform_action(platform: str, event_name: str) -> str:
    if platform == "Forum":
        return (
            "\u0110\u1ecdc th\u1ea3o lu\u1eadn, ghi pain point v\u00e0 ch\u1ec9 tham gia "
            "khi c\u00f3 insight h\u1eefu \u00edch; kh\u00f4ng spam b\u00e1n h\u00e0ng."
        )
    if platform == "Discord":
        return (
            "V\u00e0o k\u00eanh ph\u00f9 h\u1ee3p, quan s\u00e1t quy \u0111\u1ecbnh cộng đồng, "
            "tr\u1ea3 l\u1eddi/cung c\u1ea5p insight tr\u01b0\u1edbc khi nh\u1eafn tin ri\u00eang; "
            "kh\u00f4ng pitch ngay khi m\u1edbi tham gia."
        )
    return (
        f"Theo d\u00f5i {platform}; b\u00ecnh lu\u1eadn 1 insight/c\u00e2u h\u1ecfi "
        f"li\u00ean quan {event_name}; l\u01b0u ng\u01b0\u1eddi t\u01b0\u01a1ng t\u00e1c "
        "ph\u00f9 h\u1ee3p \u0111\u1ec3 follow-up."
    )


def _website_action(event_name: str) -> str:
    return (
        f"Xem trang th\u00f4ng tin c\u1ee7a {event_name}; ghi l\u1ea1i agenda, "
        "speaker, sponsor v\u00e0 audience \u0111\u1ec3 ch\u1ecdn lead c\u00f3 "
        "kh\u1ea3 n\u0103ng ph\u00f9 h\u1ee3p."
    )


def _should_send_location(region: str) -> bool:
    return bool(region and region.lower().strip() not in BROAD_REGIONS)
