
from datetime import datetime, timezone
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


def build_driver_analytics_pdf(analytics: dict) -> bytes:
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        fontSize=19,
        spaceAfter=8,
    )

    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        fontSize=12,
        spaceBefore=12,
        spaceAfter=6,
    )

    normal_style = styles["BodyText"]

    story = []

    def add_section(title):
        story.append(Paragraph(title, section_style))
        story.append(Spacer(1, 3))

    def add_table(rows, widths=None):
        table = Table(
            rows,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT",
        )

        table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#17365D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2F3")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#F2F5F9")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ])
        )

        story.append(table)
        story.append(Spacer(1, 8))

    generated_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )

    story.append(
        Paragraph("DRIVER HOS AUDIT ANALYTICS REPORT", title_style)
    )
    story.append(
        Paragraph(
            f"Generated: {generated_at}",
            ParagraphStyle(
                "GeneratedAt",
                parent=normal_style,
                alignment=TA_CENTER,
                fontSize=8,
                textColor=colors.grey,
            ),
        )
    )
    story.append(Spacer(1, 12))

    add_section("1. Driver Information")

    add_table([
        ["Field", "Value"],
        ["Driver ID", str(analytics["driver_id"])],
        ["Driver Code", str(analytics["driver_code"])],
        ["Driver Name", str(analytics["driver_name"])],
        ["Carrier", str(analytics["carrier_name"])],
        ["Cycle Type", str(analytics["cycle_type"])],
        ["First Audit", str(analytics.get("first_audit_at") or "N/A")],
        ["Latest Audit", str(analytics.get("latest_audit_at") or "N/A")],
    ], [55 * mm, 115 * mm])

    add_section("2. Audit Status Summary")

    add_table([
        ["Metric", "Count"],
        ["Total Audits", str(analytics["total_audits"])],
        ["Compliant Audits", str(analytics["compliant_audits"])],
        ["Violation Audits", str(analytics["violation_audits"])],
        ["Indeterminate Audits", str(analytics["indeterminate_audits"])],
        ["Total Violations", str(analytics["total_violations"])],
        [
            "Average Violations per Audit",
            str(analytics["average_violations_per_audit"]),
        ],
    ], [110 * mm, 60 * mm])

    add_section("3. Risk Classification")

    add_table([
        ["Risk Category", "Audit Count"],
        ["Low Risk", str(analytics["low_risk_audits"])],
        ["High Risk", str(analytics["high_risk_audits"])],
        [
            "Indeterminate Risk",
            str(analytics["indeterminate_risk_audits"]),
        ],
    ], [110 * mm, 60 * mm])

    add_section("4. Evidence Coverage")

    add_table([
        ["Coverage Metric", "Audit Count"],
        [
            "Verified Coverage",
            str(analytics["verified_coverage_audits"]),
        ],
        [
            "Unverified Coverage",
            str(analytics["unverified_coverage_audits"]),
        ],
    ], [110 * mm, 60 * mm])

    add_section("5. Monthly Audit Trend")

    trend_rows = [[
        "Month",
        "Total",
        "Compliant",
        "Violation",
        "Indeterminate",
    ]]

    for item in analytics.get("audit_trend", []):
        trend_rows.append([
            str(item["month"]),
            str(item["total_audits"]),
            str(item["compliant_audits"]),
            str(item["violation_audits"]),
            str(item["indeterminate_audits"]),
        ])

    if len(trend_rows) == 1:
        trend_rows.append(["No audit data", "-", "-", "-", "-"])

    add_table(
        trend_rows,
        [35 * mm, 27 * mm, 32 * mm, 32 * mm, 44 * mm],
    )

    add_section("Important Disclaimer")

    story.append(
        Paragraph(
            "This report is intended for operational decision support "
            "and audit analysis only. An INDETERMINATE result or "
            "unverified evidence coverage must not be interpreted as "
            "proof of compliance or violation. This report does not "
            "constitute legal certification or replace qualified "
            "compliance review.",
            normal_style,
        )
    )

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(
            16 * mm,
            10 * mm,
            "Driver HOS Compliance & Violation Auditor",
        )
        canvas.drawRightString(
            A4[0] - 16 * mm,
            10 * mm,
            f"Page {doc.page}",
        )
        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    return buffer.getvalue()
