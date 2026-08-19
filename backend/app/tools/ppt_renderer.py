"""Deterministic PowerPoint renderer for StructuredReport.

Produces a professional .pptx binary from structured report data.
No LLM calls, no network calls, no API key access.
"""

import io
import logging
import re
import unicodedata

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

from app.models.schemas import StructuredReport, PresentationPlan, PresentationSlide

logger = logging.getLogger(__name__)

SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)

MARGIN_LEFT = Inches(0.8)
MARGIN_RIGHT = Inches(0.8)
MARGIN_TOP = Inches(0.6)
MARGIN_BOTTOM = Inches(0.6)

CONTENT_LEFT = Inches(0.8)
CONTENT_WIDTH = Inches(11.733)
CONTENT_TOP = Inches(1.4)
CONTENT_HEIGHT = Inches(5.2)

COLOR_BG = RGBColor(0x0F, 0x17, 0x2A)
COLOR_BG_CARD = RGBColor(0x16, 0x20, 0x3A)
COLOR_WHITE = RGBColor(0xF1, 0xF5, 0xF9)
COLOR_GRAY = RGBColor(0x94, 0xA3, 0xB8)
COLOR_ACCENT = RGBColor(0x63, 0x66, 0xF1)
COLOR_ACCENT_LIGHT = RGBColor(0x81, 0x8C, 0xF8)
COLOR_DIVIDER = RGBColor(0x33, 0x3F, 0x5B)
COLOR_FINDING_NUM = RGBColor(0x81, 0x8C, 0xF8)

FONT_NAME = "Calibri"
FONT_TITLE_SIZE = Pt(36)
FONT_SUBTITLE_SIZE = Pt(18)
FONT_HEADING_SIZE = Pt(24)
FONT_SUBHEADING_SIZE = Pt(16)
FONT_BODY_SIZE = Pt(14)
FONT_SMALL_SIZE = Pt(11)
FONT_TINY_SIZE = Pt(9)
FONT_FOOTER_SIZE = Pt(9)

MAX_BODY_LINES_PER_SLIDE = 14
MAX_BULLET_LINES_PER_SLIDE = 8
MAX_REFERENCES_PER_SLIDE = 6


def _sanitize_filename(title: str) -> str:
    normalized = unicodedata.normalize("NFKD", title)
    safe = re.sub(r"[^\w\s\-]", "", normalized)
    safe = re.sub(r"\s+", "-", safe.strip())
    safe = re.sub(r"-{2,}", "-", safe)
    return safe[:80] or "AI-Research-Report"


def _set_slide_bg(slide, color: RGBColor):
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_textbox(slide, left, top, width, height):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    return tf


def _set_paragraph(tf, text, font_size=FONT_BODY_SIZE, color=COLOR_WHITE,
                   bold=False, alignment=PP_ALIGN.LEFT, space_after=Pt(6),
                   font_name=FONT_NAME):
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = font_size
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    p.space_after = space_after
    return p


def _add_paragraph(tf, text, font_size=FONT_BODY_SIZE, color=COLOR_WHITE,
                   bold=False, alignment=PP_ALIGN.LEFT, space_after=Pt(6),
                   font_name=FONT_NAME, space_before=Pt(0)):
    p = tf.add_paragraph()
    p.text = text
    p.font.size = font_size
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    p.space_after = space_after
    p.space_before = space_before
    return p


def _add_accent_line(slide, left, top, width, accent: RGBColor | None = None):
    shape = slide.shapes.add_shape(1, left, top, width, Pt(3))
    shape.fill.solid()
    shape.fill.fore_color.rgb = accent or COLOR_ACCENT
    shape.line.fill.background()
    return shape


def _add_slide_number(slide, number):
    tf = _add_textbox(slide, Inches(11.8), Inches(7.0), Inches(1.2), Inches(0.4))
    _set_paragraph(tf, str(number), FONT_FOOTER_SIZE, COLOR_GRAY,
                   alignment=PP_ALIGN.RIGHT, space_after=Pt(0))


