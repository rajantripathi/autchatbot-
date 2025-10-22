"""
Ollama Embeddings Wrapper
Uses nomic-embed-text via Ollama's /api/embeddings endpoint
"""
import os
import httpx
from typing import List


class OllamaEmbeddings:
    def __init__(
        self,
        base_url: str = None,
        model: str = None,
    ):
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        self.endpoint = f"{self.base_url}/api/embeddings"
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents"""
        embeddings = []
        for text in texts:
            embedding = self._embed_single(text)
            embeddings.append(embedding)
        return embeddings
    
    def embed_query(self, text: str) -> List[float]:
        """Embed a single query"""
        return self._embed_single(text)
    
    def _embed_single(self, text: str) -> List[float]:
        """Embed a single piece of text"""
        payload = {
            "model": self.model,
            "prompt": text
        }
        
        with httpx.Client(timeout=60.0) as client:
            response = client.post(self.endpoint, json=payload)
            response.raise_for_status()
            result = response.json()
            return result["embedding"]


def get_embeddings() -> OllamaEmbeddings:
    """Factory function to get embeddings instance"""
    return OllamaEmbeddings()

