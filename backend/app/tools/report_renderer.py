"""Professional PDF report renderer using ReportLab.

Renders StructuredReport to a visually polished PDF.
Supports charts, images, configurable accent color, and page size.
"""

import io
import logging
import re
import unicodedata

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.schemas import StructuredReport

logger = logging.getLogger(__name__)

PAGE_SIZES = {"A4": A4, "letter": letter, "a4": A4}


def _sanitize_filename(title: str) -> str:
    normalized = unicodedata.normalize("NFKD", title)
    safe = re.sub(r"[^\w\s\-]", "", normalized)
    safe = re.sub(r"\s+", "-", safe.strip())
    safe = re.sub(r"-{2,}", "-", safe)
    return safe[:80] or "AI-Research-Report"


def _hex(color_str: str) -> colors.Color:
    c = color_str.strip().lstrip("#")
    if len(c) == 3:
        c = c[0]*2 + c[1]*2 + c[2]*2
    try:
        return colors.HexColor(f"#{c}")
    except Exception:
        return colors.HexColor("#2563EB")


def _escape_xml(text: str) -> str:
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    return text


def _split_paragraphs(text: str) -> list[str]:
    parts = re.split(r"\n\s*\n", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _build_styles(accent_color: str = "#2563EB", font_family: str = "Helvetica"):
    styles = getSampleStyleSheet()
    accent = _hex(accent_color)
    dark = colors.HexColor("#1e293b")
    muted = colors.HexColor("#64748b")
    light_muted = colors.HexColor("#94a3af")
    body_color = colors.HexColor("#334155")

    font_bold = f"{font_family}-Bold" if font_family == "Helvetica" else font_family
    font_italic = f"{font_family}-Oblique" if font_family == "Helvetica" else font_family

    styles.add(ParagraphStyle(
        "ReportTitle", parent=styles["Title"],
        fontSize=28, leading=34, alignment=TA_CENTER,
        spaceAfter=8, textColor=dark, fontName=font_bold,
    ))
    styles.add(ParagraphStyle(
        "ReportSubtitle", parent=styles["Normal"],
        fontSize=14, leading=18, alignment=TA_CENTER,
        spaceAfter=6, textColor=muted, fontName=font_family,
    ))
    styles.add(ParagraphStyle(
        "ReportTopic", parent=styles["Normal"],
        fontSize=11, leading=14, alignment=TA_CENTER,
        spaceAfter=4, textColor=light_muted, fontName=font_italic,
    ))
    styles.add(ParagraphStyle(
        "ReportDate", parent=styles["Normal"],
        fontSize=9, leading=12, alignment=TA_CENTER,
        spaceAfter=20, textColor=light_muted, fontName=font_family,
    ))
    styles.add(ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"],
        fontSize=18, leading=24, spaceBefore=28, spaceAfter=12,
        textColor=dark, fontName=font_bold,
    ))
    styles.add(ParagraphStyle(
        "SubHeading", parent=styles["Heading3"],
        fontSize=13, leading=17, spaceBefore=16, spaceAfter=8,
        textColor=colors.HexColor("#475569"), fontName=font_bold,
    ))
    styles.add(ParagraphStyle(
        "BodyText2", parent=styles["Normal"],
        fontSize=10.5, leading=16, alignment=TA_JUSTIFY,
        spaceAfter=8, textColor=body_color, fontName=font_family,
    ))
    styles.add(ParagraphStyle(
        "BulletItem", parent=styles["Normal"],
        fontSize=10.5, leading=16, leftIndent=24,
        spaceAfter=5, textColor=body_color, fontName=font_family,
    ))
    styles.add(ParagraphStyle(
        "FindingNumber", parent=styles["Normal"],
        fontSize=22, leading=26, alignment=TA_CENTER,
        textColor=accent, fontName=font_bold,
    ))
    styles.add(ParagraphStyle(
        "ReferenceItem", parent=styles["Normal"],
        fontSize=9, leading=13, spaceAfter=4, leftIndent=24,
        textColor=colors.HexColor("#475569"), fontName=font_family,
    ))
    styles.add(ParagraphStyle(
        "Caption", parent=styles["Normal"],
        fontSize=8.5, leading=11, alignment=TA_CENTER,
        spaceAfter=12, textColor=light_muted, fontName=font_italic,
    ))
    styles.add(ParagraphStyle(
        "FooterStyle", parent=styles["Normal"],
        fontSize=8, leading=10, alignment=TA_CENTER,
        textColor=light_muted, fontName=font_family,
    ))
    return styles


