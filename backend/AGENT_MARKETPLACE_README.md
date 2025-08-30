# Agent Marketplace System

## 🎯 Overview

The Agent Marketplace is a complete "App Store for AI agents" system that allows users to publish, browse, search, rate, and monetize custom AI agents. Built with production-ready security, scalability, and user experience in mind.

## ✨ Key Features

### 🏪 **Complete Marketplace Functionality**
- **Agent Registry**: Organized by categories (Marketing, Sales, Analytics, etc.)
- **Advanced Search**: Filter by category, pricing, rating, security level
- **Featured & Trending**: Curated and algorithm-driven discovery
- **Publisher Profiles**: Verified publishers with ratings and statistics

### 💰 **Monetization System**
- **Multiple Pricing Tiers**: Free, Basic ($0.99-$9.99), Premium ($10-$49.99), Professional ($50-$199.99), Enterprise ($200+)
- **Stripe Integration**: Secure payment processing with 15% marketplace commission
- **Publisher Payouts**: Automated payouts with $50 minimum threshold
- **Revenue Analytics**: Detailed seller dashboard with performance metrics

### ⭐ **Rating & Review System**
- **5-Star Rating System**: Verified purchase reviews only
- **Helpful Reviews**: Community-driven review quality scoring
- **Publisher Feedback**: Public ratings affect agent visibility

### 🔄 **Version Control**
- **Semantic Versioning**: Full version history (1.0.0 → 2.0.0)
- **Update Notifications**: Automatic user notifications for installed agents
- **Backward Compatibility**: Compatibility scoring and requirements tracking
- **Release Notes**: Detailed change logs for each version

### 🛡️ **Security & Validation**
- **Multi-Layer Security Scanning**:
  - Static code analysis for dangerous patterns
  - Dynamic sandbox testing
  - Dependency vulnerability checking
  - Permission analysis
- **Risk Scoring**: 0-100 security risk assessment
- **Sandboxed Execution**: Restricted API access and resource limits
- **Code Size Limits**: 50MB maximum agent size

### 📦 **Agent Installation & Deployment**
- **One-Click Installation**: Seamless deployment to user workspaces
- **Configuration Management**: Schema-based config with validation
- **Workspace Integration**: Deep integration with HODOS platform
- **Usage Analytics**: Track agent performance and usage patterns

## 🏗️ Architecture

### Core Components

```python
# Data Models
class MarketplaceAgent(BaseModel):
    - Basic info (name, description, category)
    - Code & configuration management
    - Pricing & monetization data
    - Security & compliance info
    - Analytics & metrics
    - Version history

class AgentMarketplace:
    - publish_agent()        # Publish new agents
    - search_agents()        # Advanced search & filtering
    - install_agent()        # Purchase & install agents
    - submit_rating()        # Rate & review system
    - update_agent_version() # Version management
```

### Security System

```python
class AgentSecurityScan:
    - Static code analysis
    - Dynamic sandbox testing
    - Dependency vulnerability scanning
    - Permission analysis
    - Risk scoring (0-100)
```

### Categories & Types

**Agent Categories**: Marketing, Sales, Customer Service, Analytics, Content Creation, Email Marketing, Social Media, SEO, Automation, Data Analysis, Lead Generation, CRM, Advertising, Reporting, Integration, Utility

**Agent Types**: Conversational, Workflow, Task-Specific, Integration, Analytical, Creative, Monitoring, Automation

**Security Levels**: Minimal, Standard, Strict, Enterprise

## 📋 Agent Templates

The system includes ready-to-use templates for common agent types:

### 1. **Basic Chat Agent** (Beginner)
```python
class BasicChatAgent:
    def __init__(self, config):
        self.greeting_message = config.get("greeting_message")
    
    async def process_message(self, message: str) -> str:
        # Handle greetings, help requests, conversations
        return response
```

### 2. **Data Analysis Agent** (Intermediate)
```python
class DataAnalyzerAgent:
    async def analyze_data(self, data) -> Dict[str, Any]:
        # Generate summaries, detect trends, find anomalies
        return analysis_results
```

### 3. **Workflow Automation Agent** (Advanced)
```python
class WorkflowAutomationAgent:
    async def execute_workflow(self, input_data) -> Dict[str, Any]:
        # Execute multi-step workflows with error handling
        return workflow_results
```

## 🔒 Security Features

### Static Analysis Detects:
- `eval()` and `exec()` usage
- System command execution (`subprocess`, `os.system`)
- File system access patterns
- Network request patterns
- Hardcoded secrets and API keys
- Unsafe deserialization (`pickle`)

### Dynamic Analysis Tests:
- Code compilation and syntax validation
- Resource usage monitoring
- Timeout protection
- Sandbox escape attempts

### Permission System:
- `api.external.approved` - Restricted external API access
- `file.read.workspace_only` - Limited file access
- `network.http.restricted` - HTTPS-only to approved domains
- `database.read.user_data` - User data access only

