"""
Ollama LLM Wrapper
Uses llama3.1:8b via Ollama's /api/generate endpoint
"""
import os
import httpx
from typing import Optional


class OllamaLLM:
    def __init__(
        self,
        base_url: str = None,
        model: str = None,
    ):
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        self.endpoint = f"{self.base_url}/api/generate"
    
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        """Generate text from prompt"""
        # Build the full prompt with system message if provided
        full_prompt = prompt
        if system:
            full_prompt = f"{system}\n\n{prompt}"
        
        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            }
        }
        
        with httpx.Client(timeout=120.0) as client:
            response = client.post(self.endpoint, json=payload)
            response.raise_for_status()
            result = response.json()
            return result["response"]


def get_llm() -> OllamaLLM:
    """Factory function to get LLM instance"""
    return OllamaLLM()

