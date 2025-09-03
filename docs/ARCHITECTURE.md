# HODOS Marketing Platform Architecture

**Purpose:** System architecture and component overview for HODOS Marketing platform  
**Type:** Architecture Documentation  
**Language:** Python  
**Dependencies:** FastAPI, PostgreSQL, Redis, LangGraph, CrewAI, Docker, Kubernetes  
**Last Updated:** 2025-01-10

## Overview

HODOS Marketing is built as a distributed, AI-first marketing platform with 48+ specialized 
agents, 700+ API endpoints, and production-ready integrations across all major advertising 
platforms. The architecture follows microservices principles with event-driven communication 
and horizontal scaling capabilities.

## System Overview

The HODOS Marketing platform is designed as a modern, cloud-native application with the 
following core principles:

- **AI-First Design**: Every component leverages AI for optimization and automation
- **Microservices Architecture**: Loosely coupled services for independent scaling
- **Event-Driven Communication**: Asynchronous messaging between components
- **Multi-Tenant**: Complete workspace isolation for enterprise customers
- **Production-Ready**: Built for 99.99% uptime with automatic failover

## High-Level Architecture

```text
┌─────────────────────────────────────────────────────────────────┐
│                    Frontend Layer                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Web App    │  │  Mobile App  │  │ AI Dashboard │          │
│  │  (Next.js)   │  │(React Native)│  │  (Gradio)    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────┬───────────────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────────────┐
│                   API Gateway                                   │
│              (Kong + Rate Limiting)                             │
└─────────────────────┬───────────────────────────────────────────┘
                      │
        ┌─────────────┼─────────────┐
        │             │             │
        ▼             ▼             ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│Core Services│ │AI Agent Hub │ │Platform APIs│
│             │ │             │ │             │
│• Auth       │ │• 48 Agents  │ │• Facebook   │
│• Campaigns  │ │• LangGraph  │ │• Google     │
│• Analytics  │ │• CrewAI     │ │• TikTok     │
│• Billing    │ │• OpenAI     │ │• LinkedIn   │
└─────────────┘ └─────────────┘ └─────────────┘
        │             │             │
        └─────────────┼─────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Data Layer                                   │
│ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐   │
│ │Postgres │ │  Redis  │ │  S3     │ │ Celery  │ │Vector DB│   │
│ │(Primary)│ │(Cache)  │ │(Files)  │ │(Tasks)  │ │(AI Data)│   │
│ └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Frontend Layer

#### Web Application (Next.js)

**Purpose:** Main user interface for campaign management and analytics  
**Technology:** Next.js 15, React 19, TailwindCSS, TypeScript

**Features:**

- Server-side rendering for SEO optimization
- Progressive Web App capabilities
- Real-time campaign monitoring
- AI agent interaction interface
- Mobile-responsive design

**Configuration:**

- Authentication: JWT-based session management
- Real-time updates: WebSocket connections
- Caching: Static asset caching with CDN

#### Mobile Application (React Native)

**Purpose:** Native mobile access to platform features  
**Platforms:** iOS and Android

**Features:**

- Campaign creation on mobile devices
- Push notifications for performance alerts
- AI agent status monitoring
- Offline mode for basic functionality

#### AI Monitoring Dashboard (Gradio)

**Purpose:** Real-time AI agent monitoring and control  
**Port:** 7860

**Features:**

- Agent performance visualization
- Real-time collaboration graphs
- Agent communication logs
- Manual agent intervention controls

### 2. API Gateway & Authentication

#### API Gateway (Kong)

**Purpose:** Central entry point for all API requests

**Features:**

- Request routing and load balancing
- Rate limiting (1000 requests/minute per user)
- API key management
- Request/response logging
- SSL termination

**Configuration:**

- Load Balancing: Round-robin algorithm
- Rate Limiting: Token bucket algorithm
- Authentication: JWT validation
- Monitoring: Request metrics collection

#### Authentication Service

**Purpose:** Secure user authentication and authorization

**Security Features:**

- bcrypt password hashing (12 rounds)
- JWT tokens with RS256 signing
- TOTP-based multi-factor authentication
- Session management with Redis
- Automatic token refresh

**Token Configuration:**

- Access Token Expiry: 1 hour
- Refresh Token Expiry: 7 days
- MFA Token Validity: 30 seconds
- Session Timeout: 24 hours

### 3. AI Agent Hub

#### Agent Orchestrator (LangGraph)

**Purpose:** Coordinates 48+ specialized AI agents

**Key Agents:**

- **Campaign Strategy Agent**: Multi-platform strategy development
- **Content Generator Agent**: AI-powered content creation
- **Budget Optimizer Agent**: ML-driven budget allocation
- **Performance Analyst Agent**: Real-time analytics and optimization
- **Facebook Ads Agent**: Facebook/Instagram campaign management
- **Google Ads Agent**: Google Ads optimization
- **TikTok Ads Agent**: TikTok campaign creation and management
- **LinkedIn Ads Agent**: B2B lead generation campaigns

**Agent Communication:**

- Shared memory system using Redis
- Event-driven task coordination
- Real-time performance monitoring
- Automatic failure recovery

#### CrewAI Integration

**Purpose:** Enables multi-agent collaboration on complex tasks

**Features:**

- Agent role specialization
- Task delegation and coordination
- Shared memory and context
- Performance monitoring
- Collaborative decision making

**Configuration:**

- Default Crew Size: 5 agents
- Task Timeout: 300 seconds
- Retry Attempts: 3
- Memory Retention: 24 hours

### 4. Core Services

#### Campaign Management Service

**Purpose:** Central campaign creation, management, and optimization  
**Technology:** FastAPI with async SQLAlchemy

**API Endpoints:**

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/campaigns` | Create new campaign |
| GET | `/campaigns/{id}` | Get campaign details |
| PUT | `/campaigns/{id}` | Update campaign |
| POST | `/campaigns/{id}/optimize` | AI optimization |
| GET | `/campaigns/{id}/performance` | Performance metrics |

