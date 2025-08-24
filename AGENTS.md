# Repository Guidelines

## Project Structure & Module Organization
- Source: `pattern_stack/` organized by Atomic Architecture: `atoms/`, `molecules/`, `organisms/`, `features/`, `core/`. Entry points and wiring live in `main.py`.
- Tests: `pattern_stack/__tests__/` with `test_*.py` files; shared helpers in `pattern_stack/testing/`.
- Database: Alembic config in `alembic/` and `alembic.ini`.
- Docs & examples: `docs/`, `examples/`. Utility scripts in `scripts/`.

## Build, Test, and Development Commands
Use `uv` (PEP 723) via Make targets.
- Install dev deps: `make install-dev` (runs `uv sync` and installs pre-commit).
- Test (80% coverage): `make test`.
- CI-equivalent locally: `make ci` or Dockerized: `make ci-docker`.
- Lint/format/type check: `make lint`, `make format`, `make type-check`.
- Watch/fast/parallel tests: `make test-watch`, `make test-fast`, `make test-parallel`.
- Coverage report (HTML): `make coverage-html` → opens `htmlcov/index.html`.
- Run DB + migrations: `make db-up`, `make migration msg="add_users"`, `make migrate`.
- Compose services: `make docker-up`, `make docker-down`, shell: `make docker-shell`.

## Coding Style & Naming Conventions
- Language: Python 3.11+. Indent 4 spaces; max line length 88.
- Imports: absolute only (relative imports banned). `sqlalchemy` alias `sa`.
- Formatting/linting: Ruff (`make format`, `make lint`). Keep code PEP 8/pyupgrade-compliant.
- Typing: MyPy strict mode for production code. Prefer explicit types and narrow exceptions.
- Module/file names: `snake_case.py`. Tests: `test_*.py`; classes `Test*`; functions `test_*`.

## Testing Guidelines
- Frameworks: `pytest`, `pytest-asyncio`, `pytest-cov`.
- Marks: `unit`, `integration`, `benchmark`, `postgres`, `slow`, etc. Example: `uv run pytest -m unit`.
- Coverage: minimum 80% enforced in CI; HTML report in `htmlcov/`.
- Integration tests that touch patterns/db may run single-threaded in CI; use local `make test-integration`.

## Commit & Pull Request Guidelines
- Commits: Use Conventional Commits where practical: `feat: ...`, `fix: ...`, `docs: ...`, `refactor: ...`, `test: ...`, `chore: ...`. Write imperative, concise subjects; include scope when helpful (e.g., `atoms/config:`).
- PRs: Include summary, rationale, and checklist: tests added/updated, docs touched, migration notes if applicable. Link issues. For behavior changes, paste minimal repro or API snippet.

## Security & Configuration Tips
- Copy `.env.example` to `.env`; never commit secrets. Prefer Docker for local Postgres/Redis (`make docker-up`). Use Alembic migrations instead of ad-hoc schema changes.
