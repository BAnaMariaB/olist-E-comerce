# 0005: uv manages Python; only Postgres runs in Docker

**Status:** accepted, 2026-12-25

## Context
The loader first ran in its own Docker image with a `requirements.txt`. The project now also needs dbt, and later a data generator. All of them should run from one environment that is the same on every computer.

## Decision
Use uv. `pyproject.toml` lists the direct dependencies, `uv.lock` fixes the exact version of every package, and `.python-version` fixes Python 3.13. The Python tools run on the computer itself and connect to Postgres on its local port. The loader image is removed.

## Rejected
- **Keeping Python in Docker:** a reviewer would not need uv, but each new package means rebuilding an image, and editors cannot see the environment.
- **pip with `requirements.txt`:** does not fix the versions of indirect dependencies, and leaves the Python version to each user.
- **Poetry or conda:** both work, but neither also installs Python and locks packages as quickly in one tool.

## Consequences
- Setup needs one more tool, uv.
- `make build` is still the one command that builds everything once the files are downloaded.
