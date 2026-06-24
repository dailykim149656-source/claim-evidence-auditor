from __future__ import annotations

import json
import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "claim-evidence-auditor"
PROFILES = ("generic-business", "support-automation", "travel-planning", "risk-controls")
FORBIDDEN_BRAND_TERMS = (
    "vendor-specific",
    "legacy-brand",
    "legacy-profile",
    "ax_core",
)
TEXT_SUFFIXES = (".csv", ".json", ".jsonl", ".md", ".py", ".txt")


def run_cli(args: list[str], out: Path) -> None:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    subprocess.run(
        [
            "python",
            "claim_auditor/reference_core.py",
            *args,
            "--out",
            str(out),
        ],
        cwd=PLUGIN,
        env=env,
        check=True,
    )


def test_open_source_plugin_contract_and_cli_smoke(tmp_path: Path) -> None:
    assert (PLUGIN / ".codex-plugin" / "plugin.json").is_file()
    assert (PLUGIN / "skills" / "claim-evidence-auditor" / "SKILL.md").is_file()
    assert (PLUGIN / "README.md").is_file()
    assert (PLUGIN / "LICENSE").is_file()
    assert not (PLUGIN / "logs").exists()
    assert not (PLUGIN / ".claude").exists()
    assert not (PLUGIN / ".codex" / "hooks.json").exists()
    assert not (PLUGIN / "submission.zip").exists()
    assert not list(PLUGIN.rglob("__pycache__"))

    manifest = json.loads((PLUGIN / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "claim-evidence-auditor"
    assert "claim-evidence-auditor" in manifest["description"].lower()

    for module in (
        "__init__.py",
        "commands.py",
        "evidence.py",
        "evidence_report.py",
        "privacy.py",
        "reference_core.py",
        "source_tools.py",
        "types.py",
    ):
        assert (PLUGIN / "claim_auditor" / module).is_file()

    for profile in PROFILES:
        assert (PLUGIN / "profiles" / f"{profile}.json").is_file()
        assert (PLUGIN / "examples" / profile / "sample_document.md").is_file()
        assert (PLUGIN / "examples" / profile / "sample_sources.jsonl").is_file()

    out = tmp_path / "evidence"
    run_cli(
        [
            "evidence",
            "--profile",
            "profiles/generic-business.json",
            "--inputs",
            "examples/generic-business",
            "--sources",
            "examples/generic-business/sample_sources.jsonl",
        ],
        out,
    )
    for artifact in ("claim_ledger.json", "source_ledger.md", "annotated_document.md", "rewrite_suggestions.md"):
        assert (out / artifact).is_file()

    findings = json.loads((out / "claim_ledger.json").read_text(encoding="utf-8"))
    assert findings
    assert all(not finding["claim"].startswith('{"url"') for finding in findings)
    assert {finding["status"] for finding in findings} >= {"SUPPORTED", "REWRITE_TO_HEDGE"}


def test_all_profiles_expose_documented_cli_commands(tmp_path: Path) -> None:
    for profile in PROFILES:
        out = tmp_path / profile
        profile_path = f"profiles/{profile}.json"
        example_dir = f"examples/{profile}"
        source_path = f"examples/{profile}/sample_sources.jsonl"

        run_cli(["plan", "--profile", profile_path], out)
        run_cli(["audit", "--profile", profile_path, "--inputs", example_dir], out)
        run_cli(["ledger", "--profile", profile_path, "--sources", source_path], out)
        run_cli(["evidence", "--profile", profile_path, "--inputs", example_dir, "--sources", source_path], out)

        for artifact in (
            "research-plan.md",
            "input-audit.md",
            "claim-ledger.md",
            "claim-ledger.csv",
            "claim_ledger.json",
            "source_ledger.md",
            "annotated_document.md",
            "rewrite_suggestions.md",
        ):
            assert (out / artifact).is_file()

        findings = json.loads((out / "claim_ledger.json").read_text(encoding="utf-8"))
        assert findings
        assert all(not finding["claim"].startswith('{"url"') for finding in findings)


def test_open_source_plugin_tree_excludes_generated_artifacts() -> None:
    required_files = (
        ".codex-plugin/plugin.json",
        "skills/claim-evidence-auditor/SKILL.md",
        "claim_auditor/reference_core.py",
        "profiles/generic-business.json",
        "examples/generic-business/sample_sources.jsonl",
        "README.md",
        "README.ko.md",
        "assets/logo.svg",
    )
    for relative_path in required_files:
        assert (PLUGIN / relative_path).is_file()

    forbidden_fragments = ("logs", "work", "__pycache__", ".pytest_cache", ".claude")
    for path in PLUGIN.rglob("*"):
        parts = set(path.relative_to(PLUGIN).parts)
        assert not parts.intersection(forbidden_fragments)
        assert path.name != "submission.zip"
        assert path.suffix != ".pyc"


def test_open_source_plugin_has_no_company_or_company_feature_terms() -> None:
    text_files = [
        path
        for path in PLUGIN.rglob("*")
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES
    ]
    assert text_files
    for path in text_files:
        text = path.read_text(encoding="utf-8")
        lowered_text = text.lower()
        lowered_path = str(path.relative_to(PLUGIN)).lower()
        for term in FORBIDDEN_BRAND_TERMS:
            lowered_term = term.lower()
            assert lowered_term not in lowered_path
            assert lowered_term not in lowered_text


def test_fetch_cli_writes_sources_from_local_public_fixture(tmp_path: Path) -> None:
    class FixtureHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = (
                b"<html><head><title>Public evidence source</title>"
                b"<meta name='description' content='Public evidence for AI claim auditing and source ledgers.'>"
                b"</head><body>ok</body></html>"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        profile = tmp_path / "profile.json"
        profile.write_text(
            json.dumps(
                {
                    "company": "Fetch Fixture",
                    "slug": "fetch-fixture",
                    "problem": "Fetch public metadata for claim evidence testing.",
                    "seed_sources": [{"url": f"http://{host}:{port}/source", "why": "local public fixture"}],
                    "query_pack": ["public evidence source ledger"],
                    "claim_templates": [{"claim": "Public evidence can support claim auditing.", "risk": "normal"}],
                }
            ),
            encoding="utf-8",
        )

        run_cli(["fetch", "--profile", str(profile)], tmp_path / "fetch-out")
    finally:
        server.shutdown()
        server.server_close()

    sources_path = tmp_path / "fetch-out" / "sources.jsonl"
    assert sources_path.is_file()
    records = [json.loads(line) for line in sources_path.read_text(encoding="utf-8").splitlines()]
    assert records[0]["ok"] is True
    assert records[0]["title"] == "Public evidence source"
    assert "claim auditing" in records[0]["description"]
    assert not list(PLUGIN.rglob("__pycache__"))
