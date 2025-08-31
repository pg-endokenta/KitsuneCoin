.PHONY: help init dev makemigrations migrate run shell demo test lint fmt check docker-build up down i18n-extract i18n-compile clean

.DEFAULT_GOAL := help

HOST ?= 127.0.0.1
PORT ?= 8000

UV?=uv
PY=$(UV) run python

help:
	@echo "Common commands:"
	@echo "  make init          # uv sync"
	@echo "  make dev           # uv sync --dev"
	@echo "  make makemigrations migrate  # DB migrations"
	@echo "  make run           # run dev server"
	@echo "  make test          # run pytest"
	@echo "  make lint fmt      # ruff check / format"
	@echo "  make demo          # seed demo data"
	@echo "  make up/down       # docker compose up/down"
	@echo "  make i18n-extract  # extract messages"
	@echo "  make i18n-compile  # compile translations"

init:
	$(UV) sync

dev:
	$(UV) sync --dev

makemigrations:
	$(PY) manage.py makemigrations

migrate:
	$(PY) manage.py migrate

run:
	$(PY) manage.py runserver $(HOST):$(PORT)

shell:
	$(PY) manage.py shell

demo:
	$(PY) manage.py demo_seed

test:
	$(PY) -m pytest -q

lint:
	$(UV) run ruff check app tests

fmt:
	$(UV) run ruff format app tests

check: lint test

docker-build:
	docker compose build

up:
	docker compose up --build

down:
	docker compose down

i18n-extract:
	$(PY) manage.py makemessages -l ja --ignore venv --ignore .venv

i18n-compile:
	$(PY) manage.py compilemessages


clean:
	@find . -name "__pycache__" -type d -prune -exec rm -rf {} +
	@find . -name "*.pyc" -delete
