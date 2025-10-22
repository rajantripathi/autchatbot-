"""
Chroma Vector Store Module
Handles document storage and retrieval
"""
import os
import chromadb
from typing import List, Dict, Any, Optional
from .embed_ollama import get_embeddings


class ChromaStore:
    def __init__(self, persist_dir: str = None, collection_name: str = "documents"):
        self.persist_dir = persist_dir or os.getenv("CHROMA_PERSIST_DIR", "./data/vectorstore")
        self.collection_name = collection_name
        self.embeddings = get_embeddings()
        
        # Initialize Chroma client with new API (v0.4+)
        self.client = chromadb.PersistentClient(
            path=self.persist_dir
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
    
    def add_documents(
        self,
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str]
    ) -> None:
        """Add documents to the store"""
        if not texts:
            return
        
        # Generate embeddings
        embeddings = self.embeddings.embed_documents(texts)
        
        # Add to collection
        self.collection.add(
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
        
        # Note: PersistentClient auto-persists, no need to call persist()
    
    def query(
        self,
        query_text: str,
        n_results: int = 10,
        where: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Query the store"""
        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query_text)
        
        # Query collection
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"]
        )
        
        return results
    
    def delete_by_source(self, source: str) -> int:
        """Delete all documents from a specific source"""
        # Query to find all IDs with this source
        results = self.collection.get(
            where={"source": source},
            include=[]
        )
        
        ids = results.get("ids", [])
        if ids:
            self.collection.delete(ids=ids)
        
        return len(ids)
    
    def delete_by_ids(self, ids: List[str]) -> None:
        """Delete documents by IDs"""
        if ids:
            self.collection.delete(ids=ids)
    
    def get_all_sources(self) -> List[Dict[str, Any]]:
        """Get all unique sources with counts"""
        # Get all documents
        results = self.collection.get(include=["metadatas"])
        
        metadatas = results.get("metadatas", [])
        
        # Group by source
        sources = {}
        for meta in metadatas:
            source = meta.get("source", "unknown")
            if source not in sources:
                sources[source] = {
                    "source": source,
                    "type": meta.get("type", "unknown"),
                    "count": 0
                }
            sources[source]["count"] += 1
        
        return list(sources.values())
    
    def count(self) -> int:
        """Count total documents"""
        return self.collection.count()
    
    def get_by_ids(self, ids: List[str]) -> Dict[str, Any]:
        """Get documents by IDs"""
        return self.collection.get(ids=ids, include=["documents", "metadatas"])


def get_store() -> ChromaStore:
    """Factory function to get store instance"""
    return ChromaStore()

