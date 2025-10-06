.PHONY: help dev api web seed lint test clean docker-up docker-down

help: ## Show this help message
	@echo "ShopSight - Development Commands"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

dev: ## Run web + api in development mode (concurrent)
	@echo "Starting ShopSight in development mode..."
	@echo "On Windows, use: powershell -ExecutionPolicy Bypass -File dev.ps1"
	@echo "On Unix/Mac, use: make api (in one terminal) and make web (in another)"

api: ## Run API server only
	cd apps/api && python -m uvicorn main:app --reload --port 8000

web: ## Run web dev server only
	cd apps/web && npm run dev

seed: ## Run ETL seed script to generate test data
	python scripts/etl_seed.py

smoke: ## Run smoke test queries
	python scripts/smoke_query.py

ollama-up: ## Check Ollama status and show helpful message
	@echo "Checking Ollama status..."
	@curl -s http://localhost:11434/api/tags > /dev/null 2>&1 && \
		echo "✓ Ollama is running at http://localhost:11434" || \
		echo "✗ Ollama is not running. Start with: ollama serve"
	@echo ""
	@echo "Available models:"
	@curl -s http://localhost:11434/api/tags 2>/dev/null | grep -o '"name":"[^"]*"' | cut -d'"' -f4 || echo "  (none - pull a model first)"
	@echo ""
	@echo "To pull recommended models:"
	@echo "  ollama pull qwen2.5:7b-instruct"
	@echo "  ollama pull llama3.2:3b"
	@echo ""
	@echo "Configure in .env:"
	@echo "  LLM_PROVIDER=ollama"
	@echo "  OLLAMA_MODEL=qwen2.5:7b-instruct"

insight-smoke: ## Test insight endpoint with demo item
	@echo "Testing /api/insight endpoint..."
	@curl -X POST http://localhost:8000/api/insight \
		-H "Content-Type: application/json" \
		-d '{"item_id":"ITEM-0001","window_days":90}' \
		| python -m json.tool || echo "API not responding or returned invalid JSON"

lint: ## Run linters on all code
	@echo "Linting API..."
	cd apps/api && ruff check . && mypy .
	@echo "Linting Web..."
	cd apps/web && npm run lint

test: ## Run all tests
	@echo "Testing API..."
	cd apps/api && pytest
	@echo "Testing Web..."
	cd apps/web && npm run test

clean: ## Clean generated files and caches
	@if exist "data\*.db" del /Q data\*.db
	@if exist "apps\api\__pycache__" rmdir /S /Q apps\api\__pycache__
	@if exist "apps\api\.pytest_cache" rmdir /S /Q apps\api\.pytest_cache
	@if exist "apps\web\dist" rmdir /S /Q apps\web\dist
	@if exist "apps\web\node_modules\.vite" rmdir /S /Q apps\web\node_modules\.vite

docker-up: ## Start services with Docker Compose
	docker-compose up --build

docker-down: ## Stop Docker services
	docker-compose down

install-api: ## Install API dependencies
	cd apps/api && pip install -r requirements.txt

install-web: ## Install web dependencies
	cd apps/web && npm install

install: install-api install-web ## Install all dependencies