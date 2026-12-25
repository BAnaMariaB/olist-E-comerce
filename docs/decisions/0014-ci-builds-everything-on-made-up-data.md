# 0014: CI builds the whole project on made-up data

**Status:** accepted, 2026-12-25

## Context
Every pull request must be checked before it reaches `main`. The real files are not in the repository, and there is no permanent warehouse: the project runs on one computer.

## Decision
GitHub Actions starts an empty Postgres, loads 1,500 made-up orders and builds and tests everything. A second job breaks the project on purpose to check that the tests react.

`tests/make_fixture.py` writes the made-up files, always the same ones, with the oddities of the real data: repeated zip codes, canceled orders with a delivery date, products without a category.

## Rejected
- **Slim CI** (`state:modified+` with `--defer`): it builds only what changed and reads the rest from a production warehouse. There is none here, and the full build takes seconds.
- **Downloading the real files in CI:** every run would depend on Kaggle and take longer, and a change in the source would look like a mistake in the pull request.
- **Committing a sample of the real files:** their licence sets conditions on sharing, and a random sample could miss the rare cases.

## Consequences
- CI proves that the logic is right, not that the published figures are. Those are checked on the full data with `make build` and `make check-dashboards`.
- A new oddity found in the real data must also be added to the made-up data.
