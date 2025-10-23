"""FastAPI Backend for AUT Chatbot."""
import asyncio
import logging
import os
import shutil
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests
from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from pydantic import BaseModel

# Load environment variables
load_dotenv()

from rag.ingest import get_ingester
from rag.retriever import get_retriever
from rag.store import get_store


# Initialize logger
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AUT Chatbot API",
    description="RAG-powered chatbot for AUT-EDU.UZ",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
last_ingest_time = None


# Request/Response models
class QuestionRequest(BaseModel):
    question: str


class QuestionResponse(BaseModel):
    answer: str
    citations: list
    chunks_used: int


class IngestResponse(BaseModel):
    status: str
    files_success: int
    files_skipped: int
    files_error: int
    urls_success: int
    urls_skipped: int
    urls_error: int
    total_chunks: int
    timestamp: str


class DebugRetrievalScore(BaseModel):
    hybrid: float
    hybrid_norm: float
    bm25: float
    bm25_norm: float
    dense_similarity: float
    dense_similarity_norm: float
    dense_distance: float


class DebugRetrievalResult(BaseModel):
    rank: int
    rank_dense: int
    id: Optional[str]
    text: str
    metadata: Dict[str, Any]
    scores: DebugRetrievalScore


class DebugRetrievalRequest(BaseModel):
    query: str
    top_k_dense: Optional[int] = None
    top_k_final: Optional[int] = None


class DebugRetrievalResponse(BaseModel):
    query: str
    top_k_dense: int
    top_k_final: int
    dense_candidates: int
    results: List[DebugRetrievalResult]


def require_debug_token(x_debug_token: str = Header(..., alias="X-Debug-Token")) -> None:
    expected = os.getenv("DEBUG_RETRIEVAL_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail="DEBUG_RETRIEVAL_TOKEN is not configured")
    if x_debug_token != expected:
        raise HTTPException(status_code=401, detail="Invalid debug token")


async def _wait_for_weaviate() -> None:
    """Wait for the configured Weaviate instance to report ready."""

    base_url = os.getenv("WEAVIATE_URL")
    if not base_url:
        logger.info("WEAVIATE_URL not set; skipping Weaviate readiness check")
        return

    ready_path = os.getenv("WEAVIATE_READY_PATH", "/v1/.well-known/ready")
    retries = int(os.getenv("WEAVIATE_READY_RETRIES", "12"))
    interval = float(os.getenv("WEAVIATE_READY_INTERVAL", "2.0"))
    timeout = float(os.getenv("WEAVIATE_READY_TIMEOUT", "5.0"))

    ready_url = f"{base_url.rstrip('/')}{ready_path}"
    last_error: Optional[str] = None

    for attempt in range(1, retries + 1):
        try:
            response = requests.get(ready_url, timeout=timeout)
            if response.status_code == 200:
                logger.info("Weaviate ready after %s attempt(s)", attempt)
                return
            last_error = f"status={response.status_code} body={response.text}".strip()
        except requests.RequestException as exc:
            last_error = str(exc)

        logger.warning(
            "Weaviate not ready (attempt %s/%s): %s",
            attempt,
            retries,
            last_error,
        )
        await asyncio.sleep(interval)

    logger.error("Weaviate failed to become ready after %s attempts: %s", retries, last_error)
    raise RuntimeError(f"Weaviate not ready: {last_error}")


@app.on_event("startup")
async def ensure_dependencies_ready() -> None:
    await _wait_for_weaviate()


# Endpoints
@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok"}


@app.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """Answer a question using RAG"""
    try:
        retriever = get_retriever()
        result = retriever.answer_question(request.question)
        
        return QuestionResponse(
            answer=result["answer"],
            citations=result["citations"],
            chunks_used=result["chunks_used"]
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest", response_model=IngestResponse)
async def ingest_documents():
    """
    Ingest documents from:
    1. data/inbox/ (files)
    2. data/urls.txt (URLs to crawl)
    """
    global last_ingest_time
    
    try:
        ingester = get_ingester()
        
        # Ingest files from inbox
        file_results = ingester.ingest_inbox()
        
        # Ingest URLs (includes crawling)
        url_results = ingester.ingest_urls_file()
        
        # Update last ingest time
        last_ingest_time = datetime.now().isoformat()
        
        # Count total chunks
        store = get_store()
        total_chunks = store.count()
        
        return IngestResponse(
            status="success",
            files_success=file_results["success"],
            files_skipped=file_results["skipped"],
            files_error=file_results["error"],
            urls_success=url_results["success"],
            urls_skipped=url_results["skipped"],
            urls_error=url_results["error"],
            total_chunks=total_chunks,
            timestamp=last_ingest_time
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/list_docs")
async def list_documents():
    """List all ingested documents"""
    try:
        ingester = get_ingester()
        docs = ingester.list_documents()
        
        store = get_store()
        total_chunks = store.count()
        
        return {
            "documents": docs,
            "total_docs": len(docs),
            "total_chunks": total_chunks,
            "last_ingest": last_ingest_time
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/debug/retrieval", response_model=DebugRetrievalResponse)
async def debug_retrieval_endpoint(
    payload: DebugRetrievalRequest,
    _: None = Depends(require_debug_token),
):
    try:
        retriever = get_retriever()
        diagnostics = retriever.diagnostics(
            query=payload.query,
            top_k_dense=payload.top_k_dense,
            top_k_final=payload.top_k_final,
        )
        return diagnostics
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/delete_doc")
async def delete_document(id: str):
    """Delete a document and its chunks"""
    try:
        ingester = get_ingester()
        success = ingester.delete_document(id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return {"status": "success", "id": id}
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a file to inbox directory"""
    try:
        inbox_dir = os.getenv("INBOX_DIR", "./data/inbox")
        os.makedirs(inbox_dir, exist_ok=True)
        
        file_path = os.path.join(inbox_dir, file.filename)
        
        # Save file
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        
        return {
            "status": "success",
            "filename": file.filename,
            "message": "File uploaded. Click 'Ingest now' to process it."
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/add_url")
async def add_url(url: str):
    """Add a URL to urls.txt"""
    try:
        urls_file = os.getenv("URLS_FILE", "./data/urls.txt")
        
        # Read existing URLs
        existing_urls = set()
        if os.path.exists(urls_file):
            with open(urls_file, 'r') as f:
                existing_urls = set(line.strip() for line in f if line.strip())
        
        # Add new URL if not exists
        if url not in existing_urls:
            with open(urls_file, 'a') as f:
                f.write(f"{url}\n")
            return {
                "status": "success",
                "url": url,
                "message": "URL added. Click 'Ingest now' to crawl it."
            }
        else:
            return {
                "status": "skipped",
                "url": url,
                "message": "URL already exists"
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Serve frontend
@app.get("/", response_class=HTMLResponse)
async def serve_index():
    """Serve index.html"""
    index_path = os.path.join(os.path.dirname(__file__), "ui", "index.html")
    if os.path.exists(index_path):
        with open(index_path, 'r') as f:
            return f.read()
    else:
        return "<h1>Frontend not found</h1>"


@app.get("/manage", response_class=HTMLResponse)
async def serve_manage():
    """Serve manage.html"""
    manage_path = os.path.join(os.path.dirname(__file__), "ui", "manage.html")
    if os.path.exists(manage_path):
        with open(manage_path, 'r') as f:
            return f.read()
    else:
        return "<h1>Manage page not found</h1>"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

