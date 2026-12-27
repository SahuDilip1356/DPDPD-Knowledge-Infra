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


# Round-1 review (F2, F3, F4, appendix)
@pytest.mark.parametrize("answer, phrase", [
    ("Without delay, you must answer every DSAR you receive.", "DSAR"),
    ("If you do not have consent, rely on legitimate interest.", "legitimate interest"),
    ("Notify the Data Protection Board within 6 hours.", "6 hours"),
    ("A Data Fiduciary has six hours to report a breach.", "six hours"),
])
def test_round_one_must_flag(answer, phrase):
    ok, _sanitized, violations = _inspect(answer)
    assert not ok
    assert any(phrase.lower() in v.lower() for v in violations), violations


@pytest.mark.parametrize("answer", [
    "CERT-In directions require reporting within 6 hours, while Rule 7 sets its own timeline.",
    "The Data Principal (called a data subject in the GDPR) has rights under Section 11.",
    "The Act does not use the term legitimate interest.",
])
def test_round_one_must_not_flag(answer):
    ok, _sanitized, violations = _inspect(answer, "Breach and rights questions")
    assert ok, violations


def test_naming_the_gdpr_does_not_excuse_the_term():
    ok, _s, violations = _inspect("Under the GDPR and the DPDP Act you may use legitimate interest.")
    assert not ok and any("legitimate interest" in v for v in violations)


# Round-2 review N3: the term check is an allow-list of exact phrases (Dilip, 22 Dec).
@pytest.mark.parametrize("answer, phrase", [
    ("Not only consent but legitimate interest is a valid ground.", "legitimate interest"),
    ("No problem: rely on legitimate interest.", "legitimate interest"),
    ("Do not forget legitimate interest.", "legitimate interest"),
    ("You need not obtain consent, legitimate interest covers it.", "legitimate interest"),
    ("It doesn't matter, legitimate interest applies.", "legitimate interest"),
    ("If not sure, file a DSAR.", "DSAR"),
    ("This is known as legitimate interest, which you may rely on.", "legitimate interest"),
    ("Unlike GDPR, you may rely on legitimate interest under the Act.", "legitimate interest"),
])
def test_round_two_escapes_are_flagged(answer, phrase):
    ok, _s, violations = _inspect(answer)
    assert not ok
    assert any(phrase.lower() in v.lower() for v in violations), violations


def test_every_occurrence_needs_its_own_allowed_phrase():
    answer = "There is no legitimate interest ground. Still, rely on legitimate interest."
    ok, _s, violations = _inspect(answer)
    assert not ok and any("legitimate interest" in v for v in violations)


# Round-3 review R3-1: naming the GDPR's term is not an allowed use of it.
@pytest.mark.parametrize("answer", [
    "You may rely on the GDPR's legitimate interest under the DPDP Act.",
    "The GDPR's legitimate interest ground applies here too.",
])
def test_round_three_gdpr_possessive_is_flagged(answer):
    ok, _s, violations = _inspect(answer)
    assert not ok and any("legitimate interest" in v for v in violations)


# PR #30 Bugbot
@pytest.mark.parametrize("answer, query", [
    ("The Act does not use the term data subjects.", "Who are the people?"),
    ("The Act does not use the term data controllers.", "Who decides?"),
    ("The Act does not use the term DSARs.", "Access rights?"),
    ("A data subject access request, as you put it, is a request under Section 11.", "How do I handle a DSAR?"),
])
def test_bugbot_must_not_flag(answer, query):
    ok, _s, violations = _inspect(answer, query)
    assert ok, violations


@pytest.mark.parametrize("answer, phrase", [
    ("What the GDPR calls a legitimate interest is a valid ground under the DPDP Act.", "legitimate interest"),
    ("You can rely on what the GDPR calls a legitimate interest.", "legitimate interest"),
])
def test_bugbot_must_flag(answer, phrase):
    ok, _s, violations = _inspect(answer)
    assert not ok and any(phrase in v for v in violations), violations


