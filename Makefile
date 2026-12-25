.PHONY: setup up download load crm model build dashboards check-dashboards check test docs psql down reset

# Optional settings from .env, with the same defaults as docker-compose.yml.
-include .env
export PGHOST     = 127.0.0.1
export PGPORT     = $(or $(POSTGRES_PORT),5432)
export PGUSER     = $(or $(POSTGRES_USER),olist)
export PGPASSWORD = $(or $(POSTGRES_PASSWORD),olist)
export PGDATABASE = $(or $(POSTGRES_DB),olist)
export METABASE_URL = http://127.0.0.1:$(or $(METABASE_PORT),3000)
export METABASE_EMAIL
export METABASE_PASSWORD

setup:   ## Create the Python environment in .venv from uv.lock
	uv sync

up:      ## Start Postgres and wait until it accepts connections
	docker compose up -d --wait postgres

download: ## Download the nine CSVs from Kaggle into data/raw (about 45 MB)
	curl -fL --retry 3 -o data/raw/olist.zip https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce
	unzip -o data/raw/olist.zip -d data/raw
	rm data/raw/olist.zip

load: up ## Load the nine CSVs from data/raw into the raw schema
	uv run python -m ingestion.load_raw

crm: up ## Generate the synthetic CRM data from the loaded orders and load it too
	uv run python -m crm.generate

model: up ## Build and test the dbt models
	cd dbt && uv run dbt build

build: load crm model ## Build the whole warehouse from the CSVs

dashboards: ## Start Metabase and build the five dashboards at http://localhost:3000
	docker compose up -d --wait
	uv run python -m metabase.provision

check-dashboards: ## Compare the dashboards with reference SQL; writes docs/dashboard_check.md
	uv run python -m metabase.check

check: up ## Compare the loaded data with the brief; writes docs/download_check.md
	uv run python -m ingestion.check_download

test: up ## Test the loader and the CRM generator on made-up data (separate database)
	uv run pytest -q

docs: up ## Open the dbt documentation at http://localhost:8080
	cd dbt && uv run dbt docs generate && uv run dbt docs serve

psql: up ## Open a SQL prompt
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

down:    ## Stop Postgres and Metabase, and keep the data
	docker compose down

reset:   ## Stop both and DELETE the loaded data and everything in Metabase
	docker compose down -v
