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
    enriched["lead_generation_angle"] = _lead_generation_angle(enriched)
    enriched["status_interaction_strategy"] = _status_strategy(enriched)
    enriched["multi_platform_interaction_plan"] = _multi_platform_plan(enriched)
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


def _lead_generation_angle(event: dict[str, Any]) -> str:
    industry = event.get("industry") or "the topic"
    audience = event.get("target_audience") or "people showing buying intent"
    return (
        f"Use this livestream to identify {audience} around {industry}. "
        "Open with a useful insight or question, then move to DM only after "
        "someone reacts, asks a question, or shows a clear pain point."
    )


def _status_strategy(event: dict[str, Any]) -> str:
    status = str(event.get("status", "Unknown")).lower()
    event_name = event.get("event_name", "this livestream")

    if status == "upcoming":
        return (
            f"Before {event_name}, comment on the announcement with one useful "
            "question, follow the organizer/speakers, and prepare a short DM for "
            "people who visibly engage with the topic."
        )
    if status == "live":
        return (
            f"During {event_name}, join the live chat early, ask one specific "
            "business question, record names of active commenters, and follow up "
            "after the stream with context from the conversation."
        )
    if status == "past":
        return (
            f"After {event_name}, watch the replay or read the recap, comment with "
            "a concrete takeaway, then contact speakers or active commenters with "
            "a value-first follow-up."
        )
    return (
        "Confirm the event date/status first. If the audience looks relevant, "
        "treat it as a research lead and save organizer, speaker, and commenter "
        "signals before outreach."
    )


def _multi_platform_plan(event: dict[str, Any]) -> str:
    topic = event.get("topic") or event.get("event_name") or "the livestream topic"
    return (
        f"LinkedIn: comment insight and connect manually; YouTube: ask a live-chat "
        f"question about {topic}; X/Twitter: reply to event/speaker posts; "
        "Facebook/Instagram/TikTok/Threads: engage lightly where the audience is "
        "active; Discord/Forum: answer questions without pitching; Website/Email: "
        "use only for relevant organizer, sponsor, or speaker follow-up."
    )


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
