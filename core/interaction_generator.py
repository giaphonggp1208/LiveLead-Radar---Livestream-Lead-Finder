"""Generate professional, value-first interaction suggestions."""

from __future__ import annotations

from typing import Any

from templates.comment_templates import COMMENT_TEMPLATES, GENERIC_TEMPLATE


def add_interaction_suggestions(event: dict[str, Any]) -> dict[str, Any]:
    """Add comments, DM, and next action to an event dictionary."""

    enriched = event.copy()
    template = _choose_template(enriched)
    event_name = enriched.get("event_name", "the event")
    topic = enriched.get("topic") or enriched.get("industry") or "this topic"

    enriched["pre_event_comment"] = _fill(template["pre_event_comment"], event_name, topic)
    enriched["live_event_comment"] = _fill(template["live_event_comment"], event_name, topic)
    enriched["post_event_comment"] = _fill(template["post_event_comment"], event_name, topic)
    enriched["follow_up_dm"] = _fill(template["follow_up_dm"], event_name, topic)
    enriched["next_action"] = _next_action(enriched)
    return enriched


def _choose_template(event: dict[str, Any]) -> dict[str, str]:
    industry = str(event.get("industry", "")).lower()
    sub_industry = str(event.get("sub_industry", "")).lower()

    for name, template in COMMENT_TEMPLATES.items():
        if name.lower() in industry or name.lower() in sub_industry:
            return template
    return GENERIC_TEMPLATE


def _fill(text: str, event_name: str, topic: str) -> str:
    return text.replace("[Event Name]", event_name).replace("[Topic]", topic)


def _next_action(event: dict[str, Any]) -> str:
    priority = event.get("priority", "D")
    status = str(event.get("status", "Unknown")).lower()

    if priority == "A":
        if status == "upcoming":
            return "Comment before the event, attend live if possible, then send a warm follow-up DM within 24 hours."
        if status == "live":
            return "Join now, contribute one thoughtful question, capture speaker names, and follow up after the session."
        return "Review recording or recap, comment with a specific takeaway, then follow up with relevant participants."
    if priority == "B":
        return "Save to CRM, leave one relevant comment, and follow up only if organizer or speaker fit is clear."
    if priority == "C":
        return "Monitor for better contact signals before spending time on direct outreach."
    return "Keep as a low-priority reference unless new audience or organizer information appears."

