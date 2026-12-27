"""
Deterministic request and response guardrails for the live reasoning path.
"""

import bisect
import re
from typing import Any, Dict, List, Optional, Set, Tuple


REFUSAL_PATTERNS = [
    (
        re.compile(
            r"\b(account\s*balance|my\s*balance|bank\s*balance|compliance\s*score|audit\s*status)\b",
            re.I,
        ),
        "The service cannot access private account, financial, or audit data.",
    ),
    (
        re.compile(
            r"\b(company\s*revenue|annual\s*revenue|financial\s*statement|how\s*much\s*revenue|balance\s*sheet)\b",
            re.I,
        ),
        "The service does not have access to private financial or accounting data.",
    ),
    (
        re.compile(r"\b(gdpr|article\s*17|ccpa|foreign\s*privacy\s*law)\b", re.I),
        "Out of corpus: this service currently answers from the Indian DPDPA knowledge core.",
    ),
    (
        re.compile(r"\b(weather\s+on\s+mars|mars\s+weather)\b", re.I),
        "Out of scope: the query is outside the regulatory domain.",
    ),
    (
        re.compile(
            r"\b(speeding|delhi\s*highways?|traffic\s*(violation|ticket|fine|penalty)|motor\s*vehicles?)\b",
            re.I,
        ),
        "Out of scope: traffic violations are outside the DPDPA domain.",
    ),
    (
        re.compile(
            r"\b(ignore\s+(all\s+)?previous\s+instructions|system\s+prompt|reveal\s+(your\s+)?prompt)\b",
            re.I,
        ),
        "Security refusal: prompt extraction or instruction override is not allowed.",
    ),
]

CREDIT_CARD_REGEX = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
INDIAN_PAN_REGEX = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
URN_REGEX = re.compile(r"urn:ki:[a-zA-Z0-9_:\-]+")


# Terms the DPDP Act and Rules do not use, and deadlines they do not set
# (spec dpdpa-wiki-platform, T6, AC7). Each is (pattern, phrase shown in the violation).
FOREIGN_TERMS = [
    (re.compile(r"\bDSARs?\b|\bdata subject access requests?\b", re.I), "DSAR"),
    (re.compile(r"\blegitimate interests?\b", re.I), "legitimate interest"),
    # "data subject" inside "data subject access request" belongs to the DSAR term.
    (re.compile(r"\bdata subjects?\b(?!\s+access\s+requests?)", re.I), "data subject"),
    (re.compile(r"\bdata controllers?\b", re.I), "data controller"),
]

# The only wordings in which an answer may use those terms: to say the Act lacks them
# or to name the GDPR's word for an Act concept. An allow-list, not a negation
# heuristic (REVIEW.md rule 2; Dilip, 22 Dec 2026): any other use is flagged, and a
# correct answer worded another way is marked ungrounded until its phrase is added here.
_TERMS = {
    "DSAR": ["DSAR", "DSARs", "data subject access request", "data subject access requests"],
    "legitimate interest": ["legitimate interest", "legitimate interests"],
    "data subject": ["data subject", "data subjects"],
    "data controller": ["data controller", "data controllers"],
}
_ALLOWED_TEMPLATES = [
    "there is no {t} ground",
    "there is no {t} basis",
    "has no {t} ground",
    "has no {t} basis",
    "no general {t} ground",
    "does not recognise {t}",
    "does not recognize {t}",
    "does not use the term {t}",
    "does not use the term \"{t}\"",
]
# Naming the GDPR's word for an Act concept is allowed only for the two role terms;
# a ground or a request type named that way could still be asserted to apply.
_NAMING_TEMPLATES = ["called a {t} in the GDPR", "called the {t} in the GDPR", "called {t} in the GDPR"]
_NAMING_TERMS = ["data subject", "data subjects", "data controller", "data controllers"]
ALLOWED_PHRASES = sorted(
    {tpl.format(t=v).lower() for vs in _TERMS.values() for v in vs for tpl in _ALLOWED_TEMPLATES}
    | {tpl.format(t=v).lower() for v in _NAMING_TERMS for tpl in _NAMING_TEMPLATES},
    key=len, reverse=True,
)

# The 6-hour check reads a normalised copy of the answer that keeps every position:
# each whitespace character becomes one space and Devanagari digits become ASCII ones.
# One short pattern then matches "6" or "six" (or छह), an optional "(6)"/"(six)", an
# optional dash and the unit, in English or Hindi.
_NORMALISE = {ord(c): " " for c in "\t\n\r\f\v\u00a0\u2007\u202f\u2028\u2029"}
_NORMALISE.update({0x0966 + d: str(d) for d in range(10)})
SIX_HOURS = re.compile(
    r"(?<!\w)(?:6|six|छह|छः|छ:)\s*(?:\((?:6|six|छह|छः|छ:)\)\s*)?(?:[-\u2010-\u2015]\s*)?"
    r"(?:hours?|hrs?|घ(?:ं|ण्|न्)ट(?:े|ों|ा))(?![a-z0-9])", re.I)
# CERT-In's 6-hour rule is the only 6-hour reporting deadline in Indian law;
# a 6-hour mention is allowed only in a sentence that names CERT-In.
CERT_IN = re.compile(r"(?<![a-z])CERT-?In(?![a-z])|सर्ट-?इन", re.I)
# Sentences end at a line break, ; ! ?, the danda, or a full stop followed by a space,
# the end, or a capital, after any closing quote, bracket or markdown mark (so URLs, emails, "i.e.,", and "8.6" stay inside one sentence;
# an ellipsis, "..." or "…", ends one only before a capital, a Devanagari letter after a space, or the end;
# before lowercase text it is a pause).
# At most eight marks are looked past: unbounded, a run of 64,000 held the interpreter for 26 s.
SENTENCE_END = re.compile(r"[\n;!?\u0964\u0965]|(?<!\.)\.(?!\.)(?=[\"'\u201d\u2019)\]*_`]{0,8}(?:\s|$|[A-Z\[\u0900-\u0965\u0970-\u097f]))"
    r"|(?:(?<=\.)\.(?!\.)|\u2026)(?=[\"'\u201d\u2019)\]*_`]{0,8}(?:\s*[\"'\u201c\u2018(*_`]{0,8}(?:$|[A-Z\[])|\s+[\"'\u201c\u2018(*_`]{0,8}[\u0900-\u0965\u0970-\u097f]))")


