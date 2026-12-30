"""
Search by meaning without a vector database: the vector of every provision, kept beside the code.

law_vectors.json.gz holds one vector per provision of the Act and the Rules, made from the
words in `embedding_text`. The law is 75 provisions, so comparing a question with all of them
takes milliseconds. A vector is used only while the stored law text is the text it was made
from. After the law changes, `python3 -m evals.embeddings --build` makes the missing ones.
"""

import base64
import functools
import gzip
import hashlib
import json
import math
import os
import struct
from operator import mul
from typing import Dict, Iterable, List, Optional, Tuple

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "law_vectors.json.gz")
MIN_SCORE = 0.35  # the same cut as a Pinecone match


def embedding_text(ko: Dict) -> str:
    """The words an object is embedded by, here and in the Pinecone index."""
    return (f"Title: {ko['title']}. Type: {ko['type']}. "
            f"Summary: {ko['summary']}. Entities: {', '.join(ko['entities'] or [])}")


def key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pack(vector: List[float]) -> str:
    """Half-precision, base64."""
    return base64.b64encode(struct.pack(f"<{len(vector)}e", *vector)).decode("ascii")


def unit(vector: List[float]) -> List[float]:
    norm = math.sqrt(sum(x * x for x in vector))
    if not (norm and math.isfinite(norm)):
        raise ValueError("a vector is empty, all zeros or not finite")
    return [x / norm for x in vector]


def unpack(data: str) -> List[float]:
    raw = base64.b64decode(data)
    return unit(struct.unpack(f"<{len(raw) // 2}e", raw))


class LawVectors:
    def __init__(self, saved: Dict):
        self.model = saved["model"]
        self._vectors = {urn: (v["text_sha256"], unpack(v["vector"])) for urn, v in saved["vectors"].items()}
        self._reported: set = set()

    def __len__(self) -> int:
        return len(self._vectors)

    def vector(self, urn: str, full_text: str) -> Optional[List[float]]:
        """The provision's vector, or None if there is none for exactly this text."""
        sha, vector = self._vectors.get(urn, (None, None))
        return vector if sha == key(full_text) else None

    def search(self, question: List[float], law: Iterable[Tuple[str, str]]) -> List[str]:
        """The URNs of the (urn, full text) pairs close enough to the question, closest first."""
        q, scored = unit(question), []
        for urn, full_text in law:
            vector = self.vector(urn, full_text)
            if vector is None:
                if urn not in self._reported:
                    self._reported.add(urn)
                    print(f"[Retrieval] No vector for the current text of {urn}. Only word search finds it.")
            elif len(vector) != len(q):
                raise ValueError("the question's vector has another length")
            else:
                scored.append((sum(map(mul, q, vector)), urn))
        return [urn for score, urn in sorted(scored, reverse=True) if score >= MIN_SCORE]


@functools.lru_cache(maxsize=1)
def load() -> LawVectors:
    with gzip.open(PATH, "rt", encoding="utf-8") as f:
        return LawVectors(json.load(f))
