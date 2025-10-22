# 🚀 Getting Started Checklist

Complete this checklist to get your AUT Chatbot running!

## ✅ Pre-Installation Checklist

### System Requirements
- [ ] **Operating System**: Linux, macOS, or Windows with WSL2
- [ ] **RAM**: Minimum 8GB (16GB recommended)
- [ ] **Disk Space**: ~15GB free (models + data)
- [ ] **Ports Available**: 8000 (web UI), 11434 (Ollama)

### Required Software
- [ ] **Docker** installed
  - Run: `docker --version`
  - Should show: `Docker version XX.XX.X`
  - Install from: https://docs.docker.com/get-docker/

- [ ] **Docker Compose** installed
  - Run: `docker compose version`
  - Should show: `Docker Compose version vX.XX.X`
  - Usually included with Docker Desktop

- [ ] **Ollama** installed
  - Run: `ollama --version`
  - Install from: https://ollama.ai
  - Linux: `curl -fsSL https://ollama.ai/install.sh | sh`

## ✅ Installation Checklist

### Step 1: Verify Project Files
```bash
cd /home/aut/projects/autchatbot
ls -la
```

You should see:
- [ ] `app/` directory
- [ ] `rag/` directory
- [ ] `data/` directory
- [ ] `.env` file
- [ ] `docker-compose.yml`
- [ ] `requirements.txt`
- [ ] `README.md`

### Step 2: Install Ollama Models (~10-15 minutes)

```bash
# Start Ollama (if not running)
ollama serve  # Linux/WSL - run in separate terminal
# OR just launch Ollama app on macOS/Windows

# Pull LLM model (~4.7 GB)
ollama pull llama3.1:8b
```
- [ ] Model downloaded successfully

```bash
# Pull embedding model (~274 MB)
ollama pull nomic-embed-text
```
- [ ] Model downloaded successfully

```bash
# Verify both models
ollama list
```
- [ ] Both models appear in the list

### Step 3: Verify Ollama is Running

```bash
curl http://localhost:11434/api/tags
```
- [ ] Returns JSON with model list (not an error)

### Step 4: Run System Verification

```bash
cd /home/aut/projects/autchatbot
python3 verify.py
```
- [ ] All checks pass (shows ✅)
- [ ] No import errors
- [ ] FastAPI app loads

**If verification fails**, check:
- Python 3.11+ installed: `python3 --version`
- Install deps: `pip install -r requirements.txt`

### Step 5: Build Docker Container (~2-3 minutes)

```bash
docker compose build
```
- [ ] Build completes without errors
- [ ] See: "Successfully tagged autchatbot_api"

### Step 6: Start the Container

```bash
docker compose up -d
```
- [ ] Container starts successfully
- [ ] See: "Container autchatbot  Started"

```bash
# Check it's running
docker compose ps
```
- [ ] Shows `autchatbot` with status `Up`

```bash
# Check logs
docker compose logs --tail 20
```
- [ ] See: "Uvicorn running on http://0.0.0.0:8000"
- [ ] No error messages

## ✅ Data Ingestion Checklist

### Step 7: Access Admin Panel

Open browser to: **http://localhost:8000/manage**

- [ ] Page loads successfully
- [ ] See statistics: 0 documents, 0 chunks
- [ ] See "Ingest Now" button

### Step 8: Start Initial Crawl (5-15 minutes)

Click the **"🚀 Ingest Now"** button

- [ ] See "Processing..." message
- [ ] Wait patiently (check Docker logs to see progress)

```bash
# Watch crawl progress in another terminal
docker compose logs -f | grep -i crawl
```

When complete, you should see:
- [ ] Success message with counts
- [ ] "URLs: XX success, XX skipped, 0 errors"
- [ ] "Total chunks: XXX"
- [ ] Statistics updated (documents > 0, chunks > 0)

**Expected results for aut-edu.uz:**
- ~50-200 pages crawled (depends on site structure)
- ~200-500 chunks created
- Takes 5-15 minutes

### Step 9: Verify Document Inventory

On the same page (`/manage`):

- [ ] See documents in the table
- [ ] URLs are clickable
- [ ] Chunk counts shown
- [ ] Delete buttons present

## ✅ Testing Checklist

### Step 10: Test Chat Interface

Open browser to: **http://localhost:8000/**

- [ ] Page loads
- [ ] See document count (should be > 0)
- [ ] See "Last update" timestamp
- [ ] Textarea accepts input

### Step 11: Ask First Question

Try one of these:
- "What programs does AUT offer?"
- "Tell me about Computer Science courses"
- "What are the tuition fees?"