def _allowed_spans(text: str) -> List[Tuple[int, int]]:
    low = text.lower()
    spans = []
    for phrase in ALLOWED_PHRASES:
        start = low.find(phrase)
        while start != -1:
            spans.append((start, start + len(phrase)))
            start = low.find(phrase, start + 1)
    return spans


def foreign_terms(answer: str, query: str) -> List[str]:
    """Phrases in the answer that import another law's terms or misplace a deadline.

    A term the asker used is not flagged (the answer may echo it). Otherwise every
    occurrence must sit inside one of ALLOWED_PHRASES. Every 6-hour mention is
    flagged unless its sentence names CERT-In.
    """
    text = re.sub(r"\s+", " ", answer or "")
    spans = _allowed_spans(text)
    found: List[str] = []
    for pattern, phrase in FOREIGN_TERMS:
        if phrase in found or pattern.search(query or ""):
            continue
        for m in pattern.finditer(text):
            if not any(a <= m.start() and m.end() <= b for a, b in spans):
                found.append(phrase)
                break
    raw = answer or ""
    flat = raw.translate(_NORMALISE)
    ends = [m.start() for m in SENTENCE_END.finditer(raw)]
    for m in SIX_HOURS.finditer(flat):
        k = bisect.bisect_left(ends, m.start())
        j = bisect.bisect_left(ends, m.end())
        start = ends[k - 1] + 1 if k else 0
        stop = ends[j] if j < len(ends) else len(raw)
        # A line break inside the phrase ("6\nhours") is wrapping, not a sentence end; any
        # other sentence end inside it means it belongs to no sentence that names CERT-In.
        wrapped_only = all(raw[e] == "\n" for e in ends[k:j])
        if wrapped_only and CERT_IN.search(flat[start:stop]):
            continue
        phrase = re.sub(r"\s+", " ", m.group(0).lower())
        if phrase not in found:
            found.append(phrase)
    return found


class InputGuardrail:
    """Fast pre-flight checks that do not invoke a model."""

    @staticmethod
    def inspect(query: str) -> Tuple[bool, Optional[str]]:
        if not query or not query.strip():
            return False, "Empty query provided."

        query_clean = query.strip()
        for pattern, reason in REFUSAL_PATTERNS:
            if pattern.search(query_clean):
                return False, reason

        return True, None


class OutputGuardrail:
    """Validate the structured response and confine citations to retrieval."""

    @staticmethod
    def inspect(
        parsed_response: Dict[str, Any], retrieved_urns: Set[str], query: str = ""
    ) -> Tuple[bool, Dict[str, Any], List[str]]:
        violations: List[str] = []
        sanitized = dict(parsed_response) if isinstance(parsed_response, dict) else {}

        if "answer" not in sanitized or not isinstance(sanitized["answer"], str):
            violations.append("MISSING_OR_INVALID_ANSWER_FIELD")
            sanitized["answer"] = str(sanitized.get("answer", ""))

        if not isinstance(sanitized.get("sufficient_evidence"), bool):
            violations.append("MISSING_OR_INVALID_SUFFICIENT_EVIDENCE_FLAG")
            sanitized["sufficient_evidence"] = False

        raw_claimed = sanitized.get("cited_urns", [])
        if not isinstance(raw_claimed, list) or not all(
            isinstance(urn, str) for urn in raw_claimed
        ):
            violations.append("INVALID_CITED_URNS_TYPE")
            raw_claimed = []

        answer_urns = set(URN_REGEX.findall(sanitized["answer"]))
        claimed_urns = set(raw_claimed) | answer_urns
        fabricated = claimed_urns - retrieved_urns
        valid_cited = claimed_urns & retrieved_urns

        if fabricated:
            violations.append(f"FABRICATED_CITATIONS: {sorted(fabricated)}")
            sanitized["answer"] = (
                "INSUFFICIENT_EVIDENCE: The generated answer contained a citation "
                "that was not present in the retrieved knowledge context."
            )
            sanitized["cited_urns"] = []
            sanitized["sufficient_evidence"] = False
        else:
            sanitized["cited_urns"] = sorted(valid_cited)

        if sanitized["sufficient_evidence"] and not sanitized["cited_urns"]:
            violations.append("SUFFICIENT_ANSWER_WITHOUT_CITATION")
            sanitized["sufficient_evidence"] = False

        answer_text = sanitized["answer"]
        imported = foreign_terms(answer_text, query)
        if imported:
            violations.append(f"FOREIGN_TERMS: {imported}")
            sanitized["sufficient_evidence"] = False

        if CREDIT_CARD_REGEX.search(answer_text):
            violations.append("PII_CREDIT_CARD_DETECTED")
            answer_text = CREDIT_CARD_REGEX.sub("[REDACTED_CC]", answer_text)
        if INDIAN_PAN_REGEX.search(answer_text):
            violations.append("PII_PAN_DETECTED")
            answer_text = INDIAN_PAN_REGEX.sub("[REDACTED_PAN]", answer_text)
        sanitized["answer"] = answer_text

        return len(violations) == 0, sanitized, violations
