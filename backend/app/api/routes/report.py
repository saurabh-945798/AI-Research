import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.models.schemas import (
    ReportConfiguration,
    ReportGenerationRequest,
    ReportPDFRequest,
    ReportPlan,
    ReportPPTRequest,
    ReportRegenerationRequest,
    ReportRegenerationResponse,
    StructuredReport,
)
from app.services.llm import ProviderUnavailableError
from app.services.report import generate_report, regenerate_report_section
from app.services.report_planner import plan_report
from app.tools.chart_renderer import render_charts
from app.tools.image_manager import get_image_for_spec
from app.tools.auto_chart_generator import auto_generate_charts
from app.tools.visual_asset_engine import generate_visual_assets
from app.tools.source_citation_engine import build_citations_for_report
from app.tools.report_renderer import render_report_to_pdf, _sanitize_filename
from app.tools.ppt_renderer import render_presentation_from_plan

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/report", response_model=StructuredReport)
async def create_report(request: ReportGenerationRequest):
    try:
        report = generate_report(
            topic=request.topic,
            answer=request.answer,
            sources=request.sources,
            conversation_history=request.conversation_history or None,
        )
        if not report.generated_at:
            report.generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        return report
    except ProviderUnavailableError as e:
        logger.error("Report generation failed (provider unavailable): %s", e)
        raise HTTPException(
            status_code=503,
            detail={
                "error": "LLM temporarily unavailable",
                "message": "The AI providers are temporarily unavailable. Please try again shortly.",
                "retryable": True,
            },
        )
    except Exception as e:
        logger.exception("Report generation failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail="Report generation failed. Please try again.")


@router.post("/report/plan", response_model=ReportPlan)
async def create_report_plan(request: ReportGenerationRequest):
    try:
        config = ReportConfiguration()
        report_plan = plan_report(
            topic=request.topic,
            answer=request.answer,
            sources=request.sources,
            config=config,
            conversation_history=request.conversation_history or None,
        )
        return report_plan
    except ProviderUnavailableError as e:
        logger.error("Report planning failed (provider unavailable): %s", e)
        raise HTTPException(
            status_code=503,
            detail={
                "error": "LLM temporarily unavailable",
                "message": "The AI providers are temporarily unavailable. Please try again shortly.",
                "retryable": True,
            },
        )
    except Exception as e:
        logger.exception("Report planning failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail="Report planning failed. Please try again.")


@router.post("/report/regenerate-section", response_model=ReportRegenerationResponse)
async def regenerate_section(request: ReportRegenerationRequest):
    try:
        section = regenerate_report_section(
            topic=request.topic,
            answer=request.answer,
            sources=request.sources,
            section_type=request.section_type,
            current_sections=request.current_sections,
            conversation_history=request.conversation_history or None,
        )
        return ReportRegenerationResponse(section=section)
    except ProviderUnavailableError as e:
        logger.error("Section regeneration failed (provider unavailable): %s", e)
        raise HTTPException(
            status_code=503,
            detail={
                "error": "LLM temporarily unavailable",
                "message": "The AI providers are temporarily unavailable. Please try again shortly.",
                "retryable": True,
            },
        )
    except Exception as e:
        logger.exception("Section regeneration failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail="Section regeneration failed. Please try again.")


@router.post("/report/pdf")
async def export_pdf(request: ReportPDFRequest):
    try:
        report = request.report
        chart_specs = list(report.chart_plan or [])
        if not chart_specs:
            report_text = "\n".join(filter(None, [
                report.executive_summary, report.introduction,
                "\n".join(report.key_findings), report.detailed_analysis,
                report.evidence_summary, report.conclusion,
            ]))
            chart_specs = auto_generate_charts(report_text, max_charts=8)
            report.chart_plan = chart_specs
        chart_images = render_charts(chart_specs) if chart_specs else {}
        image_assets = {}
        for i, spec in enumerate(report.image_plan or []):
            img = get_image_for_spec(spec)
            if img:
                image_assets[i] = img
        if not image_assets:
            visual_assets = generate_visual_assets(
                report.title or report.topic or "Research",
                key_findings=report.key_findings,
                conclusion=report.conclusion,
                max_images=5,
            )
            for j, img_bytes in enumerate(visual_assets):
                image_assets[j] = img_bytes
        citation_engine = build_citations_for_report(
            topic=report.topic,
            answer=report.detailed_analysis or "",
            references=report.references,
            key_findings=report.key_findings,
            executive_summary=report.executive_summary,
            conclusion=report.conclusion,
        )
        try:
            from app.tools.forecast_engine import ForecastEngine
            import re as _re
            combined_text = f"{report.detailed_analysis or ''} {report.executive_summary or ''}"
            year_matches = _re.findall(r"\b(20[12]\d)\b", combined_text)
            num_matches = _re.findall(r"(\d[\d,]*\.?\d*)\s*(billion|million|B|M|K)?", combined_text)
            if year_matches and len(set(year_matches)) >= 4:
                sorted_years = sorted(set(year_matches))
                year_values = {}
                for ym in num_matches:
                    val_str = ym[0].replace(",", "")
                    try:
                        val = float(val_str)
                        if val > 0:
                            year_values[ym[0]] = val
                    except ValueError:
                        pass
                if len(year_values) >= 3:
                    fe = ForecastEngine()
                    data_vals = list(year_values.values())[:len(sorted_years)]
                    while len(data_vals) < len(sorted_years):
                        data_vals.append(data_vals[-1])
                    fc_result = fe.run(
                        date_labels=sorted_years[:len(data_vals)],
                        values=data_vals,
                        metric_name=report.topic[:30] if report.topic else "Value",
                        source_ids=list(range(1, len(report.references) + 1)),
                    )
                    if fc_result.forecast_available:
                        fc_text = fe.format_for_report(fc_result)
                        if report.evidence_summary:
                            report.evidence_summary = report.evidence_summary + "\n\n" + fc_text
                        else:
                            report.evidence_summary = fc_text
                        fc_chart, sc_chart = fe.render_charts(fc_result)
                        if fc_chart:
                            next_idx = max(chart_images.keys(), default=-1) + 1
                            chart_images[next_idx] = fc_chart
                        if sc_chart:
                            next_idx = max(chart_images.keys(), default=-1) + 1
                            chart_images[next_idx] = sc_chart
        except Exception as fc_err:
            logger.info("Forecast skipped for PDF: %s", fc_err)
        pdf_bytes = render_report_to_pdf(
            report,
            chart_images=chart_images if chart_images else None,
            image_assets=image_assets if image_assets else None,
        )
        filename = _sanitize_filename(report.title) + ".pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as e:
        logger.exception("PDF generation failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail="PDF generation failed. Your report is still available in the workspace.")


@router.post("/report/ppt")
async def export_ppt(request: ReportPPTRequest):
    try:
        report = request.report
        chart_specs = list(report.chart_plan or [])
        if not chart_specs:
            report_text = "\n".join(filter(None, [
                report.executive_summary, report.introduction,
                "\n".join(report.key_findings), report.detailed_analysis,
                report.evidence_summary, report.conclusion,
            ]))
            chart_specs = auto_generate_charts(report_text, max_charts=8)
            report.chart_plan = chart_specs
        chart_images = render_charts(chart_specs) if chart_specs else {}
        image_assets = {}
        for i, spec in enumerate(report.image_plan or []):
            img = get_image_for_spec(spec)
            if img:
                image_assets[i] = img
        if not image_assets:
            visual_assets = generate_visual_assets(
                report.title or report.topic or "Research",
                key_findings=report.key_findings,
                conclusion=report.conclusion,
                max_images=5,
            )
            for j, img_bytes in enumerate(visual_assets):
                image_assets[j] = img_bytes
        from app.tools.auto_chart_generator import generate_kpi_summary, generate_text_insights
        kpis = generate_kpi_summary(chart_specs)
        text_insights = generate_text_insights(chart_specs, report.topic)
        from app.models.schemas import PresentationPlan, PresentationSlide, PresentationConfiguration
        slides = []
        slide_num = 1
        slides.append(PresentationSlide(slide_number=slide_num, slide_type="cover", title=report.title, purpose=report.subtitle))
        slide_num += 1
        if report.executive_summary:
            chunks = [p.strip() for p in report.executive_summary.split("\n\n") if p.strip()]
            if len(chunks) <= 2:
                slides.append(PresentationSlide(slide_number=slide_num, slide_type="executive_summary", title="Executive Summary", layout="title_content", content=chunks[:6]))
                slide_num += 1
            else:
                slides.append(PresentationSlide(slide_number=slide_num, slide_type="executive_summary", title="Executive Summary", layout="title_content", content=chunks[:4]))
                slide_num += 1
        if report.key_findings:
            slides.append(PresentationSlide(slide_number=slide_num, slide_type="key_findings", title="Key Findings", layout="numbered_cards", content=[f[:100] for f in report.key_findings[:6]]))
            slide_num += 1
        if report.detailed_analysis:
            paras = [p.strip() for p in report.detailed_analysis.split("\n\n") if p.strip()]
            slides.append(PresentationSlide(slide_number=slide_num, slide_type="market_data", title="Detailed Analysis", layout="title_content", content=[p[:120] for p in paras[:5]]))
            slide_num += 1
        if chart_images:
            kpi_items = []
            if kpis:
                kpi_items = [
                    f"Highest: {kpis.get('highest', 0):,.2f}",
                    f"Lowest: {kpis.get('lowest', 0):,.2f}",
                    f"Average: {kpis.get('average', 0):,.2f}",
                    f"Data Points: {kpis.get('count', 0)}",
                ]
            slides.append(PresentationSlide(
                slide_number=slide_num, slide_type="insights",
                title="Insights & Analytics", layout="numbered_cards",
                content=kpi_items or ["Key Performance Indicators"],
                speaker_notes="Overview of key metrics and performance indicators extracted from the data.",
            ))
            slide_num += 1
            for idx, (chart_idx_key, png_bytes) in enumerate(sorted(chart_images.items())):
                spec = chart_specs[chart_idx_key] if chart_idx_key < len(chart_specs) else None
                chart_title = spec.title if spec else f"Chart {chart_idx_key + 1}"
                explanation = spec.explanation if spec else ""
                source_note = citation_engine.format_concise_source_note(
                    citation_engine.get_source_for_chart(chart_idx_key, chart_specs)
                ) if report.references else ""
                notes = explanation
                if source_note:
                    notes = f"{source_note}\n\n{explanation}" if explanation else source_note
                slides.append(PresentationSlide(
                    slide_number=slide_num, slide_type="chart",
                    title=chart_title, layout="chart",
                    chart_reference=chart_idx_key + 1,
                    purpose=source_note or explanation,
                    speaker_notes=notes,
                ))
                slide_num += 1
            if text_insights:
                slides.append(PresentationSlide(
                    slide_number=slide_num, slide_type="insights_findings",
                    title="Key Analytical Findings", layout="numbered_cards",
                    content=[f"{i+1}. {ins[:100]}" for i, ins in enumerate(text_insights[:6])],
                    speaker_notes="Data-driven insights and conclusions from the analysis.",
                ))
                slide_num += 1
        if report.conclusion:
            paras = [p.strip() for p in report.conclusion.split("\n\n") if p.strip()]
            slides.append(PresentationSlide(slide_number=slide_num, slide_type="conclusion", title="Conclusion", layout="conclusion", content=[p[:120] for p in paras[:4]]))
            slide_num += 1
        try:
            from app.tools.forecast_engine import ForecastEngine
            import re as _re
            combined_text = f"{report.detailed_analysis or ''} {report.executive_summary or ''}"
            year_matches = _re.findall(r"\b(20[12]\d)\b", combined_text)
            num_matches = _re.findall(r"(\d[\d,]*\.?\d*)\s*(billion|million|B|M|K)?", combined_text)
            if year_matches and len(set(year_matches)) >= 4:
                sorted_years = sorted(set(year_matches))
                year_values = {}
                for ym in num_matches:
                    val_str = ym[0].replace(",", "")
                    try:
                        val = float(val_str)
                        if val > 0:
                            year_values[ym[0]] = val
                    except ValueError:
                        pass
                if len(year_values) >= 3:
                    fe = ForecastEngine()
                    data_vals = list(year_values.values())[:len(sorted_years)]
                    while len(data_vals) < len(sorted_years):
                        data_vals.append(data_vals[-1])
                    fc_result = fe.run(
                        date_labels=sorted_years[:len(data_vals)],
                        values=data_vals,
                        metric_name=report.topic[:30] if report.topic else "Value",
                        source_ids=list(range(1, len(report.references) + 1)),
                    )
                    if fc_result.forecast_available:
                        fc_slides = fe.build_ppt_slides(fc_result)
                        for fc_slide in fc_slides:
                            fc_slide.slide_number = slide_num
                            slide_num += 1
                        slides.extend(fc_slides)
                        fc_chart, sc_chart = fe.render_charts(fc_result)
                        if fc_chart:
                            chart_images[len(chart_images)] = fc_chart
                            slides.append(PresentationSlide(
                                slide_number=slide_num, slide_type="chart",
                                title=f"{fc_result.metric_name} Forecast", layout="chart",
                                chart_reference=len(chart_images),
                                purpose="Historical vs Forecast projection",
                                speaker_notes=f"Forecast using {fc_result.model_used}. "
                                             "Scenarios are assumption-based, not predictions.",
                            ))
                            slide_num += 1
                        if sc_chart:
                            chart_images[len(chart_images)] = sc_chart
                            slides.append(PresentationSlide(
                                slide_number=slide_num, slide_type="chart",
                                title=f"{fc_result.metric_name} Scenario Analysis", layout="chart",
                                chart_reference=len(chart_images),
                                purpose="Base, Best, and Worst case scenarios",
                                speaker_notes="Scenario analysis. Scenarios are assumption-based projections.",
                            ))
                            slide_num += 1
        except Exception as fc_err:
            logger.info("Forecast skipped for PPT: %s", fc_err)
        citation_engine = build_citations_for_report(
            topic=report.topic,
            answer=report.detailed_analysis or "",
            references=report.references,
            key_findings=report.key_findings,
            executive_summary=report.executive_summary,
            conclusion=report.conclusion,
        )
        refs_text = citation_engine.generate_references_text()
        if refs_text:
            ref_chunks = [refs_text[i:i+5] for i in range(0, len(refs_text), 5)]
            for chunk in ref_chunks:
                slides.append(PresentationSlide(
                    slide_number=slide_num, slide_type="references",
                    title="References", layout="numbered_cards",
                    content=[r[:100] for r in chunk],
                ))
                slide_num += 1
        plan = PresentationPlan(
            title=report.title,
            subtitle=report.subtitle,
            theme="professional",
            audience="general",
            slides=slides,
        )
        pptx_bytes = render_presentation_from_plan(plan, chart_images=chart_images, image_assets=image_assets)
        filename = _sanitize_filename(report.title) + ".pptx"
        return Response(
            content=pptx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as e:
        logger.exception("PPT generation failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail="PPT generation failed. Your report is still available in the workspace.")
