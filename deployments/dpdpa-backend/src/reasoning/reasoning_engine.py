"""
Grounded Reasoning Engine — Layer 2: Reasoning Layer

Purpose:
    Retrieves evidence coordinates and Knowledge Objects from Layer 1,
    constructs a strict grounded prompt context, and queries the LLM.
    Enforces that all answers cite exact URNs, coordinates, and hashes.
    Ensures zero hallucination by rejecting queries with insufficient evidence.
"""

import glob
import json
import os
import threading
import time
import requests
from typing import Dict, List, Optional, Tuple

from src.reasoning import law_vectors
from src.reasoning.exact_match import find_provisions
from src.reasoning.fusion import fuse
from src.reasoning.guardrails import InputGuardrail, OutputGuardrail
from src.reasoning.keyword_index import LAW, SIGNPOST, LawIndex, inner_body
from src.reasoning.model_client import MockModelClient
from src.reasoning.provision_text import shown_text
from src.reasoning.tracer import TraceContext

TOP_K = 10            # provisions returned, and asked of each lane
# The vector index does not record which objects are primary, so it is asked for many more
# than are used, and the ones that are not law are dropped here. IDs only, so this is cheap.
VECTOR_CANDIDATES = 1000
SIGNPOST_ANSWERS = 5  # answers whose citations are followed
LAW_TYPES = ["Act", "Rule"]  # the types build_knowledge_objects gives primary law
INDEX_TTL_S = 600     # how long the in-process copy of the store is used
RETRY_S = 30          # how long to wait before reading a failed store again
STORE_PAGE = 1000     # rows per read; Supabase returns no more than this at once

# Pinecone index host per index name, cached after the first successful lookup
# (spec dpdpa-wiki-platform, T3, AC2).
_PINECONE_HOSTS: Dict[str, str] = {}


def _pinecone_key() -> str:
    return (os.getenv("PINECONE_API_KEY") or "").strip()


def _reset_pinecone_host_cache() -> None:
    """Forget cached hosts (tests, or after an index is recreated)."""
    _PINECONE_HOSTS.clear()


class StoreUnavailable(RuntimeError):
    """The law could not be searched: the store could not be read and no earlier copy is held,
    or the vector search failed and no other lane found anything. An outage, not a refusal:
    the API returns 503 rather than saying the law has no answer."""


