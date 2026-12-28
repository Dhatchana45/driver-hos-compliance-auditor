import io
import csv
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

BLUE = colors.HexColor("#17365D")
LIGHT = colors.HexColor("#F2F5F9")
GREY = colors.HexColor("#58595B")


def build_audit_comparison_pdf(comparison: dict) -> bytes:
    """Generate a PDF report comparing two HOS audits."""

    buffer = io.BytesIO()
    generated_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=23 * mm,
        bottomMargin=20 * mm,
        title=(
            f"HOS Audit Comparison - "
            f"{comparison['audit_1_id']} vs "
            f"{comparison['audit_2_id']}"
        ),
        author="Driver HOS Compliance & Violation Auditor",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ComparisonTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=BLUE,
        fontSize=18,
        leading=23,
        spaceAfter=8,
    )

    section_style = ParagraphStyle(
        "ComparisonSection",
        parent=styles["Heading2"],
        textColor=BLUE,
        fontSize=11,
        leading=14,
        spaceBefore=12,
        spaceAfter=7,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "ComparisonBody",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
    )

    small_style = ParagraphStyle(
        "ComparisonSmall",
        parent=body_style,
        fontSize=7,
        leading=9,
    )

    def safe(value):
        return escape(
            str(value if value is not None else "N/A")
        )

    def make_table(rows, widths):
        table = Table(
            rows,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT",
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D0D9")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                LIGHT,
            ]),
        ]))

        return table

    def add_warning_section(story, heading, warnings):
        story.append(Paragraph(heading, section_style))

        if warnings:
            for warning in warnings:
                story.append(
                    Paragraph(f"- {safe(warning)}", body_style)
                )
                story.append(Spacer(1, 3))
        else:
            story.append(
                Paragraph("No warnings recorded.", body_style)
            )

    def add_violation_section(story, heading, violations):
        story.append(Paragraph(heading, section_style))

        rows = [[
            "Rule Code",
            "Title",
            "Occurred At",
            "Observed / Limit",
            "Description",
        ]]

        for violation in violations:
            rows.append([
                Paragraph(safe(violation["rule_code"]), small_style),
                Paragraph(safe(violation["title"]), small_style),
                Paragraph(safe(violation["occurred_at"]), small_style),
                Paragraph(
                    f"{violation['observed_seconds']} / "
                    f"{violation['limit_seconds']}",
                    small_style,
                ),
                Paragraph(safe(violation["description"]), small_style),
            ])

        if len(rows) == 1:
            rows.append(["No records", "", "", "", ""])

        story.append(make_table(
            rows,
            [28 * mm, 31 * mm, 33 * mm, 31 * mm, 48 * mm],
        ))

    def add_page_header_footer(canvas, doc):
        canvas.saveState()
        page_width, page_height = A4

        canvas.setStrokeColor(BLUE)
        canvas.setLineWidth(0.6)
        canvas.line(
            15 * mm,
            page_height - 15 * mm,
            page_width - 15 * mm,
            page_height - 15 * mm,
        )

        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(BLUE)
        canvas.drawString(
            15 * mm,
            page_height - 12 * mm,
            "DRIVER HOS COMPLIANCE AUDITOR",
        )

        canvas.setStrokeColor(colors.HexColor("#B7C4D3"))
        canvas.line(
            15 * mm,
            14 * mm,
            page_width - 15 * mm,
            14 * mm,
        )

        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(GREY)
        canvas.drawString(
            15 * mm,
            9 * mm,
            f"Audits {comparison['audit_1_id']} vs "
            f"{comparison['audit_2_id']}",
        )

        canvas.drawRightString(
            page_width - 15 * mm,
            9 * mm,
            f"Page {doc.page}",
        )

        canvas.restoreState()

    story = [
        Spacer(1, 5 * mm),
        Paragraph("HOS AUDIT COMPARISON REPORT", title_style),
        Paragraph(
            "Baseline Audit vs. Comparison Audit",
            ParagraphStyle(
                "Subtitle",
                parent=body_style,
                alignment=TA_CENTER,
                textColor=GREY,
            ),
        ),
        Spacer(1, 10),
        Paragraph(
            f"<b>Driver:</b> {safe(comparison['driver_code'])}"
            f" &nbsp;&nbsp; <b>Driver ID:</b> "
            f"{comparison['driver_id']}",
            body_style,
        ),
        Paragraph(
            f"<b>Generated:</b> {generated_at}",
            body_style,
        ),
    ]

    story.append(Paragraph("1. Audit Overview", section_style))

    story.append(make_table([
        ["Field", "Baseline Audit", "Comparison Audit"],
        [
            "Audit ID",
            safe(comparison["audit_1_id"]),
            safe(comparison["audit_2_id"]),
        ],
        [
            "Audit Ended At",
            safe(comparison["audit_1_ended_at"]),
            safe(comparison["audit_2_ended_at"]),
        ],
        [
            "Overall Status",
            safe(comparison["audit_1_status"]),
            safe(comparison["audit_2_status"]),
        ],
        [
            "Total Violations",
            safe(comparison["audit_1_total_violations"]),
            safe(comparison["audit_2_total_violations"]),
        ],
        [
            "Coverage Status",
            safe(comparison["audit_1_coverage_status"]),
            safe(comparison["audit_2_coverage_status"]),
        ],
        [
            "Coverage Verified",
            safe(comparison["audit_1_coverage_verified"]),
            safe(comparison["audit_2_coverage_verified"]),
        ],
        [
            "History Complete",
            safe(comparison["audit_1_history_complete"]),
            safe(comparison["audit_2_history_complete"]),
        ],
    ], [56 * mm, 56 * mm, 59 * mm]))

    story.append(Paragraph("2. Change Summary", section_style))

    story.append(make_table([
        ["Metric", "Result"],
        [
            "Overall Status Changed",
            safe(comparison["overall_status_changed"]),
        ],
        [
            "Violation Count Change",
            safe(comparison["violation_count_change"]),
        ],
        [
            "New Violations",
            str(len(comparison["new_violations"])),
        ],
        [
            "Resolved Violations",
            str(len(comparison["resolved_violations"])),
        ],
    ], [75 * mm, 96 * mm]))

    story.append(Paragraph("3. Rule Evaluation Comparison", section_style))

    rule_rows = [[
        "Rule Code",
        "Baseline Status",
        "Comparison Status",
        "Status Changed",
    ]]

    for rule in comparison["rule_comparisons"]:
        rule_rows.append([
            Paragraph(safe(rule["rule_code"]), small_style),
            safe(rule["audit_1_status"]),
            safe(rule["audit_2_status"]),
            safe(rule["status_changed"]),
        ])

    if len(rule_rows) == 1:
        rule_rows.append(["No rule comparisons", "", "", ""])

    story.append(make_table(
        rule_rows,
        [48 * mm, 40 * mm, 42 * mm, 39 * mm],
    ))

    add_violation_section(
        story,
        "4. Newly Detected Violations",
        comparison["new_violations"],
    )

    add_violation_section(
        story,
        "5. Resolved Violations",
        comparison["resolved_violations"],
    )

    add_warning_section(
        story,
        "6. Baseline Audit Warnings",
        comparison["audit_1_warnings"],
    )

    add_warning_section(
        story,
        "7. Comparison Audit Warnings",
        comparison["audit_2_warnings"],
    )

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "<b>Important Notice:</b> This report is a decision-support "
        "document. It does not constitute a certified ELD determination "
        "or guarantee of regulatory compliance. A change in recorded "
        "violations does not independently establish compliance; "
        "evidence completeness and verification must also be considered.",
        small_style,
    ))

    document.build(
        story,
        onFirstPage=add_page_header_footer,
        onLaterPages=add_page_header_footer,
    )

    return buffer.getvalue()

