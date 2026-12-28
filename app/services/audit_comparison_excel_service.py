
from io import BytesIO
from datetime import datetime, timezone

from openpyxl import Workbook
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    PatternFill,
    Side,
)
from openpyxl.utils import get_column_letter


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
    """Convert timezone-aware datetimes to Excel-compatible UTC datetimes."""
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    return value


def style_worksheet(
    worksheet,
    column_widths: dict[int, int] | None = None,
):
    """Apply consistent professional formatting to a worksheet."""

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
        for column_index, width in column_widths.items():
            worksheet.column_dimensions[
                get_column_letter(column_index)
            ].width = width
    else:
        for column_cells in worksheet.columns:
            column_index = column_cells[0].column
            max_length = max(
                (
                    len(str(cell.value))
                    for cell in column_cells
                    if cell.value is not None
                ),
                default=10,
            )

            worksheet.column_dimensions[
                get_column_letter(column_index)
            ].width = min(max(max_length + 3, 14), 45)


def add_records_sheet(
    workbook: Workbook,
    title: str,
    headers: list[str],
    records: list[list],
):
    """Create a formatted worksheet containing tabular records."""

    worksheet = workbook.create_sheet(title=title)
    worksheet.append(headers)

    for record in records:
        worksheet.append([
            excel_safe_value(value)
            for value in record
        ])

    style_worksheet(worksheet)
    return worksheet


def build_audit_comparison_excel(comparison: dict) -> bytes:
    """Generate a multi-sheet Excel report comparing two HOS audits."""

    workbook = Workbook()

    # ---------------------------------------------------------
    # 1. AUDIT SUMMARY
    # ---------------------------------------------------------

    summary = workbook.active
    summary.title = "Audit Summary"

    summary.append([
        "Field",
        "Audit 1 - Baseline",
        "Audit 2 - Comparison",
    ])

    summary_records = [
        ("Driver ID", comparison["driver_id"], comparison["driver_id"]),
        ("Driver Code", comparison["driver_code"], comparison["driver_code"]),
        ("Audit ID", comparison["audit_1_id"], comparison["audit_2_id"]),
        (
            "Audit Ended At",
            comparison["audit_1_ended_at"],
            comparison["audit_2_ended_at"],
        ),
        (
            "Overall Status",
            comparison["audit_1_status"],
            comparison["audit_2_status"],
        ),
        (
            "Total Violations",
            comparison["audit_1_total_violations"],
            comparison["audit_2_total_violations"],
        ),
        (
            "Coverage Status",
            comparison["audit_1_coverage_status"],
            comparison["audit_2_coverage_status"],
        ),
        (
            "Coverage Verified",
            comparison["audit_1_coverage_verified"],
            comparison["audit_2_coverage_verified"],
        ),
        (
            "History Complete",
            comparison["audit_1_history_complete"],
            comparison["audit_2_history_complete"],
        ),
        (
            "Overall Status Changed",
            comparison["overall_status_changed"],
            "",
        ),
        (
            "Violation Count Change",
            comparison["violation_count_change"],
            "",
        ),
    ]

    for record in summary_records:
        summary.append([
            excel_safe_value(value)
            for value in record
        ])

    summary.append([])
    summary.append([
        "Report Generated At",
        datetime.now(timezone.utc).isoformat(),
        "",
    ])

    style_worksheet(
        summary,
        {
            1: 30,
            2: 30,
            3: 30,
        },
    )

    # ---------------------------------------------------------
    # 2. RULE COMPARISONS
    # ---------------------------------------------------------

    rule_records = []

    for rule in comparison["rule_comparisons"]:
        rule_records.append([
            rule["rule_code"],
            rule["audit_1_status"],
            rule["audit_2_status"],
            rule["status_changed"],
        ])

    add_records_sheet(
        workbook,
        "Rule Comparisons",
        [
            "Rule Code",
            "Audit 1 Status",
            "Audit 2 Status",
            "Status Changed",
        ],
        rule_records,
    )

    # ---------------------------------------------------------
    # 3. NEW VIOLATIONS
    # ---------------------------------------------------------

    def violation_records(violations):
        records = []

        for violation in violations:
            records.append([
                violation["rule_code"],
                violation["title"],
                violation["occurred_at"],
                violation["limit_seconds"],
                violation["observed_seconds"],
                violation["description"],
            ])

        return records

    violation_headers = [
        "Rule Code",
        "Title",
        "Occurred At",
        "Limit Seconds",
        "Observed Seconds",
        "Description",
    ]

    add_records_sheet(
        workbook,
        "New Violations",
        violation_headers,
        violation_records(comparison["new_violations"]),
    )

    # ---------------------------------------------------------
    # 4. RESOLVED VIOLATIONS
    # ---------------------------------------------------------

    add_records_sheet(
        workbook,
        "Resolved Violations",
        violation_headers,
        violation_records(comparison["resolved_violations"]),
    )

    # ---------------------------------------------------------
    # 5. WARNINGS AND EVIDENCE
    # ---------------------------------------------------------

    evidence = workbook.create_sheet("Warnings & Evidence")

    evidence.append([
        "Section",
        "Audit 1 - Baseline",
        "Audit 2 - Comparison",
    ])

    evidence.append([
        "Coverage Status",
        comparison["audit_1_coverage_status"],
        comparison["audit_2_coverage_status"],
    ])

    evidence.append([
        "Coverage Verified",
        comparison["audit_1_coverage_verified"],
        comparison["audit_2_coverage_verified"],
    ])

    evidence.append([
        "History Complete",
        comparison["audit_1_history_complete"],
        comparison["audit_2_history_complete"],
    ])

    max_warnings = max(
        len(comparison["audit_1_warnings"]),
        len(comparison["audit_2_warnings"]),
    )

    for index in range(max_warnings):
        warning_1 = (
            comparison["audit_1_warnings"][index]
            if index < len(comparison["audit_1_warnings"])
            else ""
        )

        warning_2 = (
            comparison["audit_2_warnings"][index]
            if index < len(comparison["audit_2_warnings"])
            else ""
        )

        evidence.append([
            f"Warning {index + 1}",
            warning_1,
            warning_2,
        ])

    evidence.append([])
    evidence.append([
        "Important Notice",
        (
            "Decision-support report only. "
            "Not a certified ELD determination "
            "or guarantee of regulatory compliance."
        ),
        "",
    ])

    style_worksheet(
        evidence,
        {
            1: 28,
            2: 65,
            3: 65,
        },
    )

    for row in evidence.iter_rows(min_row=2):
        if row[0].value == "Important Notice":
            for cell in row:
                cell.fill = WARNING_FILL
                cell.font = Font(
                    name="Calibri",
                    size=10,
                    bold=True,
                    color="7F6000",
                )

    # ---------------------------------------------------------
    # FINAL WORKBOOK OUTPUT
    # ---------------------------------------------------------

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return output.getvalue()