def _add_footer(slide, text="AI Research Agent"):
    tf = _add_textbox(slide, Inches(0.8), Inches(7.0), Inches(4), Inches(0.4))
    _set_paragraph(tf, text, FONT_FOOTER_SIZE, COLOR_GRAY,
                   alignment=PP_ALIGN.LEFT, space_after=Pt(0))


def _split_text_to_chunks(text, max_lines):
    if not text:
        return []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    chunks = []
    current_chunk = []
    current_lines = 0
    for para in paragraphs:
        estimated_lines = max(1, len(para) // 80 + 1)
        if current_lines + estimated_lines > max_lines and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = [para]
            current_lines = estimated_lines
        else:
            current_chunk.append(para)
            current_lines += estimated_lines
    if current_chunk:
        chunks.append("\n\n".join(current_chunk))
    return chunks if chunks else [text]


def _split_list_to_chunks(items, max_per_slide):
    if not items:
        return []
    chunks = []
    for i in range(0, len(items), max_per_slide):
        chunks.append(items[i : i + max_per_slide])
    return chunks


def _add_cover_slide(prs, report):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, COLOR_BG)
    tf = _add_textbox(slide, Inches(1.5), Inches(2.0), Inches(10.3), Inches(1.5))
    _set_paragraph(tf, report.title, FONT_TITLE_SIZE, COLOR_WHITE,
                   bold=True, alignment=PP_ALIGN.CENTER, space_after=Pt(8))
    _add_accent_line(slide, Inches(5.5), Inches(3.4), Inches(2.3))
    if report.subtitle:
        tf2 = _add_textbox(slide, Inches(2), Inches(3.7), Inches(9.3), Inches(0.8))
        _set_paragraph(tf2, report.subtitle, FONT_SUBTITLE_SIZE, COLOR_GRAY,
                       alignment=PP_ALIGN.CENTER, space_after=Pt(6))
    if report.topic:
        tf3 = _add_textbox(slide, Inches(2), Inches(4.5), Inches(9.3), Inches(0.6))
        _set_paragraph(tf3, f"Topic: {report.topic}", FONT_BODY_SIZE, COLOR_ACCENT_LIGHT,
                       alignment=PP_ALIGN.CENTER, space_after=Pt(4))
    if report.generated_at:
        tf4 = _add_textbox(slide, Inches(2), Inches(5.2), Inches(9.3), Inches(0.5))
        _set_paragraph(tf4, report.generated_at, FONT_SMALL_SIZE, COLOR_GRAY,
                       alignment=PP_ALIGN.CENTER, space_after=Pt(0))
    return slide


def _add_section_title_slide(prs, title, slide_number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, COLOR_BG)
    _add_accent_line(slide, Inches(1.5), Inches(3.2), Inches(2))
    tf = _add_textbox(slide, Inches(1.5), Inches(3.5), Inches(10.3), Inches(1.2))
    _set_paragraph(tf, title, FONT_HEADING_SIZE, COLOR_WHITE,
                   bold=True, alignment=PP_ALIGN.LEFT, space_after=Pt(0))
    _add_footer(slide)
    _add_slide_number(slide, slide_number)
    return slide


def _add_content_slide(prs, heading, body_text, slide_number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, COLOR_BG)
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, heading, FONT_HEADING_SIZE, COLOR_WHITE, bold=True, space_after=Pt(4))
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5))
    tf_body = _add_textbox(slide, CONTENT_LEFT, CONTENT_TOP, CONTENT_WIDTH, CONTENT_HEIGHT)
    paragraphs = body_text.split("\n\n") if body_text else [""]
    short_para_threshold = 100
    use_bullets = (
        len(paragraphs) > 1
        and all(len(p.strip()) < short_para_threshold for p in paragraphs if p.strip())
    )
    first = True
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        display_text = f"\u2022  {para}" if use_bullets else para
        if first:
            _set_paragraph(tf_body, display_text, FONT_BODY_SIZE, COLOR_WHITE,
                           space_after=Pt(10 if not use_bullets else 6))
            first = False
        else:
            _add_paragraph(tf_body, display_text, FONT_BODY_SIZE, COLOR_WHITE,
                           space_after=Pt(10 if not use_bullets else 6), space_before=Pt(4))
    _add_footer(slide)
    _add_slide_number(slide, slide_number)
    return slide


