"""Excel export helpers for LiveLead Radar."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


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
    """Export results to a one-sheet formatted Excel workbook."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = output_path / f"livelead_radar_export_{timestamp}.xlsx"

    database = pd.DataFrame(events)

    with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
        database.to_excel(writer, sheet_name="Livestream Database", index=False)

        workbook = writer.book
        worksheet = workbook["Livestream Database"]
        _format_worksheet(worksheet)
        _format_priority_column(worksheet)

    return file_path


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
