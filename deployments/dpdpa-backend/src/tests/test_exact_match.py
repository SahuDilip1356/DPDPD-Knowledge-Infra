"""T2 (spec dpdpa-wiki-platform, AC3, E3): a question that names a provision finds it."""

import pytest

from src.reasoning.exact_match import find_provisions

KNOWN = {"S7", "S8", "S9", "S43", "S44", "R7", "R13", "SCH-FIRST"}


@pytest.mark.parametrize("query, expected", [
    ("What does Section 8(6) require?", ["S8"]),
    ("explain sec 8 obligations", ["S8"]),
    ("Under s. 8 what must a fiduciary do", ["S8"]),
    ("When does Rule 7 apply?", ["R7"]),
    ("R7 breach intimation details", ["R7"]),
    ("what is in rule 7(2)", ["R7"]),
    ("धारा 8 क्या कहती है", ["S8"]),
    ("नियम 7 कब लागू होगा", ["R7"]),
    ("Compare Section 8 and Rule 13", ["S8", "R13"]),
    ("Sections 8 and 9 of the DPDP Act", ["S8", "S9"]),
])
def test_named_dpdp_provisions_are_found(query, expected):
    assert find_provisions(query, KNOWN) == expected


@pytest.mark.parametrize("query", [
    "Section 43A of the IT Act",
    "What does section 43 of the Information Technology Act say?",
    "CERT-In 6 hours reporting under rule 7",
    "Section 7 of the Companies Act",
])
def test_another_statute_is_not_matched(query):
    assert find_provisions(query, KNOWN) == []


@pytest.mark.parametrize("query", [
    "What is a Data Fiduciary?",
    "Section 99 penalties",          # not a known label
    "R2D2 and other robots",          # not a rule reference
    "I have 7 rules for my team",     # a number, not a provision
])
def test_nothing_named_finds_nothing(query):
    assert find_provisions(query, KNOWN) == []


def test_each_provision_once_in_order_of_mention():
    assert find_provisions("Rule 7, then Section 8, then rule 7 again", KNOWN) == ["R7", "S8"]


# Round-1 review (F1, F5, F7)
@pytest.mark.parametrize("query, expected", [
    ("What do the DPDP Rules 2025 say about consent?", []),
    ("Section 8 and 2023", ["S8"]),
    ("IT Rules 2011 rule 3 on sensitive data", []),
    ("SPDI rules, rule 3", []),
    ("GDPR Article 6, and DPDP Section 7", []),  # one clause with the GDPR: no exact match (round 2, N1)
    ("Unlike the Contract Act; Section 7 of the DPDP Act", ["S7"]),
    ("what does s8 say", ["S8"]),
    ("R 7 timelines", ["R7"]),
    ("Rule 13 and 7", ["R13", "R7"]),
])
def test_round_one_cases(query, expected):
    assert find_provisions(query, KNOWN) == expected


# Round-2 review (N1, N2)
@pytest.mark.parametrize("query, expected", [
    ("Section 43, 44 of the IT Act", []),
    ("Sections 8, 9 and 10 of the IT Act", []),
    ("Sec. 8, IT Act", []),
    ("Rules 3, 4 of the SPDI Rules", []),
    ("it's 3 days late", []),
    ("What's 2 weeks of retention", []),
    ("The company's 10 employees", []),
    ("company’s 9 staff", []),
    ("Sections 8, 9 and 10", ["S8", "S9"]),  # S10 not in KNOWN
])
def test_round_two_cases(query, expected):
    assert find_provisions(query, KNOWN) == expected


# PR #30 Bugbot
@pytest.mark.parametrize("query, expected", [
    ("Sections 8, 9, and 43 of the DPDP Act", ["S8", "S9", "S43"]),      # Oxford comma
    ("सूचना प्रौद्योगिकी अधिनियम की धारा 43", []),                     # Hindi IT Act name
    ("आईटी अधिनियम की धारा 43", []),
    ("धारा 8 क्या कहती है। आईटी अधिनियम की धारा 43 भी देखें", ["S8"]),  # danda ends a clause
])
def test_bugbot_cases(query, expected):
    assert find_provisions(query, KNOWN) == expected


# Confirmation review N4 / O3: आधार also means "basis"; ", &" lists
@pytest.mark.parametrize("query, expected", [
    ("धारा 7 किस आधार पर प्रसंस्करण की अनुमति देती है?", ["S7"]),
    ("सहमति के आधार पर धारा 7 क्या कहती है?", ["S7"]),
    ("धारा 8 पर आधारित दायित्व क्या हैं?", ["S8"]),
    ("आधार अधिनियम की धारा 8", []),
    ("आधार कार्ड पर धारा 8 लागू होती है?", []),
    ("Sections 8, 9, & 43 of the DPDP Act", ["S8", "S9", "S43"]),
])
def test_confirmation_review_cases(query, expected):
    assert find_provisions(query, KNOWN) == expected


# Review of a69fa3a: R3, O2 and Bugbot's Aadhaar wordings
@pytest.mark.parametrize("query, expected", [
    ("आधार एक्ट की धारा 8", []),
    ("आधार कानून की धारा 8", []),
    ("आधार नियम 3 में क्या है", []),
    ("आधार नम्बर देने पर धारा 8 लागू होती है?", []),
    ("आधार (लक्षित परिदान) अधिनियम की धारा 8", []),
    ("आधार डेटा पर धारा 8 लागू होती है?", []),
    ("आधार प्राधिकरण धारा 8 के बारे में क्या कहता है?", []),
    ("यूआईडीएआई और धारा 8", []),
    ("धारा 8, और 9", ["S8", "S9"]),
    ("धारा 7 किस आधार पर लागू होती है?", ["S7"]),
])
def test_review_a69fa3a_cases(query, expected):
    assert find_provisions(query, KNOWN) == expected


# Review of fc6993b: O1 (आधार before नियम/डेटा/विवरण can mean "basis"), O2 (hyphen)
@pytest.mark.parametrize("query, expected", [
    ("धारा 7 के तहत आधार नियम क्या है", ["S7"]),
    ("आधार-कार्ड पर धारा 8", []),
    ("आधार-अधिनियम की धारा 8", []),
])
def test_review_fc6993b_aadhaar(query, expected):
    assert find_provisions(query, KNOWN) == expected


# Bugbot on 07ed509: the full official Aadhaar Act title in brackets
def test_aadhaar_full_title_in_brackets():
    q = "आधार (वित्तीय और अन्य सहायिकियों, प्रसुविधाओं और सेवाओं का लक्षित परिदान) अधिनियम की धारा 8"
    assert find_provisions(q, KNOWN) == []


# Bugbot on ea74bc4: numbered Aadhaar Rules
@pytest.mark.parametrize("query, expected", [
    ("आधार नियम 7 में क्या है", []),
    ("आधार नियमों के नियम 7 में क्या है", []),
    ("धारा 7 के तहत आधार नियम क्या है", ["S7"]),
])
def test_numbered_aadhaar_rules(query, expected):
    assert find_provisions(query, KNOWN) == expected


# Bugbot on dad5ced: bracketed title before numbered Aadhaar Rules
def test_bracketed_aadhaar_rules():
    q = "आधार (नामांकन और अद्यतन) नियम 7 में क्या है"
    assert find_provisions(q, KNOWN) == []
