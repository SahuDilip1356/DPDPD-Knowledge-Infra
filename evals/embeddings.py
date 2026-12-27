"""
Saved embeddings of the law and the golden questions, so the vector lane runs offline.

evals/corpus/embeddings.json.gz maps the sha256 of each text to its vector (half-precision,
base64). A provision's text is exactly what index_vectors.py embeds for the live index. If a
provision or question changes, its vector is missing and the eval stops instead of scoring
stale numbers. To embed the missing ones (calls the configured provider, costs money):

    python3 -m evals.embeddings --build
"""

import base64
import gzip
import hashlib
import json
import math
import os
import struct
import sys
from typing import Dict, List, Tuple

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus", "embeddings.json.gz")
MIN_SCORE = 0.35  # the engine's own cut for a Pinecone match


def key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pack(vector: List[float]) -> str:
    return base64.b64encode(struct.pack(f"<{len(vector)}e", *vector)).decode("ascii")


def unpack(data: str) -> List[float]:
    raw = base64.b64decode(data)
    vector = struct.unpack(f"<{len(raw) // 2}e", raw)
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


def load(path: str = PATH) -> Dict:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def save(store: Dict, path: str = PATH) -> None:
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
        f.write(json.dumps(store, sort_keys=True).encode("utf-8"))


class SavedVectors:
    """Answers the engine's vector query from the saved file: cosine similarity, same cut."""

    def __init__(self, texts: List[Tuple[str, str]], path: str = PATH):
        self._saved = load(path)["vectors"]
        self._law = [(urn, self._vector(text)) for urn, text in texts]

    def _vector(self, text: str) -> List[float]:
        if key(text) not in self._saved:
            raise KeyError(f"no saved embedding for {text[:60]!r}; run python3 -m evals.embeddings --build")
        return unpack(self._saved[key(text)])

    def search(self, query: str, top_k: int) -> List[str]:
        q = self._vector(query)
        scored = sorted(((sum(a * b for a, b in zip(q, v)), urn) for urn, v in self._law), reverse=True)
        return [urn for score, urn in scored[:top_k] if score >= MIN_SCORE]


def wanted() -> List[str]:
    """Every text the offline run needs a vector for."""
    import evals.runner  # noqa: F401  puts the deployed backend first on sys.path
    from evals.real_corpus import GOLDEN_PATH, law_objects, load_golden
    from src.reasoning.index_vectors import embedding_text
    return [embedding_text(ko) for ko in law_objects()] + [c["input"] for c in load_golden(GOLDEN_PATH)]


def build() -> int:
    texts = wanted()
    from src.reasoning.model_client import ModelClient
    client = ModelClient()
    store = load() if os.path.exists(PATH) else {"model": "text-embedding-3-small", "vectors": {}}
    model = "text-embedding-004" if client.gemini_key else (client.oai_embed_model or "").split("/")[-1]
    if model != store["model"]:
        print(f"The saved vectors are from {store['model']}, the configured model is {model or 'none'}. Nothing was sent.")
        return 2
    missing = [t for t in texts if key(t) not in store["vectors"]]
    print(f"Embedding {len(missing)} of {len(texts)} texts with {model}.")
    for text in missing:
        store["vectors"][key(text)] = pack(client.embed(text))
    needed = {key(t) for t in texts}
    store["vectors"] = {k: v for k, v in store["vectors"].items() if k in needed}
    save(store)
    return 0


if __name__ == "__main__":
    if "--build" not in sys.argv:
        sys.exit("Use --build. It calls the configured embedding provider and costs money.")
    sys.exit(build())
