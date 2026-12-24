"""
What retrieval searches (spec dpdpa-wiki-platform, T4): the store's primary law, and the
answers that point to it.

Only objects marked `source_credibility: primary` can be returned. An answer marked
`primary-derived` is a signpost: matching a question to it gives the labels of the provisions
it cites, never its own words. Everything else in the store is ignored.
"""

from typing import Dict, Iterable, List, Optional

from src.reasoning.keyword_ranker import Bm25Index, ko_text

LAW = "primary"
SIGNPOST = "primary-derived"


def inner_body(ko: Dict) -> Dict:
    """The object's own body. The local database keeps the whole object as its body."""
    body = ko.get("body") or {}
    return body["body"] if isinstance(body.get("body"), dict) else body


def provision_label(ko: Dict) -> Optional[str]:
    """"S8" only for the object whose URN is Section 8's own, so no other object, whatever its
    body says, can be returned as a provision the question named."""
    label = inner_body(ko).get("provision")
    if not isinstance(label, str):
        return None
    if label == "ACT-SCHEDULE":
        urn = "act:2023:schedule"
    elif label.startswith("SCH-"):
        urn = f"rules:2025:schedule:{label[4:].lower()}"
    else:
        urn = f"act:2023:sec:{label[1:]}" if label[:1] == "S" else f"rules:2025:rule:{label[1:]}"
    return label if ko["urn"] == f"urn:ki:in:dpdp:{urn}" else None


def cited_labels(ko: Dict) -> List[str]:
    cited = inner_body(ko).get("cited")
    return [label for label in cited if isinstance(label, str)] if isinstance(cited, list) else []


def law_text(ko: Dict) -> str:
    """A provision is searched by its whole text; its summary stops at 1,500 characters."""
    return f"{ko.get('title') or ''} {inner_body(ko).get('full_text') or ko.get('summary') or ''}"


class LawIndex:
    def __init__(self, objects: Iterable[Dict]):
        objects = list(objects)
        law = [ko for ko in objects if ko.get("source_credibility") == LAW]
        self.by_urn = {ko["urn"]: ko for ko in law}
        self.by_label = {provision_label(ko): ko["urn"] for ko in law if provision_label(ko)}
        self._law = Bm25Index(law, law_text)
        self._signposts = Bm25Index([ko for ko in objects if ko.get("source_credibility") == SIGNPOST], ko_text)

    def keyword(self, query: str, top_k: int) -> List[str]:
        return [ko["urn"] for ko in self._law.search(query, top_k)]

    def signposts(self, query: str, answers: int) -> List[str]:
        """The provisions cited by the best-matching answers, in order of first mention."""
        cited = [label for ko in self._signposts.search(query, answers)
                 for label in cited_labels(ko)]
        return list(dict.fromkeys(self.by_label[label] for label in cited if label in self.by_label))
