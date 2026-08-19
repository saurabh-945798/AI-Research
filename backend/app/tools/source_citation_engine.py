"""Source & Citation Engine — modular source tracking, citation generation, and validation.

Provides:
- Source Registry: unique source IDs, metadata, reliability scoring
- Claim Registry: factual claims mapped to sources
- Citation numbering: consistent [N] references
- Source notes for charts
- References section generation
- Citation validation QA

This module does NOT modify existing chart/image/insight engines.
It integrates as a separate layer on top of existing pipeline outputs.
"""

import re
import logging
from dataclasses import dataclass, field
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


# ── Data Models ──────────────────────────────────────────────────────────────

@dataclass
class SourceEntry:
    source_id: str
    title: str
    url: str = ""
    publisher: str = ""
    source_type: str = "Web Source"
    publication_date: str = ""
    retrieval_date: str = ""
    page: str = ""
    section: str = ""
    reliability: str = "Medium"
    verified: bool = False


@dataclass
class ClaimEntry:
    claim_id: str
    claim: str
    source_ids: list[str] = field(default_factory=list)
    confidence: str = "Medium"
    claim_type: str = "fact"


@dataclass
class CitationResult:
    sources: list[SourceEntry]
    claims: list[ClaimEntry]
    citation_map: dict[str, int]
    references_text: list[str]
    quality_report: dict


# ── Source Registry ──────────────────────────────────────────────────────────

class SourceRegistry:
    """Manages sources with unique IDs and deduplication."""

    def __init__(self):
        self._sources: dict[str, SourceEntry] = {}
        self._url_index: dict[str, str] = {}
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"SRC-{self._counter:03d}"

    def add_source(
        self,
        title: str,
        url: str = "",
        publisher: str = "",
        source_type: str = "Web Source",
        publication_date: str = "",
        reliability: str = "Medium",
    ) -> str:
        normalized_url = self._normalize_url(url)
        if normalized_url and normalized_url in self._url_index:
            return self._url_index[normalized_url]

        source_id = self._next_id()
        entry = SourceEntry(
            source_id=source_id,
            title=title,
            url=url,
            publisher=publisher or self._extract_publisher(url),
            source_type=source_type,
            publication_date=publication_date,
            reliability=reliability or self._assess_reliability(url),
        )
        self._sources[source_id] = entry
        if normalized_url:
            self._url_index[normalized_url] = source_id
        return source_id

    def add_from_reference(self, ref_title: str, ref_url: str) -> str:
        reliability = self._assess_reliability(ref_url)
        source_type = self._classify_source_type(ref_url)
        return self.add_source(
            title=ref_title,
            url=ref_url,
            source_type=source_type,
            reliability=reliability,
        )

    def get_source(self, source_id: str) -> SourceEntry | None:
        return self._sources.get(source_id)

    def get_all(self) -> list[SourceEntry]:
        return list(self._sources.values())

    def get_by_id(self, source_id: str) -> SourceEntry | None:
        return self._sources.get(source_id)

    def _normalize_url(self, url: str) -> str:
        if not url:
            return ""
        url = url.strip().rstrip("/").lower()
        if url.startswith("http://"):
            url = "https://" + url[7:]
        return url

    def _extract_publisher(self, url: str) -> str:
        if not url:
            return ""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.replace("www.", "")
            parts = domain.split(".")
            if len(parts) >= 2:
                return parts[0].capitalize()
        except Exception:
            pass
        return ""

    def _assess_reliability(self, url: str) -> str:
        if not url:
            return "Medium"
        domain = ""
        try:
            domain = urlparse(url).netloc.replace("www.", "").lower()
        except Exception:
            return "Medium"

        high_reliability = [
            "gov", "edu", "org", "un.org", "worldbank.org", "imf.org",
            "oecd.org", "ieee.org", "nature.com", "science.org",
        ]
        medium_reliability = [
            "linkedin.com", "bloomberg.com", "reuters.com", "wsj.com",
            "nytimes.com", "ft.com", "economist.com", "mckinsey.com",
            "gartner.com", "forbes.com", "hbr.org",
        ]

        for pattern in high_reliability:
            if pattern in domain:
                return "High"
        for pattern in medium_reliability:
            if pattern in domain:
                return "Medium"
        return "Low"

    def _classify_source_type(self, url: str) -> str:
        if not url:
            return "User Provided"
        domain = ""
        try:
            domain = urlparse(url).netloc.replace("www.", "").lower()
        except Exception:
            return "Web Source"

        if ".gov" in domain:
            return "Government Source"
        if ".edu" in domain:
            return "Academic Source"
        if any(x in domain for x in ["arxiv.org", "pubmed", "scholar"]):
            return "Research Paper"
        if any(x in domain for x in ["gartner.com", "mckinsey.com", "idc.com", "forrester.com"]):
            return "Industry Report"
        if any(x in domain for x in ["reuters.com", "bloomberg.com", "wsj.com"]):
            return "News Source"
        return "Web Source"