def _make_header_footer(canvas, doc, title: str, accent_hex: str, font_family: str = "Helvetica"):
    canvas.saveState()
    w, h = doc.pagesize

    canvas.setStrokeColor(_hex(accent_hex))
    canvas.setLineWidth(2)
    canvas.line(0.75 * inch, h - 0.65 * inch, w - 0.75 * inch, h - 0.65 * inch)

    canvas.setFont(font_family, 7)
    canvas.setFillColor(colors.HexColor("#94a3af"))
    canvas.drawString(0.75 * inch, h - 0.55 * inch, title[:80])

    canvas.setFont(font_family, 8)
    canvas.setFillColor(colors.HexColor("#94a3af"))
    page_num = canvas.getPageNumber()
    canvas.drawCentredString(w / 2, 0.5 * inch, f"Page {page_num}")
    canvas.setStrokeColor(colors.HexColor("#E5E7EB"))
    canvas.setLineWidth(0.5)
    canvas.line(0.75 * inch, 0.7 * inch, w - 0.75 * inch, 0.7 * inch)
    canvas.restoreState()


def _make_cover_page(canvas, doc, report: StructuredReport, accent_hex: str, font_family: str = "Helvetica"):
    canvas.saveState()
    w, h = doc.pagesize
    accent = _hex(accent_hex)

    canvas.setFillColor(accent)
    canvas.rect(0, h - 0.35 * inch, w, 0.35 * inch, fill=1, stroke=0)

    canvas.setStrokeColor(accent)
    canvas.setLineWidth(3)
    canvas.line(w * 0.3, h * 0.35, w * 0.7, h * 0.35)

    canvas.setFont(font_family, 8)
    canvas.setFillColor(colors.HexColor("#94a3af"))
    canvas.drawCentredString(w / 2, 0.6 * inch, "AI Research Agent \u2014 Automated Report")
    canvas.restoreState()


def _add_page_number(canvas, doc):
    canvas.saveState()
    w = doc.pagesize[0]
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#94a3af"))
    page_num = canvas.getPageNumber()
    canvas.drawCentredString(w / 2, 0.5 * inch, f"Page {page_num}")
    canvas.restoreState()


def _build_findings_table(findings: list[str], styles, accent_hex: str) -> list:
    elements = []
    accent = _hex(accent_hex)
    for i, finding in enumerate(findings, 1):
        num_text = f'<font color="{accent_hex}" size="18"><b>{i:02d}</b></font>'
        body_text = f"<b>{_escape_xml(finding[:120])}</b>"
        if len(finding) > 120:
            body_text += f"<br/>{_escape_xml(finding[120:])}"

        row_data = [[
            Paragraph(num_text, styles["FindingNumber"]),
            Paragraph(body_text, styles["BulletItem"]),
        ]]
        tbl = Table(row_data, colWidths=[0.6 * inch, 5.5 * inch])
        tbl.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (0, 0), 0),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
        ]))
        elements.append(tbl)
    return elements


def _build_reference_list(references: list, styles) -> list:
    story = []
    for i, ref in enumerate(references, 1):
        title = getattr(ref, "title", None) or "Untitled"
        url = getattr(ref, "url", None) or ""
        ref_text = f"[{i}] {_escape_xml(title)}"
        if url:
            safe_url = _escape_xml(url)
            ref_text += f'<br/><font color="#2563EB" size="8"><a href="{safe_url}">{safe_url[:80]}</a></font>'
        story.append(Paragraph(ref_text, styles["ReferenceItem"]))
    return story


def _build_evidence_table(references: list, styles) -> list:
    if not references:
        return []
    elements = []
    header = ["#", "Source", "URL"]
    data = [header]
    for i, ref in enumerate(references, 1):
        title = getattr(ref, "title", None) or "Untitled"
        url = getattr(ref, "url", None) or ""
        data.append([str(i), _escape_xml(title[:50]), _escape_xml(url[:50])])

    col_widths = [0.4 * inch, 2.8 * inch, 3.2 * inch]
    tbl = Table(data, colWidths=col_widths)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(tbl)
    return elements


