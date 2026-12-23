"""
Grounded Reasoning Engine — Layer 2: Reasoning Layer

Purpose:
    Retrieves evidence coordinates and Knowledge Objects from Layer 1,
    constructs a strict grounded prompt context, and queries the LLM.
    Enforces that all answers cite exact URNs, coordinates, and hashes.
    Ensures zero hallucination by rejecting queries with insufficient evidence.
"""

import json
import os
import requests
from typing import Dict, List, Optional, Tuple

from src.reasoning.guardrails import InputGuardrail, OutputGuardrail
from src.reasoning.keyword_ranker import rank_by_relevance
from src.reasoning.model_client import MockModelClient
from src.reasoning.tracer import TraceContext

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
                "topK": 5,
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
            print(f"[Pinecone] Search failed: {str(e)}. Falling back to keyword search.")
            return []

    def retrieve_context(self, query: str) -> List[Dict]:
        """
        Retrieves relevant Knowledge Objects using Pinecone semantic search,
        falling back to ranked keyword matching (database, then GitLedger) if offline.
        """
        matched_kos = []
        
        # 1. Try Pinecone semantic search if available
        matched_urns = self._query_pinecone_vectors(query)
        
        if matched_urns and self.db_client:
            if getattr(self.db_client, "supabase", None):
                try:
                    res = self.db_client.supabase.table("knowledge_objects").select("*").in_("urn", matched_urns).is_("system_time_end", "null").execute()
                    if res.data:
                        order_map = {urn: index for index, urn in enumerate(matched_urns)}
                        sorted_rows = sorted(res.data, key=lambda r: order_map.get(r["urn"], 999))
                        for row in sorted_rows:
                            matched_kos.append({
                                "urn": row["urn"],
                                "title": row["title"],
                                "summary": row["summary"],
                                "entities": row.get("entities") or row.get("body", {}).get("entities", []),
                                "evidence": row["evidence"],
                                "business_impact": row["business_impact"],
                                "confidence_score": float(row["confidence_score"]),
                                "version": row["version"],
                                "date": row.get("legal_time_start", "")[:10] if row.get("legal_time_start") else "unknown"
                            })
                except Exception as e:
                    print(f"[Supabase] Error fetching vector search URNs: {str(e)}")
            else:
                session = self.db_client.Session()
                try:
                    from src.storage.models import KnowledgeObject
                    # Fetch full records for the URNs returned by Pinecone
                    db_kos = session.query(KnowledgeObject).filter(
                        KnowledgeObject.urn.in_(matched_urns),
                        KnowledgeObject.system_time_end == None
                    ).all()
                    
                    # Maintain the order of matches returned by Pinecone (relevance)
                    order_map = {urn: index for index, urn in enumerate(matched_urns)}
                    db_kos = sorted(db_kos, key=lambda k: order_map.get(k.urn, 999))
                    
                    for db_ko in db_kos:
                        matched_kos.append({
                            "urn": db_ko.urn,
                            "title": db_ko.title,
                            "summary": db_ko.summary,
                            "entities": db_ko.entities if hasattr(db_ko, 'entities') else db_ko.body.get("entities", []),
                            "evidence": db_ko.evidence,
                            "business_impact": db_ko.business_impact,
                            "confidence_score": float(db_ko.confidence_score),
                            "version": db_ko.version,
                            "date": db_ko.legal_time_start.strftime("%Y-%m-%d") if db_ko.legal_time_start else "unknown"
                        })
                except Exception as e:
                    print(f"[Database] Error fetching vector search URNs: {str(e)}. Falling back to keyword scan.")
                finally:
                    session.close()

        # 2. Fallback to ranked keyword search if vector search returned no results
        if not matched_kos and self.db_client:
            candidates = []
            if getattr(self.db_client, "supabase", None):
                try:
                    res = self.db_client.supabase.table("knowledge_objects").select("*").is_("system_time_end", "null").execute()
                    for row in res.data or []:
                        candidates.append({
                            "urn": row["urn"],
                            "title": row["title"],
                            "summary": row["summary"],
                            "entities": row.get("entities") or row.get("body", {}).get("entities", []),
                            "evidence": row["evidence"],
                            "business_impact": row["business_impact"],
                            "confidence_score": float(row["confidence_score"]),
                            "version": row["version"],
                            "date": row.get("legal_time_start", "")[:10] if row.get("legal_time_start") else "unknown"
                        })
                except Exception as e:
                    print(f"[Supabase] Error running keyword scan: {str(e)}")
            else:
                session = self.db_client.Session()
                try:
                    from src.storage.models import KnowledgeObject
                    # Fetch all active KOs (system_time_end is Null)
                    active_kos = session.query(KnowledgeObject).filter(
                        KnowledgeObject.system_time_end == None
                    ).all()
                    for db_ko in active_kos:
                        candidates.append({
                            "urn": db_ko.urn,
                            "title": db_ko.title,
                            "summary": db_ko.summary,
                            "entities": db_ko.entities or (db_ko.body or {}).get("entities", []),
                            "evidence": db_ko.evidence,
                            "business_impact": db_ko.business_impact,
                            "confidence_score": float(db_ko.confidence_score),
                            "version": db_ko.version,
                            "date": db_ko.legal_time_start.strftime("%Y-%m-%d") if db_ko.legal_time_start else "unknown"
                        })
                finally:
                    session.close()
            matched_kos = rank_by_relevance(query, candidates)

        # 3. Fallback to GitLedger scanning if database is empty or not configured
        if not matched_kos and self.git_ledger:
            # Recursively walk git ledger objects folder
            obj_dir = os.path.join(self.git_ledger.base_dir, "objects")
            if os.path.exists(obj_dir):
                import glob
                json_files = glob.glob(os.path.join(obj_dir, "**", "*.json"), recursive=True)
                
                # Read latest version of each unique URN
                latest_versions = {}
                for path in json_files:
                    try:
                        with open(path, "r") as f:
                            data = json.load(f)
                            urn = data.get("urn")
                            ver = data.get("version", 1)
                            if urn not in latest_versions or ver > latest_versions[urn]["version"]:
                                latest_versions[urn] = data
                    except Exception:
                        continue
                
                matched_kos = rank_by_relevance(query, list(latest_versions.values()))
                        
        return matched_kos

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
