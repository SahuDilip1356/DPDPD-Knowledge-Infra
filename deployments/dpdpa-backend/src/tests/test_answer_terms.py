"""T6 (spec dpdpa-wiki-platform, AC7, E7): the answer check flags terms the DPDP law does not use."""

import pytest

from src.reasoning.guardrails import OutputGuardrail, foreign_terms

URN = "urn:ki:in:dpdp:rules:2025:r7"


def _inspect(answer, query="What must we do after a breach?"):
    return OutputGuardrail.inspect(
        {"answer": f"{answer} [{URN}]", "sufficient_evidence": True, "cited_urns": [URN]},
        {URN}, query=query,
    )


@pytest.mark.parametrize("answer, phrase", [
    ("You must answer every DSAR within 30 days.", "DSAR"),
    ("You may process on the basis of legitimate interest.", "legitimate interest"),
    ("The DPDP Rules require you to report a breach within 6 hours.", "6 hours"),
    ("Under Rule 7 the Board must be told within six hours.", "six hours"),
])
def test_imported_or_conflated_terms_are_flagged(answer, phrase):
    ok, sanitized, violations = _inspect(answer)
    assert not ok
    assert sanitized["sufficient_evidence"] is False
    assert any(phrase.lower() in v.lower() for v in violations), violations


@pytest.mark.parametrize("answer, query", [
    ("There is no legitimate interest ground under the DPDP Act.", "Is there a legitimate interest basis?"),
    ("Unlike the GDPR, the Act has no legitimate interest ground.", "What lawful bases exist?"),
    ("A DSAR, as you call it, is a request under Section 11.", "How do I answer a DSAR?"),
    ("CERT-In directions require reporting within 6 hours; Rule 7 sets its own timeline.", "Breach deadlines?"),
    ("Under Rule 7 the Data Fiduciary must inform the Board without delay.", "What must we do after a breach?"),
])
def test_correct_answers_are_not_flagged(answer, query):
    ok, sanitized, violations = _inspect(answer, query)
    assert ok, violations
    assert sanitized["sufficient_evidence"] is True


def test_foreign_terms_lists_each_phrase_once():
    assert foreign_terms("DSAR, DSAR and a data controller.", "") == ["DSAR", "data controller"]
