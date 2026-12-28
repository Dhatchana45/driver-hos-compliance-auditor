
import csv
import io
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

from app.services.audit_investigation_service import (
    build_audit_investigation,
)


def build_audit_investigation_csv(audit) -> bytes:
    """Export investigation findings, evidence limitations, rules and violations."""

    investigation = build_audit_investigation(audit)

    output = io.StringIO(newline="")
    writer = csv.writer(output)

    writer.writerow(["AUDIT INVESTIGATION REPORT"])
    writer.writerow(["Generated At", datetime.now(timezone.utc).isoformat()])
    writer.writerow([])

    writer.writerow(["INVESTIGATION SUMMARY"])
    writer.writerow(["Audit ID", audit.id])
    writer.writerow(["Driver Code", audit.driver.driver_code])
    writer.writerow(["Driver Name", audit.driver.full_name])
    writer.writerow(["Carrier", audit.driver.carrier_name])
    writer.writerow(["Overall Outcome", investigation.outcome])
    writer.writerow(["Evidence Reliability", investigation.evidence_reliability])
    writer.writerow(["Coverage Verified", investigation.coverage_verified])
    writer.writerow(["History Complete", investigation.history_complete])
    writer.writerow([
        "Verified Evidence Available",
        investigation.verified_evidence_available,
    ])
    writer.writerow([])

    writer.writerow(["INVESTIGATION LIMITATIONS"])
    writer.writerow(["Limitation"])

    for limitation in investigation.investigation_limitations:
        writer.writerow([limitation])

    if not investigation.investigation_limitations:
        writer.writerow(["No investigation limitations recorded."])

    writer.writerow([])
    writer.writerow(["RULE EVALUATIONS"])
    writer.writerow(["Rule Code", "Status", "Warnings"])

    for rule in audit.rule_evaluations:
        writer.writerow([
            rule.rule_code,
            rule.status,
            rule.warnings or "",
        ])

    if not audit.rule_evaluations:
        writer.writerow(["No rule evaluations recorded."])

    writer.writerow([])
    writer.writerow(["VIOLATIONS"])
    writer.writerow([
        "Rule Code",
        "Title",
        "Occurred At",
        "Observed Seconds",
        "Limit Seconds",
        "Description",
    ])

    for violation in audit.violations:
        writer.writerow([
            violation.rule_code,
            violation.title,
            violation.occurred_at,
            violation.observed_seconds,
            violation.limit_seconds,
            violation.description,
        ])

    if not audit.violations:
        writer.writerow(["No violations recorded."])

    writer.writerow([])
    writer.writerow(["IMPORTANT NOTICE"])
    writer.writerow([investigation.decision_support_notice])

    return output.getvalue().encode("utf-8-sig")