def _add_findings_slide(prs, findings, slide_number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, COLOR_BG)
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, "Key Findings", FONT_HEADING_SIZE, COLOR_WHITE, bold=True, space_after=Pt(4))
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5))
    y_pos = Inches(1.6)
    for i, finding in enumerate(findings, 1):
        tf_num = _add_textbox(slide, CONTENT_LEFT, y_pos, Inches(0.7), Inches(0.5))
        _set_paragraph(tf_num, f"{i:02d}", FONT_HEADING_SIZE, COLOR_FINDING_NUM, bold=True, space_after=Pt(0))
        tf_text = _add_textbox(slide, Inches(1.5), y_pos, Inches(10.2), Inches(0.9))
        _set_paragraph(tf_text, finding, FONT_BODY_SIZE, COLOR_WHITE, space_after=Pt(4))
        y_pos += Inches(0.85)
    _add_footer(slide)
    _add_slide_number(slide, slide_number)
    return slide


def _add_bullets_slide(prs, heading, items, slide_number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, COLOR_BG)
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, heading, FONT_HEADING_SIZE, COLOR_WHITE, bold=True, space_after=Pt(4))
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5))
    tf_body = _add_textbox(slide, CONTENT_LEFT, CONTENT_TOP, CONTENT_WIDTH, CONTENT_HEIGHT)
    first = True
    for item in items:
        item_text = f"\u2022  {item}"
        if first:
            _set_paragraph(tf_body, item_text, FONT_BODY_SIZE, COLOR_WHITE, space_after=Pt(8))
            first = False
        else:
            _add_paragraph(tf_body, item_text, FONT_BODY_SIZE, COLOR_WHITE,
                           space_after=Pt(8), space_before=Pt(4))
    _add_footer(slide)
    _add_slide_number(slide, slide_number)
    return slide


def _add_references_slide(prs, references, start_idx, slide_number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, COLOR_BG)
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, "References", FONT_HEADING_SIZE, COLOR_WHITE, bold=True, space_after=Pt(4))
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5))
    tf_body = _add_textbox(slide, CONTENT_LEFT, CONTENT_TOP, CONTENT_WIDTH, CONTENT_HEIGHT)
    first = True
    for i, ref in enumerate(references):
        idx = start_idx + i
        title = getattr(ref, "title", None) or "Untitled"
        url = getattr(ref, "url", None) or ""
        ref_line = f"[{idx}]  {title}"
        if url:
            ref_line += f"  \u2014  {url}"
        if first:
            _set_paragraph(tf_body, ref_line, FONT_SMALL_SIZE, COLOR_GRAY, space_after=Pt(8))
            first = False
        else:
            _add_paragraph(tf_body, ref_line, FONT_SMALL_SIZE, COLOR_GRAY,
                           space_after=Pt(8), space_before=Pt(2))
    _add_footer(slide)
    _add_slide_number(slide, slide_number)
    return slide


