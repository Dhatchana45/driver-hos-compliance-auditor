
import csv
import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
)

from app.services.audit_summary_service import build_audit_risk_summary


def build_audit_csv(audit) -> bytes:
    """Generate a CSV export containing audit, rule, and violation records."""
    summary = build_audit_risk_summary(audit)

    columns = [
        "record_type", "audit_id", "driver_id", "driver_code",
        "driver_name", "carrier_name", "audit_started_at",
        "audit_ended_at", "overall_status", "risk_classification",
        "risk_explanation", "coverage_status", "coverage_verified",
        "history_complete", "total_rules_evaluated", "total_violations",
        "rule_code", "rule_status", "rule_warnings", "violation_title",
        "occurred_at", "limit_seconds", "observed_seconds", "description",
        "evidence_gaps", "warnings",
    ]

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()

    common = {
        "audit_id": audit.id,
        "driver_id": audit.driver_id,
        "driver_code": audit.driver.driver_code,
        "driver_name": audit.driver.full_name,
        "carrier_name": audit.driver.carrier_name,
        "audit_started_at": audit.audit_started_at,
        "audit_ended_at": audit.audit_ended_at,
        "overall_status": audit.overall_status,
        "risk_classification": summary["risk_classification"],
        "risk_explanation": summary["risk_explanation"],
        "coverage_status": audit.coverage_status,
        "coverage_verified": audit.coverage_verified,
        "history_complete": audit.history_complete,
        "total_rules_evaluated": audit.total_rules_evaluated,
        "total_violations": len(audit.violations),
    }

    writer.writerow({
        **common,
        "record_type": "SUMMARY",
        "evidence_gaps": " | ".join(summary["evidence_gaps"]),
        "warnings": " | ".join(summary["warnings"]),
    })

    for rule in audit.rule_evaluations:
        writer.writerow({
            **common,
            "record_type": "RULE_EVALUATION",
            "rule_code": rule.rule_code,
            "rule_status": rule.status,
            "rule_warnings": rule.warnings or "",
        })

    for violation in audit.violations:
        writer.writerow({
            **common,
            "record_type": "VIOLATION",
            "rule_code": violation.rule_code,
            "violation_title": violation.title,
            "occurred_at": violation.occurred_at,
            "limit_seconds": violation.limit_seconds,
            "observed_seconds": violation.observed_seconds,
            "description": violation.description,
        })

    return output.getvalue().encode("utf-8-sig")


