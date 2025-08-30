.PHONY: help install test run build deploy clean

# Default target
help:
	@echo "Available commands:"
	@echo "  install    - Install Python dependencies"
	@echo "  test       - Run tests"
	@echo "  run        - Run application locally"
	@echo "  build      - Build Docker image"
	@echo "  deploy     - Deploy to Cloud Run"
	@echo "  clean      - Clean up temporary files"
	@echo "  migrate    - Run database migrations"
	@echo "  format     - Format code with black"
	@echo "  lint       - Lint code with flake8"

# Install dependencies
install:
	cd app && pip install -r requirements.txt

# Run tests
test:
	cd app && python -m pytest tests/ -v

# Run application locally
run:
	cd app && python main.py

# Build Docker image
build:
	docker build -t insight-agent:latest ./app

# Deploy to Cloud Run (requires gcloud CLI)
deploy:
	gcloud builds submit --config cloudbuild.yaml

# Clean up
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage

# Database migrations
migrate:
	cd app && alembic upgrade head

# Create new migration
migrate-create:
	cd app && alembic revision --autogenerate -m "$(message)"

# Format code
format:
	cd app && black .

# Lint code
lint:
	cd app && flake8 .

# Setup development environment
setup-dev: install
	cd app && pip install black flake8 pytest-cov
	@echo "Development environment setup complete!"

# Run with coverage
test-cov:
	cd app && python -m pytest tests/ --cov=. --cov-report=html

# Local database setup (requires PostgreSQL)
setup-db:
	@echo "Setting up local PostgreSQL database..."
	@echo "Make sure PostgreSQL is running and create database 'insightagent'"
	@echo "Then run: make migrate"

# Terraform commands
tf-init:
	cd terraform && terraform init

tf-plan:
	cd terraform && terraform plan

tf-apply:
	cd terraform && terraform apply

tf-destroy:
	cd terraform && terraform destroy

