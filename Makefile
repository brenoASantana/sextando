SHELL := /bin/zsh
VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: help setup venv install run clean freeze

help:
	@echo "Targets disponiveis:"
	@echo "  make setup   - cria venv e instala dependencias"
	@echo "  make run     - executa o jogo"
	@echo "  make clean   - remove ambiente virtual e caches"
	@echo "  make freeze  - mostra dependencias instaladas"

setup: venv install

venv:
	@test -d $(VENV) || python3 -m venv $(VENV)

install:
	@$(PIP) install --upgrade pip
	@$(PIP) install -r requirements.txt

run:
	@$(PYTHON) main.py

clean:
	@rm -rf $(VENV) __pycache__
	@find . -type d -name "__pycache__" -prune -exec rm -rf {} +

freeze:
	@$(PIP) freeze
