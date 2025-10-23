"""Hybrid Retriever utilities and diagnostics."""
import os
from typing import Any, Dict, List, Optional

from rank_bm25 import BM25Okapi

from .store import get_store
from .llm_ollama import get_llm


def _minmax(values: List[float]) -> List[float]:
    """Normalize a list of values into the [0, 1] range."""

    if not values:
        return []

    lo = min(values)
    hi = max(values)
    if hi - lo <= 1e-9:
        # Avoid division by zero. All values are identical, return neutral zeros.
        return [0.0 for _ in values]

    return [(value - lo) / (hi - lo) for value in values]


def _distance_to_similarity(distance: float) -> float:
    """Convert cosine distance into a bounded similarity score."""

    return 1.0 / (1.0 + max(distance, 0.0))


class HybridRetriever:
    def __init__(
        self,
        top_k_dense: int = None,
        top_k_final: int = None
    ):
        self.store = get_store()
        self.llm = get_llm()
        self.top_k_dense = top_k_dense or int(os.getenv("TOP_K_DENSE", "24"))
        self.top_k_final = top_k_final or int(os.getenv("TOP_K_FINAL", "8"))
    
    def _dense_query(
        self,
        query: str,
        top_k_dense: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Execute the dense store query."""

        limit = top_k_dense or self.top_k_dense
        return self.store.query(query, n_results=limit)

    def _score_rows(
        self,
        query: str,
        top_k_dense: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Compute dense/BM25/hybrid scores for dense candidates."""

        dense_results = self._dense_query(query, top_k_dense=top_k_dense)

        documents = dense_results.get("documents", [[]])[0]
        metadatas = dense_results.get("metadatas", [[]])[0]
        distances = dense_results.get("distances", [[]])[0]
        ids = dense_results.get("ids", [[]])[0] if dense_results.get("ids") else [None] * len(documents)

        if not documents:
            return []

        tokenized_docs = [doc.lower().split() for doc in documents]
        bm25 = BM25Okapi(tokenized_docs)

        tokenized_query = query.lower().split()
        bm25_scores = list(bm25.get_scores(tokenized_query))

        dense_similarities = [_distance_to_similarity(dist) for dist in distances]
        dense_norm = _minmax(dense_similarities)
        bm25_norm = _minmax(bm25_scores)
        hybrid_scores = [bm25_score - (distance * 0.5) for bm25_score, distance in zip(bm25_scores, distances)]
        hybrid_norm = _minmax(hybrid_scores)

        rows: List[Dict[str, Any]] = []
        for idx, (
            doc,
            meta,
            distance,
            dense_similarity,
            dense_similarity_norm,
            bm25_score,
            bm25_norm_val,
            hybrid_score,
            hybrid_norm_val,
            doc_id,
        ) in enumerate(
            zip(
                documents,
                metadatas,
                distances,
                dense_similarities,
                dense_norm,
                bm25_scores,
                bm25_norm,
                hybrid_scores,
                hybrid_norm,
                ids,
            ),
            start=1,
        ):
            rows.append(
                {
                    "rank_dense": idx,
                    "id": doc_id,
                    "text": doc,
                    "metadata": meta,
                    "dense_distance": distance,
                    "dense_similarity": dense_similarity,
                    "dense_similarity_norm": dense_similarity_norm,
                    "bm25_score": bm25_score,
                    "bm25_score_norm": bm25_norm_val,
                    "hybrid_score": hybrid_score,
                    "hybrid_score_norm": hybrid_norm_val,
                }
            )

        rows.sort(key=lambda row: row["hybrid_score"], reverse=True)

        for rank, row in enumerate(rows, start=1):
            row["rank"] = rank

        return rows

    def retrieve(self, query: str) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents using hybrid approach:
        1. Dense retrieval (top_k_dense)
        2. BM25 re-ranking (top_k_final)
        """
        scored_rows = self._score_rows(query, top_k_dense=self.top_k_dense)

        if not scored_rows:
            return []

        top_rows = scored_rows[: self.top_k_final]

        return [
            {
                "text": row["text"],
                "metadata": row["metadata"],
                "score": row["hybrid_score"],
                "bm25_score": row["bm25_score"],
                "dense_distance": row["dense_distance"],
            }
            for row in top_rows
        ]

    def diagnostics(
        self,
        query: str,
        top_k_dense: Optional[int] = None,
        top_k_final: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Return dense + lexical scoring diagnostics for debugging endpoints."""

        dense_limit = top_k_dense or self.top_k_dense
        final_limit = top_k_final or self.top_k_final

        rows = self._score_rows(query, top_k_dense=dense_limit)

        response_rows = []
        for row in rows[:final_limit]:
            response_rows.append(
                {
                    "rank": row["rank"],
                    "rank_dense": row["rank_dense"],
                    "id": row.get("id"),
                    "text": row["text"],
                    "metadata": row["metadata"],
                    "scores": {
                        "hybrid": row["hybrid_score"],
                        "hybrid_norm": row["hybrid_score_norm"],
                        "bm25": row["bm25_score"],
                        "bm25_norm": row["bm25_score_norm"],
                        "dense_similarity": row["dense_similarity"],
                        "dense_similarity_norm": row["dense_similarity_norm"],
                        "dense_distance": row["dense_distance"],
                    },
                }
            )

        return {
            "query": query,
            "top_k_dense": dense_limit,
            "top_k_final": final_limit,
            "dense_candidates": len(rows),
            "results": response_rows,
        }

    def answer_question(self, question: str) -> Dict[str, Any]:
        """
        Answer a question using RAG
        Returns answer with citations
        """
        # Retrieve relevant chunks
        chunks = self.retrieve(question)
        
        if not chunks:
            return {
                "answer": "I don't have enough information to answer this question. Please try rephrasing or check the official AUT website.",
                "citations": [],
                "chunks_used": 0
            }
        
        # Build context
        context_parts = []
        citations = []
        citation_map = {}  # source -> citation number
        citation_counter = 1
        
        for chunk in chunks:
            source = chunk["metadata"].get("source", "unknown")
            
            # Add citation number
            if source not in citation_map:
                citation_map[source] = citation_counter
                citations.append({
                    "number": citation_counter,
                    "source": source,
                    "type": chunk["metadata"].get("type", "unknown"),
                    "title": chunk["metadata"].get("title", "")
                })
                citation_counter += 1
            
            citation_num = citation_map[source]
            context_parts.append(f"[{citation_num}] {chunk['text']}")
        
        context = "\n\n".join(context_parts)
        
        # Build prompt
        system_prompt = """You are a helpful assistant for AUT (AKFA University of Technology) students and staff. 
Your role is to answer questions about timetables, clubs, fees, courses, and other university information.

IMPORTANT RULES:
1. Answer ONLY based on the provided context
2. If the context doesn't contain enough information, say "I don't have enough information about this" and suggest where to check (e.g., "Please check the official AUT website or contact the administration")
3. Include citation numbers [1], [2], etc. when referencing information from the context
4. Be concise but complete
5. Support multilingual queries (English, Russian, Uzbek) but answer in the language of the question
6. If asked about timetables, fees, or schedules, provide specific details if available
7. Never make up information"""

        user_prompt = f"""Context from AUT documentation:

{context}

Question: {question}

Answer (include [citation numbers] when referencing information):"""

        # Generate answer
        answer = self.llm.generate(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.3,  # Lower temperature for factual answers
            max_tokens=1024
        )
        
        return {
            "answer": answer.strip(),
            "citations": citations,
            "chunks_used": len(chunks)
        }


def get_retriever() -> HybridRetriever:
    """Factory function to get retriever instance"""
    return HybridRetriever()

