# 🧪 Testing Guide

Comprehensive testing instructions for the AUT Chatbot.

## Prerequisites

Ensure you've completed the [QUICKSTART.md](QUICKSTART.md) setup first.

## 1. Verification Tests

### Run Full Verification

```bash
python3 verify.py
```

This checks:
- ✅ Python version
- ✅ All dependencies installed
- ✅ RAG modules load correctly
- ✅ FastAPI app initializes
- ✅ Required files exist

**Expected Output:**
```
🔍 Verifying AUT Chatbot Installation
==================================================

✓ Python version: 3.11.x
...
✅ All checks passed!
```

### Using Makefile

```bash
make verify
```

## 2. Crawler Tests

### Test Small Crawl (10 pages)

```bash
python3 test_crawler.py
```

Or with custom URL and page limit:

```bash
python3 test_crawler.py https://aut-edu.uz 20
```

**Expected Output:**
```
🕷️  Testing AUT Crawler
============================================================

📍 Target URL: https://aut-edu.uz
📊 Max pages: 10
⏱️  Starting crawl...

Crawled 10 pages, 8 valid
Crawl complete: 8 pages

============================================================
✅ Crawl complete!
📄 Pages crawled: 8

📋 Sample pages:
...
```

### Using Makefile

```bash
make crawl-test
```

## 3. Component Tests

### Test Ollama Embeddings

```python
python3 << 'EOF'
from rag.embed_ollama import get_embeddings

embedder = get_embeddings()
result = embedder.embed_query("Hello world")
print(f"✅ Embedding dimension: {len(result)}")
assert len(result) > 0, "Embedding should not be empty"
print("✅ Embeddings working!")
EOF
```

### Test Ollama LLM

```python
python3 << 'EOF'
from rag.llm_ollama import get_llm

llm = get_llm()
response = llm.generate("Say hello in one word", temperature=0.1)
print(f"✅ LLM Response: {response}")
assert len(response) > 0, "Response should not be empty"
print("✅ LLM working!")
EOF
```

### Test Chunking

```python
python3 << 'EOF'
from rag.chunk import chunk_text

text = "This is a test. " * 200  # ~400 words
chunks = chunk_text(text, chunk_size=100, chunk_overlap=20)
print(f"✅ Created {len(chunks)} chunks")
assert len(chunks) > 1, "Should create multiple chunks"
print("✅ Chunking working!")
EOF
```

### Test Vector Store

```python
python3 << 'EOF'
from rag.store import ChromaStore
import tempfile
import os

temp_dir = tempfile.mkdtemp()
store = ChromaStore(persist_dir=temp_dir)

# Add test document
store.add_documents(
    texts=["Test document"],
    metadatas=[{"source": "test"}],
    ids=["test_1"]
)

# Query
results = store.query("Test", n_results=1)
print(f"✅ Stored and queried: {len(results['documents'][0])} results")

# Cleanup
import shutil
shutil.rmtree(temp_dir)
print("✅ Vector store working!")
EOF
```

## 4. API Tests

### Prerequisites

Ensure the container is running:

```bash
docker compose up -d
```

### Health Check

```bash
curl http://localhost:8000/health
```

**Expected:** `{"status":"ok"}`

### Ask Question (Without Data)

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is AUT?"}'
```

**Expected (no data ingested):**
```json
{
  "answer": "I don't have enough information...",
  "citations": [],
  "chunks_used": 0
}
```

### List Documents

```bash
curl http://localhost:8000/list_docs | jq
```

**Expected:**
```json
{
  "documents": [],
  "total_docs": 0,
  "total_chunks": 0,
  "last_ingest": null
}
```

### Add URL

```bash
curl -X POST "http://localhost:8000/add_url?url=https://aut-edu.uz" | jq
```

### Trigger Ingestion

```bash
curl -X POST http://localhost:8000/ingest | jq
```

**This will take several minutes!**

### Ask Question (With Data)

After ingestion completes:

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What programs does AUT offer?"}' | jq
```

**Expected:**
```json
{
  "answer": "Based on the information...",
  "citations": [
    {
      "number": 1,
      "source": "https://aut-edu.uz/...",
      "type": "html",
      "title": "..."
    }
  ],
  "chunks_used": 8
}
```

## 5. UI Tests

### Manual UI Testing

