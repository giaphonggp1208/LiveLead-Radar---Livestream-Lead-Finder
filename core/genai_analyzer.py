"""Gemini-powered lead analysis for livestream opportunities.

The app works without Gemini. When GEMINI_API_KEY is present, this module asks
Gemini for deeper lead reasoning and safer value-first interaction guidance.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

import requests


GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-2.0-flash-lite"
GENAI_TIMEOUT_SECONDS = 30
RETRYABLE_STATUS_CODES = {503}
STOP_STATUS_CODES = {429, 503}


GENAI_FIELDS = [
    "genai_customer_presence",
    "genai_sales_reasoning",
    "genai_best_channels",
    "genai_search_queries",
    "genai_confidence_score",
    "pre_event_comment",
    "live_event_comment",
    "post_event_comment",
    "follow_up_dm",
    "lead_generation_angle",
    "status_interaction_strategy",
    "multi_platform_interaction_plan",
    "next_action",
]


def enhance_events_with_genai(
    events: list[dict[str, Any]],
    industry: str,
    keyword: str,
    region: str,
    max_items: int = 5,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Enhance top events with Gemini and return warnings for the UI."""

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return events, ["GEMINI_API_KEY is not set. Using rule-based interaction suggestions."]

    warnings: list[str] = []
    enhanced_events = [event.copy() for event in events]
    items_to_enhance = max(0, min(max_items, len(enhanced_events)))

    for index in range(items_to_enhance):
        event = enhanced_events[index]
        try:
            analysis = analyze_event_with_gemini(
                event=event,
                industry=industry,
                keyword=keyword,
                region=region,
                api_key=api_key,
            )
        except requests.HTTPError as error:
            warnings.append(
                f"Gemini stopped at {event.get('event_name', 'one event')}: "
                f"{format_gemini_error(error)} Rule-based text was kept for this "
                "and remaining results."
            )
            if _status_code(error) in STOP_STATUS_CODES:
                break
        except requests.RequestException as error:
            warnings.append(
                f"Gemini request failed for {event.get('event_name', 'one event')} "
                f"({error.__class__.__name__}). Rule-based text was kept."
            )
            continue
        except ValueError as error:
            warnings.append(
                f"Gemini returned an unusable response for "
                f"{event.get('event_name', 'one event')}: {error}."
            )
            continue

        _apply_analysis(event, analysis)

    return enhanced_events, warnings


def ask_gemini_about_results(
    question: str,
    events: list[dict[str, Any]],
    industry: str = "",
    keyword: str = "",
    region: str = "",
) -> str:
    """Answer a user's livestream strategy question using current results."""

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set")

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    url = GEMINI_API_URL.format(model=model)
    compact_events = [_event_payload(event) for event in events[:12]]
    prompt = f"""
You are advising a business middleman / information service sales team.
They use livestreams to identify potential customers and start professional,
value-first conversations. They do not scrape LinkedIn and do not spam.
Low-view or weak-audience livestreams are usually not suitable unless the
audience is extremely niche and high-value.

User question:
{question}

Search context: 
- Industry/customer group: {industry or "not limited"}
- Keyword: {keyword or "not provided"}
- Region: {region or "Global"}

Current livestream/event results:
{json.dumps(compact_events, ensure_ascii=False, indent=2)}

Answer in Vietnamese. Be concrete and practical:
1. Which livestreams look most likely to contain potential customers?
2. Why those audiences may include the target customer group.
3. Whether the public view/audience signal is strong enough.
4. How to interact before/live/after the stream to generate leads.
5. Which platforms/channels to prioritize.
6. What exact next search queries the user should try.

Keep it concise, professional, and non-spammy.
""".strip()
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}],
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
        },
    }
    data = _post_gemini(url, api_key, payload)
    return _extract_text(data)


def analyze_event_with_gemini(
    event: dict[str, Any],
    industry: str,
    keyword: str,
    region: str,
    api_key: str,
) -> dict[str, Any]:
    """Call Gemini for one event and return a parsed JSON object."""

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    url = GEMINI_API_URL.format(model=model)
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": _build_prompt(event, industry, keyword, region)}],
            }
        ],
        "generationConfig": {
            "temperature": 0.35,
            "responseMimeType": "application/json",
        },
    }
    data = _post_gemini(url, api_key, payload)
    text = _extract_text(data)
    return _parse_json(text)


def format_gemini_error(error: requests.RequestException) -> str:
    """Return a user-facing Gemini API error explanation."""

    if not isinstance(error, requests.HTTPError):
        return f"{error.__class__.__name__}."

    response = error.response
    status_code = response.status_code if response is not None else None
    api_status = ""
    api_message = ""
    if response is not None:
        try:
            payload = response.json()
            api_error = payload.get("error", {})
            api_status = str(api_error.get("status", "")).strip()
            api_message = str(api_error.get("message", "")).strip()
        except ValueError:
            api_message = response.text[:200].strip()

    if status_code == 429:
        return (
            "429 TooManyRequests: Gemini rate limit/quota was hit. "
            "Reduce Gemini-analyzed top results to 1-2, wait a bit, or use a paid/higher-quota key."
        )
    if status_code == 503:
        return (
            "503 ServiceUnavailable: Gemini service was overloaded/unavailable. "
            "Retry later or reduce request volume."
        )

    detail = api_status or api_message or error.__class__.__name__
    return f"{status_code or 'HTTP'} {detail}."


