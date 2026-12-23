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
import time
import requests
from typing import Dict, List, Optional, Tuple

from src.reasoning.exact_match import find_provisions
from src.reasoning.fusion import fuse
from src.reasoning.guardrails import InputGuardrail, OutputGuardrail
from src.reasoning.keyword_index import LawIndex
from src.reasoning.keyword_ranker import tokenize
from src.reasoning.model_client import MockModelClient
from src.reasoning.tracer import TraceContext

TOP_K = 10            # provisions returned, and asked of each lane
SIGNPOST_ANSWERS = 5  # answers whose citations are followed
LAW_TYPES = ["Act", "Rule"]  # the types build_knowledge_objects gives primary law
INDEX_TTL_S = 600     # how long the in-process copy of the store is used
STORE_PAGE = 1000     # rows per read; Supabase returns no more than this at once

# Pinecone index host per index name, cached after the first successful lookup
# (spec dpdpa-wiki-platform, T3, AC2).
_PINECONE_HOSTS: Dict[str, str] = {}


def _reset_pinecone_host_cache() -> None:
    """Forget cached hosts (tests, or after an index is recreated)."""
    _PINECONE_HOSTS.clear()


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
        self._index_read_at = 0.0

    def _query_pinecone_vectors(self, query: str) -> List[str]:
        """
        Queries Pinecone REST API for matching KO URNs.
        """
        pinecone_key = os.getenv("PINECONE_API_KEY")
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
                    return []
                host = status_res.json().get("host")
                if not host:
                    return []
                _PINECONE_HOSTS[index_name] = host

            # 2. Embed the search query
            query_vector = self.model_client.embed(query)

            # 3. Query the index
            query_url = f"https://{host}/query"
            payload = {
                "vector": query_vector,
                "topK": TOP_K,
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
            print(f"[Pinecone] Search failed: {str(e)}. The other lanes carry on.")
            return []

    # ------------------------------------------------------------ the store

    def refresh_index(self) -> None:
        """Read the store again at the next question (after publishing, and in tests)."""
        self._index_read_at = 0.0

    def _law_index(self) -> Optional[LawIndex]:
        """The searchable law, read at most once every ten minutes. If the read fails, the
        last good copy stays in use; after a failed or empty read the next question tries again."""
        now = time.monotonic()
        if self._index and self._index_read_at and now - self._index_read_at < INDEX_TTL_S:
            return self._index
        try:
            index = LawIndex(self._stored_objects()) if self.db_client else None
            if not (index and index.by_urn) and self.git_ledger:
                index = LawIndex(self._ledger_objects())
        except Exception as e:
            print(f"[Retrieval] Could not read the store: {e}. "
                  f"{'Using the last good copy.' if self._index else 'Nothing can be retrieved.'}")
            return self._index
        if index and index.by_urn:
            self._index, self._index_read_at = index, now
            return index
        self._index = None
        return None

    def _stored_objects(self) -> List[Dict]:
        """Every active object in the database, as plain dicts."""
        if getattr(self.db_client, "supabase", None):
            rows: List[Dict] = []
            while True:
                page = (self.db_client.supabase.table("knowledge_objects").select("*")
                        .is_("system_time_end", "null").order("urn")
                        .range(len(rows), len(rows) + STORE_PAGE - 1).execute()).data or []
                rows += page
                if len(page) < STORE_PAGE:
                    break
            return [{**row, "entities": row.get("entities") or (row.get("body") or {}).get("entities", []),
                     "confidence_score": float(row["confidence_score"]),
                     "date": (row.get("legal_time_start") or "")[:10] or "unknown"} for row in rows]

        from src.storage.models import KnowledgeObject
        session = self.db_client.Session()
        try:
            active = session.query(KnowledgeObject).filter(
                KnowledgeObject.system_time_end == None).order_by(KnowledgeObject.urn).all()  # noqa: E711
            return [{
                "urn": ko.urn, "title": ko.title, "summary": ko.summary, "body": ko.body,
                "entities": ko.entities or (ko.body or {}).get("entities", []),
                "evidence": ko.evidence, "business_impact": ko.business_impact,
                "interpretation_stance": ko.interpretation_stance,
                "source_credibility": ko.source_credibility,
                "confidence_score": float(ko.confidence_score), "version": ko.version,
                "date": ko.legal_time_start.strftime("%Y-%m-%d") if ko.legal_time_start else "unknown",
            } for ko in active]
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
        return list(latest.values())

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
        # The keyword search's relevance floor is the refusal gate, over the law and the answers
        # that point to it: the Act's own words rarely match a plainly put question. It reads
        # Latin script only, so it has no say on a question without any.
        if not (exact or keyword or signposts) and (tokenize(query) or query.isascii()):
            return []

        lanes = {
            "vector": [urn for urn in self._query_pinecone_vectors(query) if urn in index.by_urn],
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
            context_str += f"Date: {ko['date']}\n"
            context_str += f"Version: {ko['version']}\n"
            context_str += f"Summary: {ko['summary']}\n"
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