def build_audit_comparison_csv(comparison: dict) -> bytes:
    """Generate a CSV report comparing two HOS audits."""

    buffer = io.StringIO(newline="")

    writer = csv.writer(buffer, lineterminator="\n")

    writer.writerow([
        "Section",
        "Field",
        "Audit 1",
        "Audit 2",
        "Rule Code",
        "Title",
        "Occurred At",
        "Limit Seconds",
        "Observed Seconds",
        "Description",
    ])

    def write_summary(field, audit_1, audit_2):
        writer.writerow([
            "AUDIT_SUMMARY",
            field,
            audit_1,
            audit_2,
            "",
            "",
            "",
            "",
            "",
            "",
        ])

    # Audit identification
    writer.writerow([
        "REPORT_INFO",
        "Generated At",
        datetime.now(timezone.utc).isoformat(),
        "",
        "",
        "",
        "",
        "",
        "",
        "",
    ])

    write_summary(
        "Driver Code",
        comparison["driver_code"],
        comparison["driver_code"],
    )

    write_summary(
        "Driver ID",
        comparison["driver_id"],
        comparison["driver_id"],
    )

    write_summary(
        "Audit ID",
        comparison["audit_1_id"],
        comparison["audit_2_id"],
    )

    write_summary(
        "Audit Ended At",
        comparison["audit_1_ended_at"],
        comparison["audit_2_ended_at"],
    )

    write_summary(
        "Overall Status",
        comparison["audit_1_status"],
        comparison["audit_2_status"],
    )

    write_summary(
        "Total Violations",
        comparison["audit_1_total_violations"],
        comparison["audit_2_total_violations"],
    )

    write_summary(
        "Coverage Status",
        comparison["audit_1_coverage_status"],
        comparison["audit_2_coverage_status"],
    )

    write_summary(
        "Coverage Verified",
        comparison["audit_1_coverage_verified"],
        comparison["audit_2_coverage_verified"],
    )

    write_summary(
        "History Complete",
        comparison["audit_1_history_complete"],
        comparison["audit_2_history_complete"],
    )

    write_summary(
        "Overall Status Changed",
        comparison["overall_status_changed"],
        "",
    )

    write_summary(
        "Violation Count Change",
        comparison["violation_count_change"],
        "",
    )

    # Rule evaluation comparison
    for rule in comparison["rule_comparisons"]:
        writer.writerow([
            "RULE_COMPARISON",
            "Status Comparison",
            rule["audit_1_status"],
            rule["audit_2_status"],
            rule["rule_code"],
            "",
            "",
            "",
            "",
            f"Status changed: {rule['status_changed']}",
        ])

    # New and resolved violations
    for section, violations in [
        ("NEW_VIOLATION", comparison["new_violations"]),
        ("RESOLVED_VIOLATION", comparison["resolved_violations"]),
    ]:
        for violation in violations:
            writer.writerow([
                section,
                "",
                "",
                "",
                violation["rule_code"],
                violation["title"],
                violation["occurred_at"],
                violation["limit_seconds"],
                violation["observed_seconds"],
                violation["description"],
            ])

    # Audit warnings
    for warning in comparison["audit_1_warnings"]:
        writer.writerow([
            "AUDIT_1_WARNING",
            "Warning",
            warning,
            "",
            "",
            "",
            "",
            "",
            "",
            "",
        ])

    for warning in comparison["audit_2_warnings"]:
        writer.writerow([
            "AUDIT_2_WARNING",
            "Warning",
            "",
            warning,
            "",
            "",
            "",
            "",
            "",
            "",
        ])

    # Decision-support disclaimer
    writer.writerow([
        "DISCLAIMER",
        "Important Notice",
        (
            "Decision-support report only. "
            "Not a certified ELD determination "
            "or guarantee of regulatory compliance."
        ),
        "",
        "",
        "",
        "",
        "",
        "",
        "",
    ])

    return buffer.getvalue().encode("utf-8-sig")
