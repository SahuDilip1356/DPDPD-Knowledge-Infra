"""
Saved embeddings of the golden questions, so the real-corpus eval searches by meaning offline.

evals/corpus/embeddings.json.gz maps the sha256 of each question to its vector. The law's own
vectors ship with the backend (src/reasoning/law_vectors.py), so the eval compares the
questions with exactly what the live service uses. If a provision or question changes, its
vector is missing and the tests fail. To embed the missing ones (calls the configured
provider, costs money):

    python3 -m evals.embeddings --build
"""

import gzip
import json
import os
import sys
from typing import Dict, List

import evals.runner  # noqa: F401  puts the deployed backend first on sys.path
from src.reasoning import law_vectors
from src.reasoning.law_vectors import embedding_text, key, pack, unpack

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus", "embeddings.json.gz")


def load(path: str = PATH) -> Dict:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def save(store: Dict, path: str = PATH) -> None:
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
        f.write(json.dumps(store, sort_keys=True).encode("utf-8"))


class SavedQuestions:
    def __init__(self, path: str = PATH):
        self._saved = load(path)["vectors"]

    def vector(self, question: str) -> List[float]:
        if key(question) not in self._saved:
            raise KeyError(f"no saved embedding for {question[:60]!r}; run python3 -m evals.embeddings --build")
        return unpack(self._saved[key(question)])


def questions() -> List[str]:
    from evals.real_corpus import GOLDEN_PATH, load_golden
    return [c["input"] for c in load_golden(GOLDEN_PATH)]


def build() -> int:
    from evals.real_corpus import law_objects
    from src.reasoning.model_client import ModelClient
    client = ModelClient()
    asked, law = load(PATH), load(law_vectors.PATH)
    if not client.embed_model == asked["model"] == law["model"]:
        print(f"The saved vectors are from {law['model']}, the configured model is "
              f"{client.embed_model or 'none'}. Nothing was sent.")
        return 2
    rows = {ko["urn"]: ko for ko in law_objects()}
    stale = [urn for urn, ko in rows.items()
             if law["vectors"].get(urn, {}).get("text_sha256") != key(ko["body"]["full_text"])]
    missing = [q for q in questions() if key(q) not in asked["vectors"]]
    print(f"Embedding {len(stale)} provision(s) and {len(missing)} question(s) with {client.embed_model}.")
    for urn in stale:
        law["vectors"][urn] = {"text_sha256": key(rows[urn]["body"]["full_text"]),
                               "vector": pack(client.embed(embedding_text(rows[urn])))}
    for q in missing:
        asked["vectors"][key(q)] = pack(client.embed(q))
    law["vectors"] = {urn: v for urn, v in law["vectors"].items() if urn in rows}
    needed = {key(q) for q in questions()}
    asked["vectors"] = {k: v for k, v in asked["vectors"].items() if k in needed}
    save(law, law_vectors.PATH)
    save(asked, PATH)
    return 0


if __name__ == "__main__":
    if "--build" not in sys.argv:
        sys.exit("Use --build. It calls the configured embedding provider and costs money.")
    sys.exit(build())
