
from datetime import datetime, timezone
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    PatternFill,
    Side,
)
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter

from app.services.audit_investigation_service import (
    build_audit_investigation,
)


HEADER_FILL = PatternFill(
    fill_type="solid",
    fgColor="17365D",
)

HEADER_FONT = Font(
    name="Calibri",
    bold=True,
    color="FFFFFF",
    size=11,
)

TITLE_FONT = Font(
    name="Calibri",
    bold=True,
    color="17365D",
    size=16,
)

SECTION_FONT = Font(
    name="Calibri",
    bold=True,
    color="17365D",
    size=12,
)

BODY_FONT = Font(
    name="Calibri",
    size=10,
)

THIN_BORDER = Border(
    left=Side(style="thin", color="D9E2F3"),
    right=Side(style="thin", color="D9E2F3"),
    top=Side(style="thin", color="D9E2F3"),
    bottom=Side(style="thin", color="D9E2F3"),
)


def excel_safe_value(value):
    """Convert values into Excel-compatible representations."""

    if value is None:
        return "N/A"

    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(
                tzinfo=None
            )
        return value

    if isinstance(value, bool):
        return "Yes" if value else "No"

    return value


def style_worksheet(ws, widths=None):
    """Apply consistent formatting to a worksheet."""

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )
        cell.border = THIN_BORDER

    ws.row_dimensions[1].height = 28

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = BODY_FONT
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )
            cell.border = THIN_BORDER

    if widths:
        for column, width in widths.items():
            ws.column_dimensions[column].width = width
    else:
        for column_cells in ws.columns:
            max_length = max(
                (
                    len(str(cell.value))
                    for cell in column_cells
                    if cell.value is not None
                ),
                default=10,
            )

            column_letter = get_column_letter(
                column_cells[0].column
            )

            ws.column_dimensions[column_letter].width = min(
                max(max_length + 3, 14),
                55,
            )


def add_excel_table(ws, table_name):
    """Add a formatted Excel table when data rows exist."""

    if ws.max_row < 2:
        return

    table = Table(
        displayName=table_name,
        ref=f"A1:{get_column_letter(ws.max_column)}{ws.max_row}",
    )

    table_style = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )

    table.tableStyleInfo = table_style
    ws.add_table(table)


def add_title(ws, title):
    ws.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=2,
    )

    cell = ws.cell(row=1, column=1, value=title)
    cell.font = TITLE_FONT
    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
    )

    ws.row_dimensions[1].height = 30
    ws.sheet_view.showGridLines = False


def build_audit_investigation_excel(audit) -> bytes:
    """Build a six-sheet Excel investigation report."""

    investigation = build_audit_investigation(audit)

    workbook = Workbook()

    generated_at = datetime.now(timezone.utc)

    # Sheet 1: Investigation Summary
    ws = workbook.active
    ws.title = "Investigation Summary"

    add_title(ws, "AUDIT INVESTIGATION REPORT")

    ws.append(["Field", "Value"])

    summary_rows = [
        ("Generated At", generated_at),
        ("Audit ID", audit.id),
        ("Driver ID", audit.driver_id),
        ("Driver Code", audit.driver.driver_code),
        ("Driver Name", audit.driver.full_name),
        ("Carrier", audit.driver.carrier_name),
        ("Cycle Type", audit.driver.cycle_type),
        ("Audit Started At", audit.audit_started_at),
        ("Audit Ended At", audit.audit_ended_at),
        ("Overall Outcome", investigation.outcome),
        ("Evidence Reliability", investigation.evidence_reliability),
        ("Coverage Verified", investigation.coverage_verified),
        ("History Complete", investigation.history_complete),
        (
            "Verified Evidence Available",
            investigation.verified_evidence_available,
        ),
    ]

    for field, value in summary_rows:
        ws.append([
            field,
            excel_safe_value(value),
        ])

    style_worksheet(
        ws,
        {"A": 34, "B": 55},
    )

    # Sheet 2: Evidence Reliability
    ws = workbook.create_sheet("Evidence Reliability")

    ws.append(["Evidence Assessment", "Value"])

    evidence_rows = [
        ("Investigation Outcome", investigation.outcome),
        ("Evidence Reliability", investigation.evidence_reliability),
        ("Coverage Verified", investigation.coverage_verified),
        ("History Complete", investigation.history_complete),
        (
            "Verified Evidence Available",
            investigation.verified_evidence_available,
        ),
        ("Coverage Status", audit.coverage_status),
    ]

    for field, value in evidence_rows:
        ws.append([
            field,
            excel_safe_value(value),
        ])

    style_worksheet(
        ws,
        {"A": 38, "B": 55},
    )

    # Sheet 3: Investigation Limitations
    ws = workbook.create_sheet("Investigation Limitations")

    ws.append(["No.", "Investigation Limitation"])

    if investigation.investigation_limitations:
        for index, limitation in enumerate(
            investigation.investigation_limitations,
            start=1,
        ):
            ws.append([index, limitation])
    else:
        ws.append([
            1,
            "No investigation limitations recorded.",
        ])

    style_worksheet(
        ws,
        {"A": 10, "B": 100},
    )

    # Sheet 4: Rule Evaluations
    ws = workbook.create_sheet("Rule Evaluations")

    ws.append([
        "Rule Code",
        "Status",
        "Warnings",
    ])

    for rule in audit.rule_evaluations:
        ws.append([
            excel_safe_value(rule.rule_code),
            excel_safe_value(rule.status),
            excel_safe_value(rule.warnings),
        ])

    if not audit.rule_evaluations:
        ws.append([
            "N/A",
            "N/A",
            "No rule evaluations recorded.",
        ])

    style_worksheet(
        ws,
        {"A": 25, "B": 22, "C": 75},
    )

    add_excel_table(
        ws,
        "InvestigationRuleEvaluations",
    )

    # Sheet 5: Violation Details
    ws = workbook.create_sheet("Violation Details")

    ws.append([
        "Rule Code",
        "Title",
        "Occurred At",
        "Observed Seconds",
        "Limit Seconds",
        "Description",
    ])

    for violation in audit.violations:
        ws.append([
            excel_safe_value(violation.rule_code),
            excel_safe_value(violation.title),
            excel_safe_value(violation.occurred_at),
            excel_safe_value(violation.observed_seconds),
            excel_safe_value(violation.limit_seconds),
            excel_safe_value(violation.description),
        ])

    if not audit.violations:
        ws.append([
            "N/A",
            "No violations recorded.",
            "N/A",
            "N/A",
            "N/A",
            "N/A",
        ])

    style_worksheet(
        ws,
        {
            "A": 22,
            "B": 32,
            "C": 25,
            "D": 20,
            "E": 20,
            "F": 75,
        },
    )

    add_excel_table(
        ws,
        "InvestigationViolations",
    )

    # Sheet 6: Important Notice
    ws = workbook.create_sheet("Important Notice")

    ws.append(["Notice Type", "Details"])

    ws.append([
        "Decision Support Notice",
        investigation.decision_support_notice,
    ])

    ws.append([
        "Regulatory Disclaimer",
        (
            "This report is not a certified ELD determination "
            "or proof of regulatory compliance."
        ),
    ])

    style_worksheet(
        ws,
        {"A": 30, "B": 110},
    )

    buffer = BytesIO()
    workbook.save(buffer)

    return buffer.getvalue()
