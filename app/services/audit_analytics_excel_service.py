
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    PatternFill,
    Side,
)
from openpyxl.utils import get_column_letter

from app.services.audit_analytics_export_data_service import (
    analytics_export_records,
)


HEADER_FILL = PatternFill(
    fill_type="solid",
    fgColor="17365D",
)

HEADER_FONT = Font(
    name="Calibri",
    size=11,
    bold=True,
    color="FFFFFF",
)

BODY_FONT = Font(
    name="Calibri",
    size=10,
    color="333333",
)

WARNING_FILL = PatternFill(
    fill_type="solid",
    fgColor="FFF2CC",
)

THIN_BORDER = Border(
    bottom=Side(style="thin", color="D9E2F3")
)


def excel_safe_value(value):
    """Convert timezone-aware datetimes to Excel-compatible UTC values."""
    from datetime import datetime, timezone

    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    return value


def style_worksheet(worksheet, column_widths=None):
    worksheet.freeze_panes = "A2"
    worksheet.sheet_view.showGridLines = False

    for cell in worksheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )
        cell.border = THIN_BORDER

    worksheet.row_dimensions[1].height = 30

    for row in worksheet.iter_rows(min_row=2):
        for cell in row:
            cell.font = BODY_FONT
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )
            cell.border = THIN_BORDER

    if worksheet.max_row >= 2 and worksheet.max_column >= 1:
        worksheet.auto_filter.ref = worksheet.dimensions

    if column_widths:
        for index, width in column_widths.items():
            worksheet.column_dimensions[
                get_column_letter(index)
            ].width = width
    else:
        for column_cells in worksheet.columns:
            index = column_cells[0].column
            max_length = max(
                (
                    len(str(cell.value))
                    for cell in column_cells
                    if cell.value is not None
                ),
                default=10,
            )
            worksheet.column_dimensions[
                get_column_letter(index)
            ].width = min(max(max_length + 3, 14), 45)


def add_records_sheet(workbook, title, headers, records):
    worksheet = workbook.create_sheet(title=title)
    worksheet.append(headers)

    for record in records:
        worksheet.append([
            excel_safe_value(value)
            for value in record
        ])

    style_worksheet(worksheet)
    return worksheet


def build_driver_analytics_excel(analytics: dict) -> bytes:
    """Generate a multi-sheet Excel report for driver analytics."""

    data = analytics_export_records(analytics)
    workbook = Workbook()

    summary = workbook.active
    summary.title = "Driver Summary"
    summary.append(["Metric", "Value"])

    for record in data["summary"]:
        summary.append([
            excel_safe_value(value)
            for value in record
        ])

    style_worksheet(
        summary,
        {
            1: 35,
            2: 38,
        },
    )

    add_records_sheet(
        workbook,
        "Risk Analysis",
        ["Risk Category", "Audit Count"],
        data["risk"],
    )

    add_records_sheet(
        workbook,
        "Evidence Coverage",
        ["Coverage Metric", "Audit Count"],
        data["coverage"],
    )

    add_records_sheet(
        workbook,
        "Monthly Trend",
        [
            "Month",
            "Total Audits",
            "Compliant Audits",
            "Violation Audits",
            "Indeterminate Audits",
        ],
        data["trend"],
    )

    disclaimer = workbook.create_sheet("Important Notice")
    disclaimer.append(["Important Notice"])
    disclaimer.append([
        "This report is intended for operational decision support only."
    ])
    disclaimer.append([
        "Indeterminate results and unverified evidence coverage "
        "must not be interpreted as proof of compliance or violation."
    ])
    disclaimer.append([
        "This report does not constitute legal certification."
    ])

    style_worksheet(disclaimer, {1: 100})

    for cell in disclaimer[2]:
        cell.fill = WARNING_FILL
        cell.font = Font(
            name="Calibri",
            size=10,
            bold=True,
            color="7F6000",
        )

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return output.getvalue()
