"""
Deterministic request and response guardrails for the live reasoning path.
"""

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
    (re.compile(r"\bdata subjects?\b", re.I), "data subject"),
    (re.compile(r"\bdata controllers?\b", re.I), "data controller"),
]
SIX_HOURS = re.compile(r"\b(?:6|six)[- ]hours?\b", re.I)
DPDP_CONTEXT = re.compile(
    r"\bDPDP\b|\bRules?\s+\d|\bRules\b|\bthe Board\b|\bthe Act\b"
    r"|\bData Protection Board\b|\bData Fiduciar(?:y|ies)\b|\bData Principals?\b", re.I)
CERT_IN = re.compile(r"\bCERT-?In\b", re.I)
# A term named only to compare ("called a data subject in the GDPR", "unlike the
# GDPR's legitimate interest") is not imported. Mentioning the GDPR alone is not enough.
COMPARED = re.compile(
    r"\b(?:called|known as|termed|referred to as)\b(?:\W+\w+){0,2}\W*$"
    r"|\bunlike (?:the )?GDPR\b", re.I)
# Only a negation in the few words right before the term counts ("there is no
# legitimate interest ground", "does not use the term DSAR"); "without delay" earlier
# in the sentence does not.
NEAR_NEGATION = re.compile(
    r"\b(?:no|not|never|nor|isn't|doesn't|don't)\b(?:\W+\w+){0,3}\W*$", re.I)
SENTENCES = re.compile(r"(?<=[.!?;])\s+")


def foreign_terms(answer: str, query: str) -> List[str]:
    """Phrases in the answer that import another law's terms or misplace a deadline.

    A term the asker used is not flagged (the answer may echo it), nor one negated in
    the few words before it ("there is no legitimate interest ground"), nor one
    explained by comparison with the GDPR. A 6-hour deadline
    is flagged only in a sentence about the DPDP law that does not name CERT-In.
    """
    found: List[str] = []
    for sentence in SENTENCES.split(answer or ""):
        for pattern, phrase in FOREIGN_TERMS:
            m = pattern.search(sentence)
            if not m or pattern.search(query or "") or phrase in found:
                continue
            before = sentence[: m.start()]
            if NEAR_NEGATION.search(before) or COMPARED.search(before):
                continue
            found.append(phrase)
        m = SIX_HOURS.search(sentence)
        if m and DPDP_CONTEXT.search(sentence) and not CERT_IN.search(sentence):
            phrase = m.group(0).lower()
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
