# HODOS Developer Setup Guide

## Overview

This guide provides comprehensive instructions for setting up and developing
the HODOS Marketing platform. The platform consists of a FastAPI backend,
Next.js frontend, PostgreSQL database, Redis cache, and 60+ AI agents.

**Technology Stack:**

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Pydantic
- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS
- **Database:** PostgreSQL 16 with async support
- **Cache:** Redis 7 with clustering
- **AI Framework:** LangGraph, CrewAI, OpenAI API
- **Deployment:** Docker, Kubernetes, Nginx

## System Requirements

### Development Environment

**Minimum Requirements:**

- **OS:** macOS 12+, Ubuntu 20.04+, Windows 11 with WSL2
- **CPU:** 4 cores (8 cores recommended)
- **RAM:** 16GB (32GB recommended for full agent testing)
- **Storage:** 50GB free space
- **Network:** Stable internet connection for AI API calls

**Required Software:**

- **Python:** 3.12+
- **Node.js:** 18+
- **Docker:** 24.0+
- **Git:** 2.40+
- **PostgreSQL:** 16+ (or Docker)
- **Redis:** 7+ (or Docker)

### Development Tools

**Recommended IDEs:**

- **Backend:** PyCharm Professional, VSCode with Python extensions
- **Frontend:** VSCode, WebStorm
- **Database:** DBeaver, pgAdmin, TablePlus

**Required Extensions (VSCode):**

```json
{
    "recommendations": [
        "ms-python.python",
        "ms-python.black-formatter",
        "ms-python.isort",
        "ms-python.mypy-type-checker",
        "bradlc.vscode-tailwindcss",
        "esbenp.prettier-vscode",
        "ms-vscode.vscode-typescript-next"
    ]
}
```

## Quick Start

### 1. Repository Setup

```bash
# Clone the repository
git clone https://github.com/your-org/hodos-marketing.git
cd hodos-marketing

# Create development branch
git checkout -b feature/your-feature-name
```

### 2. Environment Configuration

```bash
# Copy environment templates
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env.local

# Generate secure secrets
python -c "import secrets; print(f'SECRET_KEY={secrets.token_urlsafe(64)}')" >> backend/.env
```

### 3. Docker Development Setup

```bash
# Start core services (PostgreSQL, Redis)
docker-compose -f docker-compose.dev.yml up -d postgres redis

# Verify services are running
docker-compose -f docker-compose.dev.yml ps
```

### 4. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements-dev.txt

# Run database migrations
alembic upgrade head

# Start development server
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

### 5. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 6. Verify Installation

**Backend Health Check:**

```bash
curl http://localhost:8001/health
# Expected: {"status": "healthy", "service": "hodos-marketing-api"}
```

**Frontend Access:**

- Open <http://localhost:3002> in your browser
- You should see the HODOS Marketing dashboard

## Detailed Setup Instructions

### Backend Development

#### Environment Variables

Create `backend/.env` with the following configuration:

```bash
# Core Configuration
PROJECT_NAME="HODOS Marketing"
VERSION="1.0.0"
ENVIRONMENT="development"
DEBUG=true

# Security
SECRET_KEY="your-generated-secret-key-here"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Database
DATABASE_URL="postgresql+asyncpg://hodos:password@localhost:5432/hodos_dev"
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=30

# Redis
REDIS_URL="redis://localhost:6379"

# AI Services
OPENAI_API_KEY="your-openai-api-key"
OPENAI_MODEL="gpt-4-turbo-preview"

# Development Features
ENABLE_AI_AGENTS=true
ENABLE_WEBSOCKETS=true
ENABLE_ANALYTICS=true

# CORS for development
CORS_ORIGINS="http://localhost:3002,http://localhost:3000"
```

#### Database Setup

```bash
# Create database
createdb hodos_dev

# Run migrations
cd backend
alembic upgrade head

# Create initial test data (optional)
python scripts/create_test_data.py
```

#### Virtual Environment Best Practices

