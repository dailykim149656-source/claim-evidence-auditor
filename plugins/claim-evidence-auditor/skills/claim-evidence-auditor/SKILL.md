---
name: claim-evidence-auditor
description: "Audit documents for weak claims, public evidence coverage, privacy risk, and safer rewrites."
---

# Claim Evidence Auditor

Use this skill when the user wants to strengthen a business, product, research, or company memo with public evidence.

## What It Does

- Extracts claim-like sentences from `.md`, `.txt`, `.csv`, `.json`, and `.jsonl` inputs.
- Compares claims with a public-source JSONL ledger.
- Marks each claim as `SUPPORTED`, `WEAK`, `REFERENCE_NEEDED`, `REWRITE_TO_HEDGE`, or `PRIVATE_OR_PII_RISK`.
- Produces `claim_ledger.json`, `source_ledger.md`, `annotated_document.md`, and `rewrite_suggestions.md`.

## Privacy And Source Rules

- Use public, verifiable sources only.
- Do not include private company data, customer data, API keys, passwords, tokens, or real personal data.
- Use synthetic examples for demos.
- Treat generated outputs as drafting aids; verify important claims manually before publication.

## Profiles

Profile files live in `profiles/`:

- `generic-business.json`
- `support-automation.json`
- `travel-planning.json`
- `risk-controls.json`

Use the generic profile for ordinary documents, or a company profile when the document is clearly about that company or domain.

## Commands

From this plugin root:

```powershell
python claim_auditor/reference_core.py plan --profile profiles/generic-business.json --out work/generic
python claim_auditor/reference_core.py fetch --profile profiles/generic-business.json --out work/generic
python claim_auditor/reference_core.py ledger --profile profiles/generic-business.json --sources examples/generic-business/sample_sources.jsonl --out work/generic
python claim_auditor/reference_core.py audit --profile profiles/generic-business.json --inputs examples/generic-business --out work/generic
python claim_auditor/reference_core.py evidence --profile profiles/generic-business.json --inputs examples/generic-business --sources examples/generic-business/sample_sources.jsonl --out work/generic
```

For Codex work, prefer this sequence:

1. Run `audit` on the user-provided draft to find evidence-sensitive claims and privacy risk.
2. Build or supply a public-source JSONL file with `url`, `domain`, `ok`, `title`, and `description` fields.
3. Run `evidence`.
4. Read `claim_ledger.json` and `rewrite_suggestions.md`.
5. Suggest claim-level edits with source IDs and conservative wording.

## Output Guidance

- For `SUPPORTED`, cite the matching source IDs and keep the claim if wording is not too broad.
- For `WEAK`, explain that only one source overlapped and ask for another independent source.
- For `REFERENCE_NEEDED`, suggest targeted search queries from the ledger.
- For `REWRITE_TO_HEDGE`, replace absolute language such as "always", "never", "guaranteed", and "can solve all".
- For `PRIVATE_OR_PII_RISK`, remove or mask personal data before further AI processing.
