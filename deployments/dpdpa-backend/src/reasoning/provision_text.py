"""What Ask shows its model of a provision: the dates it comes into force, then its whole text."""

import json
import os
from datetime import date
from typing import Dict, Optional

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "commencement.json"), encoding="utf-8") as f:
    STARTS = json.load(f)["provisions"]


def start_lines(label: Optional[str]) -> str:
    """"In force from 13 May 2027: section 8." for "S8"; one sentence for each part that starts
    on its own date. Empty for a label the table does not hold: a date is never guessed."""
    sentences = []
    for part in STARTS.get(label, []):
        day = date.fromisoformat(part["from"])
        sentences.append(f"In force from {day.day} {day.strftime('%B %Y')}: {part['provision']}.")
    return " ".join(sentences)


def shown_text(ko: Dict) -> str:
    """The text the model reads for an object. A provision's summary is cut at 1,500 characters
    and serves search and ranking, so a provision is shown from its stored full text."""
    if ko.get("interpretation_stance") != "verbatim":
        return ko["summary"]
    body = ko.get("body") or {}
    if isinstance(body.get("body"), dict):  # the local database keeps the whole object as its body
        body = body["body"]
    text = body.get("full_text")
    if not text:
        print(f"[Reasoning] Warning: {ko['urn']} has no stored full text; its summary was shown.")
        text = f"Only part of this provision's text is shown.\n{ko['summary']}"
    starts = start_lines(body.get("provision"))
    return f"{starts}\n{text}" if starts else text