class GroundedReasoningEngine:
    def __init__(self, db_client=None, git_ledger=None, model_client=None):
        """
        Initializes the Grounded Reasoning Engine.

        Args:
            db_client: DatabaseClient to query nodes, edges, and bi-temporal states.
            git_ledger: GitLedger for reading original raw JSONs.
            model_client: A client wrapper for LLM queries (e.g., Gemini API).
                          If None, falls back to a deterministic query resolver or mock.
        """
        self.db_client = db_client
        self.git_ledger = git_ledger
        self.model_client = model_client
        self._index: Optional[LawIndex] = None
        self._index_expires = 0.0
        self._wanted, self._loaded = 1, 0  # a refresh raises _wanted; a read catches _loaded up
        self._retry_at = 0.0
        self._reading = threading.Lock()
        self._law_vectors = law_vectors.load()

    def _query_pinecone_vectors(self, query: str) -> Optional[List[str]]:
        """
        Queries Pinecone REST API for matching KO URNs. None means the search failed; an empty
        list means it worked and nothing matched, or that no vector search is configured.
        """
        pinecone_key = _pinecone_key()
        index_name = os.getenv("PINECONE_INDEX_NAME", "dpdpa-knowledge")
        
        if (
            not pinecone_key
            or not self.model_client
            or isinstance(self.model_client, MockModelClient)
            or os.getenv("OFFLINE_MODE") == "1"
        ):
            return []
            
        try:
            # 1. Get host/endpoint from Pinecone Control Plane, once per process:
            # the first successful lookup is cached; a failure is not.
            headers = {
                "Api-Key": pinecone_key,
                "Content-Type": "application/json"
            }
            host = _PINECONE_HOSTS.get(index_name)
            if not host:
                status_url = f"https://api.pinecone.io/indexes/{index_name}"
                status_res = requests.get(status_url, headers=headers, timeout=10)
                if status_res.status_code != 200:
                    print(f"[Pinecone] Warning: Index '{index_name}' status check returned {status_res.status_code}.")
                    return None
                host = status_res.json().get("host")
                if not host:
                    return None
                _PINECONE_HOSTS[index_name] = host

            # 2. Embed the search query
            query_vector = self.model_client.embed(query)

            # 3. Query the index
            query_url = f"https://{host}/query"
            payload = {
                "vector": query_vector,
                "topK": VECTOR_CANDIDATES,
                "filter": {"type": {"$in": LAW_TYPES}},
                "includeMetadata": False
            }
            try:
                query_res = requests.post(query_url, headers=headers, json=payload, timeout=15)
                query_res.raise_for_status()
            except Exception:
                # The host may have moved (index recreated): look it up again next time.
                _PINECONE_HOSTS.pop(index_name, None)
                raise
            
            matches = query_res.json().get("matches", [])
            # Return matching URNs (which we set as the vector IDs)
            return [match["id"] for match in matches if match.get("score", 0.0) >= 0.35]
            
        except Exception as e:
            # Not the message: an embedding error can hold the request URL, and Gemini's holds the key.
            print(f"[Pinecone] Search failed ({type(e).__name__}). The other lanes carry on.")
            return None

    @property
    def searches_by_meaning(self) -> bool:
        """Whether a question is matched by meaning as well as by its words."""
        if os.getenv("OFFLINE_MODE") == "1":
            return False
        return bool(_pinecone_key()
                    or getattr(self.model_client, "embed_model", None) == self._law_vectors.model)

    def _query_vectors(self, query: str, index: LawIndex) -> Optional[List[str]]:
        """The law closest in meaning, from Pinecone if it is configured, else from the vectors
        kept beside the code. None means the search failed; an empty list, that nothing matched
        or that the configured model cannot be compared with the saved vectors."""
        if _pinecone_key():
            return self._query_pinecone_vectors(query)
        if not self.searches_by_meaning:
            return []
        try:
            return self._closest_law(self.model_client.embed(query), index)
        except Exception as e:
            # Not the message: it can hold the request URL or a header, and either can hold the key.
            print(f"[Retrieval] Search by meaning failed ({type(e).__name__}). The other lanes carry on.")
            return None

    @staticmethod
    def _law_texts(index: LawIndex) -> List[Tuple[str, str]]:
        return [(urn, inner_body(ko).get("full_text") or "") for urn, ko in index.by_urn.items()]

    def _closest_law(self, question: List[float], index: LawIndex) -> List[str]:
        return self._law_vectors.search(question, self._law_texts(index))

    def law_with_vectors(self) -> Optional[str]:
        """"75 of 75": how much of the law last read has a saved vector of its current text.
        None until a question has made the engine read the law."""
        if self._index is None:
            return None
        texts = self._law_texts(self._index)
        return f"{sum(self._law_vectors.vector(*t) is not None for t in texts)} of {len(texts)}"

    # ------------------------------------------------------------ the store

    def refresh_index(self) -> None:
        """Read the store again at the next question (after publishing, and in tests)."""
        self._wanted += 1
        self._retry_at = 0.0

    def _fresh(self) -> bool:
        return (self._index is not None and self._loaded == self._wanted
                and time.monotonic() < self._index_expires)

    def _law_index(self) -> Optional[LawIndex]:
        """The searchable law, read at most once every ten minutes and by one thread at a time.

        While one question reads the store, others use the last good copy, and wait only if
        there is none. A store with no law in it has failed as surely as one that cannot be
        read: either way that copy is kept, and the store is left alone for thirty seconds.
        Raises StoreUnavailable when there is no copy."""
        if not (self.db_client or self.git_ledger):
            return None
        if self._fresh():
            return self._index
        if not self._reading.acquire(blocking=self._index is None):
            return self._index
        try:
            if self._fresh():
                return self._index
            if time.monotonic() >= self._retry_at:
                self._read_store()
            if self._index is None:
                raise StoreUnavailable("The knowledge store could not be read.")
            return self._index
        finally:
            self._reading.release()

    def _read_store(self) -> None:
        wanted = self._wanted
        index, failed, keep_for = None, False, INDEX_TTL_S
        if self.db_client:
            try:
                index = LawIndex(self._stored_objects())
            except Exception as e:
                failed = True
                print(f"[Retrieval] Could not read the database ({type(e).__name__}).")
        # The ledger stands in for a database with no law in it, or for one that cannot be read
        # when there is no earlier copy. In the second case the database is tried again soon.
        if self.git_ledger and not (index and index.by_urn) and not (failed and self._index):
            try:
                index = LawIndex(self._ledger_objects())
                keep_for = RETRY_S if failed else INDEX_TTL_S
            except Exception as e:
                print(f"[Retrieval] Could not read the ledger ({type(e).__name__}).")
        if index and index.by_urn:
            self._index, self._loaded = index, wanted
            self._index_expires = time.monotonic() + keep_for
        else:
            self._retry_at = time.monotonic() + RETRY_S
            print("[Retrieval] No primary law could be read. "
                  f"{'Using the last good copy.' if self._index else 'Nothing can be retrieved.'}")

    @staticmethod
    def _searchable(rows: List[Dict]) -> List[Dict]:
        """The law and the answers that point to it, newest version of each. A malformed one is
        named and skipped, so it cannot take the rest of the law down with it."""
        kept: Dict[str, Dict] = {}
        for row in rows:
            if row.get("source_credibility") not in (LAW, SIGNPOST):
                continue
            try:
                body = row["body"]
                entities = row.get("entities") or (body.get("entities") if isinstance(body, dict) else None) or []
                impact = row.get("business_impact") or {}
                if not (isinstance(body, dict) and isinstance(row["urn"], str)
                        and isinstance(row["version"], int) and isinstance(row["title"], str)
                        and all(isinstance(inner_body(row).get(k), (str, type(None)))
                                for k in ("provision", "full_text"))
                        and isinstance(row["summary"], str) and isinstance(entities, list)
                        and isinstance(impact, dict) and isinstance(row["evidence"], list)
                        and all(isinstance(item, dict) and isinstance(item.get("coordinates") or {}, dict)
                                for item in row["evidence"])):
                    raise TypeError("a field has the wrong type")
                ko = {**row, "confidence_score": float(row["confidence_score"]),
                      "business_impact": impact, "entities": entities,
                      "date": str(row.get("legal_time_start") or row.get("date") or "unknown")[:10]}
                if ko["urn"] not in kept or ko["version"] > kept[ko["urn"]]["version"]:
                    kept[ko["urn"]] = ko
            except (KeyError, TypeError, ValueError) as e:
                print(f"[Retrieval] Skipped a malformed object: {row.get('urn')} ({type(e).__name__})")
        return list(kept.values())

    def _stored_objects(self) -> List[Dict]:
        """Every active object in the database, as plain dicts."""
        if getattr(self.db_client, "supabase", None):
            # Each page starts at the last URN read, not at a row count: publishing closes old
            # versions, which would shift a count and skip law. Repeats are dropped later.
            rows: List[Dict] = []
            start = ""
            while True:
                page = (self.db_client.supabase.table("knowledge_objects").select("*")
                        .is_("system_time_end", "null").gte("urn", start)
                        .order("urn").order("version").limit(STORE_PAGE).execute()).data or []
                rows += page
                if len(page) < STORE_PAGE:
                    return self._searchable(rows)
                if page[-1]["urn"] == start:
                    raise RuntimeError("one URN fills a whole page")
                start = page[-1]["urn"]

        from src.storage.models import KnowledgeObject
        session = self.db_client.Session()
        try:
            active = session.query(KnowledgeObject).filter(
                KnowledgeObject.system_time_end == None).order_by(KnowledgeObject.urn).all()  # noqa: E711
            return self._searchable([{column.name: getattr(ko, column.name)
                                      for column in KnowledgeObject.__table__.columns} for ko in active])
        finally:
            session.close()

    def _ledger_objects(self) -> List[Dict]:
        """The latest version of every object in the Git ledger."""
        latest: Dict[str, Dict] = {}
        pattern = os.path.join(self.git_ledger.base_dir, "objects", "**", "*.json")
        for path in sorted(glob.glob(pattern, recursive=True)):
            try:
                with open(path, "r") as f:
                    data = json.load(f)
                urn = data["urn"]
                if urn not in latest or data.get("version", 1) > latest[urn].get("version", 1):
                    latest[urn] = data
            except Exception:
                continue
        return self._searchable([{"body": ko, "version": 1, **ko} for ko in latest.values()])

    # ------------------------------------------------------------ retrieval

    def retrieve_context(self, query: str) -> List[Dict]:
        """
        The provisions that bear on a question, best first: at most ten, and only primary law.

        Four lanes are fused: provisions the question names (always first), vector matches,
        keyword matches, and the provisions cited by the stored answers that match the
        question. Each result says in "match" which lanes found it.
        """
        index = self._law_index()
        if not index:
            return []

        exact = [index.by_label[label] for label in find_provisions(query, index.by_label)]
        keyword = index.keyword(query, TOP_K)
        signposts = index.signposts(query, SIGNPOST_ANSWERS)
        # Each lane has its own cut (a relevance floor for words, 0.35 for vectors). A question is
        # refused only when every lane is empty: few people ask in the Act's own words.
        vectors = self._query_vectors(query, index)
        if vectors is None and not (exact or keyword or signposts):
            raise StoreUnavailable("Vector search failed and no other lane found anything.")

        lanes = {
            "vector": [urn for urn in vectors or [] if urn in index.by_urn][:TOP_K],
            "keyword": keyword,
            "signpost": signposts,
        }
        return [{**index.by_urn[urn], "match": match} for urn, match in fuse(lanes, exact, TOP_K)]

    def construct_grounded_prompt(self, query: str, context_kos: List[Dict]) -> str:
        """
        Builds the strict context envelope forcing the LLM to ground itself
        and use standard citation formats.
        """
        # Each object is cited by its own URN. Evidence lines name the provision a quote
        # comes from, not the source document's URN: shown a source URN, the model cited
        # it instead of the object, and the output guardrail then dropped every citation.
        context_str = ""
        for i, ko in enumerate(context_kos):
            context_str += f"--- KNOWLEDGE OBJECT {i+1} ---\n"
            context_str += f"CITE AS: [{ko['urn']}]\n"
            context_str += f"Title: {ko['title']}\n"
            context_str += f"Version: {ko['version']}\n"
            context_str += f"Summary: {shown_text(ko)}\n"
            context_str += f"Confidence Score: {ko['confidence_score']}\n"

            context_str += "Quoted law supporting this object:\n"
            for ev in ko.get("evidence", []):
                coords = ev.get("coordinates") or {}
                where = ", ".join(str(v) for k, v in coords.items() if k in ("section", "rule", "schedule", "page") and v)
                context_str += f"  - {where or 'Quote'}: \"{ev.get('citation_text')}\"\n"
            context_str += f"Business Impact: {ko.get('business_impact', {}).get('impact_summary', '')}\n"
            context_str += f"Recommended Business Action: {ko.get('business_impact', {}).get('action_required', '')}\n\n"

        prompt = f"""You are the Grounded Reasoning Engine of the Regulatory Knowledge Infrastructure.
Your task is to answer the user's query using ONLY the provided Knowledge Object contexts.

CRITICAL INSTRUCTIONS:
1. Every fact or claim must have an inline citation: the URN shown after "CITE AS" for the object it comes from, in square brackets, exactly as shown there. Name the section or rule in the sentence itself.
2. Cite only those object URNs, and list the same URNs in "cited_urns". Never cite a source document (a URN containing ":source:").
3. If the context is insufficient, set "sufficient_evidence" to false and explain the limitation in "answer". Do not extrapolate.
4. Return only a JSON object matching this schema:
{{
  "answer": "<grounded answer with inline citations, or insufficiency explanation>",
  "cited_urns": ["urn:ki:..."],
  "sufficient_evidence": true
}}

User Query: {query}

Context:
{context_str}

JSON Response:"""
        return prompt

    def query(self, query_text: str, trace_context: Optional[TraceContext] = None) -> Dict:
        """
        Executes the grounded query workflow with deterministic input/output checks.
        """
        trace = trace_context or TraceContext(query_text)

        with trace.span("guardrail_input"):
            is_allowed, refusal_reason = InputGuardrail.inspect(query_text)
        if not is_allowed:
            return {
                "query": query_text,
                "answer": f"REFUSAL: {refusal_reason}",
                "citations": [],
                "cited_urns": [],
                "grounded": False,
                "trace": trace.finish(),
            }

        with trace.span("retrieval"):
            context_kos = self.retrieve_context(query_text)

        if not context_kos:
            return {
                "query": query_text,
                "answer": "INSUFFICIENT_EVIDENCE: The query cannot be answered using the canonical knowledge core.",
                "citations": [],
                "cited_urns": [],
                "grounded": False,
                "trace": trace.finish(),
            }

        retrieved_urns = {ko["urn"] for ko in context_kos}
        prompt = self.construct_grounded_prompt(query_text, context_kos)

        with trace.span("model_generation"):
            if self.model_client:
                parsed_response = self.model_client.generate_json(prompt)
            else:
                parsed_response = self._mock_reasoning_resolve(query_text, context_kos)

        with trace.span("guardrail_output"):
            _is_valid, sanitized, violations = OutputGuardrail.inspect(
                parsed_response, retrieved_urns, query=query_text
            )
        if violations:
            trace.metadata["guardrail_violations"] = violations

        cited_urns = set(sanitized.get("cited_urns", [])) & retrieved_urns
        citations = []
        for ko in context_kos:
            if ko["urn"] in cited_urns:
                citations.append({
                    "urn": ko["urn"],
                    "title": ko["title"],
                    "version": ko["version"],
                    "evidence": ko.get("evidence", [])
                })

        grounded = bool(sanitized.get("sufficient_evidence")) and bool(citations)
        result = {
            "query": query_text,
            "answer": sanitized.get("answer", ""),
            "citations": citations,
            "cited_urns": sorted(cited_urns),
            "grounded": grounded,
            "trace": trace.finish(),
        }
        if "raw_output" in parsed_response:
            result["raw_output"] = parsed_response["raw_output"]
        return result

    def _mock_reasoning_resolve(self, query: str, context: List[Dict]) -> Dict:
        """
        A deterministic resolver used only when tests explicitly remove the model client.
        """
        # Formulate response citing the first matching KO
        primary_ko = context[0]
        evidence_item = primary_ko["evidence"][0] if primary_ko.get("evidence") else {}
        coords = evidence_item.get("coordinates", {})
        
        citation = (
            f"[{primary_ko['urn']} (Page {coords.get('page', 1)}, "
            f"Section {coords.get('section', 'unknown')}, Hash: {coords.get('hash', 'unknown')[:8]})]"
        )
        
        response = (
            f"Based on the canonical regulatory core, {primary_ko['title']} "
            f"states: \"{primary_ko['summary']}\". "
            f"This requires the following business action: \"{primary_ko['business_impact']['action_required']}\". "
            f"Source Evidence: {citation}."
        )
        return {
            "answer": response,
            "cited_urns": [primary_ko["urn"]],
            "sufficient_evidence": True,
        }
