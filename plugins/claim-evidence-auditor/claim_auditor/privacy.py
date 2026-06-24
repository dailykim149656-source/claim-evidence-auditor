from __future__ import annotations

import re
from typing import Final


PII_PATTERNS: Final = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "phone_kr": re.compile(r"\b(?:010|011|016|017|018|019)[-\s]?\d{3,4}[-\s]?\d{4}\b"),
    "rrn_like": re.compile(r"\b\d{6}[-\s]?[1-4]\d{6}\b"),
    "card_like": re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
}


def pii_counts(text: str) -> dict[str, int]:
    return {name: len(pattern.findall(text)) for name, pattern in PII_PATTERNS.items()}


def has_pii(text: str) -> bool:
    return any(count > 0 for count in pii_counts(text).values())
