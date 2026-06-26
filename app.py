from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

from core.classifier import EVENT_FIELDS, classify_event, is_current_or_upcoming_event
from core.exporter import export_events_to_excel
from core.genai_analyzer import (
    ask_gemini_about_results,
    enhance_events_with_genai,
    format_gemini_error,
)
from core.interaction_generator import add_interaction_suggestions
from core.scorer import passes_high_audience_requirement, score_event
from core.template_exporter import export_template_livestreams_to_excel
from crawlers.manual_input import build_manual_event, build_manual_linkedin_event
from crawlers.serpapi_events_crawler import search_serpapi_events
from crawlers.template_livestream_crawler import crawl_livestream_template
from crawlers.youtube_crawler import search_youtube_events


load_dotenv()

st.set_page_config(
    page_title="LiveLead Radar",
    layout="wide",
)


INDUSTRY_OPTIONS = [
    "Any / No limit",
    "Charity",
    "Tokenization",
    "Fintech",
    "Headhunt",
    "Marketing",
    "Law",
    "Data",
    "Custom",
]

PLATFORM_OPTIONS = [
    "YouTube",
    "SerpAPI/Google Events",
    "Manual LinkedIn URL",
    "Manual Entry",
]

RESULT_COLUMNS = [
    "priority",
    "lead_score",
    "event_name",
    "platform",
    "status",
    "date",
    "time",
    "region",
    "industry",
    "sub_industry",
    "target_audience",
    "estimated_scale",
    "audience_signal",
    "current_viewers",
    "view_count",
    "organizer",
    "speaker",
    "url",
    "reason_for_score",
    "next_action",
]

COMMENT_COLUMNS = [
    "event_name",
    "priority",
    "pre_event_comment",
    "live_event_comment",
    "post_event_comment",
    "follow_up_dm",
    "genai_used",
    "genai_customer_presence",
    "genai_sales_reasoning",
    "genai_best_channels",
    "genai_search_queries",
    "genai_confidence_score",
    "lead_generation_angle",
    "status_interaction_strategy",
    "multi_platform_interaction_plan",
    "next_action",
]


def main() -> None:
    st.title("LiveLead Radar - Livestream Lead Finder")
    st.caption(
        "Find public livestreams/events, rank lead potential, and draft professional value-first interactions."
    )

    sidebar_values = render_sidebar()

    if sidebar_values["search_clicked"]:
        run_search(sidebar_values)

    render_results()
    render_template_crawler()


def render_sidebar() -> dict[str, Any]:
    with st.sidebar:
        st.header("Search")
        selected_industry = st.selectbox("Industry", INDUSTRY_OPTIONS)
        custom_industry = ""
        if selected_industry == "Custom":
            custom_industry = st.text_input("Custom industry", placeholder="Example: Healthcare")

        keyword = st.text_input(
            "Keyword",
            value="nonprofit fundraising livestream",
            placeholder="Example: RWA tokenization summit",
        )
        region = st.text_input("Region", value="Global", placeholder="Example: Asia")
        platform = st.selectbox("Platform", PLATFORM_OPTIONS)
        number_of_results = st.number_input(
            "Number of results",
            min_value=1,
            max_value=50,
            value=10,
            step=1,
        )
        only_current_upcoming = st.checkbox(
            "Only events today/live or upcoming",
            value=True,
            help="Hide past events and rows with unknown dates/status.",
        )
        require_high_audience = st.checkbox(
            "Require high view/audience signal",
            value=True,
            help="Filter out low-view livestreams and weak audience-signal events.",
        )
        min_view_threshold = st.number_input(
            "Minimum YouTube viewers/views",
            min_value=0,
            max_value=1_000_000,
            value=500,
            step=100,
            disabled=not require_high_audience,
        )
        use_genai = st.checkbox(
            "Use Gemini AI analysis",
            value=True,
            help="Ask Gemini to reason about customer presence and interaction strategy for top results.",
        )
        genai_max_results = st.number_input(
            "Gemini-analyzed top results",
            min_value=1,
            max_value=5,
            value=2,
            step=1,
            disabled=not use_genai,
        )

        manual_values = render_manual_inputs(platform)
        st.divider()
        search_clicked = st.button("Search", type="primary", use_container_width=True)

    return {
        "selected_industry": selected_industry,
        "custom_industry": custom_industry,
        "keyword": keyword,
        "region": region,
        "platform": platform,
        "number_of_results": int(number_of_results),
        "only_current_upcoming": only_current_upcoming,
        "require_high_audience": require_high_audience,
        "min_view_threshold": int(min_view_threshold),
        "use_genai": use_genai,
        "genai_max_results": int(genai_max_results),
        "manual_values": manual_values,
        "search_clicked": search_clicked,
    }


