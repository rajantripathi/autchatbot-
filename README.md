# AUT Chatbot - RAG-Powered FAQ System

<!-- badges-start -->
![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11-blue.svg)
![Last Commit](https://img.shields.io/github/last-commit/rajantripathi/autchatbot-)
![Stars](https://img.shields.io/github/stars/rajantripathi/autchatbot-?style=social)
![Issues](https://img.shields.io/github/issues/rajantripathi/autchatbot-)
![Code Style: ruff](https://img.shields.io/badge/code%20style-ruff-261230.svg)
![rag](https://img.shields.io/badge/rag-informational.svg)
![ollama](https://img.shields.io/badge/ollama-informational.svg)
![chatbot](https://img.shields.io/badge/chatbot-informational.svg)
<!-- badges-end -->


A complete, open-source RAG (Retrieval-Augmented Generation) chatbot that scrapes **https://aut-edu.uz** and answers FAQs about timetables, clubs, fees, and courses using **100% local AI** with Ollama.

## 🌟 Features

- **100% Local**: No OpenAI/HuggingFace API keys required - uses only Ollama
- **Smart Web Crawler**: Automatically scrapes aut-edu.uz with sitemap support and rate limiting
- **Multi-Format Support**: Ingest PDF, DOCX, TXT, MD, CSV, XLSX, HTML files
- **Hybrid Retrieval**: Dense vector search + BM25 re-ranking for better results
- **Citation System**: Every answer includes clickable source citations
- **Multilingual**: Handles Uzbek, Russian, and English queries
- **Modern UI**: Clean, responsive vanilla HTML/JS interface
- **Docker Ready**: Single-service deployment with docker-compose

## 🏗️ Architecture

### Stack
- **Backend**: FastAPI (Python 3.11)
- **Frontend**: Vanilla HTML/CSS/JavaScript
- **Vector DB**: ChromaDB (persistent)
- **Embeddings**: `nomic-embed-text` via Ollama
- **LLM**: `llama3.1:8b` via Ollama
- **Deployment**: Docker Compose

### Core Components

```
autchatbot/
├── app/
│   ├── main.py              # FastAPI endpoints
│   └── ui/
│       ├── index.html       # Chat interface
│       └── manage.html      # Document management
├── rag/
│   ├── embed_ollama.py      # Embedding wrapper
│   ├── llm_ollama.py        # LLM wrapper
│   ├── chunk.py             # Text chunking
│   ├── store.py             # ChromaDB interface
│   ├── crawl_aut.py         # Web crawler
│   ├── ingest.py            # Document ingestion
│   └── retriever.py         # Hybrid retrieval + QA
├── data/
│   ├── inbox/               # Drop files here
│   ├── urls.txt             # URLs to crawl
│   ├── vectorstore/         # ChromaDB storage
│   └── index.json           # Document registry
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 🚀 Quick Start

### Prerequisites

1. **Docker & Docker Compose** installed
2. **Ollama** installed on host machine ([Install Ollama](https://ollama.ai))

### Step 1: Install Ollama Models

```bash
# Install required models
ollama pull llama3.1:8b
ollama pull nomic-embed-text

# Verify Ollama is running
curl http://localhost:11434/api/tags
```

### Step 2: Set Up the Project

```bash
# Clone or navigate to project directory
cd /home/aut/projects/autchatbot

# Create environment file
cat > .env << 'EOF'
# Ollama Configuration
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3.1:8b
OLLAMA_EMBED_MODEL=nomic-embed-text

# Target Site Configuration
SITE_ROOT=https://aut-edu.uz
CRAWL_MAX_PAGES=1000
CRAWL_DELAY_SEC=0.3

# Application Settings
CHROMA_PERSIST_DIR=./data/vectorstore
INDEX_PATH=./data/index.json
INBOX_DIR=./data/inbox
URLS_FILE=./data/urls.txt

# Retrieval Configuration
TOP_K_DENSE=24
TOP_K_FINAL=8
CHUNK_SIZE=900
CHUNK_OVERLAP=120
EOF
```

### Step 3: Build and Run

```bash
# Build and start the container
docker compose up --build -d

# Check logs
docker compose logs -f
```

### Step 4: Ingest Data

1. Open **http://localhost:8000/manage** in your browser
2. The default URL `https://aut-edu.uz/` is already in `data/urls.txt`
3. Click **"🚀 Ingest Now"** to start crawling
4. Wait for the crawler to finish (may take 5-15 minutes depending on site size)

### Step 5: Ask Questions!

1. Open **http://localhost:8000/** in your browser
2. Try example questions:
   - "Show Fall timetable for Year-1 CS"
   - "List student clubs and meeting times"
   - "What are international fees and payment deadlines?"
   - "Tell me about Computer Science courses"

## 📚 Usage Guide

### Web Interface

#### Chat Page (`/`)
- Enter questions in natural language
- Supports English, Russian, and Uzbek
- Click example questions for inspiration
- View answers with clickable citations
- See document statistics

#### Manage Page (`/manage`)
- **Upload Files**: Drag & drop or click to upload PDFs, DOCX, etc.
- **Add URLs**: Enter URLs to crawl (supports sitemap.xml)
- **Ingest Now**: Process uploaded files and crawl URLs
- **View Inventory**: See all documents and their chunks
- **Delete**: Remove documents you don't need

### API Endpoints

```bash
# Health check
curl http://localhost:8000/health

# Ask a question
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the tuition fees?"}'

# List documents
curl http://localhost:8000/list_docs

# Trigger ingestion
curl -X POST http://localhost:8000/ingest

# Upload file
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf"

# Add URL
curl -X POST "http://localhost:8000/add_url?url=https://aut-edu.uz/fees"

# Delete document
curl -X DELETE "http://localhost:8000/delete_doc?id=abc123..."
```

### Retrieval Debugging

Use the retrieval probe to inspect how dense and lexical signals contribute to the final hybrid ranking.

```bash
python scripts/debug_retrieval.py "When do classes start?"
```

Example output:

```
Query: When do classes start?
Dense top-k=24 • Final top-k=8

#1 hybrid=0.833 (bm25=1.000, dense=0.912, dist=0.143)
   id: timetable-row-002
   metadata: {"source": "https://aut-edu.uz/schedule", "type": "html", "title": "Spring timetable", "row_index": 2}
   text: Classes for the spring term begin on 2 September 2024 with introductory sessions for first-year cohorts …

#2 hybrid=0.511 (bm25=0.642, dense=0.577, dist=0.388)
   id: announcement-014
   metadata: {"source": "https://aut-edu.uz/news/opening-day", "type": "html", "title": "Opening day update"}
   text: Orientation week starts on 28 August and runs through 1 September, culminating in the first day of instruction …

Tip: pass --json for machine-readable output.
```

You can also inspect retrieval directly from the API (token protected) using `/debug/retrieval`:

```bash
curl -X POST http://localhost:8000/debug/retrieval \
  -H "Content-Type: application/json" \
  -H "X-Debug-Token: $DEBUG_RETRIEVAL_TOKEN" \
  -d '{"query": "When do classes start?", "top_k_final": 3}'
```

Example JSON snippet (showing normalized hybrid/BM25/dense scores):

```json
{
  "query": "When do classes start?",
  "top_k_dense": 24,
  "top_k_final": 3,
  "dense_candidates": 24,
  "results": [
    {
      "rank": 1,
      "rank_dense": 1,
      "scores": {
        "hybrid_norm": 0.833,
        "bm25_norm": 1.0,
        "dense_similarity_norm": 0.912,
        "dense_distance": 0.143
      },
      "metadata": {"source": "https://aut-edu.uz/schedule"}
    }
  ]
}
```

### Adding Documents

#### Method 1: Upload Files
1. Go to `/manage`
2. Drag & drop files into the upload zone
3. Click "Ingest Now"

#### Method 2: Copy to Inbox
```bash
cp my-document.pdf data/inbox/
# Then click "Ingest Now" in the UI
```

#### Method 3: Add URLs
1. Go to `/manage`
2. Enter URL in the text box
3. Click "Add URL"
4. Click "Ingest Now" to crawl

Or edit `data/urls.txt` directly:
```bash
echo "https://aut-edu.uz/admissions" >> data/urls.txt
```

## 🔧 Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://host.docker.internal:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3.1:8b` | LLM model for generation |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `SITE_ROOT` | `https://aut-edu.uz` | Base URL for crawling |
| `CRAWL_MAX_PAGES` | `1000` | Maximum pages to crawl |
| `CRAWL_DELAY_SEC` | `0.3` | Delay between requests |
| `TOP_K_DENSE` | `24` | Dense retrieval results |
| `TOP_K_FINAL` | `8` | Final re-ranked results |
| `DEBUG_RETRIEVAL_TOKEN` | _(required)_ | Shared secret for /debug/retrieval endpoint |
| `CHUNK_SIZE` | `900` | Chunk size in tokens |
| `CHUNK_OVERLAP` | `120` | Overlap between chunks |

### Crawler Behavior

The crawler automatically:
- ✅ Respects `robots.txt`
- ✅ Handles HTTP 429 rate limiting with backoff
- ✅ Parses `sitemap.xml` if available
- ✅ Follows only same-domain links
- ✅ Deduplicates by URL and content hash
- ✅ Blocks admin paths (`/wp-admin`, `/login`, etc.)
- ✅ Cleans HTML (removes nav, footer, scripts)
- ✅ Extracts readable content with readability-lxml

### Supported File Types

| Type | Extensions | Notes |
|------|------------|-------|
| PDF | `.pdf` | Via PyMuPDF |
| Word | `.docx` | Via python-docx |
| Text | `.txt`, `.md` | Direct read |
| Tables | `.csv`, `.xlsx` | Via pandas |
| HTML | `.html`, `.htm` | BeautifulSoup cleanup |

## 🛠️ Development

### Running Without Docker

```bash
# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file (see Step 2 above)

# Run the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Project Structure Details

- **`rag/embed_ollama.py`**: HTTP wrapper for Ollama embeddings API
- **`rag/llm_ollama.py`**: HTTP wrapper for Ollama generation API
- **`rag/chunk.py`**: Smart text chunking with tiktoken
- **`rag/store.py`**: ChromaDB persistence layer
- **`rag/crawl_aut.py`**: Web crawler with sitemap + robots.txt support
- **`rag/ingest.py`**: Unified document ingestion with deduplication
- **`rag/retriever.py`**: Hybrid retrieval (dense + BM25) + QA prompt

### Key Design Decisions

1. **Hybrid Retrieval**: Combines dense embeddings (semantic) with BM25 (keyword) for robust retrieval
2. **Idempotent Ingestion**: SHA256 hashing prevents duplicate documents
3. **Citation Tracking**: Maps chunks back to sources for transparency
4. **Chunking Strategy**: ~900 tokens with 120 overlap balances context and granularity
5. **Low Temperature**: Uses 0.3 for factual, consistent answers

## 🔄 Maintenance

### Reset Everything
```bash
# Stop container
docker compose down

# Delete vector store and index
rm -rf data/vectorstore data/index.json

# Restart and re-ingest
docker compose up -d
```

### Update Ollama Models
```bash
ollama pull llama3.1:8b
ollama pull nomic-embed-text
```

### View Logs
```bash
docker compose logs -f
```

### Backup Data
```bash
# Backup vector store and index
tar -czf backup-$(date +%Y%m%d).tar.gz data/vectorstore data/index.json data/urls.txt
```

## 🐛 Troubleshooting

### Ollama Connection Issues

**Problem**: "Connection refused" or "Cannot connect to Ollama"

**Solution**:
```bash
# Check Ollama is running
curl http://localhost:11434/api/tags

# If not running, start Ollama service
# On Linux/WSL2:
ollama serve

# On macOS/Windows, the app should auto-start
```

**Docker on WSL2**: Ensure `.env` uses `http://host.docker.internal:11434`

### No Results from Crawler

**Problem**: Crawler runs but finds 0 pages

**Solutions**:
1. Check `robots.txt` isn't blocking: `curl https://aut-edu.uz/robots.txt`
2. Verify URL is accessible: `curl -I https://aut-edu.uz/`
3. Check Docker logs for errors: `docker compose logs -f`
4. Increase `CRAWL_MAX_PAGES` in `.env`

### Slow Responses

**Problem**: Questions take >30 seconds

**Solutions**:
1. Reduce `TOP_K_DENSE` from 24 to 12
2. Reduce `TOP_K_FINAL` from 8 to 4
3. Use a smaller LLM: `ollama pull llama3.1:8b` → `llama3:8b`
4. Ensure Ollama is running on GPU (if available)

### Out of Memory

**Problem**: Docker container crashes

**Solutions**:
1. Increase Docker memory limit (Docker Desktop settings)
2. Use smaller model: `phi3:mini` instead of `llama3.1:8b`
3. Reduce chunk size and retrieval parameters

## 📝 License

MIT License - Feel free to use for educational and commercial projects.

## 🤝 Contributing

Contributions welcome! Areas for improvement:
- [ ] Add more sophisticated language detection
- [ ] Implement conversation history/context
- [ ] Add semantic caching for common queries
- [ ] Support for PDF with tables/images
- [ ] Admin authentication for `/manage`

## 📞 Support

For AUT-specific questions, visit:
- **Website**: https://aut-edu.uz
- **Email**: info@aut-edu.uz

For technical issues with this chatbot:
- Check logs: `docker compose logs -f`
- Verify Ollama: `curl http://localhost:11434/api/tags`
- Reset data: See "Reset Everything" above

---

**Built with ❤️ for American University of Technology(AUT) students and staff**

