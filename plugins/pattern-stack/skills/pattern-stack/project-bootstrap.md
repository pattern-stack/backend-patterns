# Project Bootstrap

How to set up a new application on Pattern Stack.

---

## 1. Project Structure

```
my_app/
├── pyproject.toml
├── .env
├── .env.example
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
├── config/
│   └── settings.py
├── features/
│   └── (your features here)
├── molecules/
│   └── (your molecules here)
├── organisms/
│   ├── api/
│   │   ├── app.py
│   │   └── routers/
│   └── cli/
├── tests/
│   ├── conftest.py
│   ├── features/
│   ├── molecules/
│   └── organisms/
├── Makefile
└── docker-compose.yml
```

---

## 2. pyproject.toml

```toml
[project]
name = "my-app"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "pattern-stack[dev,test]",   # The framework
    # Your app deps
]

[project.scripts]
my-app = "organisms.cli.main:app"

[tool.ruff]
target-version = "py311"
line-length = 120

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM", "C4", "TCH"]

[tool.mypy]
python_version = "3.11"
strict = true
plugins = ["pydantic.mypy", "sqlalchemy.mypy"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
markers = [
    "unit: Fast unit tests",
    "integration: Tests with external dependencies",
    "slow: Tests that take > 1 second",
]

[tool.coverage.run]
source = ["features", "molecules", "organisms"]

[tool.coverage.report]
fail_under = 80
```

---

## 3. Settings (`config/settings.py`)

```python
from functools import lru_cache
from pydantic import Field
from pattern_stack.atoms.config.settings import Settings as BaseSettings

class AppSettings(BaseSettings):
    APP_NAME: str = Field(default="My App")
    APP_VERSION: str = Field(default="0.1.0")

    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://user:pass@localhost:5432/mydb"
    )

    # App-specific settings
    WEBHOOK_SECRET: str = Field(default="")
    ANTHROPIC_API_KEY: str = Field(default="")

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
    }

@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()
```

---

## 4. App Factory (`organisms/api/app.py`)

```python
from pattern_stack.atoms.app import create_app
from config.settings import get_settings

app = create_app(get_settings())

# Register routers
from organisms.api.routers import jobs, webhooks
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(webhooks.router, prefix="/api/v1")
```

---

## 5. Alembic Setup

```ini
# alembic.ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql+asyncpg://user:pass@localhost:5432/mydb
```

```python
# alembic/env.py
from pattern_stack.atoms.data.database import Base
from config.settings import get_settings

# Import all models so they register with Base
from features.jobs.models import Job
from features.agent_runs.models import AgentRun

target_metadata = Base.metadata
```

```bash
# Generate migration
alembic revision --autogenerate -m "initial tables"

# Run migrations
alembic upgrade head
```

---

## 6. Docker Compose

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: mydb
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

---

## 7. Makefile

```makefile
.PHONY: dev test ci lint format typecheck

dev:
	uvicorn organisms.api.app:app --reload --host 0.0.0.0 --port 8000

test:
	pytest --cov --cov-fail-under=80

test-unit:
	pytest -m unit

test-integration:
	pytest -m integration

ci: format lint typecheck test

format:
	ruff format .

lint:
	ruff check .

typecheck:
	mypy .

migrate:
	alembic upgrade head

migration:
	alembic revision --autogenerate -m "$(msg)"
```

---

## 8. Test Configuration (`tests/conftest.py`)

```python
import pytest
from pattern_stack.testing.fixtures.database import *  # noqa: F401, F403

# Re-export all standard fixtures:
# db, shared_db, app, client, reset_singletons, etc.
```

---

## 9. .env.example

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/mydb

# Security
SECRET_KEY=change-me-in-production
JWT_SECRET_KEY=change-me-in-production

# App-specific
WEBHOOK_SECRET=your-webhook-secret
ANTHROPIC_API_KEY=your-api-key

# Subsystems
CACHE_BACKEND=memory
STORAGE_BACKEND=s3
STORAGE_ENDPOINT=http://localhost:9000
```

---

## 10. Subsystem Initialization

In app lifespan or startup:

```python
from pattern_stack.atoms.jobs import configure_jobs, get_job_queue, Worker, JobConfig
from pattern_stack.atoms.cache import get_cache
from pattern_stack.atoms.shared.events import get_event_store

async def startup():
    # Jobs — use database backend for production
    configure_jobs(
        JobConfig(backend="database", max_concurrent=5),
        session_factory=get_async_session,
    )

    # Register job handlers
    queue = get_job_queue()
    queue.register_handler("develop.run", handle_develop_job)

    # Start worker
    worker = Worker(queue, max_concurrent=5)
    await worker.start()
```

---

## Bootstrap Checklist

1. [ ] Create project directory structure
2. [ ] Set up pyproject.toml with pattern-stack dependency
3. [ ] Create config/settings.py extending BaseSettings
4. [ ] Create .env with database URL and secrets
5. [ ] Set up docker-compose.yml for PostgreSQL
6. [ ] Initialize alembic
7. [ ] Create app factory (organisms/api/app.py)
8. [ ] Create first feature (model + schemas + service)
9. [ ] Generate and run initial migration
10. [ ] Create first router (organisms/api/routers/)
11. [ ] Set up tests/conftest.py with fixtures
12. [ ] Write first tests
13. [ ] Run `make ci` to verify all quality gates
14. [ ] Configure subsystems (cache, jobs, events) as needed