def render_manual_inputs(platform: str) -> dict[str, Any]:
    if platform == "Manual LinkedIn URL":
        st.info("LinkedIn is manual-only in this MVP. The app does not scrape LinkedIn.")
        return {
            "linkedin_url": st.text_input("LinkedIn post/event URL"),
            "event_name": st.text_input("Manual event name"),
            "description": st.text_area("Manual description", height=120),
            "event_date": st.text_input("Date", placeholder="YYYY-MM-DD"),
            "event_time": st.text_input("Time", placeholder="Example: 14:00"),
            "organizer": st.text_input("Organizer"),
            "speaker": st.text_input("Speaker"),
            "language": st.text_input("Language", value="English"),
        }

    if platform == "Manual Entry":
        return {
            "url": st.text_input("Event URL"),
            "event_name": st.text_input("Event name"),
            "manual_platform": st.text_input("Manual platform", value="Manual Entry"),
            "description": st.text_area("Description", height=120),
            "event_date": st.text_input("Date", placeholder="YYYY-MM-DD"),
            "event_time": st.text_input("Time", placeholder="Example: 14:00"),
            "location": st.text_input("Location", value="Online"),
            "online_offline_hybrid": st.selectbox(
                "Online/Offline/Hybrid",
                ["Online", "Offline", "Hybrid"],
            ),
            "organizer": st.text_input("Organizer"),
            "speaker": st.text_input("Speaker"),
            "topic": st.text_input("Topic"),
            "target_audience": st.text_input("Target audience"),
            "estimated_scale": st.text_input("Estimated scale", value="Manual review needed"),
            "language": st.text_input("Language", value="English"),
        }

    return {}


def run_search(values: dict[str, Any]) -> None:
    selected_industry = _selected_industry(values)
    keyword = values["keyword"].strip() or selected_industry or "livestream event"
    region = values["region"].strip() or "Global"
    platform = values["platform"]
    max_results = values["number_of_results"]
    needs_extra_candidates = values["only_current_upcoming"] or values["require_high_audience"]
    fetch_limit = max_results * 5 if needs_extra_candidates else max_results
    warnings: list[str] = []

    if platform == "YouTube":
        raw_events, warnings = search_youtube_events(
            keyword,
            region,
            fetch_limit,
            include_completed=not values["only_current_upcoming"],
        )
    elif platform == "SerpAPI/Google Events":
        raw_events, warnings = search_serpapi_events(keyword, region, fetch_limit)
    elif platform == "Manual LinkedIn URL":
        raw_events = build_linkedin_manual_result(values, region)
    else:
        raw_events = build_manual_result(values, region)

    processed, filtered_count, audience_filtered_count = process_events(
        raw_events,
        selected_industry,
        region,
        only_current_upcoming=values["only_current_upcoming"],
        require_high_audience=values["require_high_audience"],
        min_view_threshold=values["min_view_threshold"],
    )
    if filtered_count:
        warnings.append(
            f"Filtered out {filtered_count} past or unknown-date result(s). "
            "Turn off the live/upcoming filter to review them."
        )
    if audience_filtered_count:
        warnings.append(
            f"Filtered out {audience_filtered_count} low-view or weak-audience result(s). "
            "Lower the minimum view threshold or turn off the high-audience filter to review them."
        )

    if values["use_genai"] and processed:
        with st.spinner("Asking Gemini to analyze lead quality and interaction strategy..."):
            processed, genai_warnings = enhance_events_with_genai(
                processed,
                industry=selected_industry,
                keyword=keyword,
                region=region,
                max_items=values["genai_max_results"],
            )
        warnings.extend(genai_warnings)

    st.session_state["results"] = processed[:max_results]
    st.session_state["warnings"] = warnings
    st.session_state["last_industry"] = selected_industry
    st.session_state["last_keyword"] = keyword
    st.session_state["last_region"] = region
    st.session_state.pop("genai_advisor_answer", None)
    st.session_state.pop("export_path", None)


