from __future__ import annotations

import argparse
import json
from pathlib import Path

from claim_auditor.evidence import audit_inputs, collect_inputs, filter_evidence_inputs, load_source_records
from claim_auditor.evidence_report import EvidenceReport, write_evidence_outputs
from claim_auditor.privacy import pii_counts
from claim_auditor.source_tools import (
    ensure_out,
    escape_md,
    fetch_url,
    load_profile,
    load_sources,
    read_urls,
    unique_urls,
    write_claim_ledger,
    write_claim_ledger_csv,
    write_source_digest,
)


def command_plan(args: argparse.Namespace) -> None:
    profile = load_profile(Path(args.profile))
    out = Path(args.out)
    ensure_out(out)
    lines = [f"# Research Plan: {profile['company']}", "", f"Problem: {profile['problem']}", ""]
    lines.extend(["## Public-Source Boundaries", ""])
    lines.extend(f"- {item}" for item in profile.get("boundaries", []))
    lines.extend(["", "## Query Pack", ""])
    for idx, query in enumerate(profile["query_pack"], 1):
        lines.append(f"{idx}. {query}")
    lines.extend(["", "## Seed Sources", ""])
    for source in profile["seed_sources"]:
        lines.append(f"- {source['url']} - {source.get('why', '')}")
    lines.extend(["", "## Claim Templates", ""])
    for claim in profile["claim_templates"]:
        lines.append(f"- [{claim.get('risk', 'normal')}] {claim['claim']}")
    (out / "research-plan.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "urls.txt").write_text(
        "\n".join(source["url"] for source in profile["seed_sources"]) + "\n",
        encoding="utf-8",
    )
    print(out / "research-plan.md")


def command_fetch(args: argparse.Namespace) -> None:
    profile = load_profile(Path(args.profile))
    out = Path(args.out)
    ensure_out(out)
    urls = [source["url"] for source in profile["seed_sources"]]
    urls.extend(read_urls(Path(args.urls_file) if args.urls_file else None))
    records = [fetch_url(url) for url in unique_urls(urls)]
    sources_path = out / "sources.jsonl"
    with sources_path.open("w", encoding="utf-8") as source_file:
        for record in records:
            source_file.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    write_source_digest(out / "source-digest.md", profile, records)
    print(sources_path)


def command_ledger(args: argparse.Namespace) -> None:
    profile = load_profile(Path(args.profile))
    out = Path(args.out)
    ensure_out(out)
    records = load_sources(Path(args.sources))
    domains = sorted({record.get("domain", "") for record in records if record.get("ok")})
    rows: list[dict[str, str]] = []
    for claim in profile["claim_templates"]:
        required = set(claim.get("preferred_domains", []))
        matched = sorted(required.intersection(domains))
        primary = "yes" if matched else "no"
        independent_count = len(set(domains))
        if claim.get("risk") == "high":
            status = "verified" if primary == "yes" and independent_count >= 2 else "unresolved"
        else:
            status = "supported" if primary == "yes" or independent_count >= 1 else "unresolved"
        rows.append(
            {
                "claim": claim["claim"],
                "risk": claim.get("risk", "normal"),
                "preferred_domains_matched": ", ".join(matched) or "none",
                "independent_ok_domains": str(independent_count),
                "primary_or_preferred": primary,
                "counter_search": "; ".join(claim.get("counter_queries", [])) or "manual required",
                "status": status,
            }
        )
    write_claim_ledger(out / "claim-ledger.md", profile, rows)
    write_claim_ledger_csv(out / "claim-ledger.csv", rows)
    print(out / "claim-ledger.md")


def command_audit(args: argparse.Namespace) -> None:
    profile = load_profile(Path(args.profile))
    out = Path(args.out)
    ensure_out(out)
    input_paths = collect_inputs([Path(path) for path in args.inputs])
    keywords = profile.get("evidence_keywords", [])
    lines = [f"# Input Audit: {profile['company']}", ""]
    for path in input_paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        keyword_hits = [kw for kw in keywords if kw.lower() in text.lower()]
        pii_hits = pii_counts(text)
        lines.extend(
            [
                f"## {path}",
                "",
                f"- Characters: {len(text)}",
                f"- Keyword hits: {', '.join(keyword_hits) or 'none'}",
                f"- PII pattern hits: {', '.join(f'{key}={value}' for key, value in pii_hits.items() if value) or 'none'}",
                "",
            ]
        )
    (out / "input-audit.md").write_text("\n".join(lines), encoding="utf-8")
    print(out / "input-audit.md")


def command_evidence(args: argparse.Namespace) -> None:
    profile = load_profile(Path(args.profile))
    out = Path(args.out)
    sources_path = Path(args.sources)
    inputs = filter_evidence_inputs(collect_inputs([Path(path) for path in args.inputs]), sources_path)
    sources = load_source_records(sources_path)
    findings = audit_inputs(profile, inputs, sources)
    write_evidence_outputs(out, EvidenceReport(profile, findings, sources))
    print(out / "claim_ledger.json")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit claims against public-source evidence artifacts.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "fetch", "ledger", "audit", "evidence"):
        command = sub.add_parser(name)
        command.add_argument("--profile", required=True)
        command.add_argument("--out", required=True)
        if name == "fetch":
            command.add_argument("--urls-file")
        if name == "ledger":
            command.add_argument("--sources", required=True)
        if name == "audit":
            command.add_argument("--inputs", nargs="+", required=True)
        if name == "evidence":
            command.add_argument("--inputs", nargs="+", required=True)
            command.add_argument("--sources", required=True)
    return parser


def run(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    match args.command:
        case "plan":
            command_plan(args)
        case "fetch":
            command_fetch(args)
        case "ledger":
            command_ledger(args)
        case "audit":
            command_audit(args)
        case "evidence":
            command_evidence(args)
        case unreachable:
            parser.error(f"unknown command: {unreachable}")
    return 0
