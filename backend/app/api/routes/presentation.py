import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.models.schemas import (
    PresentationConfiguration,
    PresentationPlan,
    PresentationSlide,
    ReportPPTRequest,
    Source,
)
from app.services.llm import ProviderUnavailableError
from app.services.presentation_planner import plan_presentation
from app.tools.chart_renderer import render_charts
from app.tools.image_manager import get_image_for_spec
from app.tools.auto_chart_generator import auto_generate_charts
from app.tools.visual_asset_engine import generate_visual_assets
from app.tools.source_citation_engine import build_citations_for_report
from app.tools.ppt_renderer import render_presentation_from_plan, _sanitize_filename
from app.tools.quality_gate import check_presentation_quality

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/presentation/plan", response_model=PresentationPlan)
async def create_presentation_plan(request: ReportPPTRequest):
    try:
        report = request.report
        config = request.config or PresentationConfiguration()
        sources = [Source(title=getattr(r, "title", ""), url=getattr(r, "url", "")) for r in report.references]
        answer_parts = [report.executive_summary, report.detailed_analysis]
        answer = "\n\n".join(p for p in answer_parts if p)
        plan = plan_presentation(
            topic=report.topic,
            answer=answer,
            sources=sources,
            config=config,
        )
        quality = check_presentation_quality(plan)
        if not quality.passed:
            errors = [i.message for i in quality.issues if i.severity == "error"]
            if errors:
                logger.warning("Presentation plan quality issues: %s", errors)
        return plan
    except ProviderUnavailableError as e:
        logger.error("Presentation planning failed (provider unavailable): %s", e)
        raise HTTPException(
            status_code=503,
            detail={
                "error": "LLM temporarily unavailable",
                "message": "The AI providers are temporarily unavailable. Please try again shortly.",
                "retryable": True,
            },
        )
    except Exception as e:
        logger.exception("Presentation planning failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail="Presentation planning failed. Please try again.")


@router.post("/presentation/generate")
async def generate_presentation(request: ReportPPTRequest):
    try:
        report = request.report
        config = request.config or PresentationConfiguration()
        plan = request.plan
        if plan is None:
            sources = [Source(title=getattr(r, "title", ""), url=getattr(r, "url", "")) for r in report.references]
            answer_parts = [report.executive_summary, report.detailed_analysis]
            answer = "\n\n".join(p for p in answer_parts if p)
            plan = plan_presentation(
                topic=report.topic,
                answer=answer,
                sources=sources,
                config=config,
            )
        report_text = "\n".join(filter(None, [
            report.executive_summary, report.introduction,
            "\n".join(report.key_findings), report.detailed_analysis,
            report.evidence_summary, report.conclusion,
        ]))
        chart_specs = list(report.chart_plan or [])
        if not chart_specs:
            chart_specs = auto_generate_charts(report_text, max_charts=8)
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
        if chart_images:
            existing_chart_slides = [s for s in plan.slides if (s.layout or "") == "chart"]
            if len(existing_chart_slides) < len(chart_images):
                from app.tools.auto_chart_generator import generate_kpi_summary, generate_text_insights
                kpis = generate_kpi_summary(chart_specs)
                text_insights = generate_text_insights(chart_specs, report.topic)
                max_slide = max((s.slide_number or 0) for s in plan.slides) if plan.slides else 0
                next_num = max_slide + 1
                kpi_items = []
                if kpis:
                    kpi_items = [
                        f"Highest: {kpis.get('highest', 0):,.2f}",
                        f"Lowest: {kpis.get('lowest', 0):,.2f}",
                        f"Average: {kpis.get('average', 0):,.2f}",
                        f"Data Points: {kpis.get('count', 0)}",
                    ]
                plan.slides.append(PresentationSlide(
                    slide_number=next_num, slide_type="insights",
                    title="Insights & Analytics", layout="numbered_cards",
                    content=kpi_items or ["Key Performance Indicators"],
                    speaker_notes="Overview of key metrics extracted from the data.",
                ))
                next_num += 1
                for idx in sorted(chart_images.keys()):
                    spec = chart_specs[idx] if idx < len(chart_specs) else None
                    source_note = citation_engine.format_concise_source_note(
                        citation_engine.get_source_for_chart(idx, chart_specs)
                    ) if report.references else ""
                    notes = spec.explanation if spec else ""
                    if source_note:
                        notes = f"{source_note}\n\n{notes}" if notes else source_note
                    plan.slides.append(PresentationSlide(
                        slide_number=next_num, slide_type="chart",
                        title=spec.title if spec else f"Chart {idx+1}",
                        layout="chart", chart_reference=idx + 1,
                        purpose=source_note or (spec.explanation if spec else ""),
                        speaker_notes=notes,
                    ))
                    next_num += 1
                if text_insights:
                    plan.slides.append(PresentationSlide(
                        slide_number=next_num, slide_type="insights_findings",
                        title="Key Analytical Findings", layout="numbered_cards",
                        content=[f"{i+1}. {ins[:100]}" for i, ins in enumerate(text_insights[:6])],
                        speaker_notes="Data-driven insights from the analysis.",
                    ))
                    next_num += 1
        refs_text = citation_engine.generate_references_text()
        if refs_text:
            ref_chunks = [refs_text[i:i+5] for i in range(0, len(refs_text), 5)]
            max_slide = max((s.slide_number or 0) for s in plan.slides) if plan.slides else 0
            next_num = max_slide + 1
            for chunk in ref_chunks:
                plan.slides.append(PresentationSlide(
                    slide_number=next_num, slide_type="references",
                    title="References", layout="numbered_cards",
                    content=[r[:100] for r in chunk],
                ))
                next_num += 1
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
                        max_slide = max((s.slide_number or 0) for s in plan.slides) if plan.slides else 0
                        for fc_slide in fc_slides:
                            fc_slide.slide_number = max_slide + 1
                            max_slide += 1
                            plan.slides.append(fc_slide)
                        fc_chart, sc_chart = fe.render_charts(fc_result)
                        if fc_chart:
                            chart_images[len(chart_images)] = fc_chart
                            plan.slides.append(PresentationSlide(
                                slide_number=max_slide + 1, slide_type="chart",
                                title=f"{fc_result.metric_name} Forecast", layout="chart",
                                chart_reference=len(chart_images),
                                purpose="Historical vs Forecast projection",
                                speaker_notes=f"Forecast using {fc_result.model_used}. Scenarios are assumption-based, not predictions.",
                            ))
                            max_slide += 1
                        if sc_chart:
                            chart_images[len(chart_images)] = sc_chart
                            plan.slides.append(PresentationSlide(
                                slide_number=max_slide + 1, slide_type="chart",
                                title=f"{fc_result.metric_name} Scenario Analysis", layout="chart",
                                chart_reference=len(chart_images),
                                purpose="Base, Best, and Worst case scenarios",
                                speaker_notes="Scenarios are assumption-based projections, not predictions.",
                            ))
                            max_slide += 1
        except Exception as fc_err:
            logger.info("Forecast skipped for presentation: %s", fc_err)
        pptx_bytes = render_presentation_from_plan(plan, chart_images=chart_images, image_assets=image_assets)
        quality = check_presentation_quality(plan, pptx_bytes)
        logger.info("Presentation quality: passed=%s, issues=%d", quality.passed, len(quality.issues))
        filename = _sanitize_filename(report.title) + ".pptx"
        return Response(
            content=pptx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except ProviderUnavailableError as e:
        logger.error("Presentation generation failed (provider unavailable): %s", e)
        raise HTTPException(
            status_code=503,
            detail={
                "error": "LLM temporarily unavailable",
                "message": "The AI providers are temporarily unavailable. Please try again shortly.",
                "retryable": True,
            },
        )
    except Exception as e:
        logger.exception("Presentation generation failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail="Presentation generation failed. Please try again.")