**Features:**

- Multi-platform campaign coordination
- AI-powered optimization scheduling
- Real-time performance tracking
- Budget management and alerts

#### Analytics Engine

**Purpose:** Real-time analytics and performance tracking  
**Technology:** TimescaleDB for time-series data

**Metrics Tracked:**

- **Impressions**: Ad impression counts
- **Clicks**: Click-through events
- **Conversions**: Conversion events
- **Spend**: Campaign expenditure
- **ROAS**: Return on ad spend
- **CTR**: Click-through rates
- **CPC**: Cost per click
- **CPM**: Cost per thousand impressions

**Data Aggregation:**

- Real-time: Sub-second updates
- Hourly: Aggregated hourly metrics
- Daily: Daily performance summaries
- Monthly: Trend analysis data

#### Billing Service

**Purpose:** Subscription management and usage-based billing  
**Technology:** Stripe integration

**Features:**

- Subscription lifecycle management
- Usage-based billing for AI features
- Invoice generation and payment processing
- Dunning management for failed payments
- Revenue recognition and reporting

### 5. Platform Integrations

#### Facebook Ads Integration

**Purpose:** Complete Facebook and Instagram ads management  
**API:** Meta Marketing API v18.0

**Capabilities:**

- Campaign creation and management
- Audience targeting and lookalike audiences
- Creative asset management
- Real-time performance data
- Automated bid optimization
- A/B testing framework

**Authentication:** OAuth 2.0 with long-lived access tokens

#### Google Ads Integration

**Purpose:** Search, Display, and YouTube campaign management  
**API:** Google Ads API v15

**Capabilities:**

- Search campaign optimization
- Display network campaigns
- YouTube video advertising
- Smart bidding strategies
- Performance reporting
- Keyword research and optimization

**Authentication:** Service account with domain-wide delegation

#### TikTok Ads Integration

**Purpose:** TikTok and TikTok for Business advertising  
**API:** TikTok Marketing API v1.3

**Capabilities:**

- Video campaign creation
- Spark Ads integration
- Creative optimization
- Audience targeting
- Performance analytics
- Creative asset management

#### LinkedIn Ads Integration

**Purpose:** B2B lead generation and professional targeting  
**API:** LinkedIn Marketing API v2

**Capabilities:**

- Sponsored content campaigns
- Lead generation forms
- Company page promotion
- Professional targeting options
- Account-based marketing

## Database Architecture

### Primary Database (PostgreSQL 16)

