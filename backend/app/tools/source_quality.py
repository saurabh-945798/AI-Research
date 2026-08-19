import logging
from urllib.parse import urlparse

from app.models.schemas import Evidence, EvidenceConfidence, ResearchConfidence, SourceQuality

logger = logging.getLogger(__name__)

_OFFICIAL_DOMAINS = {
    "gov", "edu", "mil",
}

_REPUTABLE_MEDIA = {
    "reuters.com", "apnews.com", "nytimes.com", "bbc.com", "bbc.co.uk",
    "washingtonpost.com", "theguardian.com", "economist.com", "ft.com",
    "bloomberg.com", "wsj.com", "cnbc.com", "nature.com", "science.org",
}

_TECH_COMPANIES = {
    "microsoft.com", "google.com", "openai.com", "anthropic.com",
    "meta.com", "facebook.com", "ibm.com", "amazon.com", "aws.amazon.com",
    "apple.com", "nvidia.com", "intel.com", "adobe.com", "salesforce.com",
    "oracle.com", "github.com", "huggingface.co",
}

_ACADEMIC_PLATFORMS = {
    "arxiv.org", "aclanthology.org", "semanticscholar.org",
    "scholar.google.com", "researchgate.net", "ieee.org", "acm.org",
    "springer.com", "nature.com", "sciencedirect.com",
}

_DEVELOPER_PLATFORMS = {
    "dev.to", "stackoverflow.com", "stackexchange.com",
    "gitlab.com", "bitbucket.org", "vercel.app", "netlify.app",
    "replit.com", "glitch.com",
}


def extract_domain(url: str) -> str | None:
    """Extract the registered domain from a URL.

    Returns None for malformed URLs, IP addresses, or localhost.
    """
    if not url or not isinstance(url, str):
        return None
    try:
        parsed = urlparse(url.strip())
        if not parsed.hostname:
            return None
        hostname = parsed.hostname.lower()
        if hostname in ("localhost", "127.0.0.1", "::1"):
            return None
        parts = hostname.split(".")
        if len(parts) < 2:
            return None
        if all(p.isdigit() for p in parts):
            return None
        if len(parts) >= 3 and parts[-2] in (
            "co", "com", "org", "net", "ac", "or", "go", "gob",
            "nic", "edu", "gov",
        ):
            return ".".join(parts[-3:])
        return ".".join(parts[-2:])
    except Exception:
        logger.debug("Failed to extract domain from URL: %s", url)
        return None


def _classify_domain(domain: str) -> tuple[float, str, str]:
    """Return (score, category, reason) for a domain."""
    if not domain:
        return 0.5, "unknown", "Could not extract domain."

    tld = domain.rsplit(".", 1)[-1] if "." in domain else ""

    if tld in _OFFICIAL_DOMAINS:
        return 0.95, "official", f"Official domain (TLD: .{tld})."

    for academic in _ACADEMIC_PLATFORMS:
        if domain == academic or domain.endswith("." + academic):
            return 0.92, "academic", f"Academic/research platform ({academic})."

    for media in _REPUTABLE_MEDIA:
        if domain == media or domain.endswith("." + media):
            return 0.85, "reputable_media", f"Reputable media outlet ({media})."

    for tech in _TECH_COMPANIES:
        if domain == tech or domain.endswith("." + tech):
            return 0.88, "established_technology_company", f"Established technology company ({tech})."

    for dev in _DEVELOPER_PLATFORMS:
        if domain == dev or domain.endswith("." + dev):
            return 0.65, "community", f"Developer platform ({dev})."

    if tld == "org":
        return 0.75, "industry_source", "Organization domain (.org)."

    if tld == "io" or tld == "dev":
        return 0.65, "community", f"Developer-oriented domain (.{tld})."

    if tld == "com":
        return 0.60, "unknown", "Generic commercial domain (.com), unknown organization."

    return 0.55, "unknown", f"Unknown domain (TLD: .{tld})."


