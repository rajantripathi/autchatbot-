"""
Hybrid Retriever with BM25 Re-ranking
Dense retrieval (Chroma) → BM25 re-ranking
"""
import os
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi

from .store import get_store
from .llm_ollama import get_llm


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
    
    def retrieve(self, query: str) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents using hybrid approach:
        1. Dense retrieval (top_k_dense)
        2. BM25 re-ranking (top_k_final)
        """
        # Step 1: Dense retrieval
        dense_results = self.store.query(query, n_results=self.top_k_dense)
        
        # Extract documents
        documents = dense_results.get("documents", [[]])[0]
        metadatas = dense_results.get("metadatas", [[]])[0]
        distances = dense_results.get("distances", [[]])[0]
        
        if not documents:
            return []
        
        # Step 2: BM25 re-ranking
        # Tokenize documents (simple whitespace split)
        tokenized_docs = [doc.lower().split() for doc in documents]
        
        # Create BM25 index
        bm25 = BM25Okapi(tokenized_docs)
        
        # Score documents
        tokenized_query = query.lower().split()
        bm25_scores = bm25.get_scores(tokenized_query)
        
        # Combine with dense scores (distances)
        # Lower distance = more similar, so we invert it
        combined_results = []
        for i, (doc, meta, dist, bm25_score) in enumerate(
            zip(documents, metadatas, distances, bm25_scores)
        ):
            # Normalize scores (simple approach)
            combined_score = bm25_score - (dist * 0.5)  # Penalize by distance
            
            combined_results.append({
                "text": doc,
                "metadata": meta,
                "score": combined_score,
                "bm25_score": bm25_score,
                "dense_distance": dist
            })
        
        # Sort by combined score
        combined_results.sort(key=lambda x: x["score"], reverse=True)
        
        # Return top k
        return combined_results[:self.top_k_final]
    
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