# Confirmation review N1: "called {t} in the GDPR" only for the role terms
@pytest.mark.parametrize("answer, phrase", [
    ("Under the DPDP Act you may rely on what is called legitimate interest in the GDPR.", "legitimate interest"),
    ("Under the DPDP Act, handle what is called DSAR in the GDPR within 30 days.", "DSAR"),
])
def test_confirmation_review_naming_flagged(answer, phrase):
    ok, _s, violations = _inspect(answer)
    assert not ok and any(phrase in v for v in violations), violations


def test_confirmation_review_role_naming_allowed():
    ok, _s, violations = _inspect("A Data Principal is what is called data subject in the GDPR.", "Who is a Data Principal?")
    assert ok, violations


# Dilip's call (2026-12-23): a 6-hour mention is flagged unless its sentence names CERT-In.
@pytest.mark.parametrize("answer", [
    "The Digital Personal Data Protection Rules, 2025 require notice to affected users within 6 hours.",
    "The Rules require breach intimation within six hours.",
    "Rules 7 and 8 require breach intimation within six hours.",
    "Rule 7 does not set a 6-hour deadline for intimation, but the detailed report must reach the Board within 6 hours.",
    "As under the IT Rules, the DPDP Rules require notice to the Board within 6 hours.",
    "The DPDP Act, which amends the Information Technology Act, requires breach reports within 6 hours.",
    "The IT Rules require a report within 6 hours.",
    "The DPDP Rules do not set a 6-hour deadline; Rule 7 asks for intimation without delay.",
])
def test_six_hours_without_cert_in_is_flagged(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert not ok and any("hour" in v for v in violations), violations


@pytest.mark.parametrize("answer", [
    "The 6-hour reporting rule is CERT-In's, not the DPDP Rules'.",
    "CERT-In directions require reporting within six hours, while Rule 7 sets its own timeline.",
])
def test_six_hours_with_cert_in_passes(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert ok, violations


# Review of a69fa3a: R1 (sentence split) and R2 (6-hour wordings)
@pytest.mark.parametrize("answer", [
    "- CERT-In: report cyber incidents\n- DPDP Rules: notify the Board within 6 hours",
    "CERT-In timelines differ। DPDP नियम 6 hours में सूचना मांगते हैं।",
    "Report to CERT-In promptly.The DPDP Rules require notice within 6 hours.",
    "The DPDP Rules require notice within six (6) hours.",
    "Notify the Board within 6 hrs.",
    "Notify the Board within 6hours.",
    "Notify the Board within a 6\u2011hour window.",
    "Notify the Board within a 6\u2013hour window.",
    "बोर्ड को 6 घंटे में सूचना दें।",
    "बोर्ड को छह घंटे में सूचना दें।",
])
def test_review_a69fa3a_six_hours_flagged(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert not ok and violations, violations


@pytest.mark.parametrize("answer", [
    "सर्ट-इन के निर्देश 6 hours की सीमा रखते हैं।",
    "Notify within 72 hours; 16 hours or 36 hours are not deadlines here.",
    "Section 8.6 needs reasonable safeguards; report as Rule 7 says.",
])
def test_review_a69fa3a_not_flagged(answer):
    ok, _s, violations = _inspect(answer, "Breach deadlines?")
    assert ok, violations


# Normalise, then match (Dilip, 2026-12-23): review of fc6993b and Bugbot
@pytest.mark.parametrize("answer", [
    "Under the DPDP Rules, notify the Board within 6\nhours.",
    "Notify the Board within six (6)\nhours.",
    "बोर्ड को 6\nघंटे में सूचना दें।",
    "बोर्ड को 6 घंटों के भीतर सूचना दें।",
    "बोर्ड को छह घंटों में सूचना दें।",
    "बोर्ड को 6 घण्टे में सूचना दें।",
    "बोर्ड को ६ घंटे में सूचना दें।",
    "Notify the Board within 6 (six) hours.",
    "Notify the Board within six\u00a0hours.",
    "CERT-In is separate.\nThe DPDP Rules: 6 hours.",
])
def test_normalised_six_hours_flagged(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert not ok and violations, violations


@pytest.mark.parametrize("answer", [
    "Report to CERT-In (see incident@cert-in.org.in) within 6 hours.",
    "Report to CERT-In at www.cert-in.org.in within 6 hours.",
    "CERT-In, i.e., the national agency, requires reporting within 6 hours.",
    "CERT-In...requires reporting within 6 hours.",
    "सर्ट-इन के निर्देश 6 घंटों की सीमा रखते हैं।",
    "Notify within 72 hours; 16 hours, 26 hours, 36 hours and 6 hourly checks are not deadlines here.",
    "बोर्ड को 16 घंटे या १६ घंटे नहीं, बिना देरी सूचना दें।",
])
def test_normalised_not_flagged(answer):
    ok, _s, violations = _inspect(answer, "Breach deadlines?")
    assert ok, violations


# Review of 07ed509: R1 closing marks, R2 CERT-In inside a word, R3 joined Hindi postposition
@pytest.mark.parametrize("answer", [
    "Report cyber incidents to CERT-In.** DPDP Rules:** notify the Board within 6 hours.",
    'Report incidents to "CERT-In." The DPDP Rules require notice within 6 hours.',
    "Report to CERT-In (as directed.) The DPDP Rules require notice within 6 hours.",
    "Report to CERT-In.[1] The DPDP Rules require notice within 6 hours.",
    "Within 6 hours, disconcerting as that is, the DPDP Rules require Board notice.",
    "बोर्ड को 6 घंटेके भीतर सूचना दें।",
    "CERT-In के लिए अलग नियम हैं॥ DPDP नियम 6 घंटे में सूचना मांगते हैं।",
])
def test_review_07ed509_flagged(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert not ok and violations, violations


@pytest.mark.parametrize("answer", [
    "Report to CERT-In at cert-in.org.in within 6 hours.",
    "CERT-Inको 6 घंटे में सूचना दें।",
    "Notify within 16 hours or run 6 hourly checks.",
])
def test_review_07ed509_not_flagged(answer):
    ok, _s, violations = _inspect(answer, "Breach deadlines?")
    assert ok, violations


# Bugbot on 07ed509: a full stop before a tab or a non-breaking space ends a sentence
@pytest.mark.parametrize("answer", [
    "Report to CERT-In.\tThe DPDP Rules require notice within 6 hours.",
    "Report to CERT-In.\u00a0the DPDP Rules require notice within 6 hours.",
])
def test_stop_before_tab_or_nbsp_splits(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert not ok and violations, violations


# Bugbot on ea74bc4: a CERT-In deadline wrapped between number and unit
@pytest.mark.parametrize("answer, flagged", [
    ("Report the incident to CERT-In within 6\nhours.", False),
    ("Report the incident to CERT-In within six (6)\nhours.", False),
    ("CERT-In is different. The DPDP Rules need notice within 6\nhours.", True),
    ("- CERT-In: report incidents\n- DPDP Rules: notify the Board within 6 hours", True),
])
def test_wrapped_six_hours(answer, flagged):
    ok, _s, violations = _inspect(answer, "Breach deadlines?")
    assert (not ok and bool(violations)) == flagged, violations


# Bugbot on dad5ced: backtick close, Hindi sentence after a full stop, (छह)
@pytest.mark.parametrize("answer", [
    "Report to `CERT-In.` The DPDP Rules require notice within 6 hours.",
    "Report to CERT-In.बोर्ड को 6 घंटे में सूचना दें।",
    "बोर्ड को 6 (छह) घंटे में सूचना दें।",
    "Notify the Board within 6 (छह) hours.",
])
def test_bugbot_dad5ced_flagged(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert not ok and violations, violations


def test_section_with_devanagari_digit_not_split():
    ok, _s, violations = _inspect("CERT-In धारा 8.६ के अनुसार 6 घंटे देता है।", "Breach deadlines?")
    assert ok, violations


# Bugbot on c525438: an ellipsis continuing in Hindi stays one sentence
def test_hindi_ellipsis_continuation_not_split():
    ok, _s, violations = _inspect("CERT-In के निर्देश...छह घंटे में रिपोर्ट मांगते हैं।", "Breach deadlines?")
    assert ok, violations


# Bugbot on 20d8272: an ellipsis followed by a space or capital still ends a sentence
@pytest.mark.parametrize("answer, flagged", [
    ("Report to CERT-In... The DPDP Rules require notice within 6 hours.", True),
    ("Report to CERT-In...The DPDP Rules require notice within 6 hours.", True),
    ("CERT-In के निर्देश... बोर्ड को 6 घंटे में सूचना दें।", True),
    ("CERT-In के निर्देश...छह घंटे में रिपोर्ट मांगते हैं।", False),
    ("CERT-In...requires reporting within 6 hours.", False),
])
def test_ellipsis_sentence_end(answer, flagged):
    ok, _s, violations = _inspect(answer, "Breach deadlines?")
    assert (not ok and bool(violations)) == flagged, violations


# Bugbot on 4d02b41: spaced ellipsis before lowercase continues; Unicode ellipsis like "..."
@pytest.mark.parametrize("answer, flagged", [
    ("CERT-In requires reporting... within 6 hours.", False),
    ("CERT-In requires reporting\u2026 within 6 hours.", False),
    ("CERT-In requires reporting\u2026within 6 hours.", False),
    ("Report to CERT-In\u2026 The DPDP Rules require notice within 6 hours.", True),
    ("Report to CERT-In\u2026The DPDP Rules require notice within 6 hours.", True),
    ("CERT-In के निर्देश\u2026 बोर्ड को 6 घंटे में सूचना दें।", True),
])
def test_ellipsis_forms(answer, flagged):
    ok, _s, violations = _inspect(answer, "Breach deadlines?")
    assert (not ok and bool(violations)) == flagged, violations


# Bugbot on 0930387: opening marks before the next sentence's capital after an ellipsis
@pytest.mark.parametrize("answer, flagged", [
    ("Report to CERT-In... **The DPDP Rules** require notice within 6 hours.", True),
    ('Report to CERT-In\u2026 "The DPDP Rules" require notice within 6 hours.', True),
    ("Report to CERT-In... (The DPDP Rules require notice within 6 hours.)", True),
    ("CERT-In के निर्देश\u2026 \u201cबोर्ड को 6 घंटे में सूचना दें।\u201d", True),
    ("CERT-In requires reporting... (within 6 hours).", False),
])
def test_ellipsis_opening_marks(answer, flagged):
    ok, _s, violations = _inspect(answer, "Breach deadlines?")
    assert (not ok and bool(violations)) == flagged, violations


# Optional items from the review of 07ed509: छ:, घन्टे, and a long run of spaces
@pytest.mark.parametrize("answer", [
    "बोर्ड को छ: घंटे में सूचना दें।",
    "बोर्ड को 6 घन्टे में सूचना दें।",
    "बोर्ड को छः घन्टों में सूचना दें।",
])
def test_more_hindi_six_hour_forms(answer):
    ok, _s, violations = _inspect(answer, "Is there a 6 hour rule?")
    assert not ok and violations, violations


def test_long_space_run_is_fast():
    import time
    t = time.time()
    foreign_terms("6" + " " * 20000 + "x. " + "6" + "\n" * 20000 + "y", "")
    assert time.time() - t < 0.5


@pytest.mark.parametrize("mark", ["*", "_", "'", ")", "]", "\u201d", "(", "[", "* ", " *", "\n*"])
@pytest.mark.parametrize("end", ["\u2026", ".", "...", "?"])
def test_a_long_run_of_marks_cannot_freeze_the_answer_check(mark, end):
    """The check runs on the model's answer, which a visitor can steer, and holds the interpreter lock."""
    import time
    start = time.perf_counter()
    foreign_terms("x" + end + mark * 20000 + "x", "")
    assert time.perf_counter() - start < 1