def score_sources(normalized_sources: list[dict]) -> list[SourceQuality]:
    """Score each normalized source based on its domain."""
    results: list[SourceQuality] = []
    for idx, source in enumerate(normalized_sources, start=1):
        url = source.get("url", "")
        domain = extract_domain(url)
        score, category, reason = _classify_domain(domain)
        results.append(SourceQuality(
            source_id=idx,
            url=url,
            score=score,
            category=category,
            reason=reason,
        ))
    return results


def _url_to_source_id(
    url: str,
    citation_map: dict[int, dict[str, str]],
) -> int | None:
    """Map a source URL back to its citation ID."""
    for cid, entry in citation_map.items():
        if entry.get("url") == url:
            return cid
    return None


def _unique_domains(urls: list[str]) -> set[str]:
    """Extract unique registered domains from a list of URLs."""
    domains: set[str] = set()
    for url in urls:
        domain = extract_domain(url)
        if domain:
            domains.add(domain)
    return domains


def score_evidence_confidence(
    evidence: list[Evidence],
    citation_map: dict[int, dict[str, str]],
    source_quality: list[SourceQuality],
) -> list[EvidenceConfidence]:
    """Score confidence for each evidence item deterministically."""
    quality_by_id = {sq.source_id: sq.score for sq in source_quality}

    results: list[EvidenceConfidence] = []
    for item in evidence:
        source_ids: list[int] = []
        for url in item.source_urls:
            sid = _url_to_source_id(url, citation_map)
            if sid is not None and sid in quality_by_id:
                source_ids.append(sid)

        if not source_ids:
            score = 0.3
            reason = "No valid source IDs could be mapped."
        else:
            qualities = [quality_by_id[sid] for sid in source_ids]
            avg_quality = sum(qualities) / len(qualities)

            unique_domains = _unique_domains(item.source_urls)
            domain_count = len(unique_domains) if unique_domains else 1
            independence_bonus = min(0.1, (domain_count - 1) * 0.05)

            evidence_bonus = 0.05 if item.evidence and len(item.evidence.strip()) > 20 else 0.0

            score = min(1.0, avg_quality + independence_bonus + evidence_bonus)
            unique_count = len(unique_domains)
            reason = (
                f"Based on {len(source_ids)} source(s) from "
                f"{unique_count} unique domain(s)."
            )

        results.append(EvidenceConfidence(
            claim=item.claim,
            source_ids=source_ids,
            score=round(score, 3),
            reason=reason,
        ))
    return results


def calculate_research_confidence(
    source_quality: list[SourceQuality],
    evidence_confidence: list[EvidenceConfidence],
) -> ResearchConfidence:
    """Calculate overall research confidence from source and evidence scores."""
    if source_quality:
        avg_source = sum(sq.score for sq in source_quality) / len(source_quality)
    else:
        avg_source = 0.5

    if evidence_confidence:
        avg_evidence = sum(ec.score for ec in evidence_confidence) / len(evidence_confidence)
        overall = 0.70 * avg_evidence + 0.30 * avg_source
    else:
        overall = min(0.70, avg_source)

    overall = round(max(0.0, min(1.0, overall)), 3)

    if overall >= 0.85:
        level = "high"
    elif overall >= 0.70:
        level = "moderate"
    elif overall >= 0.50:
        level = "low"
    else:
        level = "very_low"

    if evidence_confidence:
        reason = (
            f"Confidence {level} ({overall:.2f}): "
            f"based on {len(evidence_confidence)} evidence claim(s) "
            f"and {len(source_quality)} source(s)."
        )
    else:
        reason = (
            f"Confidence {level} ({overall:.2f}): "
            f"no evidence claims available, "
            f"based on {len(source_quality)} source(s) only."
        )

    return ResearchConfidence(
        overall_score=overall,
        source_quality=source_quality,
        evidence_confidence=evidence_confidence,
        reason=reason,
    )
