# 🚀 Quick Start Guide

Get up and running in 5 minutes!

## Prerequisites Checklist

- [ ] **Docker** installed ([Get Docker](https://docs.docker.com/get-docker/))
- [ ] **Ollama** installed ([Get Ollama](https://ollama.ai))

## Step-by-Step Setup

### 1. Install Ollama Models (One-time, ~10-15 minutes)

```bash
# Pull the LLM model (~4.7 GB)
ollama pull llama3.1:8b

# Pull the embedding model (~274 MB)
ollama pull nomic-embed-text

# Verify models are installed
ollama list
```

Expected output:
```
NAME                    ID              SIZE      MODIFIED
llama3.1:8b            xyz...          4.7 GB    X minutes ago
nomic-embed-text       abc...          274 MB    X minutes ago
```

### 2. Start Ollama (if not running)

**On Linux/WSL2:**
```bash
ollama serve
```

**On macOS/Windows:**
The Ollama app should start automatically. Check your system tray/menu bar.

**Verify it's running:**
```bash
curl http://localhost:11434/api/tags
```

If this returns JSON, you're good! ✅

### 3. Build and Start the Chatbot

```bash
cd /home/aut/projects/autchatbot

# Build and start (first time takes 2-3 minutes)
docker compose up --build -d

# Watch the logs (Ctrl+C to exit viewing, container keeps running)
docker compose logs -f
```

Wait until you see:
```
autchatbot | INFO:     Application startup complete.
autchatbot | INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 4. Ingest Data

Open your browser to **http://localhost:8000/manage**

1. Click the big **"🚀 Ingest Now"** button
2. Wait 5-15 minutes while it crawls https://aut-edu.uz
3. You'll see a success message with stats like:
   ```
   ✅ Ingestion complete!
   Files: 0 success, 0 skipped, 0 errors
   URLs: 47 success, 12 skipped, 0 errors
   Total chunks: 312
   ```

### 5. Ask Questions!

Open **http://localhost:8000/** and try:

- "What are the tuition fees for international students?"
- "Show me the Fall 2024 timetable for Computer Science"
- "List all student clubs and their meeting times"
- "How do I apply for admission?"

## ✅ Success Checklist

After setup, you should see:

- ✅ Ollama models downloaded (`ollama list` shows both models)
- ✅ Docker container running (`docker ps` shows `autchatbot`)
- ✅ Web UI accessible at http://localhost:8000
- ✅ Documents ingested (see count on homepage)
- ✅ Questions get answered with citations

## 🔧 Troubleshooting

### "Cannot connect to Ollama"

**Fix:**
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# If not, start it:
ollama serve  # Linux/WSL
# OR restart Ollama app (macOS/Windows)
```

### "No documents found"

**Fix:**
1. Go to http://localhost:8000/manage
2. Click "Ingest Now"
3. Wait for completion

### "Docker container won't start"

**Fix:**
```bash
# Check logs for errors
docker compose logs

# Common issue: Ollama not running (see above)
# Try rebuilding:
docker compose down
docker compose up --build
```

### "Answers are slow or wrong"

**Fix:**
1. Reduce retrieval size in `.env`:
   ```bash
   TOP_K_DENSE=12
   TOP_K_FINAL=4
   ```
2. Restart: `docker compose restart`

## 📊 Usage Examples

### Add Your Own Documents

**Upload files:**
1. Go to http://localhost:8000/manage
2. Drag & drop PDF/DOCX files
3. Click "Ingest Now"

**Add URLs:**
1. Enter URL in the box
2. Click "Add URL"
3. Click "Ingest Now"

### Reset Everything

```bash
docker compose down
rm -rf data/vectorstore data/index.json
docker compose up -d
# Then re-ingest from /manage
```

## 🎯 Next Steps

- Read the full [README.md](README.md) for advanced configuration
- Add more URLs to `data/urls.txt`
- Upload course PDFs and handbooks
- Customize the prompt in `rag/retriever.py`

## 🆘 Still Having Issues?

1. Check Docker logs: `docker compose logs -f`
2. Verify Python syntax: `python3 verify.py`
3. Ensure ports 8000 and 11434 are free
4. Try the setup script: `./setup.sh`

---

**Need help?** Check the [README.md](README.md) for detailed documentation.