def render_report_to_pdf(
    report: StructuredReport,
    chart_images: dict[int, bytes] | None = None,
    image_assets: dict[int, bytes] | None = None,
    accent_color: str = "#2563EB",
    font_family: str = "Helvetica",
    page_size: str = "A4",
) -> bytes:
    """Render a StructuredReport to professional PDF bytes."""
    buffer = io.BytesIO()
    styles = _build_styles(accent_color, font_family)
    ps = PAGE_SIZES.get(page_size, A4)

    doc = SimpleDocTemplate(
        buffer, pagesize=ps,
        leftMargin=1 * inch, rightMargin=1 * inch,
        topMargin=1 * inch, bottomMargin=1 * inch,
        title=report.title, author="AI Research Agent",
    )

    story = []

    story.append(Spacer(1, 2.2 * inch))
    story.append(Paragraph(_escape_xml(report.title), styles["ReportTitle"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(_escape_xml(report.subtitle), styles["ReportSubtitle"]))
    if report.topic:
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"Topic: {_escape_xml(report.topic)}", styles["ReportTopic"]))
    if report.generated_at:
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"Generated: {report.generated_at}", styles["ReportDate"]))
    story.append(PageBreak())

    if report.executive_summary:
        story.append(Paragraph("Executive Summary", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        for para in _split_paragraphs(report.executive_summary):
            story.append(Paragraph(_escape_xml(para), styles["BodyText2"]))
        story.append(Spacer(1, 14))

    if report.key_findings:
        story.append(Paragraph("Key Findings", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        story.extend(_build_findings_table(report.key_findings, styles, accent_color))
        story.append(Spacer(1, 14))

    if report.introduction:
        story.append(Paragraph("Introduction", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        for para in _split_paragraphs(report.introduction):
            story.append(Paragraph(_escape_xml(para), styles["BodyText2"]))
        story.append(Spacer(1, 14))

    if report.detailed_analysis:
        story.append(Paragraph("Detailed Analysis", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        for para in _split_paragraphs(report.detailed_analysis):
            story.append(Paragraph(_escape_xml(para), styles["BodyText2"]))
        story.append(Spacer(1, 14))

    if chart_images:
        from app.tools.auto_chart_generator import generate_kpi_summary, generate_text_insights
        chart_specs = report.chart_plan or []
        kpis = generate_kpi_summary(chart_specs)
        insights = generate_text_insights(chart_specs, report.topic)

        story.append(Paragraph("Insights &amp; Analytics", styles["SectionHeading"]))
        story.append(Spacer(1, 8))

        if kpis:
            kpi_data = [
                ["Metric", "Value"],
                ["Highest", f'{kpis.get("highest", 0):,.2f}'],
                ["Lowest", f'{kpis.get("lowest", 0):,.2f}'],
                ["Average", f'{kpis.get("average", 0):,.2f}'],
                ["Data Points", str(kpis.get("count", 0))],
            ]
            kpi_tbl = Table(kpi_data, colWidths=[2.5 * inch, 2.5 * inch])
            kpi_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), _hex(accent_color)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(kpi_tbl)
            story.append(Spacer(1, 14))

        for idx, png_bytes in sorted(chart_images.items()):
            spec = chart_specs[idx] if idx < len(chart_specs) else None
            title = spec.title if spec else f"Chart {idx + 1}"
            story.append(Paragraph(f"Figure {idx + 1}: {_escape_xml(title)}", styles["SubHeading"]))
            story.append(Spacer(1, 4))
            try:
                img = Image(io.BytesIO(png_bytes), width=5.5 * inch, height=3.4 * inch)
                story.append(img)
                story.append(Spacer(1, 4))
                if spec and spec.explanation:
                    story.append(Paragraph(_escape_xml(spec.explanation), styles["Caption"]))
                story.append(Spacer(1, 10))
            except Exception as e:
                logger.warning("Failed to embed chart %d: %s", idx, e)

        if insights:
            story.append(Paragraph("Key Findings", styles["SubHeading"]))
            story.append(Spacer(1, 4))
            for insight in insights:
                story.append(Paragraph(f"\u2022  {_escape_xml(insight)}", styles["BulletItem"]))
            story.append(Spacer(1, 14))

    if image_assets:
        story.append(Paragraph("Visual Assets", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        for idx, png_bytes in sorted(image_assets.items()):
            try:
                img = Image(io.BytesIO(png_bytes), width=5.5 * inch, height=3.4 * inch)
                story.append(img)
                story.append(Spacer(1, 8))
            except Exception as e:
                logger.warning("Failed to embed image %d: %s", idx, e)
        story.append(Spacer(1, 10))

    if report.evidence_summary:
        story.append(Paragraph("Evidence &amp; Sources", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        for para in _split_paragraphs(report.evidence_summary):
            story.append(Paragraph(_escape_xml(para), styles["BodyText2"]))
        if report.references:
            story.append(Spacer(1, 8))
            story.extend(_build_evidence_table(report.references, styles))
        story.append(Spacer(1, 14))

    if report.conclusion:
        story.append(Paragraph("Conclusion", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        for para in _split_paragraphs(report.conclusion):
            story.append(Paragraph(_escape_xml(para), styles["BodyText2"]))
        story.append(Spacer(1, 14))

    if report.references:
        story.append(Paragraph("References", styles["SectionHeading"]))
        story.append(Spacer(1, 4))
        story.extend(_build_reference_list(report.references, styles))

    def on_first_page(canvas, doc):
        _make_cover_page(canvas, doc, report, accent_color, font_family)

    def on_later_pages(canvas, doc):
        _make_header_footer(canvas, doc, report.title, accent_color, font_family)

    doc.build(story, onFirstPage=on_first_page, onLaterPages=on_later_pages)

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
