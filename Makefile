.PHONY: help setup build up down restart logs clean test verify crawl-test

help:
	@echo "🎓 AUT Chatbot - Available Commands"
	@echo "===================================="
	@echo ""
	@echo "Setup & Installation:"
	@echo "  make setup        - Run setup script (install Ollama models)"
	@echo "  make verify       - Verify installation"
	@echo ""
	@echo "Docker Operations:"
	@echo "  make build        - Build Docker container"
	@echo "  make up           - Start container (detached)"
	@echo "  make down         - Stop container"
	@echo "  make restart      - Restart container"
	@echo "  make logs         - Follow container logs"
	@echo ""
	@echo "Development:"
	@echo "  make test         - Run verification tests"
	@echo "  make crawl-test   - Test crawler (10 pages)"
	@echo "  make clean        - Clean all data (WARNING: deletes vectorstore)"
	@echo ""
	@echo "Quick Start:"
	@echo "  make setup && make build && make up"

setup:
	@echo "🚀 Running setup script..."
	@./setup.sh

verify:
	@echo "🔍 Verifying installation..."
	@python3 verify.py

build:
	@echo "🏗️  Building Docker container..."
	@docker compose build

up:
	@echo "▶️  Starting container..."
	@docker compose up -d
	@echo "✅ Container started! Visit:"
	@echo "   - Chat: http://localhost:8000"
	@echo "   - Manage: http://localhost:8000/manage"
	@echo ""
	@echo "View logs: make logs"

down:
	@echo "⏹️  Stopping container..."
	@docker compose down

restart:
	@echo "🔄 Restarting container..."
	@docker compose restart

logs:
	@echo "📋 Following logs (Ctrl+C to exit)..."
	@docker compose logs -f

clean:
	@echo "⚠️  WARNING: This will delete all ingested data!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		echo "🧹 Cleaning data..."; \
		rm -rf data/vectorstore data/index.json; \
		echo "✅ Cleaned!"; \
	else \
		echo "Cancelled."; \
	fi

test:
	@echo "🧪 Running tests..."
	@python3 verify.py

crawl-test:
	@echo "🕷️  Testing crawler (10 pages)..."
	@python3 test_crawler.py

dev:
	@echo "💻 Starting in development mode..."
	@echo "Installing dependencies..."
	@pip install -r requirements.txt > /dev/null
	@echo "Starting uvicorn..."
	@uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

env:
	@if [ ! -f .env ]; then \
		echo "Creating .env file..."; \
		cp .env.example .env 2>/dev/null || echo ".env already exists"; \
	else \
		echo ".env already exists"; \
	fi