def build_linkedin_manual_result(values: dict[str, Any], region: str) -> list[dict[str, Any]]:
    manual = values["manual_values"]
    linkedin_url = manual.get("linkedin_url", "").strip()
    if not linkedin_url:
        st.warning("Paste a LinkedIn post/event URL before searching.")
        return []

    return [
        build_manual_linkedin_event(
            linkedin_url=linkedin_url,
            event_name=manual.get("event_name", ""),
            description=manual.get("description", ""),
            event_date=manual.get("event_date", ""),
            event_time=manual.get("event_time", ""),
            organizer=manual.get("organizer", ""),
            speaker=manual.get("speaker", ""),
            region=region,
            language=manual.get("language", "English"),
        )
    ]


def build_manual_result(values: dict[str, Any], region: str) -> list[dict[str, Any]]:
    manual = values["manual_values"]
    event_name = manual.get("event_name", "").strip()
    if not event_name:
        st.warning("Enter an event name before searching.")
        return []

    return [
        build_manual_event(
            event_name=event_name,
            url=manual.get("url", ""),
            platform=manual.get("manual_platform", "Manual Entry"),
            description=manual.get("description", ""),
            event_date=manual.get("event_date", ""),
            event_time=manual.get("event_time", ""),
            location=manual.get("location", ""),
            online_offline_hybrid=manual.get("online_offline_hybrid", "Online"),
            organizer=manual.get("organizer", ""),
            speaker=manual.get("speaker", ""),
            topic=manual.get("topic", ""),
            target_audience=manual.get("target_audience", ""),
            estimated_scale=manual.get("estimated_scale", "Manual review needed"),
            region=region,
            language=manual.get("language", "English"),
        )
    ]


def process_events(
    raw_events: list[dict[str, Any]],
    selected_industry: str,
    region: str,
    only_current_upcoming: bool = True,
    require_high_audience: bool = True,
    min_view_threshold: int = 500,
) -> tuple[list[dict[str, Any]], int, int]:
    processed = []
    filtered_count = 0
    audience_filtered_count = 0
    for raw_event in raw_events:
        event = classify_event(
            raw_event,
            preferred_industry=selected_industry,
            preferred_region=region,
        )
        if only_current_upcoming and not is_current_or_upcoming_event(event):
            filtered_count += 1
            continue
        event = score_event(event, selected_industry=selected_industry, selected_region=region)
        if require_high_audience:
            passes_audience_filter, audience_reason = passes_high_audience_requirement(
                event,
                min_view_threshold=min_view_threshold,
            )
            event["audience_signal"] = event.get("audience_signal") or audience_reason
            if not passes_audience_filter:
                audience_filtered_count += 1
                continue
        event = add_interaction_suggestions(event)
        processed.append({field: event.get(field, "") for field in EVENT_FIELDS})

    sorted_events = sorted(processed, key=lambda row: row.get("lead_score", 0), reverse=True)
    return sorted_events, filtered_count, audience_filtered_count


def render_results() -> None:
    warnings = st.session_state.get("warnings", [])
    for warning in warnings:
        st.warning(warning)

    results = st.session_state.get("results", [])
    if not results:
        st.info("Run a search or enter a manual opportunity to see ranked results.")
        return

    dataframe = pd.DataFrame(results)
    render_summary(dataframe)

    ranked_tab, comments_tab, full_data_tab = st.tabs(
        ["Ranked Results", "Suggested Interactions", "Full Data"]
    )

    with ranked_tab:
        st.dataframe(
            dataframe[[column for column in RESULT_COLUMNS if column in dataframe.columns]],
            use_container_width=True,
            hide_index=True,
        )

    with comments_tab:
        st.dataframe(
            dataframe[[column for column in COMMENT_COLUMNS if column in dataframe.columns]],
            use_container_width=True,
            hide_index=True,
        )

    with full_data_tab:
        st.dataframe(dataframe, use_container_width=True, hide_index=True)

    render_genai_advisor(results)
    render_export_controls(results)


def render_summary(dataframe: pd.DataFrame) -> None:
    total = len(dataframe)
    average_score = round(float(dataframe["lead_score"].mean()), 1) if total else 0
    priority_a = int((dataframe["priority"] == "A").sum()) if total else 0
    priority_b = int((dataframe["priority"] == "B").sum()) if total else 0

    metric_columns = st.columns(4)
    metric_columns[0].metric("Results", total)
    metric_columns[1].metric("Average score", average_score)
    metric_columns[2].metric("Priority A", priority_a)
    metric_columns[3].metric("Priority B", priority_b)


