"""
Document Ingestion Module
Supports PDF, DOCX, TXT, MD, CSV, XLSX, HTML, URLs
"""
import os
import json
import hashlib
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

# Document loaders
import fitz  # PyMuPDF
from docx import Document as DocxDocument
import pandas as pd
from bs4 import BeautifulSoup

from .chunk import chunk_text
from .store import get_store
from .crawl_aut import crawl_site
from .telegram_scraper import get_scraper

# Set up logger
logger = logging.getLogger(__name__)


class DocumentIngester:
    def __init__(self, index_path: str = None):
        self.index_path = index_path or os.getenv("INDEX_PATH", "./data/index.json")
        self.store = get_store()
        self.index = self._load_index()
    
    def _load_index(self) -> Dict[str, Any]:
        """Load document index"""
        if os.path.exists(self.index_path):
            with open(self.index_path, 'r') as f:
                return json.load(f)
        return {"documents": {}}
    
    def _save_index(self):
        """Save document index"""
        os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
        with open(self.index_path, 'w') as f:
            json.dump(self.index, f, indent=2)
    
    def _compute_hash(self, content: str) -> str:
        """Compute SHA256 hash of content"""
        return hashlib.sha256(content.encode()).hexdigest()
    
    def ingest_file(self, file_path: str) -> Dict[str, Any]:
        """Ingest a single file"""
        path = Path(file_path)
        
        # Check if already ingested
        with open(file_path, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()
        
        if file_hash in self.index["documents"]:
            print(f"File {path.name} already ingested (hash: {file_hash[:8]})")
            return {"status": "skipped", "reason": "duplicate"}
        
        # Load content based on file type
        ext = path.suffix.lower()
        
        try:
            if ext == '.pdf':
                text, metadata = self._load_pdf(file_path)
            elif ext == '.docx':
                text, metadata = self._load_docx(file_path)
            elif ext in ['.txt', '.md']:
                text, metadata = self._load_text(file_path)
            elif ext in ['.csv', '.xlsx']:
                text, metadata = self._load_table(file_path)
            elif ext in ['.html', '.htm']:
                text, metadata = self._load_html(file_path)
            else:
                return {"status": "error", "reason": f"Unsupported file type: {ext}"}
            
            if not text or len(text) < 50:
                return {"status": "error", "reason": "No content extracted"}
            
            # Add file metadata
            metadata.update({
                "source": str(path.absolute()),
                "type": ext[1:],  # Remove dot
                "name": path.name,
                "created_at": datetime.now().isoformat()
            })
            
            # Chunk text
            chunks = chunk_text(text, metadata=metadata)
            
            # Generate IDs and store
            chunk_ids = []
            chunk_texts = []
            chunk_metas = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{file_hash}_{i}"
                chunk_ids.append(chunk_id)
                chunk_texts.append(chunk["text"])
                chunk_metas.append(chunk["metadata"])
            
            # Add to store
            self.store.add_documents(chunk_texts, chunk_metas, chunk_ids)
            
            # Update index
            self.index["documents"][file_hash] = {
                "source": str(path.absolute()),
                "type": ext[1:],
                "name": path.name,
                "n_chunks": len(chunks),
                "created_at": metadata["created_at"]
            }
            self._save_index()
            
            return {
                "status": "success",
                "file": path.name,
                "chunks": len(chunks),
                "hash": file_hash
            }
        
        except Exception as e:
            return {"status": "error", "reason": str(e)}
    
    def ingest_url(self, url: str, text: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Ingest a URL with its content"""
        # Check if URL already ingested (by source)
        for doc_id, doc_data in self.index["documents"].items():
            if doc_data.get("source") == url:
                return {"status": "skipped", "reason": "duplicate", "url": url}
        
        # Compute hash
        content_hash = self._compute_hash(text)
        
        # Double-check by content hash
        if content_hash in self.index["documents"]:
            return {"status": "skipped", "reason": "duplicate"}
        
        # Add metadata
        metadata.update({
            "source": url,
            "type": "html",
            "created_at": datetime.now().isoformat()
        })
        
        # Chunk text
        chunks = chunk_text(text, metadata=metadata)
        
        # Generate IDs and store
        chunk_ids = []
        chunk_texts = []
        chunk_metas = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{content_hash}_{i}"
            chunk_ids.append(chunk_id)
            chunk_texts.append(chunk["text"])
            chunk_metas.append(chunk["metadata"])
        
        # Add to store
        self.store.add_documents(chunk_texts, chunk_metas, chunk_ids)
        
        # Update index
        self.index["documents"][content_hash] = {
            "source": url,
            "type": "html",
            "name": metadata.get("title", url),
            "n_chunks": len(chunks),
            "created_at": metadata["created_at"]
        }
        self._save_index()
        
        return {
            "status": "success",
            "url": url,
            "chunks": len(chunks),
            "hash": content_hash
        }
    
    def ingest_inbox(self, inbox_dir: str = None) -> Dict[str, Any]:
        """Ingest all files from inbox directory"""
        inbox_dir = inbox_dir or os.getenv("INBOX_DIR", "./data/inbox")
        inbox_path = Path(inbox_dir)
        
        results = {
            "success": 0,
            "skipped": 0,
            "error": 0,
            "files": []
        }
        
        if not inbox_path.exists():
            return results
        
        for file_path in inbox_path.iterdir():
            if file_path.is_file() and not file_path.name.startswith('.'):
                result = self.ingest_file(str(file_path))
                results["files"].append(result)
                
                if result["status"] == "success":
                    results["success"] += 1
                elif result["status"] == "skipped":
                    results["skipped"] += 1
                else:
                    results["error"] += 1
        
        return results
    
    def ingest_urls_file(self, urls_file: str = None) -> Dict[str, Any]:
        """Ingest URLs from urls.txt"""
        urls_file = urls_file or os.getenv("URLS_FILE", "./data/urls.txt")
        
        results = {
            "success": 0,
            "skipped": 0,
            "error": 0,
            "urls": []
        }
        
        if not os.path.exists(urls_file):
            return results
        
        with open(urls_file, 'r') as f:
            urls = [line.strip() for line in f if line.strip()]
        
        # Crawl each URL
        for url in urls:
            # Check if URL already ingested (before crawling)
            already_ingested = False
            for doc_id, doc_data in self.index["documents"].items():
                if doc_data.get("source", "").startswith(url):
                    already_ingested = True
                    break
            
            if already_ingested:
                print(f"Skipping {url} (already ingested)")
                results["skipped"] += 1
                results["urls"].append({
                    "status": "skipped",
                    "url": url,
                    "reason": "already ingested"
                })
                continue
            
            print(f"Crawling {url}...")
            try:
                pages = crawl_site(start_url=url)
                
                for page in pages:
                    metadata = {
                        "title": page.get("title", ""),
                        "lang": page.get("lang", "unknown"),
                        "path": page.get("path", "")
                    }
                    
                    result = self.ingest_url(
                        url=page["url"],
                        text=page["text"],
                        metadata=metadata
                    )
                    
                    results["urls"].append(result)
                    
                    if result["status"] == "success":
                        results["success"] += 1
                    elif result["status"] == "skipped":
                        results["skipped"] += 1
                    else:
                        results["error"] += 1
            
            except Exception as e:
                print(f"Error crawling {url}: {e}")
                results["error"] += 1
                results["urls"].append({
                    "status": "error",
                    "url": url,
                    "reason": str(e)
                })
        
        return results
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete a document and its chunks"""
        if doc_id not in self.index["documents"]:
            return False
        
        # Delete from store
        self.store.delete_by_source(self.index["documents"][doc_id]["source"])
        
        # Remove from index
        del self.index["documents"][doc_id]
        self._save_index()
        
        return True
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all ingested documents"""
        docs = []
        for doc_id, doc_data in self.index["documents"].items():
            docs.append({
                "id": doc_id,
                "source": doc_data["source"],
                "type": doc_data["type"],
                "name": doc_data["name"],
                "n_chunks": doc_data["n_chunks"],
                "created_at": doc_data["created_at"]
            })
        return docs
    
    def _load_pdf(self, file_path: str) -> tuple:
        """Load PDF file"""
        doc = fitz.open(file_path)
        text = ""
        for page in doc:
            text += page.get_text()
        
        metadata = {
            "title": doc.metadata.get("title", Path(file_path).stem),
            "pages": len(doc)
        }
        
        return text, metadata
    
    def _load_docx(self, file_path: str) -> tuple:
        """Load DOCX file"""
        doc = DocxDocument(file_path)
        text = "\n".join([para.text for para in doc.paragraphs])
        
        metadata = {
            "title": Path(file_path).stem
        }
        
        return text, metadata
    
    def _load_text(self, file_path: str) -> tuple:
        """Load text file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        metadata = {
            "title": Path(file_path).stem
        }
        
        return text, metadata
    
    def _load_table(self, file_path: str) -> tuple:
        """Load CSV/XLSX file"""
        ext = Path(file_path).suffix.lower()
        
        if ext == '.csv':
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        
        # Convert to text representation
        text = df.to_string()
        
        metadata = {
            "title": Path(file_path).stem,
            "rows": len(df),
            "columns": len(df.columns)
        }
        
        return text, metadata
    
    def _load_html(self, file_path: str) -> tuple:
        """Load HTML file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            html = f.read()
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove script and style
        for tag in soup(['script', 'style']):
            tag.decompose()
        
        text = soup.get_text(separator=' ', strip=True)
        
        metadata = {
            "title": soup.title.string if soup.title else Path(file_path).stem
        }
        
        return text, metadata
    
    def ingest_telegram_channel(self, limit: int = 100) -> Dict[str, Any]:
        """
        Ingest messages from Telegram channel
        
        Args:
            limit: Maximum number of messages to fetch
            
        Returns:
            Dictionary with results including IDs of latest 3 embedded messages
        """
        results = {
            "success": 0,
            "skipped": 0,
            "error": 0,
            "messages": [],
            "latest_embedded_ids": []
        }
        
        try:
            logger.info("Initializing Telegram scraper...")
            scraper = get_scraper()
            
            # Fetch messages
            logger.info(f"Fetching up to {limit} messages from Telegram channel...")
            messages = scraper.fetch_messages_sync(limit=limit)
            
            if not messages:
                logger.warning("No messages found in Telegram channel")
                return results
            
            logger.info(f"Found {len(messages)} messages, processing...")
            
            # Process each message
            for msg in messages:
                try:
                    # Create unique source identifier
                    source = f"telegram://channel/heianvx/message/{msg['id']}"
                    
                    # Check if already ingested
                    already_exists = False
                    for doc_id, doc_data in self.index["documents"].items():
                        if doc_data.get("source") == source:
                            already_exists = True
                            break
                    
                    if already_exists:
                        results["skipped"] += 1
                        results["messages"].append({
                            "status": "skipped",
                            "id": msg["id"],
                            "reason": "already ingested"
                        })
                        continue
                    
                    # Prepare text and metadata
                    text = msg["text"]
                    metadata = {
                        "source": source,
                        "type": "telegram",
                        "message_id": msg["id"],
                        "date": msg.get("date"),
                        "views": msg.get("views", 0),
                        "forwards": msg.get("forwards", 0),
                        "title": f"Telegram Message {msg['id']}",
                        "created_at": datetime.now().isoformat()
                    }
                    
                    # Skip if text is too short
                    if len(text) < 50:
                        results["skipped"] += 1
                        results["messages"].append({
                            "status": "skipped",
                            "id": msg["id"],
                            "reason": "text too short"
                        })
                        continue
                    
                    # Compute hash
                    content_hash = self._compute_hash(text)
                    
                    # Check if content already exists
                    if content_hash in self.index["documents"]:
                        results["skipped"] += 1
                        results["messages"].append({
                            "status": "skipped",
                            "id": msg["id"],
                            "reason": "duplicate content"
                        })
                        continue
                    
                    # Chunk text
                    chunks = chunk_text(text, metadata=metadata)
                    
                    # Generate IDs and store
                    chunk_ids = []
                    chunk_texts = []
                    chunk_metas = []
                    
                    for i, chunk in enumerate(chunks):
                        chunk_id = f"{content_hash}_{i}"
                        chunk_ids.append(chunk_id)
                        chunk_texts.append(chunk["text"])
                        chunk_metas.append(chunk["metadata"])
                    
                    # Add to store
                    self.store.add_documents(chunk_texts, chunk_metas, chunk_ids)
                    
                    # Update index
                    self.index["documents"][content_hash] = {
                        "source": source,
                        "type": "telegram",
                        "name": f"Telegram Message {msg['id']}",
                        "message_id": msg["id"],
                        "n_chunks": len(chunks),
                        "created_at": metadata["created_at"]
                    }
                    
                    results["success"] += 1
                    results["messages"].append({
                        "status": "success",
                        "id": msg["id"],
                        "chunks": len(chunks)
                    })
                    
                except Exception as e:
                    logger.error(f"Error processing message {msg.get('id')}: {e}", exc_info=True)
                    results["error"] += 1
                    results["messages"].append({
                        "status": "error",
                        "id": msg.get("id"),
                        "reason": str(e)
                    })
            
            # Save index
            self._save_index()
            
            # Save the IDs of the 3 latest successfully embedded messages
            successfully_embedded = [
                m for m in results["messages"] 
                if m["status"] == "success"
            ]
            
            if successfully_embedded:
                # Sort by ID descending (newest first) and take top 3
                successfully_embedded.sort(key=lambda x: x["id"], reverse=True)
                latest_ids = [m["id"] for m in successfully_embedded[:3]]
                results["latest_embedded_ids"] = latest_ids
                
                # Save to state file
                scraper.process_and_save_latest(messages, n_latest=3)
                logger.info(f"Saved latest embedded message IDs: {latest_ids}")
            
            logger.info(f"Telegram ingestion complete: {results['success']} success, "
                       f"{results['skipped']} skipped, {results['error']} error")
            
            return results
            
        except Exception as e:
            logger.error(f"Error in Telegram ingestion: {e}", exc_info=True)
            results["error"] += 1
            results["messages"].append({
                "status": "error",
                "reason": str(e)
            })
            return results


def get_ingester() -> DocumentIngester:
    """Factory function to get ingester instance"""
    return DocumentIngester()

