"""
Text Chunking Module
Splits text into overlapping chunks for embedding
"""
import os
import tiktoken
from typing import List, Dict, Any


def count_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """Count tokens in text"""
    try:
        encoding = tiktoken.get_encoding(encoding_name)
        return len(encoding.encode(text))
    except Exception:
        # Fallback: rough approximation
        return len(text) // 4


def chunk_text(
    text: str,
    chunk_size: int = None,
    chunk_overlap: int = None,
    metadata: Dict[str, Any] = None
) -> List[Dict[str, Any]]:
    """
    Split text into chunks with overlap
    
    Args:
        text: Text to chunk
        chunk_size: Target chunk size in tokens (default from env)
        chunk_overlap: Overlap between chunks in tokens (default from env)
        metadata: Metadata to attach to each chunk
    
    Returns:
        List of chunks with metadata
    """
    if chunk_size is None:
        chunk_size = int(os.getenv("CHUNK_SIZE", "900"))
    if chunk_overlap is None:
        chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "120"))
    if metadata is None:
        metadata = {}
    
    # Split by sentences first
    sentences = _split_sentences(text)
    
    chunks = []
    current_chunk = []
    current_tokens = 0
    
    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)
        
        # If single sentence is too large, split it further
        if sentence_tokens > chunk_size:
            # Save current chunk if not empty
            if current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append({
                    "text": chunk_text,
                    "metadata": metadata.copy(),
                    "tokens": current_tokens
                })
                current_chunk = []
                current_tokens = 0
            
            # Split large sentence by characters
            words = sentence.split()
            temp_chunk = []
            temp_tokens = 0
            
            for word in words:
                word_tokens = count_tokens(word)
                if temp_tokens + word_tokens > chunk_size and temp_chunk:
                    chunk_text = " ".join(temp_chunk)
                    chunks.append({
                        "text": chunk_text,
                        "metadata": metadata.copy(),
                        "tokens": temp_tokens
                    })
                    # Keep overlap
                    overlap_words = []
                    overlap_tokens = 0
                    for w in reversed(temp_chunk):
                        w_tokens = count_tokens(w)
                        if overlap_tokens + w_tokens <= chunk_overlap:
                            overlap_words.insert(0, w)
                            overlap_tokens += w_tokens
                        else:
                            break
                    temp_chunk = overlap_words
                    temp_tokens = overlap_tokens
                
                temp_chunk.append(word)
                temp_tokens += word_tokens
            
            if temp_chunk:
                current_chunk = temp_chunk
                current_tokens = temp_tokens
        
        # Add sentence to current chunk
        elif current_tokens + sentence_tokens <= chunk_size:
            current_chunk.append(sentence)
            current_tokens += sentence_tokens
        
        # Start new chunk with overlap
        else:
            # Save current chunk
            chunk_text = " ".join(current_chunk)
            chunks.append({
                "text": chunk_text,
                "metadata": metadata.copy(),
                "tokens": current_tokens
            })
            
            # Create overlap from end of previous chunk
            overlap_chunk = []
            overlap_tokens = 0
            for sent in reversed(current_chunk):
                sent_tokens = count_tokens(sent)
                if overlap_tokens + sent_tokens <= chunk_overlap:
                    overlap_chunk.insert(0, sent)
                    overlap_tokens += sent_tokens
                else:
                    break
            
            # Start new chunk with overlap + new sentence
            current_chunk = overlap_chunk + [sentence]
            current_tokens = overlap_tokens + sentence_tokens
    
    # Add final chunk
    if current_chunk:
        chunk_text = " ".join(current_chunk)
        chunks.append({
            "text": chunk_text,
            "metadata": metadata.copy(),
            "tokens": current_tokens
        })
    
    return chunks


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences (simple approach)"""
    import re
    
    # Split on sentence boundaries
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    # Filter out empty sentences
    sentences = [s.strip() for s in sentences if s.strip()]
    
    return sentences