- [ ] Question submitted
- [ ] See "Thinking..." indicator
- [ ] Answer appears (within 10 seconds)
- [ ] Citations shown below answer
- [ ] Citations are clickable (if URLs)
- [ ] Answer makes sense based on crawled data

### Step 12: Test Example Questions

Click each example button:
- [ ] 🗓️ Timetable question
- [ ] 👥 Clubs question
- [ ] 💰 Fees question
- [ ] 📖 Courses question

Each should:
- [ ] Populate the textarea
- [ ] Can be submitted
- [ ] Returns an answer

### Step 13: API Health Check

```bash
curl http://localhost:8000/health
```
- [ ] Returns: `{"status":"ok"}`

```bash
curl http://localhost:8000/list_docs | jq
```
- [ ] Returns JSON with document list
- [ ] `total_docs` > 0
- [ ] `total_chunks` > 0

## ✅ Optional: Advanced Testing

### Test File Upload (Optional)

1. Download a sample PDF about AUT
2. Go to http://localhost:8000/manage
3. Drag PDF onto upload zone
4. Click "Ingest Now"
5. Check document appears in inventory

- [ ] File uploaded successfully
- [ ] Appears in document list
- [ ] Chunks created

### Test URL Addition (Optional)

1. Go to http://localhost:8000/manage
2. Enter a URL (e.g., another AUT page)
3. Click "Add URL"
4. Click "Ingest Now"
5. Wait for crawl

- [ ] URL added
- [ ] Crawl completes
- [ ] New documents appear

### Test Document Deletion (Optional)

1. Pick a document from the list
2. Click "Delete" button
3. Confirm deletion
4. Refresh page

- [ ] Document removed from list
- [ ] Chunk count decreased

## ✅ Troubleshooting Checklist

### If Container Won't Start

```bash
# Check logs
docker compose logs

# Common issues:
```
- [ ] Ollama not running → Start: `ollama serve`
- [ ] Port 8000 in use → Stop other services: `lsof -i :8000`
- [ ] Build failed → Check: `docker compose build 2>&1 | tail -20`

### If Crawl Fails

```bash
# Test crawler independently
python3 test_crawler.py https://aut-edu.uz 5
```
- [ ] Crawls at least 1 page
- [ ] No connection errors
- [ ] Content extracted

### If Questions Don't Work

Verify Ollama models:
```bash
ollama list
```
- [ ] `llama3.1:8b` present
- [ ] `nomic-embed-text` present

Test embeddings:
```bash
curl http://localhost:11434/api/embeddings \
  -d '{"model":"nomic-embed-text","prompt":"test"}'
```
- [ ] Returns embedding array

Test LLM:
```bash
curl http://localhost:11434/api/generate \
  -d '{"model":"llama3.1:8b","prompt":"Say hi","stream":false}'
```
- [ ] Returns response

### If Answers Are Wrong

- [ ] Re-run ingestion (may have failed partially)
- [ ] Check document count (should be > 20 for good results)
- [ ] Try more specific questions
- [ ] Check crawler found relevant pages: view `/manage` inventory

## ✅ Success Criteria

Your installation is successful if:

- [x] ✅ Docker container running (`docker compose ps`)
- [x] ✅ Web UI accessible (http://localhost:8000)
- [x] ✅ Documents ingested (see count on homepage)
- [x] ✅ Questions get answers (not "I don't have enough information")
- [x] ✅ Citations appear with answers
- [x] ✅ No errors in logs (`docker compose logs`)

## 🎉 You're Ready!

If all checks pass, your AUT Chatbot is ready for use!

### Next Steps:
1. **Add More Data**: Upload PDFs, add more URLs
2. **Customize**: Edit prompts in `rag/retriever.py`
3. **Share**: Let students and staff use it!
4. **Monitor**: Check `docker compose logs` periodically
5. **Update**: Refresh data by re-running ingestion

### Useful Commands:
```bash
make up          # Start
make down        # Stop  
make restart     # Restart
make logs        # View logs
make verify      # Check system
make clean       # Reset data (WARNING: deletes all)
```

### Documentation:
- **Quick Setup**: [QUICKSTART.md](QUICKSTART.md)
- **Full Docs**: [README.md](README.md)
- **Architecture**: [ARCHITECTURE.md](ARCHITECTURE.md)
- **Testing**: [TESTING.md](TESTING.md)

---

**Enjoy your AUT Chatbot! 🎓✨**

Report issues: Check logs → Review TESTING.md → Read README.md troubleshooting

