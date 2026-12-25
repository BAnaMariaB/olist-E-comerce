.PHONY: setup up download load crm model build dashboards check-dashboards check-security performance check test fixture lint prove ci replay replay-check docs psql down reset

# Optional settings from .env, with the same defaults as docker-compose.yml.
-include .env
export PGHOST     = 127.0.0.1
export PGPORT     = $(or $(POSTGRES_PORT),5432)
export PGUSER     = $(or $(POSTGRES_USER),olist)
export PGPASSWORD = $(or $(POSTGRES_PASSWORD),olist)
export PGDATABASE = $(or $(POSTGRES_DB),olist)
export ROLE_PASSWORD = $(or $(TEAM_PASSWORD),olist-local-1)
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
	cd dbt && uv run dbt build --full-refresh

build: load crm model ## Build the whole warehouse from the CSVs

dashboards: ## Start Metabase and build the five dashboards at http://localhost:3000
	docker compose up -d --wait
	uv run python -m metabase.provision

check-dashboards: ## Compare Metabase, Power BI and reference SQL; writes docs/dashboard_check.md and docs/kpi_reconciliation.md
	uv run python -m metabase.check

check-security: up ## Connect as each regional role and check what it can read; writes docs/security.md
	uv run python -m security.check --report

performance: ## Time the dashboard queries before and after each change; writes docs/performance_check.md
	uv run python -m performance.measure

check: up ## Compare the loaded data with the brief; writes docs/download_check.md
	uv run python -m ingestion.check_download

test: up ## Test the loader and the CRM generator on made-up data (separate database)
	uv run pytest -q

# The checks use their own database, olist_ci, so your loaded data is never touched.
fixture lint ci prove: export PGDATABASE = olist_ci

fixture: ## Load the small made-up dataset into olist_ci (`make ci` creates it)
	uv run python -m tests.make_fixture
	uv run python -m ingestion.load_raw --data-dir data/fixture --batch-id fixture
	uv run python -m crm.generate --out data/fixture/crm --batch-id fixture

lint:    ## Check the SQL style
	uv run sqlfluff lint dbt/models dbt/tests dbt/analyses
	uv run sqlfluff lint sql_showcase --templater raw

ci: up   ## Run the same checks as GitHub, except `make prove`
	docker compose exec -T postgres sh -c 'dropdb --if-exists --force -U "$$POSTGRES_USER" olist_ci && createdb -U "$$POSTGRES_USER" olist_ci'
	$(MAKE) fixture lint
	uv run pytest -q
	cd dbt && uv run dbt build
	uv run python -m security.check
	$(MAKE) replay-check

prove: ci ## Break the project on purpose and check that every test can fail; writes docs/test_proof.md
	uv run python -m tests.prove_dbt_tests

# The replay deletes its database first, so it has its own. Your loaded data is never touched.
replay: export PGDATABASE = olist_replay
replay: up ## Replay the data month by month in olist_replay and check the result; writes docs/replay_check.md
	uv run python -m replay.run --report docs/replay_check.md

replay-check: export PGDATABASE = olist_ci_replay
replay-check: ## The same on the made-up data, in two batches (`make fixture` writes it)
	uv run python -m replay.run --data-dir data/fixture --out data/fixture/batches --batches 2017-10,2018-10

docs: up ## Open the dbt documentation at http://localhost:8080
	cd dbt && uv run dbt docs generate && uv run dbt docs serve

psql: up ## Open a SQL prompt; `make psql DB=olist_replay` opens the replayed database
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$(or $(DB),$$POSTGRES_DB)"'

down:    ## Stop Postgres and Metabase, and keep the data
	docker compose down

reset:   ## Stop both and DELETE the loaded data and everything in Metabase
	docker compose down -v
