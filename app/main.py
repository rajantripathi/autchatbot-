"""
FastAPI Backend for AUT Chatbot
Endpoints: /health, /ask, /ingest, /list_docs, /delete_doc, /upload
"""
import os
import shutil
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),  # Log to console (Docker logs)
        logging.FileHandler('/app/data/chatbot.log')  # Log to file in mounted volume
    ],
    force=True  # Override any existing logging config
)
logger = logging.getLogger(__name__)
logger.info("AUT Chatbot starting up...")

# Import RAG modules
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.retriever import get_retriever
from rag.ingest import get_ingester
from rag.store import get_store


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
        
        # Ingest files from inbox only (no web crawling)
        file_results = ingester.ingest_inbox()
        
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
            urls_success=0,
            urls_skipped=0,
            urls_error=0,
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
    """Add a URL to urls.txt or trigger Telegram channel scraping if URL is '1'"""
    try:
        # Special case: if URL is "1", trigger Telegram channel scraping
        if url.strip() == "1":
            try:
                logger.info("Triggering Telegram channel scraping...")
                ingester = get_ingester()
                results = ingester.ingest_telegram_channel(limit=100)
                
                message = (
                    f"Telegram channel scraped! "
                    f"{results['success']} messages embedded, "
                    f"{results['skipped']} skipped, "
                    f"{results['error']} errors. "
                )
                
                if results['latest_embedded_ids']:
                    message += f"Latest embedded IDs: {results['latest_embedded_ids']}"
                
                # Include error details if there are errors
                if results['error'] > 0:
                    error_messages = [
                        m.get('reason', 'Unknown error') 
                        for m in results.get('messages', []) 
                        if m.get('status') == 'error'
                    ]
                    if error_messages:
                        message += f" Errors: {', '.join(error_messages[:3])}"  # Show first 3 errors
                        logger.error(f"Telegram scraping encountered errors: {error_messages}")
                
                return {
                    "status": "success",
                    "url": url,
                    "message": message,
                    "telegram_results": results
                }
            except RuntimeError as e:
                # RuntimeError is used for authentication issues
                error_msg = str(e)
                logger.error(f"Telegram authentication error: {error_msg}")
                return {
                    "status": "error",
                    "url": url,
                    "message": f"⚠️ {error_msg}",
                    "telegram_results": {
                        "error": error_msg,
                        "help": "Run 'python authenticate_telegram.py' on the host machine to authenticate."
                    }
                }
            except Exception as e:
                logger.error(f"Telegram scraping error: {e}", exc_info=True)
                return {
                    "status": "error",
                    "url": url,
                    "message": f"Telegram scraping failed: {str(e)}"
                }
        
        # Normal URL handling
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