def render_export_controls(results: list[dict[str, Any]]) -> None:
    st.divider()
    export_clicked = st.button("Export to Excel", use_container_width=False)
    if export_clicked:
        export_path = export_events_to_excel(results)
        st.session_state["export_path"] = str(export_path)
        st.success(f"Exported Excel workbook: {export_path}")

    export_path_value = st.session_state.get("export_path")
    if export_path_value:
        export_path = Path(export_path_value)
        if export_path.exists():
            st.download_button(
                "Download Excel file",
                data=export_path.read_bytes(),
                file_name=export_path.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )


def render_genai_advisor(results: list[dict[str, Any]]) -> None:
    with st.expander("Ask Gemini about livestream lead strategy"):
        st.caption(
            "Ask questions such as: Which livestreams attract headhunters? "
            "How should I interact to generate leads?"
        )
        default_question = (
            "Trong các livestream này, livestream nào vừa có nhiều view/audience "
            "vừa có nhiều khách hàng tiềm năng trong lĩnh vực Headhunt? "
            "Tôi nên tương tác như thế nào để bán hàng kiếm tiền nhưng không spam?"
        )
        question = st.text_area("Question for Gemini", value=default_question, height=110)
        if st.button("Ask Gemini", use_container_width=False):
            with st.spinner("Gemini is reasoning over the current results..."):
                try:
                    answer = ask_gemini_about_results(
                        question,
                        results,
                        industry=st.session_state.get("last_industry", ""),
                        keyword=st.session_state.get("last_keyword", ""),
                        region=st.session_state.get("last_region", ""),
                    )
                except ValueError as error:
                    st.warning(str(error))
                except requests.RequestException as error:
                    st.warning(f"Gemini request failed: {format_gemini_error(error)}")
                else:
                    st.session_state["genai_advisor_answer"] = answer

        if st.session_state.get("genai_advisor_answer"):
            st.markdown(st.session_state["genai_advisor_answer"])


def render_template_crawler() -> None:
    st.divider()
    with st.expander("Crawl livestreams to your multi-platform template Excel"):
        st.caption(
            "Uses SerpAPI public search results. LinkedIn and other social platforms are URL discovery only; no platform scraping."
        )
        columns = st.columns([1, 2, 1, 1])
        with columns[0]:
            template_industry = st.text_input("Template industry", value="Marketing")
        with columns[1]:
            template_keyword = st.text_input(
                "Template keyword",
                value="marketing livestream events 2026",
            )
        with columns[2]:
            template_region = st.text_input("Template region", value="Global")
        with columns[3]:
            template_max_events = st.number_input(
                "Template rows",
                min_value=1,
                max_value=15,
                value=5,
                step=1,
            )
        template_only_current_upcoming = st.checkbox(
            "Template only today/live or upcoming",
            value=True,
            help="Apply the same date filter to the multi-platform template export.",
        )

        if st.button("Crawl and export template Excel", type="primary"):
            with st.spinner("Crawling public search results and building template workbook..."):
                rows, sources, warnings = crawl_livestream_template(
                    industry=template_industry,
                    keyword=template_keyword,
                    region=template_region,
                    max_events=int(template_max_events),
                    only_current_upcoming=template_only_current_upcoming,
                )
                st.session_state["template_warnings"] = warnings
                st.session_state["template_rows"] = rows
                st.session_state["template_sources"] = sources
                if rows:
                    export_path = export_template_livestreams_to_excel(
                        rows,
                        sources,
                        filename_prefix=f"{template_industry.lower()}_livestream_template",
                    )
                    st.session_state["template_export_path"] = str(export_path)
                else:
                    st.session_state.pop("template_export_path", None)

        for warning in st.session_state.get("template_warnings", []):
            st.warning(warning)

        template_rows = st.session_state.get("template_rows", [])
        if template_rows:
            st.dataframe(pd.DataFrame(template_rows), use_container_width=True, hide_index=True)

        template_export_path = st.session_state.get("template_export_path")
        if template_export_path:
            export_path = Path(template_export_path)
            st.success(f"Template workbook exported: {export_path}")
            if export_path.exists():
                st.download_button(
                    "Download template Excel",
                    data=export_path.read_bytes(),
                    file_name=export_path.name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )


def _selected_industry(values: dict[str, Any]) -> str:
    if values["selected_industry"] == "Any / No limit":
        return ""
    if values["selected_industry"] == "Custom":
        return values["custom_industry"].strip() or "Custom"
    return values["selected_industry"]


if __name__ == "__main__":
    main()