def _post_gemini(url: str, api_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Post to Gemini with one short retry for transient service errors."""

    last_response: requests.Response | None = None
    for attempt in range(2):
        response = requests.post(
            url,
            params={"key": api_key},
            json=payload,
            timeout=GENAI_TIMEOUT_SECONDS,
        )
        last_response = response
        if response.status_code in RETRYABLE_STATUS_CODES and attempt == 0:
            time.sleep(1.5)
            continue
        response.raise_for_status()
        return response.json()

    assert last_response is not None
    last_response.raise_for_status()
    return last_response.json()


def _status_code(error: requests.HTTPError) -> int | None:
    if error.response is None:
        return None
    return error.response.status_code


def _apply_analysis(event: dict[str, Any], analysis: dict[str, Any]) -> None:
    event["genai_used"] = "Yes"
    for field in GENAI_FIELDS:
        value = analysis.get(field)
        if value is None:
            continue
        if isinstance(value, list):
            value = "; ".join(str(item).strip() for item in value if str(item).strip())
        value_text = str(value).strip()
        if value_text:
            event[field] = value_text

    if analysis.get("target_audience") and not event.get("target_audience"):
        event["target_audience"] = str(analysis["target_audience"]).strip()
    if analysis.get("reason_for_score"):
        event["reason_for_score"] = str(analysis["reason_for_score"]).strip()


def _build_prompt(event: dict[str, Any], industry: str, keyword: str, region: str) -> str:
    event_json = json.dumps(_event_payload(event), ensure_ascii=False, indent=2)
    target_industry = industry or "any industry where buyers/customers may be present"
    return f"""
You are helping a business middleman / information service sales team find
livestreams where potential customers may appear. The team does not sell
aggressively in chat. It first contributes useful comments, identifies warm
signals, and follows up professionally.
Low-view livestreams are usually not a good fit. Prefer livestreams with strong
public view/current-viewer signals, or strong non-numeric scale signals such as
major summit, conference, global event, well-known organizer, or high-value
niche audience.

User search intent:
- Target industry/customer group: {target_industry}
- Search keyword: {keyword or "not provided"}
- Region: {region or "Global"}

Analyze this livestream/event:
{event_json}

Answer these practical questions:
- Does this livestream likely attract potential customers in the target group?
- For Headhunt/HR examples, would recruiters, headhunters, HR leaders, hiring
  managers, or recruitment agency owners likely join or care?
- Is the event better for pre-event, live-event, or post-event interaction?
- Which platforms should the team prioritize?
- Is the public view/audience signal strong enough for sales work?
- What exact value-first comments/DM should they use to sell indirectly without
  sounding spammy?
- What search queries should the user try next to find more livestreams like it?

Return ONLY valid JSON using this exact schema:
{{
  "genai_customer_presence": "short answer: who is likely present and why",
  "genai_sales_reasoning": "short reasoning for why this livestream can or cannot generate leads",
  "genai_best_channels": ["LinkedIn", "YouTube", "Website"],
  "genai_search_queries": ["query 1", "query 2", "query 3"],
  "genai_confidence_score": 0,
  "target_audience": "specific likely target customers",
  "reason_for_score": "one sentence reason",
  "pre_event_comment": "professional value-first comment",
  "live_event_comment": "professional value-first live-chat comment or question",
  "post_event_comment": "professional value-first post-event comment",
  "follow_up_dm": "short DM with [Name] and event context",
  "lead_generation_angle": "how to use this livestream to find warm leads",
  "status_interaction_strategy": "what to do for this status: past/live/upcoming",
  "multi_platform_interaction_plan": "platform-by-platform concise plan",
  "next_action": "single next action"
}}

Rules:
- Do not generate spam, fake claims, pressure tactics, or misleading comments.
- Do not claim attendance, partnership, or expertise that is not in the event data.
- Keep each text field concise and directly usable.
- genai_confidence_score must be an integer from 0 to 100.
""".strip()


def _event_payload(event: dict[str, Any]) -> dict[str, Any]:
    keys = [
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
        "region",
        "language",
        "lead_score",
        "priority",
        "reason_for_score",
    ]
    return {key: event.get(key, "") for key in keys}


def _extract_text(data: dict[str, Any]) -> str:
    candidates = data.get("candidates", [])
    if not candidates:
        raise ValueError("no candidates")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(str(part.get("text", "")) for part in parts).strip()
    if not text:
        raise ValueError("empty text")
    return text


def _parse_json(text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("not JSON") from None
        parsed = json.loads(text[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("JSON root is not an object")
    return parsed
