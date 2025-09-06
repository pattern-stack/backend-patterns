# Finance Tracker Demo Application

A demonstration application showcasing Pattern Stack's capabilities for building production-ready financial applications using Atomic Architecture v2.1.

## Overview

This finance tracker demonstrates how Pattern Stack's layered architecture enables rapid development of complex CRM-style applications with proper separation of concerns, type safety, and maintainability.

## Architecture

The application follows Pattern Stack's Atomic Architecture:

```
examples/finance_tracker/
├── features/          # Data services (CRUD for single models)
│   ├── households/    # Household management
│   ├── finance_users/ # User profiles with financial context
│   ├── accounts/      # Bank accounts, credit cards, etc.
│   ├── categories/    # Transaction categorization
│   └── transactions/  # Financial transactions
├── molecules/         # Business logic & orchestration
│   ├── entities/      # Domain objects composing multiple services
│   └── workflows/     # Multi-entity business processes
├── organisms/         # User interfaces
│   └── api/          # REST API endpoints
└── config/           # Application configuration
```

## Features (Planned)

- **Multi-household Support**: Manage finances for multiple households
- **Account Management**: Track multiple account types (checking, savings, credit)
- **Transaction Tracking**: Categorized income and expense tracking
- **Budget Management**: Set and monitor budgets by category
- **Financial Reports**: Analytics and insights on spending patterns

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Pattern Stack framework

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up the database:
```bash
# Create the finance_tracker_demo database
createdb finance_tracker_demo

# Run migrations (when available)
python demo.py migrate
```

3. Run the demo:
```bash
python demo.py
```

The API will be available at http://localhost:8000

API documentation: http://localhost:8000/docs

## Development Status

This is a skeleton implementation demonstrating the project structure. Full functionality will be implemented in subsequent phases:

- [x] Phase 1: Project structure (BE-49)
- [ ] Phase 2: Data models and services (BE-50)
- [ ] Phase 3: Business logic layer
- [ ] Phase 4: API endpoints
- [ ] Phase 5: Demo data and scenarios

## Technology Stack

- **Framework**: Pattern Stack (Atomic Architecture v2.1)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **API**: FastAPI with Pydantic validation
- **Authentication**: JWT-based auth via Pattern Stack
- **Testing**: Pytest with 80% coverage requirement

## License

This demo application is part of the Pattern Stack framework and follows the same license terms.
