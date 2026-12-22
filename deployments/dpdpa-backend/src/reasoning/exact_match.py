"""
Exact provision matching (spec dpdpa-wiki-platform, T2, AC3).

Finds the DPDP Act sections and DPDP Rules a question names ("Section 8(6)", "sec 8",
"s. 8", "Rule 7", "R7", "rule 7(2)", "धारा 8", "नियम 7") and returns their labels
("S8", "R7") in order of first mention. Only labels the store holds are returned.

A question that names another statute (the IT Act, its section 43A, CERT-In, the
Companies Act and the like) returns nothing: "Section 43" there is not the DPDP Act's.
"""

import re
from typing import Iterable, List

# Another statute or regulator named anywhere in the question switches matching off.
OTHER_STATUTE = re.compile(
    r"\b(?:IT|Information\s+Technology|Companies|Contract|Consumer\s+Protection|"
    r"Telecommunications?|Evidence|Right\s+to\s+Information|RTI)\s+Act\b"
    r"|\b43A\b|\bCERT-?In\b|\bIPC\b|\bBNS\b|\bBNSS\b|\bCrPC\b|\bGDPR\b",
    re.IGNORECASE,
)

# "Section 8(6)", "Sections 8 and 9", "sec 8", "s. 8", "धारा 8"
SECTION = re.compile(
    r"(?:\bsections?\b|\bsecs?\.?|\bs\.\s?|धारा)\s*(\d{1,2})(?:\s*\(\d+\))?"
    r"((?:\s*(?:,|and|&)\s*\d{1,2}(?:\s*\(\d+\))?)*)",
    re.IGNORECASE,
)
# "Rule 7", "rules 7 and 13", "rule 7(2)", "नियम 7"
RULE = re.compile(
    r"(?:\brules?\b|नियम)\s*(\d{1,2})(?:\s*\(\d+\))?"
    r"((?:\s*(?:,|and|&)\s*\d{1,2}(?:\s*\(\d+\))?)*)",
    re.IGNORECASE,
)
# Bare labels: "S8", "R7" (upper case, no letters or digits around them)
BARE = re.compile(r"(?<![A-Za-z0-9])([SR])(\d{1,2})(?![A-Za-z0-9])")


def _hits(query: str):
    """(position, label) for every provision the query names."""
    for pattern, prefix in ((SECTION, "S"), (RULE, "R")):
        for m in pattern.finditer(query):
            yield m.start(), f"{prefix}{int(m.group(1))}"
            for n in re.findall(r"\d{1,2}", re.sub(r"\(\d+\)", "", m.group(2) or "")):
                yield m.start(2), f"{prefix}{int(n)}"
    for m in BARE.finditer(query):
        yield m.start(), f"{m.group(1)}{int(m.group(2))}"


def find_provisions(query: str, known_labels: Iterable[str]) -> List[str]:
    """Labels of the DPDP provisions the query names, in order of first mention."""
    if not query or OTHER_STATUTE.search(query):
        return []
    known = set(known_labels)
    out: List[str] = []
    for _, label in sorted(_hits(query), key=lambda h: h[0]):
        if label in known and label not in out:
            out.append(label)
    return out