1. **Homepage Test** (http://localhost:8000)
   - [ ] Page loads
   - [ ] Document count displays
   - [ ] Text area accepts input
   - [ ] Example buttons populate textarea
   - [ ] Ask button works
   - [ ] Answer displays with formatting
   - [ ] Citations are clickable (for URLs)

2. **Manage Page Test** (http://localhost:8000/manage)
   - [ ] Page loads
   - [ ] Statistics display correctly
   - [ ] File upload zone accepts drag & drop
   - [ ] URL input box works
   - [ ] Ingest button triggers ingestion
   - [ ] Progress/loading indicators show
   - [ ] Document table populates after ingestion
   - [ ] Delete buttons work

### Automated Browser Tests (Optional)

Using `selenium` (not included in requirements):

```python
# Install: pip install selenium
from selenium import webdriver
from selenium.webdriver.common.by import By
import time

driver = webdriver.Chrome()

# Test homepage
driver.get("http://localhost:8000")
assert "AUT Chatbot" in driver.title

# Test question submission
textarea = driver.find_element(By.ID, "question")
textarea.send_keys("What is AUT?")
driver.find_element(By.ID, "askBtn").click()

time.sleep(5)  # Wait for response

answer = driver.find_element(By.ID, "answer")
assert len(answer.text) > 0, "Answer should not be empty"

driver.quit()
print("✅ UI test passed!")
```

## 6. Load Testing

### Simple Load Test

```bash
# Install: pip install locust

# Create locustfile.py
cat > locustfile.py << 'EOF'
from locust import HttpUser, task, between

class ChatbotUser(HttpUser):
    wait_time = between(1, 5)
    
    @task
    def ask_question(self):
        self.client.post("/ask", json={
            "question": "What programs does AUT offer?"
        })
    
    @task(2)
    def list_docs(self):
        self.client.get("/list_docs")
EOF

# Run load test
locust -f locustfile.py --host http://localhost:8000 --users 10 --spawn-rate 2
```

Visit http://localhost:8089 to see results.

## 7. End-to-End Test

Complete workflow test:

```bash
#!/bin/bash
set -e

echo "🧪 Running End-to-End Test"

# 1. Verify system
echo "1. Verifying system..."
python3 verify.py

# 2. Clean existing data
echo "2. Cleaning existing data..."
rm -rf data/vectorstore data/index.json

# 3. Start container
echo "3. Starting container..."
docker compose up -d
sleep 5

# 4. Health check
echo "4. Health check..."
curl -f http://localhost:8000/health

# 5. Ingest data (sample URL)
echo "5. Adding test URL..."
curl -X POST "http://localhost:8000/add_url?url=https://example.com"

# 6. List documents (should be empty)
echo "6. Checking documents (should be 0)..."
DOCS=$(curl -s http://localhost:8000/list_docs | jq '.total_docs')
[ "$DOCS" -eq 0 ] && echo "✅ Correct (0 docs before ingestion)"

# 7. Ask question (should have no data)
echo "7. Asking question without data..."
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Test question"}' | jq

# 8. Small crawl test
echo "8. Testing crawler..."
python3 test_crawler.py https://example.com 3

echo ""
echo "✅ All E2E tests passed!"
```

## 8. Performance Benchmarks

### Query Response Time

```python
import time
import requests

url = "http://localhost:8000/ask"
question = "What programs does AUT offer?"

times = []
for i in range(10):
    start = time.time()
    response = requests.post(url, json={"question": question})
    elapsed = time.time() - start
    times.append(elapsed)
    print(f"Request {i+1}: {elapsed:.2f}s")

avg = sum(times) / len(times)
print(f"\n✅ Average response time: {avg:.2f}s")
assert avg < 10, "Average response time should be < 10s"
```

### Ingestion Speed

Track ingestion time in logs:

```bash
docker compose logs -f | grep -i "crawl\|ingest"
```

**Typical Performance:**
- Embedding: ~50-100 chunks/sec
- Crawling: ~2-3 pages/sec (respecting rate limits)
- Query: ~2-5 seconds per question

## 9. Troubleshooting Tests

### If Tests Fail

1. **Check Ollama:**
   ```bash
   curl http://localhost:11434/api/tags
   ollama list
   ```

2. **Check Docker:**
   ```bash
   docker compose ps
   docker compose logs --tail 50
   ```

3. **Check Dependencies:**
   ```bash
   pip list | grep -E "fastapi|chromadb|ollama"
   ```

4. **Check Ports:**
   ```bash
   lsof -i :8000
   lsof -i :11434
   ```

### Common Issues

| Issue | Solution |
|-------|----------|
| Connection refused | Ensure Ollama is running: `ollama serve` |
| Timeout errors | Check Ollama model is pulled: `ollama pull llama3.1:8b` |
| Memory errors | Reduce batch sizes in `.env` |
| Slow responses | Reduce `TOP_K_DENSE` and `TOP_K_FINAL` |

## 10. Test Checklist

Before deployment, verify:

- [ ] `make verify` passes
- [ ] `make crawl-test` works
- [ ] All API endpoints return 200
- [ ] UI loads and accepts input
- [ ] Ingestion completes without errors
- [ ] Questions return answers with citations
- [ ] Delete document works
- [ ] Container restarts successfully
- [ ] Logs show no critical errors
- [ ] Performance is acceptable (<10s per query)

---

**Happy Testing! 🎉**

