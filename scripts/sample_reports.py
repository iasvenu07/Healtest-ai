"""Create the public demo workbooks from the same sample steps the UI shows."""

import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

dashboard = Path(__file__).resolve().parents[1] / "frontend-dashboard"
out = dashboard / "public" / "samples"
out.mkdir(exist_ok=True, parents=True)


def format_sheet(sheet, widths):
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    for row in sheet.iter_rows():
        sheet.row_dimensions[row[0].row].height = 36 if row[0].row == 1 else 48
        for cell in row:
            header = cell.row == 1
            color = "4538AA" if header else "F1F0FF" if cell.row % 2 == 0 else "FFFFFF"
            cell.fill = PatternFill("solid", fgColor=color)
            cell.font = Font(
                name="Calibri",
                size=12,
                color="FFFFFF" if header else "20233E",
                bold=header,
            )
            cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1)


for run in json.loads((dashboard / "app" / "samples.json").read_text()):
    book = Workbook()
    summary = book.active
    summary.title = "Summary"
    summary.append(["HealTest AI", "Sample run"])
    for name, value in [
        ("Run ID", run["id"]),
        ("Suite", run["name"]),
        ("Result", run["status"]),
        ("Duration in seconds", run["duration"]),
        ("Steps", len(run["steps"])),
        ("Healed steps", len(run["changes"])),
        ("Failure", run["failure"] or "None"),
    ]:
        summary.append([name, value])
    format_sheet(summary, [28, 68])
    details = book.create_sheet("Step details")
    details.append(
        [
            "Step",
            "Action",
            "Original selector",
            "Executed selector",
            "Result",
            "Seconds",
        ]
    )
    for n, step in enumerate(run["steps"], 1):
        original = next(
            (f["old"] for f in run["changes"] if f["selector"] == step["selector"]),
            step["selector"],
        )
        details.append(
            [
                n,
                step["label"],
                original,
                step["selector"],
                step["status"],
                step["duration"],
            ]
        )
    format_sheet(details, [10, 40, 26, 26, 16, 14])
    book.save(out / f"healtest-sample-{run['id']}.xlsx")