```bash
# Create isolated environment
python -m venv venv --prompt hodos

# Activate environment
source venv/bin/activate

# Upgrade pip and setuptools
pip install --upgrade pip setuptools wheel

# Install dependencies with development tools
pip install -r requirements-dev.txt

# Verify installation
pip list | grep fastapi
```

#### Code Quality Tools

```bash
# Format code
black backend/
isort backend/

# Type checking
mypy backend/

# Linting
ruff check backend/

# Security scanning
bandit -r backend/

# Run all quality checks
make lint  # Uses Makefile
```

### Frontend Development

#### Environment Configuration

Create `frontend/.env.local`:

```bash
# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8001
NEXT_PUBLIC_WS_URL=ws://localhost:8001

# Authentication
NEXTAUTH_URL=http://localhost:3002
NEXTAUTH_SECRET=your-nextauth-secret

# Feature Flags
NEXT_PUBLIC_ENABLE_ANALYTICS=true
NEXT_PUBLIC_ENABLE_AI_CHAT=true

# Development
NODE_ENV=development
```

#### Package Management

```bash
# Install dependencies
npm install

# Add new dependency
npm install package-name

# Add development dependency
npm install --save-dev package-name

# Update dependencies
npm update

# Audit security vulnerabilities
npm audit
npm audit fix
```

#### Development Scripts

```bash
# Development server with hot reload
npm run dev

# Type checking
npm run type-check

# Linting
npm run lint
npm run lint:fix

# Build for production
npm run build

# Start production build locally
npm start
```

## Database Management

### Migrations

```bash
# Create new migration
cd backend
alembic revision --autogenerate -m "Add new table"

# Review migration file
# Edit alembic/versions/xxx_add_new_table.py if needed

# Apply migration
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Schema Management

**Best Practices:**

- Always use migrations for schema changes
- Test migrations on development data before production
- Keep migrations small and focused
- Add appropriate indexes for performance

**Common Patterns:**

```python
# Adding a new column
op.add_column('campaigns', sa.Column('new_field', sa.String(255), nullable=True))

# Creating an index
op.create_index('ix_campaigns_new_field', 'campaigns', ['new_field'])

# Adding foreign key
op.add_column('campaigns', sa.Column('workspace_id', sa.UUID(), nullable=False))
op.create_foreign_key(
    'fk_campaigns_workspace', 'campaigns', 'workspaces', 
    ['workspace_id'], ['id']
)
```

### Development Data

```bash
# Create test workspaces and campaigns
python scripts/create_dev_data.py

# Reset database (destructive)
python scripts/reset_dev_db.py

# Import sample data
python scripts/import_sample_data.py --file sample_data.json
```

## Testing

### Backend Testing

#### Test Structure

```text
backend/tests/
├── conftest.py              # Pytest configuration and fixtures
├── test_api/               # API endpoint tests
│   ├── test_auth.py
│   ├── test_campaigns.py
│   └── test_agents.py
├── test_services/          # Service layer tests
│   ├── test_ai_service.py
│   └── test_compliance_service.py
├── test_models/            # Database model tests
│   └── test_campaign.py
└── test_agents/            # AI agent tests
    ├── test_marketing_crew.py
    └── test_google_ads_agent.py
```

#### Running Tests

```bash
cd backend

# Run all tests
pytest

# Run specific test file
pytest tests/test_api/test_campaigns.py

# Run tests with coverage
pytest --cov=. --cov-report=html

# Run tests in parallel
pytest -n auto

# Run only failed tests
pytest --lf
```

#### Test Configuration

```python
# conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from httpx import AsyncClient