def build_audit_investigation_pdf(audit) -> bytes:
    """Generate a professional PDF investigation report."""

    investigation = build_audit_investigation(audit)

    generated_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=23 * mm,
        bottomMargin=20 * mm,
        title=f"Audit Investigation Report - {audit.id}",
        author="Driver HOS Compliance & Violation Auditor",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "InvestigationTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        fontSize=18,
        leading=23,
        spaceAfter=6,
    )

    subtitle_style = ParagraphStyle(
        "InvestigationSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#58595B"),
        fontSize=9,
        spaceAfter=12,
    )

    section_style = ParagraphStyle(
        "InvestigationSection",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        fontSize=12,
        leading=15,
        spaceBefore=12,
        spaceAfter=7,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "InvestigationBody",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=12,
    )

    small_style = ParagraphStyle(
        "InvestigationSmall",
        parent=body_style,
        fontSize=7.5,
        leading=10,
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
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#17365D"),
            ),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#C8D0D9"),
            ),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F2F5F9"),
                ],
            ),
        ]))

        return table

    def add_header_footer(canvas, doc):
        canvas.saveState()

        page_width, page_height = A4

        canvas.setStrokeColor(colors.HexColor("#17365D"))
        canvas.setLineWidth(0.6)
        canvas.line(
            16 * mm,
            page_height - 15 * mm,
            page_width - 16 * mm,
            page_height - 15 * mm,
        )

        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(colors.HexColor("#17365D"))
        canvas.drawString(
            16 * mm,
            page_height - 12 * mm,
            "DRIVER HOS COMPLIANCE AUDITOR",
        )

        canvas.setStrokeColor(colors.HexColor("#B7C4D3"))
        canvas.line(
            16 * mm,
            14 * mm,
            page_width - 16 * mm,
            14 * mm,
        )

        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#58595B"))
        canvas.drawString(
            16 * mm,
            9 * mm,
            f"Investigation #{audit.id} | {generated_at}",
        )

        canvas.drawRightString(
            page_width - 16 * mm,
            9 * mm,
            f"Page {doc.page}",
        )

        canvas.restoreState()

    story = [
        Spacer(1, 5 * mm),
        Paragraph(
            "AUDIT INVESTIGATION REPORT",
            title_style,
        ),
        Paragraph(
            "Evidence Review | Investigation Findings | Decision Support",
            subtitle_style,
        ),
        Paragraph(
            f"<b>Audit ID:</b> {safe(audit.id)} &nbsp;&nbsp;"
            f"<b>Driver:</b> {safe(audit.driver.driver_code)}",
            body_style,
        ),
        Spacer(1, 8),
    ]

    # 1. Driver Information
    story.append(
        Paragraph("1. Driver Information", section_style)
    )

    story.append(make_table([
        ["Field", "Value"],
        ["Driver Code", safe(audit.driver.driver_code)],
        ["Driver Name", safe(audit.driver.full_name)],
        ["Carrier", safe(audit.driver.carrier_name)],
        ["Cycle Type", safe(audit.driver.cycle_type)],
    ], [48 * mm, 130 * mm]))

    # 2. Investigation Summary
    story.append(
        Paragraph("2. Investigation Summary", section_style)
    )

    story.append(make_table([
        ["Field", "Value"],
        ["Audit ID", safe(audit.id)],
        ["Audit Started At", safe(audit.audit_started_at)],
        ["Audit Ended At", safe(audit.audit_ended_at)],
        ["Investigation Outcome", safe(investigation.outcome)],
        [
            "Evidence Reliability",
            safe(investigation.evidence_reliability),
        ],
        [
            "Coverage Verified",
            safe(investigation.coverage_verified),
        ],
        [
            "History Complete",
            safe(investigation.history_complete),
        ],
        [
            "Verified Evidence Available",
            safe(investigation.verified_evidence_available),
        ],
    ], [65 * mm, 113 * mm]))

    # 3. Investigation Limitations
    story.append(
        Paragraph("3. Investigation Limitations", section_style)
    )

    if investigation.investigation_limitations:
        for limitation in investigation.investigation_limitations:
            story.append(
                Paragraph(
                    f"- {safe(limitation)}",
                    body_style,
                )
            )
            story.append(Spacer(1, 3))
    else:
        story.append(
            Paragraph(
                "No investigation limitations recorded.",
                body_style,
            )
        )

    # 4. Rule Evaluations
    story.append(
        Paragraph("4. Rule Evaluations", section_style)
    )

    rule_rows = [[
        "Rule Code",
        "Status",
        "Warnings",
    ]]

    for rule in audit.rule_evaluations:
        rule_rows.append([
            Paragraph(safe(rule.rule_code), small_style),
            Paragraph(safe(rule.status), small_style),
            Paragraph(safe(rule.warnings), small_style),
        ])

    if len(rule_rows) == 1:
        rule_rows.append([
            "No rule evaluations recorded.",
            "",
            "",
        ])

    story.append(
        make_table(
            rule_rows,
            [43 * mm, 32 * mm, 103 * mm],
        )
    )

    # 5. Violation Details
    story.append(
        Paragraph("5. Violation Details", section_style)
    )

    violation_rows = [[
        "Rule Code",
        "Title",
        "Occurred At",
        "Observed / Limit",
        "Description",
    ]]

    for violation in audit.violations:
        violation_rows.append([
            Paragraph(safe(violation.rule_code), small_style),
            Paragraph(safe(violation.title), small_style),
            Paragraph(safe(violation.occurred_at), small_style),
            Paragraph(
                f"{safe(violation.observed_seconds)} / "
                f"{safe(violation.limit_seconds)}",
                small_style,
            ),
            Paragraph(safe(violation.description), small_style),
        ])

    if len(violation_rows) == 1:
        violation_rows.append([
            "No violations recorded.",
            "",
            "",
            "",
            "",
        ])

    story.append(
        make_table(
            violation_rows,
            [28 * mm, 32 * mm, 34 * mm, 34 * mm, 50 * mm],
        )
    )

    # 6. Important Notice
    story.append(
        Paragraph("6. Important Notice", section_style)
    )

    story.append(
        Paragraph(
            safe(investigation.decision_support_notice),
            body_style,
        )
    )

    document.build(
        story,
        onFirstPage=add_header_footer,
        onLaterPages=add_header_footer,
    )

    return buffer.getvalue()
