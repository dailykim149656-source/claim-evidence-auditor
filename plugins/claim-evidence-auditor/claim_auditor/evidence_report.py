from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from claim_auditor.evidence import ClaimFinding, SourceRecord
from claim_auditor.source_tools import escape_md
from claim_auditor.types import JsonObject


def write_evidence_outputs(out: Path, report: EvidenceReport) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "claim_ledger.json").write_text(
        json.dumps([asdict(finding) for finding in report.findings], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_source_ledger(out / "source_ledger.md", report)
    write_annotated_document(out / "annotated_document.md", report)
    write_rewrite_suggestions(out / "rewrite_suggestions.md", report)


@dataclass(frozen=True, slots=True)
class EvidenceReport:
    profile: JsonObject
    findings: list[ClaimFinding]
    sources: list[SourceRecord]


def write_source_ledger(path: Path, report: EvidenceReport) -> None:
    lines = [f"# Source Ledger: {report.profile['company']}", ""]
    for source in report.sources:
        lines.extend(
            [
                f"## {source.source_id}: {source.title or source.url}",
                "",
                f"- URL: {source.url}",
                f"- Domain: {source.domain}",
                f"- Public fetch OK: {'yes' if source.is_public else 'no'}",
                f"- Description: {source.description or 'none'}",
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_annotated_document(path: Path, report: EvidenceReport) -> None:
    lines = [f"# Annotated Document: {report.profile['company']}", ""]
    for finding in report.findings:
        sources = ", ".join(finding.evidence_source_ids) or "no source"
        lines.append(f"- [{finding.status}] {finding.claim} ({sources})")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_rewrite_suggestions(path: Path, report: EvidenceReport) -> None:
    lines = [f"# Rewrite Suggestions: {report.profile['company']}", ""]
    for finding in report.findings:
        if finding.status == "SUPPORTED":
            continue
        lines.extend(
            [
                f"## {finding.claim_id}",
                "",
                f"- Original: {escape_md(finding.claim)}",
                f"- Status: {finding.status}",
                f"- Reason: {finding.reason}",
                f"- safer wording: {escape_md(finding.safer_wording)}",
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")
