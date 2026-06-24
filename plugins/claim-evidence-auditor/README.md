# Claim Evidence Auditor

![Claim Evidence Auditor logo](assets/logo.svg)

[한국어 README](README.ko.md)

Claim Evidence Auditor is an open-source Codex plugin for reviewing documents before they are published or shared. It finds weak, unsupported, private, or overconfident claims, compares them with public evidence metadata, and suggests safer rewrites when the evidence is missing or thin.

The CLI writes generated artifacts only to the `--out` directory you choose. Keep local logs, generated outputs, private data, API keys, passwords, and tokens out of the repository.

## Why This Project Started

The starting point was a simple document-quality problem: drafts often contain claims that sound finished before their evidence is ready. That problem gets sharper with AI-assisted writing, because a model can produce fluent statements faster than a reviewer can check them.

This plugin treats claim review as a repeatable workflow:

- extract evidence-sensitive sentences,
- compare them with public-source metadata,
- flag unsupported or absolute wording,
- identify personal-data risk,
- produce a source ledger and safer rewrite suggestions.

The goal is not to replace human judgment. The goal is to make weak evidence visible early enough that a writer can fix the claim, add a source, or lower the wording before publication.

## Detailed Feature Overview

### Claim Extraction

The auditor scans supported input files and extracts claim-like sentences. A sentence is treated as review-worthy when it includes profile keywords or absolute wording such as "always", "never", "guaranteed", or "can solve all".

Supported input formats:

- `.md`
- `.txt`
- `.csv`
- `.json`
- `.jsonl`

### Public Evidence Matching

The plugin compares extracted claims with a source JSONL file. Each source record contains a URL, domain, title, and description. Matching is deterministic and local: the auditor scores overlap between claim terms and source metadata, then records the source IDs that support each claim.

This makes the result easy to inspect. The plugin does not hide its reasoning behind an opaque retrieval service; it writes the exact source IDs used for each claim.

### Claim Risk Classification

Each extracted claim receives a status:

- `SUPPORTED`: enough supplied public evidence overlaps with the claim
- `WEAK`: some evidence exists, but coverage is thin
- `REFERENCE_NEEDED`: no supplied public source matches strongly enough
- `REWRITE_TO_HEDGE`: the wording is more absolute than the evidence supports
- `PRIVATE_OR_PII_RISK`: the text appears to contain personal-data patterns

These statuses are designed for editing decisions. A writer can keep supported claims, add sources for weak claims, research missing references, or rewrite overconfident language.

### Rewrite Suggestions

When a claim is weak, unsupported, or too absolute, the plugin suggests a safer version. It favors hedged language such as "may", "can help", "based on limited public evidence", or "treat as a hypothesis" instead of unsupported certainty.

### Source Ledger

The generated source ledger gives reviewers a compact map of the evidence set:

- source ID
- URL
- domain
- public-fetch status
- title
- description

This is useful when a document needs a traceable source trail before publication.

### Input Audit

The `audit` command summarizes files before evidence matching. It reports character counts, profile keyword hits, and personal-data pattern hits. Use it as a quick preflight before running the full `evidence` command.

### Research Plan And Seed Fetching

The `plan` command turns a profile into a public-source research plan with seed URLs, query ideas, and claim templates. The `fetch` command can fetch metadata for seed URLs and write a `sources.jsonl` file that can be inspected or edited before evidence matching.

### Functional Profiles

Profiles define the domain lens for a review:

- source boundaries
- seed sources
- query suggestions
- claim templates
- preferred source domains
- keywords used for extraction

The included profiles are intentionally generic so the plugin can be reused across different organizations and document types.

## What It Produces

The `evidence` command writes four review artifacts:

- `claim_ledger.json`: machine-readable claim findings and statuses
- `source_ledger.md`: source IDs, URLs, domains, and descriptions
- `annotated_document.md`: claim-by-claim annotations
- `rewrite_suggestions.md`: safer alternatives for risky claims