def build_audit_pdf(audit) -> bytes:
    """Generate a professionally formatted PDF audit report."""
    summary = build_audit_risk_summary(audit)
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
        title=f"HOS Audit Report - {audit.id}",
        author="Driver HOS Compliance & Violation Auditor",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        fontSize=19,
        leading=24,
        spaceAfter=6,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#58595B"),
        fontSize=9,
        spaceAfter=12,
    )

    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        fontSize=12,
        leading=15,
        spaceBefore=12,
        spaceAfter=7,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=12,
        alignment=TA_LEFT,
    )

    small_style = ParagraphStyle(
        "ReportSmall",
        parent=body_style,
        fontSize=7.5,
        leading=10,
    )

    def safe(value):
        return escape(str(value if value is not None else "N/A"))

    def add_page_header_footer(canvas, doc):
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
            f"Audit #{audit.id} | Generated: {generated_at}",
        )
        canvas.drawRightString(
            page_width - 16 * mm,
            9 * mm,
            f"Page {doc.page}",
        )

        canvas.restoreState()

    def make_table(rows, widths):
        table = Table(
            rows,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT",
        )
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D0D9")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#F2F5F9"),
            ]),
        ]))
        return table

    story = [
        Spacer(1, 5 * mm),
        Paragraph("DRIVER HOS AUDIT REPORT", title_style),
        Paragraph(
            "Compliance Review | Audit Evidence | Risk Assessment",
            subtitle_style,
        ),
        Paragraph(
            f"<b>Audit ID:</b> {audit.id} &nbsp;&nbsp; "
            f"<b>Driver:</b> {safe(audit.driver.driver_code)} "
            f"&nbsp;&nbsp; <b>Generated:</b> {generated_at}",
            body_style,
        ),
        Spacer(1, 8),
    ]

    story.append(Paragraph("1. Driver Information", section_style))
    story.append(make_table([
        ["Field", "Value"],
        ["Driver Code", safe(audit.driver.driver_code)],
        ["Driver Name", safe(audit.driver.full_name)],
        ["Carrier", safe(audit.driver.carrier_name)],
        ["Cycle Type", safe(audit.driver.cycle_type)],
    ], [48 * mm, 122 * mm]))
    story.append(Spacer(1, 6))

    story.append(Paragraph("2. Audit Summary", section_style))
    story.append(make_table([
        ["Field", "Value"],
        ["Audit ID", safe(audit.id)],
        ["Started At", safe(audit.audit_started_at)],
        ["Ended At", safe(audit.audit_ended_at)],
        ["Overall Status", safe(audit.overall_status)],
        ["Risk Classification", safe(summary["risk_classification"])],
        ["Risk Explanation", Paragraph(
            safe(summary["risk_explanation"]), body_style
        )],
        ["Total Rules Evaluated", safe(audit.total_rules_evaluated)],
        ["Total Violations", safe(len(audit.violations))],
        ["Coverage Status", safe(audit.coverage_status)],
        ["Coverage Verified", safe(audit.coverage_verified)],
        ["History Complete", safe(audit.history_complete)],
    ], [48 * mm, 122 * mm]))
    story.append(Spacer(1, 6))

    story.append(Paragraph("3. Rule Evaluations", section_style))

    rule_rows = [[
        "Rule Code", "Status", "Warnings"
    ]]

    for rule in audit.rule_evaluations:
        rule_rows.append([
            Paragraph(safe(rule.rule_code), small_style),
            safe(rule.status),
            Paragraph(safe(rule.warnings), small_style),
        ])

    if len(rule_rows) == 1:
        rule_rows.append(["No rule evaluations", "", ""])

    story.append(make_table(
        rule_rows,
        [43 * mm, 32 * mm, 95 * mm],
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("4. Violation Details", section_style))

    violation_rows = [[
        "Rule Code",
        "Title",
        "Occurred At",
        "Observed / Limit (sec)",
        "Description",
    ]]

    for violation in audit.violations:
        violation_rows.append([
            Paragraph(safe(violation.rule_code), small_style),
            Paragraph(safe(violation.title), small_style),
            Paragraph(safe(violation.occurred_at), small_style),
            Paragraph(
                f"{violation.observed_seconds} / "
                f"{violation.limit_seconds}",
                small_style,
            ),
            Paragraph(safe(violation.description), small_style),
        ])

    if len(violation_rows) == 1:
        violation_rows.append(["No violations recorded", "", "", "", ""])

    story.append(make_table(
        violation_rows,
        [29 * mm, 32 * mm, 34 * mm, 34 * mm, 41 * mm],
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("5. Evidence Gaps", section_style))

    if summary["evidence_gaps"]:
        for gap in summary["evidence_gaps"]:
            story.append(Paragraph(
                f"- {safe(gap)}", body_style
            ))
            story.append(Spacer(1, 3))
    else:
        story.append(Paragraph(
            "No evidence gaps recorded.", body_style
        ))

    story.append(Paragraph("6. Audit Warnings", section_style))

    if summary["warnings"]:
        for warning in summary["warnings"]:
            story.append(Paragraph(
                f"- {safe(warning)}", body_style
            ))
            story.append(Spacer(1, 3))
    else:
        story.append(Paragraph(
            "No warnings recorded.", body_style
        ))

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "<b>Important Notice:</b> This report is a decision-support "
        "document. It does not constitute a certified ELD determination "
        "or guarantee of regulatory compliance. Findings depend on the "
        "availability, completeness, and verification of source records.",
        small_style,
    ))

    document.build(
        story,
        onFirstPage=add_page_header_footer,
        onLaterPages=add_page_header_footer,
    )

    return buffer.getvalue()