# ── Claim Registry ───────────────────────────────────────────────────────────

class ClaimRegistry:
    """Maps factual claims to sources with confidence levels."""

    def __init__(self):
        self._claims: dict[str, ClaimEntry] = {}
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"CLM-{self._counter:03d}"

    def add_claim(
        self,
        claim: str,
        source_ids: list[str] | None = None,
        confidence: str = "Medium",
        claim_type: str = "fact",
    ) -> str:
        claim_id = self._next_id()
        entry = ClaimEntry(
            claim_id=claim_id,
            claim=claim,
            source_ids=source_ids or [],
            confidence=confidence,
            claim_type=claim_type,
        )
        self._claims[claim_id] = entry
        return claim_id

    def get_all(self) -> list[ClaimEntry]:
        return list(self._claims.values())

    def get_unsupported(self) -> list[ClaimEntry]:
        return [c for c in self._claims.values() if not c.source_ids]


# ── Citation Engine ──────────────────────────────────────────────────────────

class SourceCitationEngine:
    """Main engine: extracts sources, maps claims, generates citations."""

    def __init__(self):
        self.sources = SourceRegistry()
        self.claims = ClaimRegistry()
        self._citation_map: dict[str, int] = {}

    def extract_sources_from_references(self, references: list) -> list[str]:
        source_ids = []
        for ref in references:
            title = getattr(ref, "title", "") or (ref.get("title", "") if isinstance(ref, dict) else "")
            url = getattr(ref, "url", "") or (ref.get("url", "") if isinstance(ref, dict) else "")
            if title or url:
                sid = self.sources.add_from_reference(title, url)
                source_ids.append(sid)
        return source_ids

    def extract_sources_from_text(self, text: str) -> list[str]:
        source_ids = []
        url_pattern = re.compile(r'https?://[^\s\])\>"\']+')
        for match in url_pattern.finditer(text):
            url = match.group(0).rstrip(".,;:)")
            if url not in [s.url for s in self.sources.get_all()]:
                sid = self.sources.add_source(title=f"Web Source: {url[:50]}", url=url)
                source_ids.append(sid)
        return source_ids

    def register_claims_from_findings(self, findings: list[str], source_ids: list[str]) -> list[str]:
        claim_ids = []
        for finding in findings:
            has_number = bool(re.search(r'\d+(?:\.\d+)?\s*(%|billion|million|trillion|x\b)', finding, re.IGNORECASE))
            confidence = "High" if has_number and source_ids else "Medium"
            cid = self.claims.add_claim(
                claim=finding,
                source_ids=source_ids if has_number else [],
                confidence=confidence,
                claim_type="fact" if has_number else "analysis",
            )
            claim_ids.append(cid)
        return claim_ids

    def register_claims_from_text(self, text: str, source_ids: list[str]) -> list[str]:
        claim_ids = []
        sentences = re.split(r'[.!?\n]+', text)
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 20:
                continue
            has_number = bool(re.search(r'\d+(?:\.\d+)?\s*(%|billion|million|trillion|x\b|\d{4})', sent, re.IGNORECASE))
            if has_number:
                cid = self.claims.add_claim(
                    claim=sent[:200],
                    source_ids=source_ids,
                    confidence="High" if source_ids else "Low",
                    claim_type="fact",
                )
                claim_ids.append(cid)
        return claim_ids

    def build_citation_map(self) -> dict[str, int]:
        all_source_ids = set()
        for claim in self.claims.get_all():
            all_source_ids.update(claim.source_ids)
        for source in self.sources.get_all():
            if source.source_id in all_source_ids:
                continue

        sorted_ids = sorted(all_source_ids)
        self._citation_map = {sid: i + 1 for i, sid in enumerate(sorted_ids)}

        for source in self.sources.get_all():
            if source.source_id not in self._citation_map:
                self._citation_map[source.source_id] = len(self._citation_map) + 1

        return self._citation_map

    def get_citation_number(self, source_id: str) -> int:
        return self._citation_map.get(source_id, 0)

    def format_citation(self, source_id: str) -> str:
        num = self.get_citation_number(source_id)
        source = self.sources.get_source(source_id)
        if not source:
            return f"[{num}]" if num else ""
        return f"[{num}]"

    def format_source_note(self, source_ids: list[str]) -> str:
        if not source_ids:
            return ""
        nums = sorted(set(self._citation_map.get(sid, 0) for sid in source_ids if self._citation_map.get(sid, 0)))
        if not nums:
            return ""
        return "Source: " + ", ".join(f"[{n}]" for n in nums)

    def format_concise_source_note(self, source_ids: list[str]) -> str:
        parts = []
        for sid in source_ids:
            source = self.sources.get_source(sid)
            if source:
                publisher = source.publisher or source.title[:30]
                parts.append(publisher)
        if not parts:
            return ""
        return "Sources: " + "; ".join(dict.fromkeys(parts))

    def generate_references_text(self) -> list[str]:
        self.build_citation_map()
        refs = []
        used_ids = set()
        for claim in self.claims.get_all():
            used_ids.update(claim.source_ids)

        sorted_sources = sorted(
            self.sources.get_all(),
            key=lambda s: self._citation_map.get(s.source_id, 999),
        )
        for source in sorted_sources:
            num = self._citation_map.get(source.source_id, 0)
            parts = [f"[{num}]"]
            if source.publisher:
                parts.append(f"{source.publisher}.")
            parts.append(f"{source.title}.")
            if source.publication_date:
                parts.append(f"{source.publication_date}.")
            if source.url:
                parts.append(f"{source.url}")
            refs.append(" ".join(parts))
        return refs

    def generate_references_section(self) -> str:
        refs = self.generate_references_text()
        if not refs:
            return "No external sources referenced."
        return "## References\n\n" + "\n\n".join(refs)

    def get_source_for_chart(self, chart_index: int, chart_specs: list) -> list[str]:
        if chart_index < len(chart_specs):
            spec = chart_specs[chart_index]
            ref_ids = getattr(spec, "source_reference_ids", [])
            return [f"SRC-{rid:03d}" for rid in ref_ids if rid > 0]
        return []

    def validate(self) -> dict:
        total_claims = len(self.claims.get_all())
        unsupported = len(self.claims.get_unsupported())
        total_sources = len(self.sources.get_all())

        claims_with_sources = sum(1 for c in self.claims.get_all() if c.source_ids)
        claim_coverage = claims_with_sources / total_claims if total_claims > 0 else 0

        referenced_source_ids = set()
        for claim in self.claims.get_all():
            referenced_source_ids.update(claim.source_ids)
        source_coverage = len(referenced_source_ids) / total_sources if total_sources > 0 else 0

        nums = list(self._citation_map.values())
        citation_consistent = len(nums) == len(set(nums))

        return {
            "total_sources": total_sources,
            "total_claims": total_claims,
            "unsupported_claims": unsupported,
            "claim_coverage": round(claim_coverage, 2),
            "source_coverage": round(source_coverage, 2),
            "citation_consistent": citation_consistent,
            "issues": self._find_issues(),
        }

    def _find_issues(self) -> list[str]:
        issues = []
        unsupported = self.claims.get_unsupported()
        for c in unsupported[:5]:
            issues.append(f"Unsupported claim: {c.claim[:60]}...")
        used_ids = set()
        for claim in self.claims.get_all():
            used_ids.update(claim.source_ids)
        for source in self.sources.get_all():
            if source.source_id not in used_ids:
                issues.append(f"Unused source: {source.source_id} ({source.title[:40]})")
        return issues


# ── Convenience Functions ────────────────────────────────────────────────────

def build_citations_for_report(
    topic: str,
    answer: str,
    references: list,
    key_findings: list[str] | None = None,
    executive_summary: str = "",
    conclusion: str = "",
) -> SourceCitationEngine:
    engine = SourceCitationEngine()

    source_ids = engine.extract_sources_from_references(references)
    answer_source_ids = engine.extract_sources_from_text(answer)
    all_source_ids = list(dict.fromkeys(source_ids + answer_source_ids))

    if key_findings:
        engine.register_claims_from_findings(key_findings, all_source_ids)
    if executive_summary:
        engine.register_claims_from_text(executive_summary, all_source_ids)
    if conclusion:
        engine.register_claims_from_text(conclusion, all_source_ids)

    engine.build_citation_map()
    return engine
