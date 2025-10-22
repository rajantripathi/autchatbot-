# 🏗️ Architecture Documentation

Detailed technical documentation of the AUT Chatbot system.

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                       User Interface                         │
│              (Vanilla HTML/CSS/JavaScript)                   │
│                                                              │
│  ┌──────────────┐              ┌──────────────┐           │
│  │  index.html  │              │ manage.html  │           │
│  │  (Chat UI)   │              │  (Admin UI)  │           │
│  └──────┬───────┘              └──────┬───────┘           │
└─────────┼──────────────────────────────┼───────────────────┘
          │                              │
          │         HTTP/JSON            │
          ▼                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI Backend                         │
│                      (app/main.py)                           │
│                                                              │
│  Endpoints:                                                  │
│  • GET  /health                                             │
│  • POST /ask        → Query RAG pipeline                    │
│  • POST /ingest     → Trigger ingestion                     │
│  • GET  /list_docs  → Document inventory                    │
│  • POST /upload     → File upload                           │
│  • POST /add_url    → Add URL to crawl queue               │
│  • DELETE /delete_doc → Remove document                     │
└─────────────────────────────────────────────────────────────┘
          │                              │
          │                              │
          ▼                              ▼
┌──────────────────────┐      ┌──────────────────────┐
│   RAG Pipeline       │      │  Ingestion Pipeline  │
│   (retriever.py)     │      │   (ingest.py)        │
│                      │      │                      │
│  1. Query embedding  │      │  1. Crawl web        │
│  2. Dense retrieval  │      │  2. Load files       │
│  3. BM25 re-rank     │      │  3. Chunk text       │
│  4. LLM generation   │      │  4. Embed chunks     │
│  5. Citation format  │      │  5. Store vectors    │
└──────────────────────┘      └──────────────────────┘
          │                              │
          ▼                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Core RAG Components                       │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │   Embedder   │  │     LLM      │  │   Chunker    │    │
│  │ (embed_      │  │  (llm_       │  │  (chunk.py)  │    │
│  │  ollama.py)  │  │   ollama.py) │  │              │    │
│  └──────────────┘  └──────────────┘  └──────────────┘    │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐                       │
│  │ Vector Store │  │   Crawler    │                       │
│  │  (store.py)  │  │ (crawl_aut   │                       │
│  │              │  │     .py)     │                       │
│  └──────────────┘  └──────────────┘                       │
└─────────────────────────────────────────────────────────────┘
          │                              │
          ▼                              ▼
┌──────────────────────┐      ┌──────────────────────┐
│   Ollama (Host)      │      │  ChromaDB (Volume)   │
│                      │      │                      │
│  • llama3.1:8b      │      │  • Embeddings        │
│  • nomic-embed-text │      │  • Metadata          │
│                      │      │  • Persistent        │
│  Port: 11434         │      │    ./data/vectorstore│
└──────────────────────┘      └──────────────────────┘
```

## Component Details

### 1. Frontend (`app/ui/`)

#### `index.html` - Chat Interface
- **Purpose**: User-facing Q&A interface
- **Features**:
  - Question input with example prompts
  - Real-time answer display
  - Clickable citation links
  - Document count status
  - Last ingestion timestamp
- **API Calls**:
  - `GET /list_docs` - Load stats on page load
  - `POST /ask` - Submit questions

#### `manage.html` - Admin Interface
- **Purpose**: Document management and ingestion control
- **Features**:
  - Drag-and-drop file upload
  - URL addition interface
  - Manual ingestion trigger
  - Document inventory table
  - Delete functionality
  - Statistics dashboard
- **API Calls**:
  - `POST /upload` - Upload files
  - `POST /add_url` - Add URLs
  - `POST /ingest` - Trigger ingestion
  - `GET /list_docs` - Load inventory
  - `DELETE /delete_doc` - Remove documents

### 2. Backend (`app/main.py`)

**Technology**: FastAPI (async-capable)

**Key Features**:
- Auto-generated OpenAPI docs at `/docs`
- CORS enabled for development
- Static file serving for UI
- Global state tracking (`last_ingest_time`)

**Endpoint Breakdown**:

| Endpoint | Method | Purpose | Response Time |
|----------|--------|---------|---------------|
| `/health` | GET | Health check | <10ms |
| `/ask` | POST | Answer question | 2-10s |
| `/ingest` | POST | Ingest documents | 5-30min |
| `/list_docs` | GET | List documents | <100ms |
| `/upload` | POST | Upload file | <1s |
| `/add_url` | POST | Add URL | <100ms |
| `/delete_doc` | DELETE | Delete document | <1s |

### 3. RAG Core Modules (`rag/`)

#### `embed_ollama.py` - Embeddings Wrapper
```python
class OllamaEmbeddings:
    - embed_documents(texts: List[str]) -> List[List[float]]
    - embed_query(text: str) -> List[float]