## 💻 API Endpoints

### Publishing & Management
```http
POST   /api/v1/agents/publish         # Publish new agent
PUT    /api/v1/agents/{id}            # Update agent
POST   /api/v1/agents/{id}/version    # Add new version
GET    /api/v1/agents/{id}/versions   # Get version history
```

### Discovery & Search
```http
GET    /api/v1/agents/search          # Advanced search
GET    /api/v1/agents/featured        # Featured agents
GET    /api/v1/agents/trending        # Trending agents
GET    /api/v1/agents/{id}            # Agent details
GET    /api/v1/agents/categories      # Browse categories
```

### Installation & Monetization
```http
POST   /api/v1/agents/{id}/install    # Purchase & install
POST   /api/v1/agents/{id}/uninstall  # Remove agent
GET    /api/v1/agents/installed       # User's installed agents
POST   /api/v1/agents/{id}/rate       # Submit rating
```

### Analytics & Management
```http
GET    /api/v1/agents/publisher/dashboard  # Seller analytics
POST   /api/v1/agents/publisher/payout     # Request payout
GET    /api/v1/agents/{id}/analytics       # Agent metrics
```

## 🚀 Usage Examples

### Publishing an Agent
```python
result = await marketplace.publish_agent(
    publisher_id="user_123",
    name="Email Campaign Optimizer",
    description="AI agent that optimizes email campaigns...",
    short_description="Email optimization agent",
    category=AgentCategory.EMAIL_MARKETING,
    agent_type=AgentType.ANALYTICAL,
    agent_code=agent_code,
    metadata={
        "author": "Marketing Expert",
        "license": "MIT",
        "keywords": ["email", "optimization", "analytics"],
        "api_permissions": ["api.external.approved"]
    },
    pricing_tier=AgentPricingTier.PREMIUM,
    price=Decimal("29.99")
)
```

### Searching Agents
```python
results = await marketplace.search_agents(
    query="email marketing",
    category=AgentCategory.EMAIL_MARKETING,
    pricing_tier=AgentPricingTier.FREE,
    min_rating=4.0,
    sort_by="rating",
    page_size=20
)
```

### Installing an Agent
```python
installation = await marketplace.install_agent(
    agent_id="agent_123",
    user_id="user_456",
    workspace_id="workspace_789",
    payment_method_id="pm_stripe_123"
)
```

## 📊 Analytics & Metrics

### For Publishers:
- Revenue tracking with commission breakdown
- Download and installation metrics
- User rating trends
- Performance analytics by agent
- Geographic usage data

### For Platform:
- Marketplace growth metrics
- Category popularity trends
- Security incident tracking
- Payment processing analytics
- User engagement metrics

## 🔧 Configuration

### Environment Variables
```bash
STRIPE_SECRET_KEY=sk_live_...
STRIPE_PUBLISHABLE_KEY=pk_live_...
REDIS_URL=redis://localhost:6379
MARKETPLACE_COMMISSION_RATE=0.15
AGENT_MAX_SIZE_MB=50
SECURITY_SCAN_TIMEOUT=30
```

### Cache Keys Structure
```
agent_marketplace:agent:{agent_id}              # Agent data
agent_marketplace:user_installations:{user_id}   # User's agents
agent_marketplace:rating:{agent_id}:{user_id}    # Ratings
agent_marketplace:featured                       # Featured agents
agent_marketplace:trending:{period}              # Trending agents
agent_marketplace:category:{category}            # Category index
agent_marketplace:publisher:{publisher_id}       # Publisher data
```

## 🎯 Production Considerations

### Scalability
- Redis caching for fast lookups
- Paginated search results
- Background processing for security scans
- CDN integration for agent assets

### Security
- Input validation on all endpoints
- Rate limiting by tier
- Audit logging for all transactions
- Regular security scan updates

### Monitoring
- Agent execution monitoring
- Payment processing alerts
- Security incident notifications
- Performance metrics dashboard

### Compliance
- GDPR compliance for user data
- PCI DSS for payment processing
- SOC 2 for security controls
- Terms of service enforcement

## 🚀 Getting Started

1. **Set up environment variables** for Stripe and Redis
2. **Initialize the marketplace** with `agent_marketplace = AgentMarketplace()`
3. **Create agent templates** using provided examples
4. **Publish your first agent** with security scanning
5. **Test installation flow** in development environment
6. **Monitor analytics** through publisher dashboard

The Agent Marketplace provides a complete, production-ready platform for AI agent discovery, monetization, and management - making it easy for developers to share their innovations and for users to enhance their workflows with powerful AI agents.

## 📝 File Structure

```
backend/core/agent_marketplace.py       # Main marketplace system (1,800+ lines)
backend/test_agent_marketplace.py       # Comprehensive test suite
backend/mock_dependencies.py            # Test dependencies
```

**Status**: ✅ Production-ready implementation complete with full security, monetization, and marketplace features.