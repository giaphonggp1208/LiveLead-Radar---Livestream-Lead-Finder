"""Excel export helpers for LiveLead Radar."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from templates.comment_templates import COMMENT_TEMPLATES, GENERIC_TEMPLATE


PRIORITY_FILLS = {
    "A": PatternFill("solid", fgColor="C6EFCE"),
    "B": PatternFill("solid", fgColor="FFEB9C"),
    "C": PatternFill("solid", fgColor="F4B183"),
    "D": PatternFill("solid", fgColor="F8CBAD"),
}


def export_events_to_excel(
    events: list[dict[str, Any]] | pd.DataFrame,
    output_dir: str | Path = "data/output",
) -> Path:
    """Export results to a formatted Excel workbook and return the path."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = output_path / f"livelead_radar_export_{timestamp}.xlsx"

    database = pd.DataFrame(events)
    templates = _comment_template_dataframe()
    dashboard = _dashboard_dataframe(database)
    lead_crm = _lead_crm_dataframe(database)
    weekly_report = _weekly_report_dataframe(database)

    with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
        dashboard.to_excel(writer, sheet_name="Dashboard", index=False)
        database.to_excel(writer, sheet_name="Livestream Database", index=False)
        templates.to_excel(writer, sheet_name="Comment Templates", index=False)
        lead_crm.to_excel(writer, sheet_name="Lead CRM", index=False)
        weekly_report.to_excel(writer, sheet_name="Weekly Report", index=False)

        workbook = writer.book
        for worksheet in workbook.worksheets:
            _format_worksheet(worksheet)

        if "Livestream Database" in workbook.sheetnames:
            _format_priority_column(workbook["Livestream Database"])
        if "Lead CRM" in workbook.sheetnames:
            _format_priority_column(workbook["Lead CRM"])

    return file_path


def _comment_template_dataframe() -> pd.DataFrame:
    rows = []
    all_templates = {**COMMENT_TEMPLATES, "Generic": GENERIC_TEMPLATE}
    for industry, template in all_templates.items():
        for template_type, text in template.items():
            rows.append(
                {
                    "industry": industry,
                    "template_type": template_type,
                    "comment": text,
                }
            )
    return pd.DataFrame(rows)


def _dashboard_dataframe(database: pd.DataFrame) -> pd.DataFrame:
    if database.empty:
        return pd.DataFrame(
            [{"metric": "Total opportunities", "value": 0, "notes": "No rows exported"}]
        )

    priority_counts = database["priority"].value_counts().to_dict()
    average_score = round(float(database["lead_score"].mean()), 1)
    return pd.DataFrame(
        [
            {
                "metric": "Total opportunities",
                "value": len(database),
                "notes": "All exported rows",
            },
            {
                "metric": "Average lead score",
                "value": average_score,
                "notes": "Weighted score out of 100",
            },
            {
                "metric": "Priority A",
                "value": priority_counts.get("A", 0),
                "notes": "Highest priority follow-up",
            },
            {
                "metric": "Priority B",
                "value": priority_counts.get("B", 0),
                "notes": "Good fit with some missing signals",
            },
            {
                "metric": "Priority C/D",
                "value": priority_counts.get("C", 0) + priority_counts.get("D", 0),
                "notes": "Monitor or manual review",
            },
        ]
    )


def _lead_crm_dataframe(database: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "event_name",
        "url",
        "platform",
        "status",
        "date",
        "organizer",
        "speaker",
        "industry",
        "lead_score",
        "priority",
        "next_action",
        "work_status",
        "notes",
    ]
    if database.empty:
        return pd.DataFrame(columns=columns)
    return database[[column for column in columns if column in database.columns]]


def _weekly_report_dataframe(database: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "priority",
        "event_name",
        "status",
        "date",
        "industry",
        "region",
        "lead_score",
        "next_action",
    ]
    if database.empty:
        return pd.DataFrame(columns=columns)
    report = database[[column for column in columns if column in database.columns]].copy()
    if "lead_score" in report.columns:
        report = report.sort_values("lead_score", ascending=False)
    return report


def _format_worksheet(worksheet) -> None:
    worksheet.freeze_panes = "A2"

    for cell in worksheet[1]:
        cell.font = Font(bold=True)

    for column_cells in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)
        for cell in column_cells:
            if cell.value is None:
                continue
            max_length = max(max_length, len(str(cell.value)))
        worksheet.column_dimensions[column_letter].width = min(max_length + 2, 60)


def _format_priority_column(worksheet) -> None:
    header_map = {cell.value: cell.column for cell in worksheet[1]}
    priority_column = header_map.get("priority")
    if not priority_column:
        return

    column_letter = get_column_letter(priority_column)
    priority_range = f"{column_letter}2:{column_letter}{worksheet.max_row}"
    for priority, fill in PRIORITY_FILLS.items():
        worksheet.conditional_formatting.add(
            priority_range,
            CellIsRule(operator="equal", formula=[f'"{priority}"'], fill=fill),
        )

    for row in range(2, worksheet.max_row + 1):
        cell = worksheet.cell(row=row, column=priority_column)
        fill = PRIORITY_FILLS.get(str(cell.value).upper())
        if fill:
            cell.fill = fill