```
- **Model**: `nomic-embed-text` (768 dimensions)
- **API**: HTTP POST to `{OLLAMA_BASE_URL}/api/embeddings`
- **Batch Processing**: Sequential (no built-in batching)
- **Timeout**: 60 seconds

#### `llm_ollama.py` - LLM Wrapper
```python
class OllamaLLM:
    - generate(prompt, system, temperature, max_tokens) -> str
```
- **Model**: `llama3.1:8b` (configurable)
- **API**: HTTP POST to `{OLLAMA_BASE_URL}/api/generate`
- **Streaming**: Disabled (`stream: false`)
- **Timeout**: 120 seconds

#### `chunk.py` - Text Chunking
```python
chunk_text(text, chunk_size=900, chunk_overlap=120) -> List[Dict]
```
- **Algorithm**: Sentence-based with overlap
- **Token Counting**: `tiktoken` (cl100k_base encoding)
- **Strategy**:
  1. Split text into sentences
  2. Accumulate sentences until chunk_size
  3. Create overlap from previous chunk end
  4. Handle oversized sentences by word-level splitting
- **Output**: List of `{text, metadata, tokens}`

#### `store.py` - Vector Store
```python
class ChromaStore:
    - add_documents(texts, metadatas, ids)
    - query(query_text, n_results, where)
    - delete_by_source(source)
    - get_all_sources()
```
- **Backend**: ChromaDB with DuckDB + Parquet
- **Distance**: Cosine similarity
- **Persistence**: Auto-persists on every write
- **Location**: `./data/vectorstore/`

#### `crawl_aut.py` - Web Crawler
```python
class AUTCrawler:
    - crawl() -> List[Dict[str, Any]]
```
- **Features**:
  - Sitemap.xml parsing
  - Robots.txt compliance
  - Rate limiting (0.3s default)
  - HTTP 429 backoff handling
  - Same-domain filtering
  - URL normalization (remove fragments)
  - Content deduplication (SHA256)
  - HTML cleaning (readability-lxml + BeautifulSoup)
  - Language detection (Cyrillic vs. Latin)
- **Blocked Patterns**:
  - `/wp-admin`, `/login`, `/cart`, `/checkout`
  - Binary files (`.jpg`, `.pdf`, `.zip`, etc.)

#### `ingest.py` - Document Ingestion
```python
class DocumentIngester:
    - ingest_file(file_path) -> Dict
    - ingest_url(url, text, metadata) -> Dict
    - ingest_inbox() -> Dict
    - ingest_urls_file() -> Dict
    - delete_document(doc_id) -> bool
    - list_documents() -> List[Dict]
