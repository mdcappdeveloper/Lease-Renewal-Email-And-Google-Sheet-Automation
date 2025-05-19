# Lease Renewal System - Directory Structure

```
api/
├── .env                  # Environment variables (API keys, DB credentials)
├── .env.example         # Example environment file
├── app/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py      # Dependencies (auth, DB sessions)
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── api.py   # Main router
│   │       └── endpoints/
│   │           ├── leases.py           # Lease management
│   │           ├── renewals.py         # Renewal process
│   │           ├── notifications.py    # Notification handling
│   │           ├── documents.py        # Document management
│   │           └── accounting.py       # Financial operations
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py    # App configuration
│   │   ├── database.py  # Database setup
│   │   └── security.py  # Auth & security
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── lease.py     # Lease models
│   │   ├── renewal.py   # Renewal models
│   │   ├── notification.py
│   │   └── document.py
│   ├── models/          # Database models
│   │   ├── __init__.py
│   │   ├── lease.py
│   │   ├── renewal.py
│   │   └── notification.py
│   ├── services/        # Business logic
│   │   ├── __init__.py
│   │   ├── lease_service.py
│   │   ├── renewal_service.py
│   │   ├── notification_service.py
│   │   ├── document_service.py
│   │   └── accounting_service.py
│   └── agents/          # Autonomous agents
│       ├── __init__.py
│       ├── reminder_agent.py
│       ├── document_agent.py
│       ├── status_agent.py
│       └── accounting_agent.py
├── main.py             # Application entry
├── requirements.txt    # Dependencies
└── alembic/           # Database migrations
    ├── versions/
    └── alembic.ini
```

## Key Components Description

### API Endpoints (`app/api/v1/endpoints/`)
- `leases.py`: Lease CRUD operations
- `renewals.py`: Renewal process management
- `notifications.py`: Notification handling
- `documents.py`: Document generation and management
- `accounting.py`: Financial operations

### Schemas (`app/schemas/`)
Pydantic models for:
- Lease data validation
- Renewal process
- Notifications
- Document generation
- API responses

### Services (`app/services/`)
Business logic implementation:
- Lease management
- Renewal processing
- Notification handling
- Document generation
- Financial calculations

### Agents (`app/agents/`)
Autonomous agent implementation:
- Reminder scheduling
- Document processing
- Status tracking
- Accounting automation

### Core (`app/core/`)
System fundamentals:
- Configuration management
- Database connections
- Security & authentication
- Integration settings

### Models (`app/models/`)
SQLAlchemy models for:
- Leases
- Renewals
- Notifications
- Documents
- Audit logs

## Key Files

### main.py
```python
from fastapi import FastAPI
from app.api.v1.api import api_router
from app.core.config import settings

app = FastAPI(
    title="Lease Renewal System",
    description="API for automated lease renewal management",
    version="1.0.0"
)

app.include_router(api_router, prefix="/api/v1")
```

### .env.example
```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/lease_renewal

# External Services
DOCUSIGN_API_KEY=your_docusign_key
BUILDIUM_API_KEY=your_buildium_key
CLICKUP_API_KEY=your_clickup_key

# Security
SECRET_KEY=your_secret_key
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email
SMTP_PASSWORD=your_password
``` 