from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

from claim_auditor.privacy import has_pii
from claim_auditor.source_tools import domain_of
from claim_auditor.types import JsonObject


EvidenceStatus = Literal["SUPPORTED", "WEAK", "REFERENCE_NEEDED", "REWRITE_TO_HEDGE", "PRIVATE_OR_PII_RISK"]

ABSOLUTE_MARKERS: Final = (
    "all",
    "always",
    "never",
    "guaranteed",
    "100%",
    "without human",
    "every",
    "모든",
    "항상",
    "절대",
    "완전히",
)
SENTENCE_RE: Final = re.compile(r"(?<=[.!?。！？])\s+|\n+")
TOKEN_RE: Final = re.compile(r"[A-Za-z0-9가-힣]+")
GENERATED_ARTIFACT_NAMES: Final = {
    "claim_ledger.json",
    "source_ledger.md",
    "rewrite_suggestions.md",
    "annotated_document.md",
    "claim-ledger.md",
    "claim-ledger.csv",
    "source-digest.md",
    "input-audit.md",
}


@dataclass(frozen=True, slots=True)
class SourceRecord:
    source_id: str
    url: str
    domain: str
    title: str
    description: str
    is_public: bool


@dataclass(frozen=True, slots=True)
class ClaimFinding:
    claim_id: str
    document: str
    claim: str
    status: EvidenceStatus
    risk: str
    evidence_source_ids: tuple[str, ...]
    reason: str
    query_suggestions: tuple[str, ...]
    safer_wording: str


@dataclass(frozen=True, slots=True)
class ClaimContext:
    profile: JsonObject
    document: Path
    sources: list[SourceRecord]
    ordinal: int


def load_source_records(path: Path) -> list[SourceRecord]:
    records: list[SourceRecord] = []
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        raw = json.loads(line)
        url = str(raw.get("url", ""))
        records.append(
            SourceRecord(
                source_id=f"S{index}",
                url=url,
                domain=str(raw.get("domain") or domain_of(url)),
                title=str(raw.get("title") or ""),
                description=str(raw.get("description") or ""),
                is_public=bool(raw.get("ok")),
            )
        )
    return records


def collect_inputs(paths: list[Path]) -> list[Path]:
    output: list[Path] = []
    allowed = {".txt", ".md", ".csv", ".json", ".jsonl"}
    for path in paths:
        if path.is_file() and path.suffix.lower() in allowed:
            output.append(path)
        elif path.is_dir():
            for child in path.rglob("*"):
                if child.is_file() and child.suffix.lower() in allowed:
                    output.append(child)
    return sorted(output)


def filter_evidence_inputs(input_paths: list[Path], sources_path: Path) -> list[Path]:
    source_file = sources_path.resolve()
    return [
        path
        for path in input_paths
        if path.resolve() != source_file and path.name not in GENERATED_ARTIFACT_NAMES
    ]


def audit_inputs(profile: JsonObject, input_paths: list[Path], sources: list[SourceRecord]) -> list[ClaimFinding]:
    findings: list[ClaimFinding] = []
    for document in input_paths:
        text = document.read_text(encoding="utf-8", errors="replace")
        for claim in extract_claims(text, profile):
            context = ClaimContext(profile=profile, document=document, sources=sources, ordinal=len(findings) + 1)
            finding = classify_claim(context, claim)
            findings.append(finding)
    return findings


def extract_claims(text: str, profile: JsonObject) -> list[str]:
    keywords = [str(keyword).lower() for keyword in profile.get("evidence_keywords", [])]
    claims: list[str] = []
    for sentence in SENTENCE_RE.split(text):
        cleaned = " ".join(sentence.split())
        lowered = cleaned.lower()
        if len(cleaned) < 24:
            continue
        keyword_hit = any(keyword in lowered for keyword in keywords)
        absolute_hit = contains_absolute_marker(lowered)
        if keyword_hit or absolute_hit:
            claims.append(cleaned)
    return claims