```
- **Supported Formats**:
  - PDF → PyMuPDF (`fitz`)
  - DOCX → `python-docx`
  - TXT/MD → Direct read
  - CSV/XLSX → `pandas`
  - HTML → BeautifulSoup
- **Deduplication**: SHA256 hash of file content
- **Metadata Storage**: JSON file at `./data/index.json`
- **Idempotency**: Skip already-ingested documents

#### `retriever.py` - Hybrid Retrieval + QA
```python
class HybridRetriever:
    - retrieve(query) -> List[Dict]
    - answer_question(question) -> Dict
```
- **Retrieval Algorithm**:
  1. **Dense Retrieval**: Query ChromaDB for top 24 chunks
  2. **BM25 Re-ranking**: Score chunks with BM25Okapi
  3. **Combine Scores**: `bm25_score - (distance * 0.5)`
  4. **Return Top K**: Default 8 chunks
- **QA Prompt Structure**:
  - System: Role definition + rules
  - Context: Numbered chunks with citations
  - Question: User query
  - Temperature: 0.3 (low for factual answers)
- **Citation Tracking**: Maps sources to [1], [2], etc.

### 4. Data Persistence

#### Volumes & Directories
```
data/
├── inbox/              # Uploaded files (transient)
├── urls.txt            # URLs to crawl
├── vectorstore/        # ChromaDB persistence
│   ├── chroma.sqlite3
│   └── ...
└── index.json          # Document registry
```

#### `index.json` Structure
```json
{
  "documents": {
    "sha256_hash": {
      "source": "path/or/url",
      "type": "pdf|html|docx|...",
      "name": "display_name",
      "n_chunks": 42,
      "created_at": "2024-01-01T12:00:00"
    }
  }
}
```

### 5. Docker Setup

#### `Dockerfile`
- **Base**: `python:3.11-slim`
- **System Deps**: `build-essential`, `libxml2-dev`, `libxslt-dev`
- **Working Dir**: `/app`
- **Exposed Port**: 8000
- **CMD**: `uvicorn app.main:app --host 0.0.0.0 --port 8000`

#### `docker-compose.yml`
- **Service**: `api`
- **Volumes**:
  - `./data:/app/data` (persistence)
  - `./app:/app/app` (hot reload in dev)
  - `./rag:/app/rag` (hot reload in dev)
- **Extra Hosts**: `host.docker.internal:host-gateway` (Ollama access)
- **Restart Policy**: `unless-stopped`

## Data Flow

### Ingestion Flow

```
1. User Action
   ├─ Upload file → /upload → data/inbox/
   └─ Add URL → /add_url → data/urls.txt

2. Trigger /ingest

3. Process Inbox Files
   ├─ For each file:
   │   ├─ Load content (PDF, DOCX, etc.)
   │   ├─ Compute SHA256 hash
   │   ├─ Check if already ingested
   │   ├─ Chunk text (900 tokens, 120 overlap)
   │   ├─ Generate embeddings (Ollama)
   │   ├─ Store in ChromaDB
   │   └─ Update index.json

4. Process URLs
   ├─ For each URL in urls.txt:
   │   ├─ Crawl website (sitemap + links)
   │   ├─ For each page:
   │   │   ├─ Clean HTML
   │   │   ├─ Compute content hash
   │   │   ├─ Check if duplicate
   │   │   ├─ Chunk text
   │   │   ├─ Generate embeddings
   │   │   └─ Store in ChromaDB

5. Return Summary
   └─ {files_success, urls_success, total_chunks}
```

### Query Flow

```
1. User submits question → POST /ask

2. Embed question
   └─ Ollama nomic-embed-text → query_vector

3. Dense retrieval
   └─ ChromaDB.query(query_vector, n=24) → chunks

4. BM25 re-ranking
   ├─ Tokenize chunks and query
   ├─ BM25Okapi.get_scores()
   ├─ Combine: bm25_score - (distance * 0.5)
   └─ Sort and take top 8

5. Build context
   ├─ Deduplicate sources
   ├─ Assign citation numbers [1], [2], ...
   └─ Format: "[1] chunk_text\n[2] chunk_text..."

