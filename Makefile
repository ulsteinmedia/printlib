.PHONY: help install dev test build clean docker

help:
	@echo "PrintLib - Development Commands"
	@echo ""
	@echo "install        Install backend and frontend dependencies"
	@echo "dev            Run development servers (backend + frontend)"
	@echo "test           Run backend tests"
	@echo "build          Build frontend for production"
	@echo "clean          Clean build artifacts and caches"
	@echo "docker         Build Docker image"

install:
	@echo "Installing backend dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "Installing frontend dependencies..."
	cd frontend && npm install
	@echo "Done!"

dev:
	@echo "Starting development servers..."
	@echo "Backend will run on http://localhost:8000"
	@echo "Frontend will run on http://localhost:5173"
	@echo ""
	@echo "Starting backend..."
	cd backend && uvicorn app.main:app --reload &
	@echo "Starting frontend..."
	cd frontend && npm run dev

test:
	@echo "Running backend tests..."
	cd backend && pytest -v

build:
	@echo "Building frontend for production..."
	cd frontend && npm run build
	@echo "Frontend built to frontend/dist/"

clean:
	@echo "Cleaning build artifacts..."
	rm -rf frontend/dist
	rm -rf frontend/node_modules
	rm -rf backend/__pycache__
	rm -rf backend/app/__pycache__
	rm -rf backend/.pytest_cache
	rm -rf backend/*.egg-info
	find . -type d -name "__pycache__" -exec rm -rf {} +
	@echo "Done!"

docker:
	@echo "Building Docker image..."
	docker build -t printlib:latest -f addon/Dockerfile .
	@echo "Done! Run with: docker run -p 8000:8000 -v ./data:/data printlib:latest"
