from __future__ import annotations

import csv
import datetime as dt
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Final

from claim_auditor.types import JsonObject, JsonValue

USER_AGENT: Final = "ClaimEvidenceAuditor/0.1 (+public-source-ledger)"


class MetadataParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.title_parts: list[str] = []
        self.meta: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "title":
            self.in_title = True
        if tag.lower() == "meta":
            key = attrs_dict.get("property") or attrs_dict.get("name")
            content = attrs_dict.get("content")
            if key and content:
                self.meta[key.lower()] = html.unescape(content.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join(part.strip() for part in self.title_parts if part.strip()).strip()


def load_profile(path: Path) -> JsonObject:
    with path.open(encoding="utf-8") as profile_file:
        data: JsonObject = json.load(profile_file)
    required = ["company", "slug", "problem", "seed_sources", "query_pack", "claim_templates"]
    missing = [key for key in required if key not in data]
    if missing:
        raise SystemExit(f"profile missing required keys: {', '.join(missing)}")
    return data


def ensure_out(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def domain_of(url: str) -> str:
    return urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")


def read_urls(path: Path | None) -> list[str]:
    if not path or not path.exists():
        return []
    urls: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            urls.append(stripped)
    return urls


def unique_urls(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for url in urls:
        if url not in seen:
            seen.add(url)
            output.append(url)
    return output


def fetch_url(url: str, timeout: int = 20) -> JsonObject:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(1_500_000)
            status = getattr(response, "status", 0)
            content_type = response.headers.get("content-type", "")
            final_url = response.geturl()
    except urllib.error.HTTPError as exc:
        body = exc.read(100_000)
        status = exc.code
        content_type = exc.headers.get("content-type", "") if exc.headers else ""
        final_url = url
    except OSError as exc:
        return failed_record(url, started, str(exc))

    text = body.decode("utf-8", errors="replace")
    parser = MetadataParser()
    try:
        parser.feed(text[:500_000])
    except AssertionError:
        raise
    except (HTMLParseError, UnicodeError):
        pass
    jsonld_types = extract_jsonld_types(text)
    description = (
        parser.meta.get("og:description")
        or parser.meta.get("description")
        or parser.meta.get("twitter:description")
        or ""
    )
    title = parser.meta.get("og:title") or parser.title or ""
    blocked = detect_blocked(status, text)
    return {
        "url": url,
        "domain": domain_of(final_url or url),
        "fetched_at": started,
        "ok": 200 <= status < 300 and not blocked,
        "status": status,
        "error": "blocked_or_auth_required" if blocked else "",
        "title": clean(title),
        "description": clean(description),
        "jsonld_types": jsonld_types,
        "bytes": len(body),
        "content_type": content_type,
        "final_url": final_url,
    }


def failed_record(url: str, fetched_at: str, error: str) -> JsonObject:
    return {
        "url": url,
        "domain": domain_of(url),
        "fetched_at": fetched_at,
        "ok": False,
        "status": 0,
        "error": error,
        "title": "",
        "description": "",
        "jsonld_types": [],
        "bytes": 0,
        "final_url": url,
    }


def detect_blocked(status: int, text: str) -> bool:
    lowered = text.lower()
    markers = [
        "sign in",
        "login",
        "subscribe to read",
        "paywall",
        "captcha",
        "access denied",
        "checking your browser",
        "enable javascript",
    ]
    if status in (401, 402, 403, 407):
        return True
    return any(marker in lowered for marker in markers)


def extract_jsonld_types(text: str) -> list[str]:
    types: list[str] = []
    blocks = re.findall(
        r"<script[^>]+type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    for block in blocks[:20]:
        raw_block = html.unescape(block.strip())
        try:
            data = json.loads(raw_block)
        except json.JSONDecodeError:
            continue
        collect_jsonld_types(data, types)
    return sorted(set(types))


def collect_jsonld_types(value: JsonValue, types: list[str]) -> None:
    if isinstance(value, dict):
        item_type = value.get("@type")
        if isinstance(item_type, str):
            types.append(item_type)
        elif isinstance(item_type, list):
            types.extend(str(item) for item in item_type)
        for child in value.values():
            collect_jsonld_types(child, types)
    elif isinstance(value, list):
        for item in value:
            collect_jsonld_types(item, types)


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def load_sources(path: Path) -> list[JsonObject]:
    records: list[JsonObject] = []
    if not path.exists():
        return records
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def write_source_digest(path: Path, profile: JsonObject, records: list[JsonObject]) -> None:
    lines = [f"# Source Digest: {profile['company']}", ""]
    for idx, record in enumerate(records, 1):
        status = "OK" if record.get("ok") else "CHECK"
        lines.extend(
            [
                f"## S{idx}: {record.get('title') or record['url']}",
                "",
                f"- Status: {status} ({record.get('status')})",
                f"- Domain: {record.get('domain')}",
                f"- URL: {record.get('url')}",
                f"- Final URL: {record.get('final_url')}",
                f"- Bytes: {record.get('bytes')}",
                f"- JSON-LD types: {', '.join(record.get('jsonld_types') or []) or 'none'}",
                f"- Description: {record.get('description') or 'none'}",
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_claim_ledger(path: Path, profile: JsonObject, rows: list[dict[str, str]]) -> None:
    lines = [
        f"# Claim Ledger: {profile['company']}",
        "",
        "| Claim | Risk | Matched Domains | Independent Domains | Primary? | Counter Search | Status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        escaped = {key: escape_md(value) for key, value in row.items()}
        lines.append(
            "| {claim} | {risk} | {preferred_domains_matched} | {independent_ok_domains} | "
            "{primary_or_preferred} | {counter_search} | {status} |".format(**escaped)
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_claim_ledger_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as ledger_file:
        writer = csv.DictWriter(ledger_file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def escape_md(value: str) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


class HTMLParseError(Exception):
    pass