6. Generate answer
   ├─ Build prompt (system + context + question)
   ├─ Ollama llama3.1:8b.generate()
   └─ Parse response

7. Return
   └─ {answer, citations, chunks_used}
```

## Configuration

### Environment Variables

```bash
# Ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3.1:8b
OLLAMA_EMBED_MODEL=nomic-embed-text

# Crawler
SITE_ROOT=https://aut-edu.uz
CRAWL_MAX_PAGES=1000
CRAWL_DELAY_SEC=0.3

# RAG
TOP_K_DENSE=24      # Dense retrieval results
TOP_K_FINAL=8       # Final re-ranked results
CHUNK_SIZE=900      # Tokens per chunk
CHUNK_OVERLAP=120   # Overlap tokens
```

### Tuning Guidelines

| Parameter | Lower Value | Higher Value | Trade-off |
|-----------|-------------|--------------|-----------|
| `TOP_K_DENSE` | Faster, less context | Slower, more context | Speed vs. Accuracy |
| `TOP_K_FINAL` | Faster, focused | Slower, comprehensive | Speed vs. Coverage |
| `CHUNK_SIZE` | More chunks, granular | Fewer chunks, context | Granularity vs. Context |
| `CHUNK_OVERLAP` | Less redundancy | More continuity | Storage vs. Coherence |
| `CRAWL_DELAY_SEC` | Faster crawl | Polite crawl | Speed vs. Server load |

## Security Considerations

### Current Implementation
- ✅ Robots.txt compliance
- ✅ Rate limiting
- ✅ Same-domain restriction
- ✅ Admin path blocking
- ✅ Content hash verification
- ✅ Docker isolation

### Production Recommendations
- [ ] Add authentication for `/manage` endpoints
- [ ] Implement API rate limiting (FastAPI-Limiter)
- [ ] Add HTTPS/TLS
- [ ] Sanitize uploaded files (virus scan)
- [ ] Validate URL schemes (block file://, etc.)
- [ ] Add CSRF protection
- [ ] Implement user sessions
- [ ] Add logging and audit trails

## Performance Optimization

### Current Bottlenecks
1. **Embedding Generation**: ~100-200ms per chunk (sequential)
2. **LLM Generation**: 2-5s per query
3. **Web Crawling**: Limited by rate limiting (0.3s/page)

### Optimization Strategies

#### 1. Batch Embeddings
```python
# Instead of sequential
for chunk in chunks:
    embed = embedder.embed(chunk)

# Use batch
embeddings = embedder.embed_documents(chunks)
```

#### 2. Caching
```python
# Add Redis cache for common queries
@cache.memoize(timeout=3600)
def answer_question(question):
    ...
```

#### 3. Async Processing
```python
# Use async Ollama calls
async def embed_async(text):
    async with httpx.AsyncClient() as client:
        ...
```

#### 4. Parallel Crawling
```python
# Use asyncio for concurrent crawling
async def crawl_parallel(urls, max_concurrent=5):
    ...
```

## Monitoring & Observability

### Recommended Tools
- **Logs**: `docker compose logs -f | grep ERROR`
- **Metrics**: Prometheus + Grafana
- **Tracing**: OpenTelemetry
- **Profiling**: cProfile for Python code

### Key Metrics to Track
- Query latency (p50, p95, p99)
- Embedding generation time
- LLM generation time
- Crawl success rate
- Storage size growth
- Error rates by endpoint

## Scalability

### Horizontal Scaling
- Use load balancer (nginx/Traefik)
- Run multiple API containers
- Share ChromaDB via network volume (NFS/Ceph)
- Use Redis for shared cache

### Vertical Scaling
- Increase Docker memory limits
- Use GPU for Ollama (faster inference)
- Upgrade to larger models (llama3:70b)
- Increase ChromaDB HNSW parameters

---

**For implementation details, see source code comments in `rag/*.py` and `app/*.py`**