Claim statuses:

- `SUPPORTED`: two or more public sources overlap with the claim
- `WEAK`: one public source overlaps with the claim
- `REFERENCE_NEEDED`: no supplied public source sufficiently matches
- `REWRITE_TO_HEDGE`: wording is too absolute for the supplied evidence
- `PRIVATE_OR_PII_RISK`: the claim contains a personal-data pattern

## Install As A Local Codex Plugin

From a repository root that contains this plugin under `plugins/claim-evidence-auditor`:

```powershell
codex plugin marketplace add <repo-root>
codex plugin add claim-evidence-auditor@<marketplace-name>
```

Example for a repo-local marketplace named `claim-tools`:

```powershell
codex plugin marketplace add <repo-root>
codex plugin add claim-evidence-auditor@claim-tools
```

Start a new Codex thread after installing so the plugin skill is loaded.

## CLI Quick Start

Run from this plugin root:

```powershell
python claim_auditor/reference_core.py evidence `
  --profile profiles/generic-business.json `
  --inputs examples/generic-business `
  --sources examples/generic-business/sample_sources.jsonl `
  --out work/generic
```

The command reads sample documents and a public-source JSONL file, then writes review artifacts into `work/generic`.

## Full CLI Workflow

```powershell
python claim_auditor/reference_core.py plan --profile profiles/generic-business.json --out work/generic
python claim_auditor/reference_core.py fetch --profile profiles/generic-business.json --out work/generic
python claim_auditor/reference_core.py ledger --profile profiles/generic-business.json --sources examples/generic-business/sample_sources.jsonl --out work/generic
python claim_auditor/reference_core.py audit --profile profiles/generic-business.json --inputs examples/generic-business --out work/generic
python claim_auditor/reference_core.py evidence --profile profiles/generic-business.json --inputs examples/generic-business --sources examples/generic-business/sample_sources.jsonl --out work/generic
```

Command purposes:

- `plan`: creates a public-source research plan from a profile
- `fetch`: fetches metadata for seed URLs
- `ledger`: checks profile claim templates against supplied source domains
- `audit`: summarizes input files, keyword hits, and personal-data patterns
- `evidence`: creates claim findings, source ledger, annotations, and rewrites

## Source JSONL Format

Each line is one public source record:

```json
{"url":"https://www.nist.gov/itl/ai-risk-management-framework","domain":"nist.gov","ok":true,"title":"AI Risk Management Framework","description":"Public guidance for AI risk management."}
```

Recommended fields:

- `url`: public URL
- `domain`: source domain
- `ok`: `true` when the source is publicly reachable and usable
- `title`: short title
- `description`: source summary used for claim matching

## Profiles

The plugin ships with generic functional profiles:

- `generic-business.json`: general business documents
- `support-automation.json`: AI support readiness, escalation, and personal-data masking
- `travel-planning.json`: travel planning, availability constraints, hallucination risk, and content QA
- `risk-controls.json`: internal control, AI/cyber risk, evidence requests, and review readiness

Profiles are plain JSON. Add a profile when your document type has its own source boundaries, claim templates, or keyword set.

## Privacy And Release Hygiene

- Use public, verifiable sources.
- Use synthetic examples for demos.
- Do not process private customer records or secrets unless you have a separate governance process.
- Do not commit `logs/`, generated `work/`, `.codex/`, `.claude/`, `.pytest_cache/`, `__pycache__/`, or `.pyc` files.
- Review generated rewrites manually before publication.

## Development Checks

```powershell
python -m pytest -q
python -m compileall -q plugins/claim-evidence-auditor/claim_auditor tests
python C:\Users\daily\.codex\skills\.system\plugin-creator\scripts\validate_plugin.py plugins\claim-evidence-auditor
```

The tests verify CLI behavior, packaging hygiene, and that the public plugin surface does not include company-specific names or local log artifacts.
