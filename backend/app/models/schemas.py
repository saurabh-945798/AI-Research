from typing import Any, Literal

from pydantic import BaseModel, Field


class GeminiTestRequest(BaseModel):
    prompt: str


class GeminiTestResponse(BaseModel):
    response: str


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)


class ResearchRequest(BaseModel):
    topic: str = Field(..., min_length=1, description="The research topic")
    conversation_history: list[ConversationMessage] = []

    @property
    def trimmed_topic(self) -> str:
        return self.topic.strip()


class ResearchPlan(BaseModel):
    needs_web_search: bool
    search_query: str | None = None
    research_intent: str = ""
    freshness_required: bool = False
    reason: str = ""


class Evidence(BaseModel):
    claim: str
    source_urls: list[str]
    evidence: str


class ResearchEvidence(BaseModel):
    evidence: list[Evidence]


class Source(BaseModel):
    title: str
    url: str


class ResearchResponse(BaseModel):
    answer: str
    used_web_search: bool
    sources: list[Source]


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="The search query")


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]


class ClaimVerification(BaseModel):
    claim: str
    citation_ids: list[int]
    supported: bool
    reason: str


class ResearchVerification(BaseModel):
    claims: list[ClaimVerification]
    overall_supported: bool


class SourceQuality(BaseModel):
    source_id: int
    url: str
    score: float = Field(ge=0.0, le=1.0)
    category: str
    reason: str


class EvidenceConfidence(BaseModel):
    claim: str
    source_ids: list[int]
    score: float = Field(ge=0.0, le=1.0)
    reason: str


class ResearchConfidence(BaseModel):
    overall_score: float = Field(ge=0.0, le=1.0)
    source_quality: list[SourceQuality]
    evidence_confidence: list[EvidenceConfidence]
    reason: str


class RefinementRequest(BaseModel):
    refined_answer: str


class GroundingMetric(BaseModel):
    citation_count: int
    cited_source_count: int
    total_source_count: int
    citation_coverage: float = Field(ge=0.0, le=1.0)
    source_coverage: float = Field(ge=0.0, le=1.0)
    unsupported_claim_ratio: float = Field(ge=0.0, le=1.0)
    grounding_score: float = Field(ge=0.0, le=1.0)


class GroundingAssessment(BaseModel):
    is_grounded: bool
    metrics: GroundingMetric
    issues: list[str]


# ── Report schemas ──────────────────────────────────────────────────────────

ReportSectionType = Literal[
    "executive_summary",
    "introduction",
    "key_findings",
    "detailed_analysis",
    "evidence",
    "conclusion",
    "references",
]


class ReportSection(BaseModel):
    section_type: ReportSectionType
    title: str
    content: str = ""
    items: list[str] = []


class ReferenceEntry(BaseModel):
    title: str
    url: str


class ChartSpec(BaseModel):
    chart_type: str
    title: str
    x_labels: list[str] = []
    values: list[float] = []
    series: list[list[float]] = []
    x_axis_label: str = ""
    y_axis_label: str = ""
    source_reference_ids: list[int] = []
    explanation: str = ""


class ImageSpec(BaseModel):
    query: str
    target_section: str = ""
    source_reference_id: int = -1
    caption: str = ""


class StructuredReport(BaseModel):
    title: str
    subtitle: str = ""
    topic: str = ""
    generated_at: str = ""
    executive_summary: str = ""
    introduction: str = ""
    key_findings: list[str] = []
    detailed_analysis: str = ""
    evidence_summary: str = ""
    conclusion: str = ""
    references: list[ReferenceEntry] = []
    sections: list[ReportSection] = []
    chart_plan: list[ChartSpec] = []
    image_plan: list[ImageSpec] = []


class ReportGenerationRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)
    sources: list[Source] = []
    conversation_history: list[ConversationMessage] = []


class ReportRegenerationRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    answer: str
    sources: list[Source] = []
    section_type: ReportSectionType
    current_sections: list[ReportSection] = []
    conversation_history: list[ConversationMessage] = []


class ReportRegenerationResponse(BaseModel):
    section: ReportSection


class ReportPDFRequest(BaseModel):
    report: StructuredReport


# ── Report configuration (Phase 11) ────────────────────────────────────────

ReportLength = Literal["short", "medium", "detailed"]
ReportStyle = Literal["professional", "academic", "business", "minimal"]
ChartPreference = Literal["automatic", "none", "1-2", "3-5", "as_many_as_useful"]
ImagePreference = Literal["none", "low", "medium", "high"]
CitationStyle = Literal["numbered"]

ReportSectionTypeV2 = Literal[
    "cover",
    "executive_summary",
    "key_findings",
    "introduction",
    "methodology",
    "detailed_analysis",
    "data_visual_insights",
    "evidence",
    "conclusion",
    "references",
]


class VisualPreferences(BaseModel):
    include_images: bool = True
    include_charts: bool = True
    include_methodology: bool = False
    include_research_confidence: bool = False
    include_references: bool = True


class ReportAdvancedOptions(BaseModel):
    font_family: str = "Helvetica"
    accent_color: str = "#2563EB"
    page_size: str = "letter"


