#!/bin/bash

echo "🚀 AUT Chatbot Setup Script"
echo "============================"
echo ""

# Check if Ollama is installed
if ! command -v ollama &> /dev/null; then
    echo "❌ Ollama is not installed!"
    echo "   Please install from: https://ollama.ai"
    exit 1
fi

echo "✅ Ollama is installed"

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "❌ Ollama is not running!"
    echo "   Please start Ollama: 'ollama serve' (on Linux/WSL)"
    echo "   Or start the Ollama app (on macOS/Windows)"
    exit 1
fi

echo "✅ Ollama is running"

# Pull required models
echo ""
echo "📥 Pulling required models..."
echo "   This may take a while (models are ~4-8GB)"
echo ""

echo "Pulling llama3.1:8b..."
ollama pull llama3.1:8b

echo "Pulling nomic-embed-text..."
ollama pull nomic-embed-text

echo ""
echo "✅ Models downloaded successfully"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed!"
    echo "   Please install from: https://docs.docker.com/get-docker/"
    exit 1
fi

echo "✅ Docker is installed"

# Check if docker-compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null 2>&1; then
    echo "❌ Docker Compose is not installed!"
    exit 1
fi

echo "✅ Docker Compose is installed"

# Create necessary directories
echo ""
echo "📁 Creating directories..."
mkdir -p data/inbox data/vectorstore

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Review .env file if needed: nano .env"
echo "2. Build and start: docker compose up --build -d"
echo "3. Check logs: docker compose logs -f"
echo "4. Open http://localhost:8000/manage to ingest data"
echo "5. Open http://localhost:8000 to ask questions"
echo ""

