"""Quality gate checks for reports and presentations.

Runs deterministic validation before export.
Logs warnings but never crashes the pipeline.
"""

import logging

logger = logging.getLogger(__name__)

SUPPORTED_LAYOUTS = {"cover", "title_content", "two_column", "numbered_cards", "chart", "quote", "comparison", "image_text", "timeline", "conclusion"}

PLACEHOLDER_PATTERNS = [
    "[Visual Summary]", "[Image]", "[Chart]", "[Insert Image]",
    "[Insert Chart]", "TODO", "PLACEHOLDER", "[Diagram]",
]


def _check_for_placeholders(text: str, context: str = "") -> list:
    from app.models.schemas import QualityIssue
    issues = []
    if not text:
        return issues
    for pattern in PLACEHOLDER_PATTERNS:
        if pattern.lower() in text.lower():
            issues.append(QualityIssue(
                severity="error", category="placeholder_detected",
                message=f"Placeholder '{pattern}' found{f' in {context}' if context else ''}",
            ))
    return issues


def check_report_quality(report, chart_images=None):
    from app.models.schemas import ReportQualityGate, QualityIssue

    issues = []

    if not report.title or not report.title.strip():
        issues.append(QualityIssue(severity="error", category="missing_title", message="Report has no title"))

    if not report.executive_summary and not report.key_findings and not report.detailed_analysis:
        issues.append(QualityIssue(severity="warning", category="empty_sections", message="Report has no substantive content"))

    if not report.references:
        issues.append(QualityIssue(severity="warning", category="missing_references", message="No references provided"))

    if report.key_findings:
        for i, finding in enumerate(report.key_findings):
            if not finding or not finding.strip():
                issues.append(QualityIssue(severity="warning", category="empty_finding", message=f"Finding {i+1} is empty", section="key_findings"))

    if report.executive_summary and len(report.executive_summary) < 50:
        issues.append(QualityIssue(severity="warning", category="short_summary", message="Executive summary is very short"))

    if chart_images:
        for idx, png in chart_images.items():
            if not png or len(png) < 100:
                issues.append(QualityIssue(severity="warning", category="invalid_chart", message=f"Chart {idx} appears invalid", section="data_visual_insights"))

    chart_plan = getattr(report, "chart_plan", None)
    if chart_plan:
        for i, spec in enumerate(chart_plan):
            if spec.values:
                if any(v < 0 for v in spec.values) and spec.chart_type == "pie":
                    issues.append(QualityIssue(severity="warning", category="negative_pie", message=f"Chart {i} has negative values in pie chart", section="data_visual_insights"))
                labels = spec.x_labels or []
                if len(set(labels)) < len(labels):
                    issues.append(QualityIssue(severity="warning", category="duplicate_labels", message=f"Chart {i} has duplicate labels", section="data_visual_insights"))

    for field_name in ["executive_summary", "detailed_analysis", "evidence_summary", "conclusion"]:
        text = getattr(report, field_name, "") or ""
        issues.extend(_check_for_placeholders(text, field_name))

    for i, finding in enumerate(report.key_findings or []):
        issues.extend(_check_for_placeholders(finding, f"key_findings[{i}]"))

    has_error = any(i.severity == "error" for i in issues)
    return ReportQualityGate(passed=not has_error, issues=issues)


def check_presentation_quality(plan, pptx_bytes=None):
    from app.models.schemas import PresentationQualityGate, QualityIssue

    issues = []

    if not plan.title or not plan.title.strip():
        issues.append(QualityIssue(severity="error", category="missing_title", message="Presentation has no title"))

    if not plan.slides:
        issues.append(QualityIssue(severity="error", category="empty_slides", message="No slides in plan"))
    else:
        for slide in plan.slides:
            if not slide.title or not slide.title.strip():
                issues.append(QualityIssue(severity="warning", category="untitled_slide", message=f"Slide {slide.slide_number} has no title"))
            if slide.layout == "chart" and slide.chart_reference <= 0:
                issues.append(QualityIssue(severity="warning", category="missing_chart_ref", message=f"Slide {slide.slide_number} references chart but has no chart_reference"))
            if slide.layout == "image_text" and slide.image_reference <= 0:
                issues.append(QualityIssue(severity="info", category="missing_image_ref", message=f"Slide {slide.slide_number} is image_text layout but has no image_reference"))
            if len(slide.content or []) > 8:
                issues.append(QualityIssue(severity="warning", category="excessive_text", message=f"Slide {slide.slide_number} has {len(slide.content)} content items (may overflow)"))
            if slide.layout and slide.layout not in SUPPORTED_LAYOUTS:
                issues.append(QualityIssue(severity="warning", category="unsupported_layout", message=f"Slide {slide.slide_number} uses unsupported layout '{slide.layout}'"))
            if slide.speaker_notes and len(slide.speaker_notes) < 20:
                issues.append(QualityIssue(severity="info", category="short_notes", message=f"Slide {slide.slide_number} speaker notes are very short"))

        slide_numbers = [s.slide_number for s in plan.slides]
        if len(slide_numbers) != len(set(slide_numbers)):
            issues.append(QualityIssue(severity="warning", category="duplicate_slides", message="Duplicate slide numbers detected"))

        for slide in plan.slides:
            issues.extend(_check_for_placeholders(slide.title, f"slide {slide.slide_number} title"))
            issues.extend(_check_for_placeholders(slide.purpose, f"slide {slide.slide_number} purpose"))
            for ci, content in enumerate(slide.content or []):
                issues.extend(_check_for_placeholders(content, f"slide {slide.slide_number} content[{ci}]"))

    if pptx_bytes and len(pptx_bytes) < 500:
        issues.append(QualityIssue(severity="warning", category="small_output", message="PPTX file is suspiciously small"))
    if pptx_bytes and len(pptx_bytes) > 50 * 1024 * 1024:
        issues.append(QualityIssue(severity="warning", category="large_output", message="PPTX file is unusually large"))

    has_error = any(i.severity == "error" for i in issues)
    return PresentationQualityGate(passed=not has_error, issues=issues)