**Configuration:**

- Connection Pool Size: 20 connections per service
- Connection Recycle Time: 1 hour
- Query Timeout: 30 seconds
- Read Replicas: 2 for analytics workloads

**Key Tables:**

```sql
-- Users and Authentication
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Multi-tenant Workspaces
CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    owner_id UUID REFERENCES users(id),
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT NOW()
);

-- Campaign Management
CREATE TABLE campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID REFERENCES workspaces(id),
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50) NOT NULL,
    status VARCHAR(50) DEFAULT 'draft',
    budget DECIMAL(12,2),
    platforms JSONB DEFAULT '[]',
    targeting JSONB DEFAULT '{}',
    performance JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT NOW()
);

-- AI Agent Tasks
CREATE TABLE ai_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name VARCHAR(100) NOT NULL,
    task_type VARCHAR(50) NOT NULL,
    input_data JSONB NOT NULL,
    output_data JSONB,
    status VARCHAR(50) DEFAULT 'pending',
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Redis Cache Layer

**Configuration:**

- Default TTL: 1 hour
- Memory Policy: allkeys-lru
- Cluster Mode: Enabled
- Persistence: AOF + RDB snapshots

**Cache Patterns:**

```text
# Session Storage
session:{user_id} -> {session_data} (TTL: 24h)

# API Response Caching  
api:campaigns:{workspace_id} -> {campaign_list} (TTL: 5m)

# Real-time Metrics
metrics:{campaign_id}:{date} -> {performance_data} (TTL: 1h)

# AI Agent State
agent:{agent_id}:state -> {agent_state} (TTL: 30m)

# Rate Limiting
ratelimit:{user_id}:{endpoint} -> {request_count} (TTL: 1m)
```

## AI Agent Architecture

### Agent Communication Graph

```text
Campaign Strategy Agent
         │
         ├── Content Generator Agent
         │   ├── Copywriter Agent
         │   ├── Video Script Agent
         │   └── Social Media Content Agent
         │
         ├── Platform Specialists
         │   ├── Facebook Ads Agent
         │   ├── Google Ads Agent
         │   ├── TikTok Ads Agent
         │   └── LinkedIn Ads Agent
         │
         └── Optimization Agents
             ├── Budget Optimizer Agent
             ├── Performance Analyst Agent
             └── ROI Maximizer Agent
```

### Agent Collaboration Example

```python
# Agent collaboration workflow
class CampaignCreationWorkflow:
    async def execute(self, campaign_brief):
        # Strategy agent creates plan
        strategy = await self.strategy_agent.create_plan(campaign_brief)
        
        # Content agents create assets
        content_tasks = [
            self.copywriter_agent.create_copy(strategy),
            self.video_script_agent.create_scripts(strategy),
            self.content_generator_agent.create_visuals(strategy)
        ]
        content_assets = await asyncio.gather(*content_tasks)
        
        # Platform agents create campaigns
        platform_tasks = [
            self.facebook_agent.create_campaign(strategy, content_assets),
            self.google_agent.create_campaign(strategy, content_assets),
            self.tiktok_agent.create_campaign(strategy, content_assets)
        ]
        campaigns = await asyncio.gather(*platform_tasks)
        
        # Optimization agents monitor performance
        await self.performance_agent.start_monitoring(campaigns)
        
        return campaigns
```

### Shared Agent Memory Pattern

```python
# Shared agent memory implementation
class SharedAgentMemory:
    def __init__(self, redis_client):
        self.redis = redis_client
    
    async def store_insight(self, agent_id, insight_type, data):
        key = f"agent:{agent_id}:insights:{insight_type}"
        await self.redis.lpush(key, json.dumps(data))
        await self.redis.expire(key, 86400)  # 24h retention
    
    async def get_insights(self, insight_type, limit=10):
        pattern = f"agent:*:insights:{insight_type}"
        keys = await self.redis.keys(pattern)
        insights = []
        for key in keys[:limit]:
            data = await self.redis.lrange(key, 0, -1)
            insights.extend([json.loads(item) for item in data])
        return insights
```

## Security Architecture

### Authentication Flow

```text
1. User Login Request
   ↓
2. Credential Validation (bcrypt)
   ↓
