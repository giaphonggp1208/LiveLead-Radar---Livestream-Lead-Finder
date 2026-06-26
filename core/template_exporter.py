"""Excel exporter for the user's multi-platform livestream template."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from crawlers.template_livestream_crawler import TEMPLATE_COLUMNS


LINK_COLUMNS = {
    "Linkedin",
    "Facebook",
    "Twitter",
    "Instargram",
    "Tiktok",
    "Youtube",
    "Pinterest",
    "Threads",
    "Forum",
    "Discord",
    "Website",
    "Email",
}


def export_template_livestreams_to_excel(
    rows: list[dict[str, Any]],
    sources: list[dict[str, str]] | None = None,
    output_dir: str | Path = "data/output",
    filename_prefix: str = "template_livestreams",
) -> Path:
    """Export template rows to a styled workbook."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = output_path / f"{filename_prefix}_{timestamp}.xlsx"

    dataframe = pd.DataFrame(rows, columns=TEMPLATE_COLUMNS)
    sources_dataframe = pd.DataFrame(sources or [], columns=["Event", "Source", "URL", "Notes"])

    with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
        dataframe.to_excel(writer, sheet_name="Livestream Template", index=False)
        sources_dataframe.to_excel(writer, sheet_name="Sources", index=False)

    _format_workbook(file_path)
    return file_path


def _format_workbook(file_path: Path) -> None:
    workbook = load_workbook(file_path)
    thin_gray = Side(style="thin", color="D9E2F3")
    border = Border(left=thin_gray, right=thin_gray, top=thin_gray, bottom=thin_gray)
    header_fill = PatternFill("solid", fgColor="1F4E78")
    link_fill = PatternFill("solid", fgColor="E2F0D9")
    action_fill = PatternFill("solid", fgColor="FFF2CC")
    body_fill = PatternFill("solid", fgColor="FFFFFF")

    for worksheet in workbook.worksheets:
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        worksheet.sheet_view.showGridLines = False

        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border
        worksheet.row_dimensions[1].height = 36

        for row in worksheet.iter_rows(min_row=2):
            for cell in row:
                header = worksheet.cell(row=1, column=cell.column).value
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                cell.border = border
                cell.fill = body_fill

                if header in LINK_COLUMNS and cell.value:
                    cell.fill = link_fill
                    if str(cell.value).startswith("http"):
                        cell.hyperlink = str(cell.value)
                        cell.font = Font(color="0563C1", underline="single")
                elif _is_action_header(str(header)) and cell.value:
                    cell.fill = action_fill

        if worksheet.title == "Livestream Template":
            _format_template_sheet(worksheet)
        else:
            _auto_width_sheet(worksheet)

    workbook.save(file_path)


def _format_template_sheet(worksheet) -> None:
    widths = {
        "A": 34,
        "B": 20,
        "C": 32,
        "D": 58,
        "E": 18,
        "F": 24,
        "G": 36,
        "H": 42,
        "I": 36,
        "J": 42,
        "K": 32,
        "L": 42,
        "M": 36,
        "N": 42,
        "O": 30,
        "P": 42,
        "Q": 38,
        "R": 42,
        "S": 30,
        "T": 42,
        "U": 30,
        "V": 42,
        "W": 38,
        "X": 42,
        "Y": 38,
        "Z": 42,
        "AA": 42,
        "AB": 42,
        "AC": 28,
        "AD": 42,
    }
    for column_letter, width in widths.items():
        worksheet.column_dimensions[column_letter].width = width
    for row_index in range(2, worksheet.max_row + 1):
        worksheet.row_dimensions[row_index].height = 72


def _auto_width_sheet(worksheet) -> None:
    for column_cells in worksheet.columns:
        column_letter = get_column_letter(column_cells[0].column)
        max_length = 0
        for cell in column_cells:
            if cell.value:
                max_length = max(max_length, min(len(str(cell.value)), 70))
        worksheet.column_dimensions[column_letter].width = min(max_length + 2, 55)


def _is_action_header(header: str) -> bool:
    return "T\u01b0\u01a1ng t\u00e1c" in header or header == "G\u1eedi Email"