@pytest.fixture
async def db_session():
    """Create test database session."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with AsyncSession(engine) as session:
        yield session

@pytest.fixture
async def client(db_session):
    """Create test HTTP client."""
    app.dependency_overrides[get_db] = lambda: db_session
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
```

### Frontend Testing

#### Test Setup

```bash
cd frontend

# Install testing dependencies
npm install --save-dev @testing-library/react @testing-library/jest-dom vitest

# Run tests
npm run test

# Run tests in watch mode
npm run test:watch

# Generate coverage report
npm run test:coverage
```

#### Example Test

```typescript
// __tests__/components/Dashboard.test.tsx
import { render, screen } from '@testing-library/react'
import { Dashboard } from '@/components/Dashboard'

describe('Dashboard', () => {
  it('renders dashboard with campaign metrics', () => {
    render(<Dashboard />)
    
    expect(screen.getByText('Campaign Performance')).toBeInTheDocument()
    expect(screen.getByText('Total Campaigns')).toBeInTheDocument()
  })
})
```

## AI Agent Development

### Creating a New Agent

```python
# agents/my_custom_agent.py
from core.langgraph_base import BaseAgent
from typing import Dict, Any

class MyCustomAgent(BaseAgent):
    """Custom agent for specialized marketing tasks."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session)
        self.agent_id = "my_custom_agent"
        self.capabilities = ["custom_capability"]
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process a marketing task."""
        task_type = task.get("type")
        
        if task_type == "analyze_market":
            return await self._analyze_market(task["data"])
        elif task_type == "generate_strategy":
            return await self._generate_strategy(task["data"])
        else:
            return {"error": f"Unknown task type: {task_type}"}
    
    async def _analyze_market(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market conditions."""
        # Your custom logic here
        return {
            "status": "completed",
            "analysis": {
                "market_size": "large",
                "competition": "moderate",
                "opportunities": ["social_media", "content_marketing"]
            }
        }
```

### Agent Registration

```python
# agents/registry/my_agents.py
from .types import AgentDict, AgentCategory, AgentCapability

def register_my_agents() -> AgentDict:
    """Register custom agents."""
    return {
        "my_custom_agent": {
            "id": "my_custom_agent",
            "name": "My Custom Agent",
            "description": "Specialized agent for custom marketing tasks",
            "category": AgentCategory.MARKETING,
            "capabilities": [AgentCapability.MARKET_ANALYSIS],
            "priority": 1,
            "module": "my_custom_agent",
            "class": "MyCustomAgent",
            "version": "1.0.0",
        }
    }
```

### Agent Testing

```python
# tests/test_agents/test_my_custom_agent.py
import pytest
from agents.my_custom_agent import MyCustomAgent

@pytest.mark.asyncio
async def test_custom_agent_market_analysis(db_session):
    """Test custom agent market analysis."""
    agent = MyCustomAgent(db_session)
    
    task = {
        "type": "analyze_market",
        "data": {
            "industry": "legal",
            "location": "California"
        }
    }
    
    result = await agent.process_task(task)
    
    assert result["status"] == "completed"
    assert "analysis" in result
    assert result["analysis"]["market_size"] is not None
```

## API Development

### Creating New Endpoints

```python
# api/my_endpoint.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from api.auth import get_current_user

router = APIRouter()

class MyRequest(BaseModel):
    name: str
    description: str

class MyResponse(BaseModel):
    id: str
    name: str
    created_at: str