def render_presentation(report: StructuredReport) -> bytes:
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT
    slide_num = 0
    _add_cover_slide(prs, report)
    slide_num += 1
    if report.executive_summary:
        chunks = _split_text_to_chunks(report.executive_summary, MAX_BODY_LINES_PER_SLIDE)
        if len(chunks) == 1:
            _add_content_slide(prs, "Executive Summary", chunks[0], slide_num)
            slide_num += 1
        else:
            _add_section_title_slide(prs, "Executive Summary", slide_num)
            slide_num += 1
            for chunk in chunks:
                _add_content_slide(prs, "Executive Summary", chunk, slide_num)
                slide_num += 1
    if report.key_findings:
        finding_chunks = _split_list_to_chunks(report.key_findings, MAX_BULLET_LINES_PER_SLIDE)
        if len(finding_chunks) == 1:
            _add_findings_slide(prs, finding_chunks[0], slide_num)
            slide_num += 1
        else:
            _add_section_title_slide(prs, "Key Findings", slide_num)
            slide_num += 1
            for chunk in finding_chunks:
                _add_findings_slide(prs, chunk, slide_num)
                slide_num += 1
    if report.introduction:
        chunks = _split_text_to_chunks(report.introduction, MAX_BODY_LINES_PER_SLIDE)
        if len(chunks) == 1:
            _add_content_slide(prs, "Introduction", chunks[0], slide_num)
            slide_num += 1
        else:
            _add_section_title_slide(prs, "Introduction", slide_num)
            slide_num += 1
            for chunk in chunks:
                _add_content_slide(prs, "Introduction", chunk, slide_num)
                slide_num += 1
    if report.detailed_analysis:
        chunks = _split_text_to_chunks(report.detailed_analysis, MAX_BODY_LINES_PER_SLIDE)
        if len(chunks) == 1:
            _add_content_slide(prs, "Detailed Analysis", chunks[0], slide_num)
            slide_num += 1
        else:
            _add_section_title_slide(prs, "Detailed Analysis", slide_num)
            slide_num += 1
            for chunk in chunks:
                _add_content_slide(prs, "Detailed Analysis", chunk, slide_num)
                slide_num += 1
    if report.evidence_summary:
        chunks = _split_text_to_chunks(report.evidence_summary, MAX_BODY_LINES_PER_SLIDE)
        if len(chunks) == 1:
            _add_content_slide(prs, "Evidence & Sources", chunks[0], slide_num)
            slide_num += 1
        else:
            _add_section_title_slide(prs, "Evidence & Sources", slide_num)
            slide_num += 1
            for chunk in chunks:
                _add_content_slide(prs, "Evidence & Sources", chunk, slide_num)
                slide_num += 1
    if report.conclusion:
        chunks = _split_text_to_chunks(report.conclusion, MAX_BODY_LINES_PER_SLIDE)
        if len(chunks) == 1:
            _add_content_slide(prs, "Conclusion", chunks[0], slide_num)
            slide_num += 1
        else:
            _add_section_title_slide(prs, "Conclusion", slide_num)
            slide_num += 1
            for chunk in chunks:
                _add_content_slide(prs, "Conclusion", chunk, slide_num)
                slide_num += 1
    if report.references:
        ref_chunks = _split_list_to_chunks(report.references, MAX_REFERENCES_PER_SLIDE)
        if len(ref_chunks) == 1:
            _add_references_slide(prs, ref_chunks[0], 1, slide_num)
            slide_num += 1
        else:
            _add_section_title_slide(prs, "References", slide_num)
            slide_num += 1
            ref_idx = 1
            for chunk in ref_chunks:
                _add_references_slide(prs, chunk, ref_idx, slide_num)
                ref_idx += len(chunk)
                slide_num += 1
    buffer = io.BytesIO()
    prs.save(buffer)
    pptx_bytes = buffer.getvalue()
    buffer.close()
    return pptx_bytes


# ── PresentationPlan renderer (Phase 11) ────────────────────────────────────

THEMES = {
    "professional": {
        "bg": RGBColor(0x0F, 0x17, 0x2A), "accent": RGBColor(0x63, 0x66, 0xF1),
        "text": RGBColor(0xF1, 0xF5, 0xF9), "muted": RGBColor(0x94, 0xA3, 0xB8),
        "font": "Calibri",
    },
    "modern": {
        "bg": RGBColor(0x18, 0x18, 0x1B), "accent": RGBColor(0x10, 0xB9, 0x81),
        "text": RGBColor(0xFA, 0xFA, 0xFA), "muted": RGBColor(0xA1, 0xA1, 0xAA),
        "font": "Segoe UI",
    },
    "academic": {
        "bg": RGBColor(0xFF, 0xFF, 0xFF), "accent": RGBColor(0x1E, 0x40, 0xAF),
        "text": RGBColor(0x1F, 0x29, 0x37), "muted": RGBColor(0x6B, 0x72, 0x80),
        "font": "Georgia",
    },
    "startup": {
        "bg": RGBColor(0x0A, 0x0A, 0x0A), "accent": RGBColor(0xF5, 0x9E, 0x0B),
        "text": RGBColor(0xFF, 0xFF, 0xFF), "muted": RGBColor(0xA3, 0xA3, 0xA3),
        "font": "Montserrat",
    },
    "minimal": {
        "bg": RGBColor(0xF8, 0xFA, 0xFC), "accent": RGBColor(0x33, 0x41, 0x55),
        "text": RGBColor(0x1E, 0x29, 0x3B), "muted": RGBColor(0x94, 0xA3, 0xB8),
        "font": "Inter",
    },
    "dark": {
        "bg": RGBColor(0x00, 0x00, 0x00), "accent": RGBColor(0x8B, 0x5C, 0xF6),
        "text": RGBColor(0xE4, 0xE4, 0xE7), "muted": RGBColor(0x71, 0x71, 0x7A),
        "font": "Roboto",
    },
}