class ReportConfiguration(BaseModel):
    length: ReportLength = "medium"
    style: ReportStyle = "professional"
    visual_preferences: VisualPreferences = VisualPreferences()
    chart_preference: ChartPreference = "automatic"
    image_preference: ImagePreference = "low"
    citation_style: CitationStyle = "numbered"
    advanced: ReportAdvancedOptions = ReportAdvancedOptions()


# ── Report plan (Phase 11) ─────────────────────────────────────────────────

class ReportPlanSection(BaseModel):
    section_type: str
    title: str
    purpose: str
    priority: int = Field(ge=1, le=10)
    include: bool = True
    visual_requirements: list[str] = []


class ReportPlan(BaseModel):
    title: str
    subtitle: str = ""
    style: ReportStyle = "professional"
    length: ReportLength = "medium"
    sections: list[ReportPlanSection] = []
    chart_plan: list[ChartSpec] = []
    image_plan: list[ImageSpec] = []


# ── Presentation configuration (Phase 11) ──────────────────────────────────

PresentationSlideCount = Literal[6, 8, 10, 12, 15]
PresentationStyle = Literal["professional", "modern", "academic", "startup", "minimal", "dark"]
PresentationFont = Literal["Inter", "Poppins", "Roboto", "Montserrat"]
AudienceType = Literal["general", "technical", "business", "academic", "investor"]


class PresentationConfiguration(BaseModel):
    slide_count: PresentationSlideCount = 10
    style: PresentationStyle = "professional"
    font: PresentationFont = "Inter"
    accent_color: str = "#4F46E5"
    images: ImagePreference = "low"
    charts: ChartPreference = "automatic"
    include_diagrams: bool = True
    include_speaker_notes: bool = True
    audience: AudienceType = "general"


# ── Presentation plan (Phase 11) ───────────────────────────────────────────

SlideType = Literal[
    "cover",
    "executive_summary",
    "key_findings",
    "market_data",
    "architecture",
    "challenges",
    "comparison",
    "timeline",
    "chart",
    "image",
    "quote",
    "conclusion",
    "references",
    "insights",
    "insights_findings",
    "forecast_overview",
    "forecast_chart",
    "forecast_insights",
    "forecast_recommendations",
]

SlideLayout = Literal[
    "cover",
    "title_content",
    "two_column",
    "numbered_cards",
    "chart",
    "image_text",
    "quote",
    "comparison",
    "timeline",
    "conclusion",
]


class PresentationSlide(BaseModel):
    slide_number: int
    slide_type: SlideType
    title: str
    purpose: str = ""
    layout: SlideLayout = "title_content"
    content: list[str] = []
    visual_type: str = ""
    chart_reference: int = -1
    image_reference: int = -1
    speaker_notes: str = ""


class PresentationPlan(BaseModel):
    title: str
    subtitle: str = ""
    theme: PresentationStyle = "professional"
    audience: AudienceType = "general"
    slides: list[PresentationSlide] = []


class ReportPPTRequest(BaseModel):
    report: StructuredReport
    config: PresentationConfiguration | None = None
    plan: PresentationPlan | None = None


# ── Quality gates (Phase 11) ───────────────────────────────────────────────

class QualityIssue(BaseModel):
    severity: str
    category: str
    message: str
    section: str = ""


class ReportQualityGate(BaseModel):
    passed: bool
    issues: list[QualityIssue] = []


class PresentationQualityGate(BaseModel):
    passed: bool
    issues: list[QualityIssue] = []


# ── Forecast schemas ─────────────────────────────────────────────────────────

ForecastStatus = Literal["success", "insufficient_data", "error"]


class ForecastConfiguration(BaseModel):
    target_metric: str = ""
    date_column: str = ""
    forecast_horizon: int | None = None
    confidence_level: float = 0.80
    enable_scenarios: bool = True
    enable_confidence: bool = True
    source_ids: list[int] = []


class ForecastInput(BaseModel):
    date_labels: list[str]
    values: list[float]
    metric_name: str = "Value"
    config: ForecastConfiguration = ForecastConfiguration()


class ForecastDataPoint(BaseModel):
    label: str
    value: float


class ForecastScenario(BaseModel):
    name: str
    values: list[float] = []
    assumptions: list[str] = []
    growth_adjustment: float = 0.0


class ForecastInsightItem(BaseModel):
    category: str = ""
    title: str = ""
    description: str = ""
    severity: str = "info"


class ForecastOutputSchema(BaseModel):
    status: ForecastStatus = "success"
    forecast_available: bool = False
    metric_name: str = ""
    historical_period: str = ""
    forecast_period: str = ""
    historical_labels: list[str] = []
    historical_values: list[float] = []
    forecast_labels: list[str] = []
    forecast_values: list[float] = []
    model_used: str = ""
    baseline_model: str = ""
    trend_direction: str = ""
    trend_growth_rate: float = 0.0
    trend_cagr: float | None = None
    trend_volatility: float = 0.0
    scenarios: dict[str, ForecastScenario] = {}
    uncertainty_lower: list[float] = []
    uncertainty_upper: list[float] = []
    uncertainty_level: float = 0.80
    validation_metrics: dict[str, Any] = {}
    assumptions: list[str] = []
    limitations: list[str] = []
    insights: list[ForecastInsightItem] = []
    recommendations: list[str] = []
    source_ids: list[int] = []
    reason: str = ""


class ForecastRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    data: ForecastInput
    report: StructuredReport | None = None