@router.post("/my-resource", response_model=MyResponse)
async def create_my_resource(
    request: MyRequest,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new resource."""
    # Your endpoint logic here
    return MyResponse(
        id="resource_123",
        name=request.name,
        created_at="2025-01-03T10:00:00Z"
    )
```

### API Testing

```python
# tests/test_api/test_my_endpoint.py
@pytest.mark.asyncio
async def test_create_my_resource(client, auth_headers):
    """Test creating a new resource."""
    payload = {
        "name": "Test Resource",
        "description": "A test resource"
    }
    
    response = await client.post(
        "/api/v1/my-resource",
        json=payload,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Resource"
```

## Performance Optimization

### Database Optimization

```python
# Efficient querying with joins
async def get_campaigns_with_performance(db: AsyncSession, workspace_id: str):
    result = await db.execute(
        select(Campaign)
        .options(selectinload(Campaign.performance_metrics))
        .where(Campaign.workspace_id == workspace_id)
        .order_by(desc(Campaign.created_at))
        .limit(50)
    )
    return result.scalars().all()

# Using indexes effectively
class Campaign(Base):
    __tablename__ = "campaigns"
    
    id = Column(UUID, primary_key=True)
    workspace_id = Column(UUID, ForeignKey("workspaces.id"), index=True)
    platform = Column(Enum(Platform), index=True)
    status = Column(Enum(CampaignStatus), index=True)
    created_at = Column(DateTime, index=True)
    
    __table_args__ = (
        Index('ix_campaigns_workspace_status', 'workspace_id', 'status'),
        Index('ix_campaigns_platform_created', 'platform', 'created_at'),
    )
```

### Caching Strategy

```python
# Redis caching for expensive operations
from core.cache import cache

@cache(expire=300)  # 5-minute cache
async def get_campaign_analytics(campaign_id: str) -> Dict[str, Any]:
    """Get campaign analytics with caching."""
    # Expensive analytics calculation
    return analytics_data

# Cache invalidation
async def update_campaign(campaign_id: str, updates: Dict[str, Any]):
    """Update campaign and invalidate cache."""
    await db.execute(
        update(Campaign)
        .where(Campaign.id == campaign_id)
        .values(**updates)
    )
    
    # Invalidate related caches
    await cache.delete(f"campaign_analytics_{campaign_id}")
```

## Security Best Practices

### Authentication and Authorization

```python
# Secure endpoint with proper permissions
@router.get("/sensitive-data")
async def get_sensitive_data(
    current_user=Depends(get_current_user),
    required_permissions=Depends(require_permissions(["admin", "read_sensitive"]))
):
    """Get sensitive data with proper authorization."""
    # Only accessible by users with required permissions
    return sensitive_data

# Input validation and sanitization
class SecureRequest(BaseModel):
    user_input: str = Field(..., min_length=1, max_length=1000)
    
    @validator('user_input')
    def validate_input(cls, v):
        # Prevent SQL injection and XSS
        if any(char in v for char in ['<', '>', ';', '--']):
            raise ValueError("Invalid characters in input")
        return v
```

### Data Protection

```python
# Encrypt sensitive data
from cryptography.fernet import Fernet

class SecureDataHandler:
    def __init__(self, key: bytes):
        self.cipher = Fernet(key)
    
    def encrypt_data(self, data: str) -> str:
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        return self.cipher.decrypt(encrypted_data.encode()).decode()
```

## Debugging and Logging

### Structured Logging

```python
# Use structured logging
from loguru import logger

logger.configure(
    handlers=[
        {
            "sink": "logs/app.log",
            "format": "{time:YYYY-MM-DD HH:mm:ss} | {level} | " +
                       "{name}:{function}:{line} | {message}",
            "rotation": "1 day",
            "compression": "gz"
        }
    ]
)

# Context-aware logging
async def process_campaign(campaign_id: str):
    logger.bind(campaign_id=campaign_id).info("Processing campaign")
    
    try:
        result = await expensive_operation()
        logger.bind(campaign_id=campaign_id).info("Campaign processed successfully")
        return result
    except Exception as e:
        logger.bind(campaign_id=campaign_id).error(
            f"Campaign processing failed: {e}"
        )
        raise
```

### Debugging Tools

```python
# Development debugging
import pdb; pdb.set_trace()  # Python debugger

# Async debugging
import asyncio
import logging
logging.getLogger("asyncio").setLevel(logging.DEBUG)

# SQL query debugging
DATABASE_URL += "?echo=true"  # Log all SQL queries
```

## Code Quality Standards

### Python Code Style

```python
# Follow PEP 8 and type hints
from typing import Optional, List, Dict, Any
from datetime import datetime

async def process_campaigns(
    workspace_id: str,
    campaign_ids: Optional[List[str]] = None,
    include_analytics: bool = True
) -> Dict[str, Any]:
    """
    Process campaigns for a workspace.
    
    Args:
        workspace_id: The workspace identifier
        campaign_ids: Optional list of specific campaign IDs
        include_analytics: Whether to include performance analytics
    
    Returns:
        Dictionary containing processing results
    
    Raises:
        ValueError: If workspace_id is invalid
        ProcessingError: If campaign processing fails
    """
    if not workspace_id:
        raise ValueError("workspace_id is required")
    
    # Implementation here
    return {"status": "success", "processed": 0}
```

### Error Handling

```python
# Custom exception hierarchy
class HODOSException(Exception):
    """Base exception for HODOS platform."""
    pass

class ValidationError(HODOSException):
    """Validation error."""
    pass

class ProcessingError(HODOSException):
    """Processing error."""
    pass

# Proper error handling
async def handle_request():
    try:
        result = await risky_operation()
        return result
    except ValidationError as e:
        logger.error(f"Validation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except ProcessingError as e:
        logger.error(f"Processing failed: {e}")
        raise HTTPException(status_code=500, detail="Internal processing error")
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

## Development Workflow

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/new-agent-system

# Make changes and commit
git add .
git commit -m "feat: add new AI agent system

- Implement CustomAgent class
- Add agent registry integration
- Update tests and documentation"

# Push and create PR
git push origin feature/new-agent-system
# Create pull request in GitHub/GitLab
```

### Code Review Checklist

**Before Submitting PR:**

- [ ] All tests pass locally
- [ ] Code follows style guidelines
- [ ] Documentation updated
- [ ] No sensitive data in commits
- [ ] Performance impact considered
- [ ] Security implications reviewed

**Review Criteria:**

- [ ] Code functionality and correctness
- [ ] Test coverage and quality
- [ ] Documentation completeness
- [ ] Security vulnerabilities
- [ ] Performance implications
- [ ] Maintainability and readability

## Troubleshooting

### Common Issues

**Database Connection Issues:**

```bash
# Check PostgreSQL status
brew services status postgresql
# or
systemctl status postgresql

# Test connection
psql -h localhost -p 5432 -U hodos -d hodos_dev
```

**Redis Connection Issues:**

```bash
# Check Redis status
redis-cli ping
# Expected: PONG

# Monitor Redis commands
redis-cli monitor
```

**AI API Issues:**

```bash
# Test OpenAI API
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"
```

**Frontend Build Issues:**

```bash
# Clear Next.js cache
rm -rf .next
npm run build

# Clear node_modules
rm -rf node_modules
npm install
```

### Performance Debugging

```python
# Profile slow endpoints
import cProfile
import pstats

@app.middleware("http")
async def profile_middleware(request, call_next):
    if request.url.path.startswith("/api/v1/slow-endpoint"):
        profiler = cProfile.Profile()
        profiler.enable()
        
        response = await call_next(request)
        
        profiler.disable()
        stats = pstats.Stats(profiler)
        stats.sort_stats('cumulative')
        stats.print_stats(10)  # Top 10 slowest functions
        
        return response
    
    return await call_next(request)
```

## Support and Resources

### Documentation Links

- **API Reference:** `/docs/API_REFERENCE.md`
- **Agent System:** `/docs/AGENTS.md`
- **Deployment Guide:** `/docs/DEPLOYMENT.md`
- **Troubleshooting:** `/docs/TROUBLESHOOTING.md`

### Local Development Tools

- **API Testing:** <http://localhost:8001/docs> (Swagger UI)
- **Database Admin:** <http://localhost:8080> (pgAdmin)
- **Redis Admin:** <http://localhost:8081> (RedisInsight)

### Support Channels

- **Technical Questions:** <dev-support@hodos.ai>
- **Architecture Discussion:** <architecture@hodos.ai>
- **Security Issues:** <security@hodos.ai>
- **Bug Reports:** Create GitHub issue with label `bug`

### Additional Resources

- **Python Style Guide:** <https://pep8.org>
- **FastAPI Documentation:** <https://fastapi.tiangolo.com>
- **Next.js Documentation:** <https://nextjs.org/docs>
- **PostgreSQL Documentation:** <https://www.postgresql.org/docs>
- **Redis Documentation:** <https://redis.io/documentation>
