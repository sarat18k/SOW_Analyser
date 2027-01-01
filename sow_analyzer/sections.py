"""Parse SOW documents into sections and match checklist headers to sections."""

from __future__ import annotations

import re
from difflib import get_close_matches
from typing import Dict, List, Tuple

DEFAULT_HEADER_SYNONYMS: Dict[str, List[str]] = {
    "risk management": ["risks", "risk mgmt", "risk mitigation"],
    "escalation matrix": ["escalation process", "escalation procedure"],
    "payment schedule": ["payment terms", "payment plan"],
    "technical specifications": ["technical details", "specifications"],
    "confidentiality and data protection clauses": ["confidentiality", "data protection"],
}


def extract_sections_from_text(text: str) -> Dict[str, str]:
    """Split document text into sections keyed by heading line."""
    pattern = re.compile(
        r"(^\d+(?:\.\d+)*\.?\s+.+$|^[A-Z][A-Z\s\-&]+$)",
        re.MULTILINE,
    )
    matches = list(pattern.finditer(text))
    sections: Dict[str, str] = {}
    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        title = match.group().strip()
        sections[title] = text[start:end].strip()
    return sections


def find_best_section(
    header: str,
    sections: Dict[str, str],
    synonyms: Dict[str, List[str]] | None = None,
) -> Tuple[str | None, str | None]:
    """Return the best-matching section title and body for a checklist header."""
    header_lower = header.lower().strip()

    for title in sections:
        if header_lower == title.lower().strip():
            return title, sections[title]

    if synonyms and header_lower in synonyms:
        for syn in synonyms[header_lower]:
            for title in sections:
                if syn.lower() in title.lower():
                    return title, sections[title]

    close = get_close_matches(header, list(sections.keys()), n=1, cutoff=0.7)
    if close:
        return close[0], sections[close[0]]

    for title in sections:
        if header_lower in title.lower():
            return title, sections[title]

    return None, None