def _hex_to_rgb(hex_str: str) -> RGBColor:
    c = hex_str.strip().lstrip("#")
    if len(c) == 3:
        c = c[0]*2 + c[1]*2 + c[2]*2
    try:
        return RGBColor(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
    except Exception:
        return RGBColor(0x63, 0x66, 0xF1)


def _add_speaker_notes(slide, notes_text: str):
    if not notes_text or not notes_text.strip():
        return
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes_text.strip()


def _plan_cover_slide(prs, plan: PresentationPlan, theme: dict, accent: RGBColor, slide_num: int, hero_image: bytes | None = None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    if hero_image:
        try:
            img_stream = io.BytesIO(hero_image)
            slide.shapes.add_picture(img_stream, Inches(0), Inches(0), SLIDE_WIDTH, SLIDE_HEIGHT)
            overlay = slide.shapes.add_shape(1, Inches(0), Inches(0), SLIDE_WIDTH, SLIDE_HEIGHT)
            overlay.fill.solid()
            overlay.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            overlay.line.fill.background()
            overlay.fill.fore_color.brightness = 0.0
        except Exception:
            pass
    tf = _add_textbox(slide, Inches(1.5), Inches(2.0), Inches(10.3), Inches(1.5))
    _set_paragraph(tf, plan.title, FONT_TITLE_SIZE, theme["text"],
                   bold=True, alignment=PP_ALIGN.CENTER, space_after=Pt(8), font_name=font)
    _add_accent_line(slide, Inches(5.5), Inches(3.4), Inches(2.3), accent)
    if plan.subtitle:
        tf2 = _add_textbox(slide, Inches(2), Inches(3.7), Inches(9.3), Inches(0.8))
        _set_paragraph(tf2, plan.subtitle, FONT_SUBTITLE_SIZE, theme["muted"],
                       alignment=PP_ALIGN.CENTER, space_after=Pt(6), font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    return slide


def _plan_content_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, space_after=Pt(4), font_name=font)
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
    tf_body = _add_textbox(slide, CONTENT_LEFT, CONTENT_TOP, CONTENT_WIDTH, CONTENT_HEIGHT)
    first = True
    for item in (plan_slide.content or []):
        item_text = f"\u2022  {item}" if len(plan_slide.content) > 1 else item
        if first:
            _set_paragraph(tf_body, item_text, FONT_BODY_SIZE, theme["text"], space_after=Pt(8), font_name=font)
            first = False
        else:
            _add_paragraph(tf_body, item_text, FONT_BODY_SIZE, theme["text"],
                           space_after=Pt(8), space_before=Pt(4), font_name=font)
    if not plan_slide.content:
        _set_paragraph(tf_body, plan_slide.purpose or "", FONT_BODY_SIZE, theme["muted"], space_after=Pt(8), font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_two_column_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, space_after=Pt(4), font_name=font)
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
    content = plan_slide.content or []
    mid = (len(content) + 1) // 2
    left_items = content[:mid]
    right_items = content[mid:]
    col_width = Inches(5.5)
    left_x = CONTENT_LEFT
    right_x = Inches(7.0)
    for col_x, items in [(left_x, left_items), (right_x, right_items)]:
        tf_col = _add_textbox(slide, col_x, CONTENT_TOP, col_width, CONTENT_HEIGHT)
        first = True
        for item in items:
            item_text = f"\u2022  {item}"
            if first:
                _set_paragraph(tf_col, item_text, FONT_BODY_SIZE, theme["text"], space_after=Pt(8), font_name=font)
                first = False
            else:
                _add_paragraph(tf_col, item_text, FONT_BODY_SIZE, theme["text"],
                               space_after=Pt(8), space_before=Pt(4), font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_numbered_cards_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, space_after=Pt(4), font_name=font)
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
    y_pos = Inches(1.6)
    for i, item in enumerate(plan_slide.content or [], 1):
        tf_num = _add_textbox(slide, CONTENT_LEFT, y_pos, Inches(0.7), Inches(0.5))
        _set_paragraph(tf_num, f"{i:02d}", FONT_HEADING_SIZE, accent, bold=True, space_after=Pt(0), font_name=font)
        tf_text = _add_textbox(slide, Inches(1.5), y_pos, Inches(10.2), Inches(0.9))
        _set_paragraph(tf_text, item, FONT_BODY_SIZE, theme["text"], space_after=Pt(4), font_name=font)
        y_pos += Inches(0.85)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_chart_slide(prs, plan_slide: PresentationSlide, chart_image: bytes | None, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, space_after=Pt(4), font_name=font)
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
    if chart_image:
        img_stream = io.BytesIO(chart_image)
        slide.shapes.add_picture(img_stream, Inches(1.5), Inches(1.6), Inches(10), Inches(5.2))
    else:
        tf_body = _add_textbox(slide, CONTENT_LEFT, CONTENT_TOP, CONTENT_WIDTH, CONTENT_HEIGHT)
        _set_paragraph(tf_body, plan_slide.purpose or "[Chart data not available]", FONT_BODY_SIZE, theme["muted"], font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_quote_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    shape = slide.shapes.add_shape(1, Inches(2), Inches(2.5), Pt(4), Inches(2.5))
    shape.fill.solid()
    shape.fill.fore_color.rgb = accent
    shape.line.fill.background()
    quote_text = (plan_slide.content[0] if plan_slide.content else plan_slide.purpose) or ""
    tf = _add_textbox(slide, Inches(2.5), Inches(2.5), Inches(8.5), Inches(2.5))
    _set_paragraph(tf, f"\u201C{quote_text}\u201D", Pt(20), theme["text"],
                   alignment=PP_ALIGN.LEFT, space_after=Pt(12), font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_comparison_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, space_after=Pt(4), font_name=font)
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
    content = plan_slide.content or []
    mid = (len(content) + 1) // 2
    left_items = content[:mid]
    right_items = content[mid:]
    for col_x, items, label in [(Inches(1), left_items, "Option A"), (Inches(7), right_items, "Option B")]:
        tf_label = _add_textbox(slide, col_x, Inches(1.6), Inches(5), Inches(0.5))
        _set_paragraph(tf_label, label, FONT_SUBHEADING_SIZE, accent, bold=True, space_after=Pt(6), font_name=font)
        tf_col = _add_textbox(slide, col_x, Inches(2.2), Inches(5), Inches(4.5))
        first = True
        for item in items:
            item_text = f"\u2022  {item}"
            if first:
                _set_paragraph(tf_col, item_text, FONT_BODY_SIZE, theme["text"], space_after=Pt(8), font_name=font)
                first = False
            else:
                _add_paragraph(tf_col, item_text, FONT_BODY_SIZE, theme["text"],
                               space_after=Pt(8), space_before=Pt(4), font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_image_text_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int, image_bytes: bytes | None = None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, space_after=Pt(4), font_name=font)
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
    if image_bytes:
        img_stream = io.BytesIO(image_bytes)
        slide.shapes.add_picture(img_stream, Inches(0.8), Inches(1.6), Inches(5.5), Inches(4.8))
        text_x = Inches(6.8)
        text_w = Inches(5.7)
    else:
        text_x = CONTENT_LEFT
        text_w = CONTENT_WIDTH
    tf_body = _add_textbox(slide, text_x, Inches(1.8), text_w, Inches(4.8))
    first = True
    for item in (plan_slide.content or []):
        item_text = f"\u2022  {item}" if len(plan_slide.content) > 1 else item
        if first:
            _set_paragraph(tf_body, item_text, FONT_BODY_SIZE, theme["text"], space_after=Pt(8), font_name=font)
            first = False
        else:
            _add_paragraph(tf_body, item_text, FONT_BODY_SIZE, theme["text"],
                           space_after=Pt(8), space_before=Pt(4), font_name=font)
    if not plan_slide.content:
        _set_paragraph(tf_body, plan_slide.purpose or "", FONT_BODY_SIZE, theme["muted"], font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_timeline_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    tf = _add_textbox(slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, space_after=Pt(4), font_name=font)
    _add_accent_line(slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
    items = plan_slide.content or []
    n = len(items)
    if n == 0:
        _add_footer(slide)
        _add_slide_number(slide, slide_num)
        if plan_slide.speaker_notes:
            _add_speaker_notes(slide, plan_slide.speaker_notes)
        return slide
    timeline_y = Inches(3.5)
    line_left = Inches(1.0)
    line_right = Inches(12.3)
    line_width = line_right - line_left
    shape = slide.shapes.add_shape(1, line_left, timeline_y, line_width, Pt(3))
    shape.fill.solid()
    shape.fill.fore_color.rgb = accent
    shape.line.fill.background()
    for i, item in enumerate(items):
        x_frac = i / max(n - 1, 1)
        x = Inches(1.0 + x_frac * 11.3)
        circle = slide.shapes.add_shape(9, x - Inches(0.15), timeline_y - Inches(0.15), Inches(0.3), Inches(0.3))
        circle.fill.solid()
        circle.fill.fore_color.rgb = accent
        circle.line.fill.background()
        tf_num = _add_textbox(slide, x - Inches(0.4), timeline_y - Inches(0.45), Inches(0.8), Inches(0.35))
        _set_paragraph(tf_num, str(i + 1), FONT_SMALL_SIZE, accent, bold=True,
                       alignment=PP_ALIGN.CENTER, space_after=Pt(0), font_name=font)
        if i % 2 == 0:
            tf_label = _add_textbox(slide, x - Inches(1.2), timeline_y + Inches(0.3), Inches(2.4), Inches(1.5))
        else:
            tf_label = _add_textbox(slide, x - Inches(1.2), timeline_y - Inches(1.8), Inches(2.4), Inches(1.5))
        _set_paragraph(tf_label, item[:80], FONT_SMALL_SIZE, theme["text"],
                       alignment=PP_ALIGN.CENTER, space_after=Pt(2), font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


def _plan_conclusion_slide(prs, plan_slide: PresentationSlide, theme: dict, accent: RGBColor, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme["bg"])
    font = theme.get("font", "Calibri")
    shape = slide.shapes.add_shape(1, Inches(5.5), Inches(3.2), Inches(2.3), Pt(3))
    shape.fill.solid()
    shape.fill.fore_color.rgb = accent
    shape.line.fill.background()
    tf = _add_textbox(slide, Inches(1.5), Inches(2.0), Inches(10.3), Inches(1.2))
    _set_paragraph(tf, plan_slide.title, FONT_HEADING_SIZE, theme["text"],
                   bold=True, alignment=PP_ALIGN.CENTER, space_after=Pt(12), font_name=font)
    if plan_slide.content:
        tf_body = _add_textbox(slide, Inches(2), Inches(3.5), Inches(9.3), Inches(3))
        first = True
        for item in plan_slide.content:
            if first:
                _set_paragraph(tf_body, item, FONT_BODY_SIZE, theme["muted"],
                               alignment=PP_ALIGN.CENTER, space_after=Pt(8), font_name=font)
                first = False
            else:
                _add_paragraph(tf_body, item, FONT_BODY_SIZE, theme["muted"],
                               alignment=PP_ALIGN.CENTER, space_after=Pt(8), font_name=font)
    _add_footer(slide)
    _add_slide_number(slide, slide_num)
    if plan_slide.speaker_notes:
        _add_speaker_notes(slide, plan_slide.speaker_notes)
    return slide


_LAYOUT_DISPATCH = {
    "cover": _plan_cover_slide,
    "title_content": _plan_content_slide,
    "two_column": _plan_two_column_slide,
    "numbered_cards": _plan_numbered_cards_slide,
    "chart": _plan_chart_slide,
    "quote": _plan_quote_slide,
    "comparison": _plan_comparison_slide,
    "image_text": _plan_image_text_slide,
    "timeline": _plan_timeline_slide,
    "conclusion": _plan_conclusion_slide,
}


def render_presentation_from_plan(
    plan: PresentationPlan,
    chart_images: dict[int, bytes] | None = None,
    image_assets: dict[int, bytes] | None = None,
) -> bytes:
    theme_name = plan.theme or "professional"
    theme = THEMES.get(theme_name, THEMES["professional"])
    accent = theme["accent"]

    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT

    hero_img = (image_assets or {}).get(0) if image_assets else None
    remaining_images = {k: v for k, v in (image_assets or {}).items() if k > 0}
    img_queue = list(remaining_images.values())

    for i, ps in enumerate(plan.slides, 1):
        layout = ps.layout or "title_content"
        renderer = _LAYOUT_DISPATCH.get(layout)

        if renderer is _plan_cover_slide:
            _plan_cover_slide(prs, plan, theme, accent, i, hero_image=hero_img)
        elif renderer is _plan_chart_slide:
            chart_img = (chart_images or {}).get(ps.chart_reference - 1) if ps.chart_reference > 0 else None
            _plan_chart_slide(prs, ps, chart_img, theme, accent, i)
        elif renderer is _plan_image_text_slide:
            img = (image_assets or {}).get(ps.image_reference - 1) if ps.image_reference > 0 else None
            _plan_image_text_slide(prs, ps, theme, accent, i, image_bytes=img)
        elif renderer:
            renderer(prs, ps, theme, accent, i)
        else:
            _plan_content_slide(prs, ps, theme, accent, i)

        if layout == "chart" and img_queue:
            section_img = img_queue.pop(0)
            section_slide = prs.slides.add_slide(prs.slide_layouts[6])
            _set_slide_bg(section_slide, theme["bg"])
            font_name = theme.get("font", "Calibri")
            tf = _add_textbox(section_slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
            _set_paragraph(tf, f"Visual: {ps.title}", FONT_HEADING_SIZE, theme["text"],
                           bold=True, space_after=Pt(4), font_name=font_name)
            _add_accent_line(section_slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
            try:
                img_stream = io.BytesIO(section_img)
                section_slide.shapes.add_picture(img_stream, Inches(1.5), Inches(1.6), Inches(10), Inches(5.2))
            except Exception:
                pass
            _add_footer(section_slide)

    if img_queue:
        last_slide = prs.slides.add_slide(prs.slide_layouts[6])
        _set_slide_bg(last_slide, theme["bg"])
        font_name = theme.get("font", "Calibri")
        tf = _add_textbox(last_slide, CONTENT_LEFT, Inches(0.6), CONTENT_WIDTH, Inches(0.7))
        _set_paragraph(tf, "Supporting Visuals", FONT_HEADING_SIZE, theme["text"],
                       bold=True, space_after=Pt(4), font_name=font_name)
        _add_accent_line(last_slide, CONTENT_LEFT, Inches(1.25), Inches(1.5), accent)
        positions = [(Inches(0.5), Inches(1.6), Inches(5.8), Inches(5.0)),
                     (Inches(6.8), Inches(1.6), Inches(5.8), Inches(5.0))]
        for j, img_bytes in enumerate(img_queue[:2]):
            if j < len(positions):
                x, y, w, h = positions[j]
                try:
                    img_stream = io.BytesIO(img_bytes)
                    last_slide.shapes.add_picture(img_stream, x, y, w, h)
                except Exception:
                    pass
        _add_footer(last_slide)

    buffer = io.BytesIO()
    prs.save(buffer)
    pptx_bytes = buffer.getvalue()
    buffer.close()
    return pptx_bytes