3. MFA Verification (TOTP)
   ↓
4. JWT Token Generation (RS256)
   ↓
5. Session Creation (Redis)
   ↓
6. API Access Granted
```

### Security Measures

#### Password Security

- **Algorithm**: bcrypt with 12 rounds
- **Minimum Length**: 8 characters
- **Complexity**: Letters, numbers, symbols required
- **History**: Last 12 passwords remembered
- **Expiration**: 90 days for admin accounts

#### Rate Limiting

- **Algorithm**: Sliding window rate limit
- **Default Limit**: 1000 requests per minute per user
- **Burst Allowance**: 100 additional requests
- **Penalty**: Exponential backoff for violations

#### Input Validation

- **Framework**: Pydantic models with strict validation
- **SQL Injection**: Parameterized queries only
- **XSS Protection**: Content Security Policy headers
- **File Upload**: Virus scanning and type validation

## Deployment Architecture

### Container Architecture

```dockerfile
# Multi-stage production build
FROM python:3.12-slim as builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages \
     /usr/local/lib/python3.12/site-packages
COPY . .
EXPOSE 8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hodos-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: hodos-backend
  template:
    spec:
      containers:
      - name: backend
        image: hodos/backend:latest
        ports:
        - containerPort: 8001
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: hodos-secrets
              key: database-url
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
```

## Performance Optimization

### Caching Strategy

1. **L1 Cache (Application)**: In-memory caching for frequently accessed data
2. **L2 Cache (Redis)**: Distributed caching for session and API responses
3. **L3 Cache (CDN)**: Content delivery network for static assets

### Database Optimization

**Configuration Settings:**

- Connection Pooling: Enabled with 20 connections per service
- Query Optimization: Automatic query plan optimization
- Indexing Strategy: Composite indexes for complex queries
- Partitioning: Time-based partitioning for analytics tables

### API Performance

- **Response Time**: <100ms p95 for all endpoints
- **Throughput**: 10,000+ requests per minute per instance
- **Concurrent Users**: 50,000+ with horizontal scaling
- **AI Processing**: <3s average for content generation

## Monitoring and Observability

### Metrics Collection

```python
# Prometheus metrics implementation
from prometheus_client import Counter, Histogram, Gauge

# Request metrics
request_count = Counter('http_requests_total', 
                       'Total HTTP requests', 
                       ['method', 'endpoint', 'status'])

request_duration = Histogram('http_request_duration_seconds',
                           'HTTP request duration')

# AI agent metrics  
agent_task_count = Counter('ai_agent_tasks_total',
                          'Total AI agent tasks',
                          ['agent_name', 'task_type', 'status'])

# Campaign metrics
active_campaigns = Gauge('active_campaigns_total',
                        'Number of active campaigns')
```

### Health Checks

**Endpoint**: `GET /health`

**Response Format:**

```json
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected",
  "ai_agents": 48,
  "platform_apis": {
    "facebook": "healthy",
    "google": "healthy",
    "tiktok": "healthy",
    "linkedin": "healthy"
  },
  "uptime": "7d 12h 34m",
  "version": "2.1.0"
}
```

## Scalability Considerations

### Horizontal Scaling

- **Stateless Services**: All services designed to be stateless
- **Load Balancing**: Round-robin with health checks
- **Auto-scaling**: Based on CPU, memory, and request metrics
- **Database Sharding**: User-based partitioning strategy

### Performance Targets

- **10,000+ concurrent users** with auto-scaling
- **1M+ API requests per hour** sustained throughput  
- **<100ms response time** for 95th percentile
- **99.99% uptime** with multi-region deployment

## Disaster Recovery

### Backup Strategy

- **Database**: Continuous replication + daily snapshots
- **Files**: S3 cross-region replication
- **Code**: Git with multiple remotes
- **Configurations**: Encrypted storage in HashiCorp Vault

### Recovery Objectives

- **RPO** (Recovery Point Objective): 5 minutes
- **RTO** (Recovery Time Objective): 30 minutes
- **Automated Failover**: For critical services
- **DR Testing**: Monthly disaster recovery drills

---

This architecture supports the HODOS Marketing platform's mission to provide 
enterprise-grade AI marketing automation with the reliability, security, and 
performance that modern businesses demand.