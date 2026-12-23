"""
Exact provision matching (spec dpdpa-wiki-platform, T2, AC3).

Finds the DPDP Act sections and DPDP Rules a question names ("Section 8(6)", "sec 8",
"s. 8", "s8", "Rule 7", "R7", "R 7", "rule 7(2)", "धारा 8", "नियम 7") and returns their
labels ("S8", "R7") in order of first mention. Only labels the store holds are returned.

A reference in the same clause as another statute or regulator (the IT Act or IT Rules,
SPDI, Aadhaar, CERT-In, the GDPR, the Companies Act and the like) is dropped: "Section 43"
there is not the DPDP Act's. A DPDP reference in another clause of the same question
still counts ("the IT Act; Section 8" finds S8).
"""

import re
from typing import Iterable, List, Tuple

OTHER_STATUTE = re.compile(
    r"\b(?:IT|Information\s+Technology|Companies|Contract|Consumer\s+Protection|"
    r"Telecommunications?|Evidence|Right\s+to\s+Information|RTI|Aadhaar)\s+(?:Act|Rules)\b"
    r"|\bSPDI\b|\bAadhaar\b|\b43A\b|\bCERT-?In\b|\bIPC\b|\bBNSS?\b|\bCrPC\b|\bGDPR\b"
    # The same laws named in Hindi: IT Act, Aadhaar, Companies Act, CERT-In, Contract Act
    r"|सूचना\s*प्रौद्योगिकी|आईटी\s*(?:अधिनियम|नियम)|आधार[\s-]*(?:\([^)]{0,200}\)\s*)?(?:अधिनियम|एक्ट|ऐक्ट|कानून|कार्ड|संख्या|नंबर|नम्बर|डेटा|प्राधिकरण|प्रमाणीकरण)|आधार[\s-]*(?:\([^)]{0,200}\)\s*)?नियम(?:ों)?\s*(?:के\s*नियम\s*)?\d|यूआईडीएआई|\bUIDAI\b|कंपनी\s*अधिनियम|सर्ट-?इन|संविदा\s*अधिनियम",
    re.IGNORECASE,
)
# A clause ends at ; ! ? । (the Hindi danda) or a full stop followed by a capital (not "s. 8"). Commas do
# not end one: "Sections 43, 44 of the IT Act" is all about the IT Act.
CLAUSE_END = re.compile(r"[;!?।]|\.(?=\s+[A-Z])")

NUM = r"(\d{1,2})(?!\d)(?:\s*\(\d+\))?"
LIST = r"((?:\s*(?:,\s*(?:and|&|और)|,|and|&|और)\s*\d{1,2}(?!\d)(?:\s*\(\d+\))?)*)"
SECTION = re.compile(r"(?:\bsections?\b|\bsecs?\.?|\bs\.\s?|धारा)\s*" + NUM + LIST, re.IGNORECASE)
RULE = re.compile(r"(?:\brules?\b|नियम)\s*" + NUM + LIST, re.IGNORECASE)
# Bare labels: "S8", "s8", "R7", "R 7" (a space only after a capital; not after an
# apostrophe, so "it's 3 days" is not Section 3)
BARE = re.compile(r"(?<![A-Za-z0-9'’])(?:([SR])\s?|([sr]))(\d{1,2})(?![A-Za-z0-9])")


def _hits(query: str):
    """(position, label) for every provision the query names."""
    for pattern, prefix in ((SECTION, "S"), (RULE, "R")):
        for m in pattern.finditer(query):
            yield m.start(), f"{prefix}{int(m.group(1))}"
            tail = re.sub(r"\(\d+\)", "", m.group(2) or "")
            for n in re.findall(r"\d{1,2}", tail):
                yield m.start(2), f"{prefix}{int(n)}"
    for m in BARE.finditer(query):
        letter = (m.group(1) or m.group(2)).upper()
        yield m.start(), f"{letter}{int(m.group(3))}"


def _clauses(query: str) -> List[Tuple[int, int]]:
    spans, start = [], 0
    for m in CLAUSE_END.finditer(query):
        spans.append((start, m.end()))
        start = m.end()
    spans.append((start, len(query)))
    return spans


def find_provisions(query: str, known_labels: Iterable[str]) -> List[str]:
    """Labels of the DPDP provisions the query names, in order of first mention."""
    if not query:
        return []
    foreign = [(a, b) for a, b in _clauses(query) if OTHER_STATUTE.search(query[a:b])]
    known = set(known_labels)
    out: List[str] = []
    for pos, label in sorted(_hits(query), key=lambda h: h[0]):
        if any(a <= pos < b for a, b in foreign):
            continue
        if label in known and label not in out:
            out.append(label)
    return out