def classify_claim(context: ClaimContext, claim: str) -> ClaimFinding:
    matched = match_sources(context.profile, claim, context.sources)
    overclaimed = contains_absolute_marker(claim.lower())
    private_risk = has_pii(claim)
    source_ids = tuple(source.source_id for source in matched)
    status = choose_status(private_risk, overclaimed, matched)
    reason = build_reason(status, matched, overclaimed)
    return ClaimFinding(
        claim_id=f"C{context.ordinal}",
        document=str(context.document),
        claim=claim,
        status=status,
        risk="high" if overclaimed else "normal",
        evidence_source_ids=source_ids,
        reason=reason,
        query_suggestions=tuple(build_queries(context.profile, claim)),
        safer_wording=safer_wording(claim, status),
    )


def match_sources(profile: JsonObject, claim: str, sources: list[SourceRecord]) -> list[SourceRecord]:
    claim_tokens = set(tokenize(claim))
    preferred = preferred_domains(profile)
    scored: list[tuple[int, SourceRecord]] = []
    for source in sources:
        if not source.is_public:
            continue
        source_tokens = set(tokenize(f"{source.title} {source.description} {source.domain}"))
        overlap = len(claim_tokens.intersection(source_tokens))
        domain_bonus = 2 if source.domain in preferred else 0
        score = overlap + domain_bonus
        if score >= 3:
            scored.append((score, source))
    return [source for _, source in sorted(scored, key=lambda item: item[0], reverse=True)[:3]]


def choose_status(private_risk: bool, overclaimed: bool, matched: list[SourceRecord]) -> EvidenceStatus:
    if private_risk:
        return "PRIVATE_OR_PII_RISK"
    if overclaimed:
        return "REWRITE_TO_HEDGE"
    if len(matched) >= 2:
        return "SUPPORTED"
    if len(matched) == 1:
        return "WEAK"
    return "REFERENCE_NEEDED"


def build_reason(status: EvidenceStatus, matched: list[SourceRecord], overclaimed: bool) -> str:
    if status == "PRIVATE_OR_PII_RISK":
        return "Private or personal-data pattern found in the claim text."
    if overclaimed:
        return "Absolute wording exceeds the public evidence found."
    if status == "SUPPORTED":
        return "Two or more public sources overlap with the claim."
    if status == "WEAK":
        return "Only one public source overlaps with the claim."
    return "No sufficiently matching public source was supplied."


def build_queries(profile: JsonObject, claim: str) -> list[str]:
    base_queries = [str(query) for query in profile.get("query_pack", [])[:2]]
    company = str(profile.get("company", ""))
    return [*base_queries, f"{company} {claim[:96]} public source"]


def safer_wording(claim: str, status: EvidenceStatus) -> str:
    if status == "SUPPORTED":
        return claim
    if status == "PRIVATE_OR_PII_RISK":
        return "Remove or mask personal data before sending this claim to an AI workflow."
    softened = replace_absolute_markers(claim)
    if status == "WEAK":
        return f"Based on limited public evidence, {softened[0].lower()}{softened[1:]}"
    if status == "REWRITE_TO_HEDGE":
        return f"Public evidence supports a narrower statement: {softened}"
    return f"Treat as a hypothesis until a public source is added: {softened}"


def replace_absolute_markers(claim: str) -> str:
    replacements = {
        " can solve all ": " may help handle some ",
        " without human escalation": " when paired with human escalation rules",
        " always ": " often ",
        " never ": " may not ",
        " guaranteed": " possible",
        "100%": "materially",
    }
    output = claim
    for old, new in replacements.items():
        output = output.replace(old, new)
    return output


def contains_absolute_marker(lowered: str) -> bool:
    return any(marker in lowered for marker in ABSOLUTE_MARKERS)


def tokenize(text: str) -> list[str]:
    stopwords = {"the", "and", "or", "to", "a", "an", "of", "for", "with", "in", "on", "is", "are"}
    return [token.lower() for token in TOKEN_RE.findall(text) if token.lower() not in stopwords]


def preferred_domains(profile: JsonObject) -> set[str]:
    domains: set[str] = set()
    for template in profile.get("claim_templates", []):
        if isinstance(template, dict):
            domains.update(str(domain) for domain in template.get("preferred_domains", []))
    return domains
