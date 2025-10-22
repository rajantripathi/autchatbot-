#!/usr/bin/env python3
"""
Quick verification script to check all imports and configuration
"""
import sys
import os

print("🔍 Verifying AUT Chatbot Installation")
print("=" * 50)

# Check Python version
print(f"\n✓ Python version: {sys.version}")

# Try importing dependencies
print("\n📦 Checking dependencies...")

required_packages = [
    "fastapi",
    "uvicorn",
    "dotenv",
    "requests",
    "bs4",
    "readability",
    "lxml",
    "fitz",
    "docx",
    "pandas",
    "chromadb",
    "rank_bm25",
    "httpx",
    "tiktoken",
]

missing = []
for package in required_packages:
    try:
        __import__(package.replace("fitz", "pymupdf").replace("bs4", "beautifulsoup4").replace("dotenv", "python-dotenv"))
        print(f"  ✓ {package}")
    except ImportError:
        print(f"  ✗ {package} - MISSING")
        missing.append(package)

if missing:
    print(f"\n❌ Missing packages: {', '.join(missing)}")
    print("   Run: pip install -r requirements.txt")
    sys.exit(1)

# Check RAG modules
print("\n🔧 Checking RAG modules...")
sys.path.insert(0, os.path.dirname(__file__))

modules = [
    "rag.embed_ollama",
    "rag.llm_ollama",
    "rag.chunk",
    "rag.store",
    "rag.crawl_aut",
    "rag.ingest",
    "rag.retriever",
]

for module in modules:
    try:
        __import__(module)
        print(f"  ✓ {module}")
    except Exception as e:
        print(f"  ✗ {module} - ERROR: {e}")
        sys.exit(1)

# Check FastAPI app
print("\n🌐 Checking FastAPI app...")
try:
    from app.main import app
    print(f"  ✓ FastAPI app loaded")
    print(f"  ✓ Routes: {len(app.routes)}")
except Exception as e:
    print(f"  ✗ Failed to load app: {e}")
    sys.exit(1)

# Check directories
print("\n📁 Checking directories...")
dirs = ["data", "data/inbox", "app/ui"]
for d in dirs:
    if os.path.exists(d):
        print(f"  ✓ {d}")
    else:
        print(f"  ✗ {d} - MISSING")
        sys.exit(1)

# Check files
print("\n📄 Checking essential files...")
files = [
    ".env",
    "data/urls.txt",
    "app/ui/index.html",
    "app/ui/manage.html",
    "requirements.txt",
    "Dockerfile",
    "docker-compose.yml",
]
for f in files:
    if os.path.exists(f):
        print(f"  ✓ {f}")
    else:
        print(f"  ⚠ {f} - Missing (may be optional)")

print("\n" + "=" * 50)
print("✅ All checks passed!")
print("\nNext steps:")
print("1. Ensure Ollama is running: curl http://localhost:11434/api/tags")
print("2. Pull models: ollama pull llama3.1:8b && ollama pull nomic-embed-text")
print("3. Build: docker compose up --build -d")
print("4. Visit: http://localhost:8000")
print("")

