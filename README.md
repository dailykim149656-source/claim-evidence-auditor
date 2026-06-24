# Claim Evidence Auditor

![Claim Evidence Auditor logo](plugins/claim-evidence-auditor/assets/logo.svg)

[한국어 README](README.ko.md)

Claim Evidence Auditor is an open-source Codex plugin that reviews business documents for weak, unsupported, private, or overconfident claims.

The publishable plugin lives in [`plugins/claim-evidence-auditor`](plugins/claim-evidence-auditor). The surrounding workspace may contain local experiments, tests, or private run artifacts; `.gitignore` is configured so those are not part of a public release.

## Why This Exists

This project started from a common writing problem: AI-assisted drafts often sound confident before the evidence is ready. A sentence may be useful, but still needs a public source, a narrower wording, or a privacy check before it belongs in a memo, proposal, README, or product document.

Claim Evidence Auditor turns that review into a repeatable Codex workflow. It extracts evidence-sensitive claims, compares them with public-source metadata, and produces a claim ledger plus safer rewrite suggestions.

## Feature Overview

Claim Evidence Auditor works like a lightweight evidence linter for documents:

- Claim extraction: finds sentences that mention evidence-sensitive topics or use absolute wording.
- Evidence matching: compares each claim with supplied public-source metadata.
- Risk labeling: marks claims as supported, weak, reference-needed, overconfident, or privacy-sensitive.
- Source ledger generation: turns source metadata into a reviewable list of URLs, domains, titles, and descriptions.
- Rewrite suggestions: proposes safer wording when a claim is too broad or insufficiently sourced.
- Functional profiles: ships with reusable profiles for general business writing, support automation, travel planning, and risk/control reviews.
- Local-first CLI: runs without a hosted service and writes artifacts only to the output directory you choose.

## Quick Start

```powershell
cd plugins\claim-evidence-auditor
python claim_auditor\reference_core.py evidence `
  --profile profiles\generic-business.json `
  --inputs examples\generic-business `
  --sources examples\generic-business\sample_sources.jsonl `
  --out work\generic
```

Read the full usage guide in [`plugins/claim-evidence-auditor/README.md`](plugins/claim-evidence-auditor/README.md).

## Public Release Checklist

- Keep `logs/`, `.codex/`, `.claude/`, `submissions/`, and local `work/` outputs out of Git.
- Publish the plugin root, not local run artifacts.
- Do not include API keys, customer data, private documents, or generated chat logs.
- Run `python -m pytest -q` before cutting a release.
