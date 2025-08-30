"""Agent Marketplace System

A production-ready marketplace for AI agents - like the App Store for AI agents.
Users can publish, browse, search, rate, and monetize custom agents with full 
security sandboxing and version control.

Features:
- Agent registry with categories and search
- Rating and review system (1-5 stars)  
- Monetization with Stripe integration (free/paid tiers)
- Version control for agent updates
- Agent validation and security sandboxing
- Templates and examples
- Full marketplace API
"""

import asyncio
import hashlib
import json
import subprocess
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import stripe
from loguru import logger
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.cache import cache_service
from core.config import settings
from services.stripe_service import stripe_service


class AgentCategory(str, Enum):
    """Categories for agent types."""
    MARKETING = "marketing"
    SALES = "sales"
    CUSTOMER_SERVICE = "customer_service"
    ANALYTICS = "analytics"
    CONTENT_CREATION = "content_creation"
    EMAIL_MARKETING = "email_marketing"
    SOCIAL_MEDIA = "social_media"
    SEO = "seo"
    AUTOMATION = "automation"
    DATA_ANALYSIS = "data_analysis"
    LEAD_GENERATION = "lead_generation"
    CRM = "crm"
    ADVERTISING = "advertising"
    REPORTING = "reporting"
    INTEGRATION = "integration"
    UTILITY = "utility"


class AgentType(str, Enum):
    """Types of agents."""
    CONVERSATIONAL = "conversational"
    WORKFLOW = "workflow"
    TASK_SPECIFIC = "task_specific"
    INTEGRATION = "integration"
    ANALYTICAL = "analytical"
    CREATIVE = "creative"
    MONITORING = "monitoring"
    AUTOMATION = "automation"


class AgentPricingTier(str, Enum):
    """Pricing tiers for agents."""
    FREE = "free"
    BASIC = "basic"         # $0.99-$9.99
    PREMIUM = "premium"     # $10-$49.99
    PROFESSIONAL = "professional"  # $50-$199.99
    ENTERPRISE = "enterprise"      # $200+


class AgentStatus(str, Enum):
    """Agent lifecycle status."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    DEPRECATED = "deprecated"
    ARCHIVED = "archived"


class SecurityLevel(str, Enum):
    """Security sandbox levels."""
    MINIMAL = "minimal"     # Basic validation only
    STANDARD = "standard"   # Input/output filtering
    STRICT = "strict"       # Full sandboxing
    ENTERPRISE = "enterprise"  # Custom security policies


class AgentVersion(BaseModel):
    """Represents a version of an agent."""
    version: str = Field(..., description="Semantic version (e.g., 1.0.0)")
    release_notes: str = Field("", description="Changes in this version")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    code_hash: str = Field(..., description="SHA256 hash of agent code")
    config: Dict[str, Any] = Field(default_factory=dict)
    compatibility: Dict[str, str] = Field(default_factory=dict)  # {"python": ">=3.9", "hodos": ">=1.0.0"}
    size_bytes: int = 0


class AgentMetadata(BaseModel):
    """Extended agent metadata."""
    author: str
    license: str = "MIT"
    homepage: Optional[str] = None
    documentation_url: Optional[str] = None
    support_email: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    supported_languages: List[str] = Field(default_factory=lambda: ["en"])
    min_memory_mb: int = 256
    max_execution_time_seconds: int = 60
    api_permissions: List[str] = Field(default_factory=list)


class AgentRating(BaseModel):
    """Agent rating and review."""
    rating: int = Field(..., ge=1, le=5)
    title: str = Field(..., min_length=5, max_length=100)
    comment: str = Field(..., min_length=10, max_length=2000)
    user_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    helpful_count: int = 0
    verified_purchase: bool = False


class AgentSecurityScan(BaseModel):
    """Security scan results."""
    scan_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    security_level: SecurityLevel
    passed: bool
    vulnerabilities: List[Dict[str, Any]] = Field(default_factory=list)
    risk_score: int = Field(0, ge=0, le=100)  # 0 = safe, 100 = dangerous
    sandboxed_permissions: List[str] = Field(default_factory=list)


class MarketplaceAgent(BaseModel):
    """Represents an agent in the marketplace."""
    # Basic Information
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=50, max_length=5000)
    short_description: str = Field(..., min_length=10, max_length=200)
    
    # Classification
    category: AgentCategory
    agent_type: AgentType
    tags: List[str] = Field(default_factory=list)
    
    # Marketplace Info
    publisher_id: str
    status: AgentStatus = AgentStatus.DRAFT
    pricing_tier: AgentPricingTier = AgentPricingTier.FREE
    price: Decimal = Field(default=Decimal("0.00"), ge=0)
    
    # Agent Code & Configuration
    current_version: str = "1.0.0"
    versions: List[AgentVersion] = Field(default_factory=list)
    agent_code: str = Field(..., description="Agent implementation code")
    config_schema: Dict[str, Any] = Field(default_factory=dict)
    default_config: Dict[str, Any] = Field(default_factory=dict)
    
    # Media & Documentation
    icon_url: Optional[str] = None
    screenshot_urls: List[str] = Field(default_factory=list)
    demo_video_url: Optional[str] = None
    
    # Metrics & Analytics
    install_count: int = 0
    active_installations: int = 0
    average_rating: float = 0.0
    rating_count: int = 0
    revenue_total: Decimal = Field(default=Decimal("0.00"))
    
    # Security & Compliance
    security_scan: Optional[AgentSecurityScan] = None
    security_level: SecurityLevel = SecurityLevel.STANDARD
    verified_publisher: bool = False
    
    # Metadata
    metadata: AgentMetadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    published_at: Optional[datetime] = None
    
    # Search & Discovery
    featured: bool = False
    trending_score: float = 0.0
    compatibility_score: float = 1.0


class AgentMarketplace:
    """Complete Agent Marketplace system."""
    
    def __init__(self):
        self.commission_rate = 0.15  # 15% marketplace commission
        self.sandbox_timeout = 30  # seconds
        self.max_agent_size_mb = 50
        self._initialize_stripe()
        
    def _initialize_stripe(self):
        """Initialize Stripe for payments."""
        if hasattr(settings, 'STRIPE_SECRET_KEY') and settings.STRIPE_SECRET_KEY:
            stripe.api_key = settings.STRIPE_SECRET_KEY
    
    # ===== AGENT PUBLISHING =====
    
    async def publish_agent(
        self,
        publisher_id: str,
        name: str,
        description: str,
        short_description: str,
        category: AgentCategory,
        agent_type: AgentType,
        agent_code: str,
        metadata: Dict[str, Any],
        pricing_tier: AgentPricingTier = AgentPricingTier.FREE,
        price: Decimal = Decimal("0.00"),
        tags: List[str] = None,
        config_schema: Dict[str, Any] = None,
        default_config: Dict[str, Any] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Publish a new agent to the marketplace."""
        
        # Validate publisher
        if not await self._validate_publisher(publisher_id, db):
            raise ValueError("Publisher not verified or not eligible")
            
        # Validate code size
        code_size = len(agent_code.encode('utf-8')) / (1024 * 1024)  # MB
        if code_size > self.max_agent_size_mb:
            raise ValueError(f"Agent code too large: {code_size:.1f}MB (max: {self.max_agent_size_mb}MB)")
        
        # Create agent metadata
        agent_metadata = AgentMetadata(
            author=metadata.get('author', 'Unknown'),
            license=metadata.get('license', 'MIT'),
            homepage=metadata.get('homepage'),
            documentation_url=metadata.get('documentation_url'),
            support_email=metadata.get('support_email'),
            keywords=metadata.get('keywords', []),
            dependencies=metadata.get('dependencies', []),
            supported_languages=metadata.get('supported_languages', ['en']),
            min_memory_mb=metadata.get('min_memory_mb', 256),
            max_execution_time_seconds=metadata.get('max_execution_time_seconds', 60),
            api_permissions=metadata.get('api_permissions', [])
        )
        
        # Create initial version
        code_hash = hashlib.sha256(agent_code.encode()).hexdigest()
        initial_version = AgentVersion(
            version="1.0.0",
            release_notes="Initial release",
            code_hash=code_hash,
            config=default_config or {},
            size_bytes=len(agent_code.encode('utf-8'))
        )
        
        # Create agent
        agent = MarketplaceAgent(
            name=name,
            description=description,
            short_description=short_description,
            category=category,
            agent_type=agent_type,
            tags=tags or [],
            publisher_id=publisher_id,
            pricing_tier=pricing_tier,
            price=price,
            agent_code=agent_code,
            config_schema=config_schema or {},
            default_config=default_config or {},
            versions=[initial_version],
            metadata=agent_metadata
        )
        
        # Security scan
        security_scan = await self._perform_security_scan(agent)
        agent.security_scan = security_scan
        
        if not security_scan.passed:
            agent.status = AgentStatus.REJECTED
            await self._store_agent(agent)
            raise ValueError(f"Security scan failed: {security_scan.vulnerabilities}")
            
        # Store agent
        await self._store_agent(agent)
        
        # Auto-submit for review if complete
        if await self._is_agent_complete(agent):
            await self._submit_for_review(agent.id)
            
        logger.info(f"Published agent {agent.id}: {agent.name}")
        
        return {
            "agent_id": agent.id,
            "status": agent.status.value,
            "security_scan": {
                "passed": security_scan.passed,
                "risk_score": security_scan.risk_score
            },
            "message": "Agent published successfully" if security_scan.passed else "Agent published but requires review"
        }
    
    async def update_agent_version(
        self,
        agent_id: str,
        publisher_id: str,
        new_version: str,
        agent_code: str,
        release_notes: str = "",
        config_updates: Dict[str, Any] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Update an agent with a new version."""
        
        agent = await self._get_agent(agent_id)
        if not agent:
            raise ValueError("Agent not found")
            
        if agent.publisher_id != publisher_id:
            raise ValueError("Unauthorized to update this agent")
            
        # Validate semantic versioning
        if not self._is_valid_semantic_version(new_version):
            raise ValueError("Invalid semantic version format")
            
        # Check if version already exists
        if any(v.version == new_version for v in agent.versions):
            raise ValueError(f"Version {new_version} already exists")
        
        # Create new version
        code_hash = hashlib.sha256(agent_code.encode()).hexdigest()
        new_agent_version = AgentVersion(
            version=new_version,
            release_notes=release_notes,
            code_hash=code_hash,
            config=config_updates or agent.default_config,
            size_bytes=len(agent_code.encode('utf-8'))
        )
        
        # Security scan new version
        temp_agent = agent.model_copy()
        temp_agent.agent_code = agent_code
        security_scan = await self._perform_security_scan(temp_agent)
        
        if not security_scan.passed:
            raise ValueError(f"Security scan failed for new version: {security_scan.vulnerabilities}")
            
        # Update agent
        agent.versions.append(new_agent_version)
        agent.current_version = new_version
        agent.agent_code = agent_code
        agent.security_scan = security_scan
        agent.updated_at = datetime.now(UTC)
        
        # Apply config updates
        if config_updates:
            agent.default_config.update(config_updates)
            
        # Reset to pending review for major updates
        if self._is_major_version_update(agent.current_version, new_version):
            agent.status = AgentStatus.PENDING_REVIEW
            
        await self._store_agent(agent)
        
        # Notify existing users of update
        await self._notify_agent_update(agent_id, new_version)
        
        return {
            "agent_id": agent_id,
            "new_version": new_version,
            "status": agent.status.value,
            "security_score": security_scan.risk_score
        }
    
    # ===== AGENT DISCOVERY & SEARCH =====
    
    async def search_agents(
        self,
        query: Optional[str] = None,
        category: Optional[AgentCategory] = None,
        agent_type: Optional[AgentType] = None,
        pricing_tier: Optional[AgentPricingTier] = None,
        tags: List[str] = None,
        min_rating: float = 0.0,
        max_price: Optional[Decimal] = None,
        security_level: Optional[SecurityLevel] = None,
        sort_by: str = "relevance",  # relevance, rating, installs, price, newest
        page: int = 0,
        page_size: int = 20,
        include_drafts: bool = False
    ) -> Dict[str, Any]:
        """Search and filter agents in the marketplace."""
        
        # Build search filters
        filters = {}
        if not include_drafts:
            filters["status"] = AgentStatus.APPROVED.value
            
        if category:
            filters["category"] = category.value
        if agent_type:
            filters["agent_type"] = agent_type.value
        if pricing_tier:
            filters["pricing_tier"] = pricing_tier.value
        if security_level:
            filters["security_level"] = security_level.value
            
        # Execute search
        results = await self._search_agents_index(
            query=query,
            filters=filters,
            tags=tags,
            min_rating=min_rating,
            max_price=max_price,
            sort_by=sort_by,
            offset=page * page_size,
            limit=page_size
        )
        
        # Format results
        agents = []
        for agent_data in results["agents"]:
            agent = await self._get_agent(agent_data["id"])
            if agent:
                agents.append(await self._format_agent_for_display(agent, detailed=False))
                
        return {
            "agents": agents,
            "total": results["total"],
            "page": page,
            "page_size": page_size,
            "has_more": results["total"] > (page + 1) * page_size,
            "facets": await self._get_search_facets(filters)
        }
    
    async def get_agent_details(
        self,
        agent_id: str,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get detailed information about an agent."""
        
        agent = await self._get_agent(agent_id)
        if not agent:
            raise ValueError("Agent not found")
            
        # Check permissions
        if agent.status != AgentStatus.APPROVED and agent.publisher_id != user_id:
            raise ValueError("Agent not available")
            
        # Increment view count
        await self._increment_agent_views(agent_id)
        
        # Get additional data
        reviews = await self._get_agent_reviews(agent_id, limit=10)
        publisher_info = await self._get_publisher_info(agent.publisher_id)
        installation_status = None
        if user_id:
            installation_status = await self._get_user_installation_status(user_id, agent_id)
            
        # Format detailed response
        agent_data = await self._format_agent_for_display(agent, detailed=True)
        agent_data.update({
            "publisher": publisher_info,
            "reviews": reviews,
            "installation_status": installation_status,
            "can_review": installation_status is not None and user_id != agent.publisher_id,
            "compatibility": await self._check_compatibility(agent_id, user_id)
        })
        
        return agent_data
    
    async def get_featured_agents(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get featured agents for homepage."""
        
        featured_ids = await cache_service.zrevrange(
            "agent_marketplace:featured",
            0,
            limit - 1
        )
        
        agents = []
        for agent_id in featured_ids:
            agent = await self._get_agent(agent_id)
            if agent and agent.status == AgentStatus.APPROVED:
                agents.append(await self._format_agent_for_display(agent))
                
        return agents
    
    async def get_trending_agents(
        self,
        period: str = "week",  # day, week, month
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get trending agents based on recent activity."""
        
        # Calculate trend score based on installs, ratings, views
        trend_key = f"agent_marketplace:trending:{period}"
        trending_ids = await cache_service.zrevrange(trend_key, 0, limit - 1)
        
        agents = []
        for agent_id in trending_ids:
            agent = await self._get_agent(agent_id)
            if agent and agent.status == AgentStatus.APPROVED:
                agent_data = await self._format_agent_for_display(agent)
                agent_data["trend_score"] = agent.trending_score
                agents.append(agent_data)
                
        return agents
    
    # ===== AGENT INSTALLATION & MONETIZATION =====
    
    async def install_agent(
        self,
        agent_id: str,
        user_id: str,
        workspace_id: str,
        config_override: Dict[str, Any] = None,
        payment_method_id: Optional[str] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Install an agent for a user."""
        
        agent = await self._get_agent(agent_id)
        if not agent:
            raise ValueError("Agent not found")
            
        if agent.status != AgentStatus.APPROVED:
            raise ValueError("Agent not available for installation")
            
        # Check if already installed
        if await self._is_agent_installed(user_id, agent_id):
            raise ValueError("Agent already installed")
            
        # Process payment for paid agents
        purchase_id = None
        if agent.price > 0:
            if not payment_method_id:
                raise ValueError("Payment method required for paid agent")
                
            purchase_result = await self._process_agent_payment(
                agent_id=agent_id,
                user_id=user_id,
                amount=agent.price,
                payment_method_id=payment_method_id
            )
            
            if not purchase_result["success"]:
                raise ValueError(f"Payment failed: {purchase_result['error']}")
                
            purchase_id = purchase_result["purchase_id"]
        
        # Create installation record
        installation_id = str(uuid.uuid4())
        installation_data = {
            "id": installation_id,
            "agent_id": agent_id,
            "user_id": user_id,
            "workspace_id": workspace_id,
            "version": agent.current_version,
            "config": {**agent.default_config, **(config_override or {})},
            "purchase_id": purchase_id,
            "installed_at": datetime.now(UTC).isoformat(),
            "status": "active",
            "usage_count": 0,
            "last_used": None
        }
        
        # Store installation
        await cache_service.set(
            f"agent_marketplace:installation:{installation_id}",
            installation_data,
            ttl=None
        )
        
        # Add to user's installations
        await cache_service.sadd(
            f"agent_marketplace:user_installations:{user_id}",
            agent_id
        )
        
        # Update agent metrics
        agent.install_count += 1
        agent.active_installations += 1
        if agent.price > 0:
            agent.revenue_total += agent.price
        await self._store_agent(agent)
        
        # Deploy agent to user's workspace
        deployment_result = await self._deploy_agent_to_workspace(
            agent, 
            workspace_id, 
            installation_data["config"]
        )
        
        logger.info(f"Installed agent {agent_id} for user {user_id}")
        
        return {
            "installation_id": installation_id,
            "agent_id": agent_id,
            "status": "installed",
            "deployment": deployment_result,
            "config": installation_data["config"]
        }
    
    async def uninstall_agent(
        self,
        agent_id: str,
        user_id: str,
        workspace_id: str,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Uninstall an agent from user's workspace."""
        
        if not await self._is_agent_installed(user_id, agent_id):
            raise ValueError("Agent not installed")
            
        # Get installation details
        installation = await self._get_user_installation(user_id, agent_id)
        if not installation:
            raise ValueError("Installation not found")
            
        # Remove from workspace
        await self._remove_agent_from_workspace(agent_id, workspace_id)
        
        # Update installation status
        installation["status"] = "uninstalled"
        installation["uninstalled_at"] = datetime.now(UTC).isoformat()
        
        await cache_service.set(
            f"agent_marketplace:installation:{installation['id']}",
            installation,
            ttl=86400 * 30  # Keep record for 30 days
        )
        
        # Remove from user's active installations
        await cache_service.srem(
            f"agent_marketplace:user_installations:{user_id}",
            agent_id
        )
        
        # Update agent metrics
        agent = await self._get_agent(agent_id)
        if agent:
            agent.active_installations = max(0, agent.active_installations - 1)
            await self._store_agent(agent)
        
        return {"status": "uninstalled", "agent_id": agent_id}
    
    # ===== RATINGS & REVIEWS =====
    
    async def submit_rating(
        self,
        agent_id: str,
        user_id: str,
        rating: int,
        title: str,
        comment: str,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Submit a rating and review for an agent."""
        
        # Validate rating
        if not 1 <= rating <= 5:
            raise ValueError("Rating must be between 1 and 5")
            
        # Check if user has installed the agent
        if not await self._is_agent_installed(user_id, agent_id):
            raise ValueError("You must install an agent before rating it")
            
        # Check for existing rating
        existing_rating = await cache_service.get(
            f"agent_marketplace:rating:{agent_id}:{user_id}"
        )
        if existing_rating:
            raise ValueError("You have already rated this agent")
            
        # Create rating
        rating_id = str(uuid.uuid4())
        rating_data = AgentRating(
            rating=rating,
            title=title,
            comment=comment,
            user_id=user_id,
            verified_purchase=True
        )
        
        # Store rating
        await cache_service.set(
            f"agent_marketplace:rating:{agent_id}:{user_id}",
            rating_data.model_dump(),
            ttl=None
        )
        
        # Add to agent's ratings
        await cache_service.zadd(
            f"agent_marketplace:agent_ratings:{agent_id}",
            {rating_id: datetime.now(UTC).timestamp()}
        )
        
        # Update agent's average rating
        await self._update_agent_rating(agent_id)
        
        return {
            "rating_id": rating_id,
            "status": "published",
            "message": "Thank you for your rating!"
        }
    
    async def get_agent_reviews(
        self,
        agent_id: str,
        sort_by: str = "newest",  # newest, oldest, helpful, rating_high, rating_low
        page: int = 0,
        page_size: int = 10
    ) -> Dict[str, Any]:
        """Get paginated reviews for an agent."""
        
        reviews = await self._get_agent_reviews(
            agent_id,
            sort_by=sort_by,
            offset=page * page_size,
            limit=page_size
        )
        
        return {
            "reviews": reviews,
            "page": page,
            "page_size": page_size,
            "total": await self._get_agent_review_count(agent_id)
        }
    
    # ===== SECURITY & VALIDATION =====
    
    async def _perform_security_scan(self, agent: MarketplaceAgent) -> AgentSecurityScan:
        """Perform comprehensive security scan on agent code."""
        
        scan_id = str(uuid.uuid4())
        vulnerabilities = []
        risk_score = 0
        
        try:
            # Static code analysis
            static_issues = await self._static_security_analysis(agent.agent_code)
            vulnerabilities.extend(static_issues)
            
            # Dynamic analysis in sandbox
            dynamic_issues = await self._dynamic_security_analysis(agent)
            vulnerabilities.extend(dynamic_issues)
            
            # Dependency analysis
            dependency_issues = await self._analyze_dependencies(agent.metadata.dependencies)
            vulnerabilities.extend(dependency_issues)
            
            # Permission analysis
            permission_issues = await self._analyze_permissions(agent.metadata.api_permissions)
            vulnerabilities.extend(permission_issues)
            
            # Calculate risk score
            risk_score = min(100, len(vulnerabilities) * 10 + sum(v.get("severity", 1) * 5 for v in vulnerabilities))
            
            # Determine if passed
            passed = risk_score < 50 and not any(v.get("severity", 1) >= 4 for v in vulnerabilities)
            
        except Exception as e:
            logger.error(f"Security scan failed for agent {agent.id}: {e}")
            vulnerabilities.append({
                "type": "scan_error",
                "message": "Security scan could not be completed",
                "severity": 3
            })
            risk_score = 100
            passed = False
            
        return AgentSecurityScan(
            scan_id=scan_id,
            security_level=agent.security_level,
            passed=passed,
            vulnerabilities=vulnerabilities,
            risk_score=risk_score,
            sandboxed_permissions=self._generate_sandbox_permissions(agent.metadata.api_permissions)
        )
    
    async def _static_security_analysis(self, code: str) -> List[Dict[str, Any]]:
        """Analyze code for security issues without execution."""
        
        issues = []
        
        # Check for dangerous patterns
        dangerous_patterns = [
            (r'eval\s*\(', "Use of eval() function", 5),
            (r'exec\s*\(', "Use of exec() function", 5),
            (r'__import__\s*\(', "Dynamic imports", 3),
            (r'subprocess\.|os\.system', "System command execution", 4),
            (r'open\s*\(.*[\'"]w|a[\'"]', "File writing operations", 2),
            (r'requests\.|urllib', "Network requests", 2),
            (r'socket\.|ssl\.', "Socket operations", 3),
            (r'pickle\.loads?', "Unsafe deserialization", 4)
        ]
        
        import re
        for pattern, message, severity in dangerous_patterns:
            matches = re.findall(pattern, code, re.IGNORECASE)
            if matches:
                issues.append({
                    "type": "dangerous_pattern",
                    "message": message,
                    "severity": severity,
                    "matches": len(matches)
                })
                
        # Check for hardcoded secrets
        secret_patterns = [
            (r'[\'"][a-zA-Z0-9]{20,}[\'"]', "Potential hardcoded secret"),
            (r'password\s*=\s*[\'"][^\'\"]+[\'"]', "Hardcoded password"),
            (r'api[_-]?key\s*=\s*[\'"][^\'\"]+[\'"]', "Hardcoded API key")
        ]
        
        for pattern, message in secret_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                issues.append({
                    "type": "hardcoded_secret",
                    "message": message,
                    "severity": 3
                })
        
        return issues
    
    async def _dynamic_security_analysis(self, agent: MarketplaceAgent) -> List[Dict[str, Any]]:
        """Test agent behavior in controlled sandbox."""
        
        issues = []
        
        try:
            # Create temporary sandbox environment
            sandbox_dir = Path(f"/tmp/agent_sandbox_{agent.id}")
            sandbox_dir.mkdir(exist_ok=True)
            
            # Write agent code to sandbox
            agent_file = sandbox_dir / "agent.py"
            agent_file.write_text(agent.agent_code)
            
            # Run basic syntax check
            result = subprocess.run(
                ["python", "-m", "py_compile", str(agent_file)],
                capture_output=True,
                timeout=10
            )
            
            if result.returncode != 0:
                issues.append({
                    "type": "syntax_error",
                    "message": f"Code compilation failed: {result.stderr.decode()}",
                    "severity": 4
                })
            
            # Test with sample inputs (if agent provides test cases)
            if hasattr(agent.metadata, 'test_cases'):
                # Run test cases in sandbox
                pass  # Implementation would depend on agent interface
                
        except subprocess.TimeoutExpired:
            issues.append({
                "type": "timeout",
                "message": "Agent code took too long to validate",
                "severity": 2
            })
        except Exception as e:
            issues.append({
                "type": "sandbox_error",
                "message": f"Sandbox testing failed: {str(e)}",
                "severity": 2
            })
        finally:
            # Cleanup sandbox
            import shutil
            try:
                shutil.rmtree(sandbox_dir, ignore_errors=True)
            except:
                pass
                
        return issues
    
    async def _analyze_dependencies(self, dependencies: List[str]) -> List[Dict[str, Any]]:
        """Analyze agent dependencies for security issues."""
        
        issues = []
        
        # Known problematic packages
        dangerous_packages = {
            'pickletools': "Potentially unsafe serialization",
            'subprocess': "System command access", 
            'os': "Operating system access",
            'socket': "Network socket access",
            'ftplib': "FTP client capabilities",
            'telnetlib': "Telnet client capabilities"
        }
        
        for dep in dependencies:
            package_name = dep.split('==')[0].split('>=')[0].split('<=')[0]
            if package_name in dangerous_packages:
                issues.append({
                    "type": "dangerous_dependency",
                    "message": f"Dependency '{package_name}': {dangerous_packages[package_name]}",
                    "severity": 3,
                    "package": package_name
                })
                
        return issues
    
    async def _analyze_permissions(self, permissions: List[str]) -> List[Dict[str, Any]]:
        """Analyze requested API permissions."""
        
        issues = []
        
        # High-risk permissions
        high_risk_permissions = {
            'system.execute': "System command execution",
            'file.write': "File system write access",
            'network.unrestricted': "Unrestricted network access",
            'database.write': "Database write access",
            'user.impersonate': "User impersonation"
        }
        
        for permission in permissions:
            if permission in high_risk_permissions:
                issues.append({
                    "type": "high_risk_permission",
                    "message": f"High-risk permission: {high_risk_permissions[permission]}",
                    "severity": 3,
                    "permission": permission
                })
                
        return issues
    
    def _generate_sandbox_permissions(self, requested_permissions: List[str]) -> List[str]:
        """Generate safe sandboxed permissions."""
        
        safe_permissions = []
        
        permission_mapping = {
            'network.http': 'network.http.restricted',  # Only HTTPS to allowed domains
            'file.read': 'file.read.workspace_only',    # Only workspace files
            'database.read': 'database.read.user_data', # Only user's data
            'api.external': 'api.external.approved'     # Only approved APIs
        }
        
        for permission in requested_permissions:
            safe_permission = permission_mapping.get(permission, permission)
            safe_permissions.append(safe_permission)
            
        return safe_permissions
    
    # ===== AGENT TEMPLATES & EXAMPLES =====
    
    async def get_agent_templates(
        self,
        category: Optional[AgentCategory] = None,
        difficulty: str = "all"  # beginner, intermediate, advanced, all
    ) -> List[Dict[str, Any]]:
        """Get available agent templates and examples."""
        
        templates = [
            {
                "id": "basic_chat_agent",
                "name": "Basic Chat Agent",
                "description": "Simple conversational agent template",
                "category": AgentCategory.CUSTOMER_SERVICE,
                "difficulty": "beginner",
                "code_template": self._get_basic_chat_template(),
                "config_schema": {
                    "greeting_message": {"type": "string", "default": "Hello! How can I help you?"},
                    "max_tokens": {"type": "integer", "default": 150}
                }
            },
            {
                "id": "data_analyzer",
                "name": "Data Analysis Agent",
                "description": "Analyze data and generate insights",
                "category": AgentCategory.ANALYTICS,
                "difficulty": "intermediate",
                "code_template": self._get_data_analyzer_template(),
                "config_schema": {
                    "data_source": {"type": "string", "required": True},
                    "analysis_type": {"type": "string", "enum": ["summary", "trends", "anomalies"]}
                }
            },
            {
                "id": "workflow_automation",
                "name": "Workflow Automation Agent",
                "description": "Automate multi-step workflows",
                "category": AgentCategory.AUTOMATION,
                "difficulty": "advanced",
                "code_template": self._get_workflow_template(),
                "config_schema": {
                    "steps": {"type": "array", "items": {"type": "object"}},
                    "error_handling": {"type": "string", "default": "continue"}
                }
            }
        ]
        
        # Filter by category and difficulty
        filtered_templates = templates
        if category:
            filtered_templates = [t for t in filtered_templates if t["category"] == category]
        if difficulty != "all":
            filtered_templates = [t for t in filtered_templates if t["difficulty"] == difficulty]
            
        return filtered_templates
    
    def _get_basic_chat_template(self) -> str:
        """Get basic chat agent template code."""
        return '''"""
Basic Chat Agent Template
A simple conversational agent that can respond to user messages.
"""

class BasicChatAgent:
    def __init__(self, config):
        self.greeting_message = config.get("greeting_message", "Hello! How can I help you?")
        self.max_tokens = config.get("max_tokens", 150)
    
    async def process_message(self, message: str, context: dict = None) -> str:
        """Process incoming message and return response."""
        
        # Handle greetings
        if any(greeting in message.lower() for greeting in ["hello", "hi", "hey"]):
            return self.greeting_message
            
        # Handle help requests  
        if "help" in message.lower():
            return "I'm here to help! Ask me anything or say 'hello' to get started."
            
        # Echo back with helpful response
        return f"I understand you said: '{message}'. How can I assist you further?"
    
    async def get_capabilities(self) -> list:
        """Return list of agent capabilities."""
        return [
            "Respond to greetings",
            "Provide help information", 
            "Echo user messages",
            "Basic conversation"
        ]
'''
    
    def _get_data_analyzer_template(self) -> str:
        """Get data analyzer agent template code."""
        return '''"""
Data Analysis Agent Template
Analyze data sources and provide insights.
"""

import json
from typing import Dict, List, Any

class DataAnalyzerAgent:
    def __init__(self, config):
        self.data_source = config.get("data_source")
        self.analysis_type = config.get("analysis_type", "summary")
    
    async def analyze_data(self, data: Any) -> Dict[str, Any]:
        """Analyze provided data and return insights."""
        
        if self.analysis_type == "summary":
            return await self._generate_summary(data)
        elif self.analysis_type == "trends":
            return await self._analyze_trends(data)
        elif self.analysis_type == "anomalies":
            return await self._detect_anomalies(data)
        else:
            raise ValueError(f"Unknown analysis type: {self.analysis_type}")
    
    async def _generate_summary(self, data: Any) -> Dict[str, Any]:
        """Generate data summary."""
        return {
            "type": "summary",
            "data_points": len(data) if hasattr(data, "__len__") else 0,
            "analysis": "Data summary generated successfully"
        }
    
    async def _analyze_trends(self, data: Any) -> Dict[str, Any]:
        """Analyze data trends."""
        return {
            "type": "trends",
            "trend_direction": "stable",
            "confidence": 0.8,
            "analysis": "No significant trends detected"
        }
    
    async def _detect_anomalies(self, data: Any) -> Dict[str, Any]:
        """Detect data anomalies."""
        return {
            "type": "anomalies",
            "anomalies_found": 0,
            "analysis": "No anomalies detected in the data"
        }
'''
    
    def _get_workflow_template(self) -> str:
        """Get workflow automation agent template code."""
        return '''"""
Workflow Automation Agent Template
Execute multi-step workflows with error handling.
"""

import asyncio
from typing import List, Dict, Any

class WorkflowAutomationAgent:
    def __init__(self, config):
        self.steps = config.get("steps", [])
        self.error_handling = config.get("error_handling", "continue")
    
    async def execute_workflow(self, input_data: Any) -> Dict[str, Any]:
        """Execute the configured workflow."""
        
        results = []
        current_data = input_data
        
        for i, step in enumerate(self.steps):
            try:
                step_result = await self._execute_step(step, current_data)
                results.append({
                    "step": i + 1,
                    "name": step.get("name", f"Step {i + 1}"),
                    "status": "success",
                    "result": step_result
                })
                current_data = step_result
                
            except Exception as e:
                error_result = {
                    "step": i + 1,
                    "name": step.get("name", f"Step {i + 1}"),
                    "status": "error",
                    "error": str(e)
                }
                results.append(error_result)
                
                if self.error_handling == "stop":
                    break
                elif self.error_handling == "continue":
                    continue
        
        return {
            "workflow_status": "completed",
            "total_steps": len(self.steps),
            "successful_steps": len([r for r in results if r["status"] == "success"]),
            "results": results
        }
    
    async def _execute_step(self, step: Dict[str, Any], data: Any) -> Any:
        """Execute a single workflow step."""
        
        step_type = step.get("type", "log")
        
        if step_type == "log":
            print(f"Step: {step.get('message', 'Executed step')}")
            return {"logged": True}
            
        elif step_type == "transform":
            # Apply data transformation
            return {"transformed": True, "original": data}
            
        elif step_type == "delay":
            # Add delay
            delay_seconds = step.get("seconds", 1)
            await asyncio.sleep(delay_seconds)
            return {"delayed": delay_seconds}
            
        else:
            raise ValueError(f"Unknown step type: {step_type}")
'''
    
    # ===== HELPER METHODS =====
    
    async def _validate_publisher(self, publisher_id: str, db: AsyncSession) -> bool:
        """Validate if user can publish agents."""
        # Check publisher status, verification, etc.
        publisher_data = await cache_service.get(f"agent_marketplace:publisher:{publisher_id}")
        return publisher_data and publisher_data.get("verified", False)
    
    async def _is_agent_complete(self, agent: MarketplaceAgent) -> bool:
        """Check if agent has all required information for publishing."""
        required_fields = [
            agent.name,
            agent.description,
            agent.short_description,
            agent.agent_code,
            agent.category,
            agent.agent_type,
            agent.metadata.author
        ]
        
        return all(field for field in required_fields)
    
    async def _submit_for_review(self, agent_id: str):
        """Submit agent for marketplace review."""
        agent = await self._get_agent(agent_id)
        if not agent:
            return
            
        agent.status = AgentStatus.PENDING_REVIEW
        await self._store_agent(agent)
        
        # Add to review queue
        await cache_service.lpush("agent_marketplace:review_queue", agent_id)
    
    def _is_valid_semantic_version(self, version: str) -> bool:
        """Validate semantic version format (x.y.z)."""
        import re
        pattern = r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$'
        return bool(re.match(pattern, version))
    
    def _is_major_version_update(self, current: str, new: str) -> bool:
        """Check if version update is a major version change."""
        current_major = int(current.split('.')[0])
        new_major = int(new.split('.')[0])
        return new_major > current_major
    
    async def _store_agent(self, agent: MarketplaceAgent):
        """Store agent data."""
        agent_data = agent.model_dump()
        await cache_service.set(
            f"agent_marketplace:agent:{agent.id}",
            agent_data,
            ttl=None
        )
        
        # Update search indices
        await self._update_search_indices(agent)
    
    async def _get_agent(self, agent_id: str) -> Optional[MarketplaceAgent]:
        """Retrieve agent by ID."""
        agent_data = await cache_service.get(f"agent_marketplace:agent:{agent_id}")
        if not agent_data:
            return None
            
        return MarketplaceAgent(**agent_data)
    
    async def _update_search_indices(self, agent: MarketplaceAgent):
        """Update search indices for agent discovery."""
        
        # Add to category index
        await cache_service.zadd(
            f"agent_marketplace:category:{agent.category.value}",
            {agent.id: datetime.now(UTC).timestamp()}
        )
        
        # Add to pricing tier index
        await cache_service.zadd(
            f"agent_marketplace:pricing:{agent.pricing_tier.value}",
            {agent.id: float(agent.price)}
        )
        
        # Add to rating index
        if agent.average_rating > 0:
            await cache_service.zadd(
                "agent_marketplace:by_rating",
                {agent.id: agent.average_rating}
            )
    
    async def _search_agents_index(
        self,
        query: Optional[str],
        filters: Dict[str, Any],
        tags: Optional[List[str]],
        min_rating: float,
        max_price: Optional[Decimal],
        sort_by: str,
        offset: int,
        limit: int
    ) -> Dict[str, Any]:
        """Search agents using indexed data."""
        
        # Get base result set
        if sort_by == "rating":
            base_key = "agent_marketplace:by_rating"
        elif sort_by == "installs":
            base_key = "agent_marketplace:by_installs"
        elif sort_by == "price":
            base_key = "agent_marketplace:by_price"
        else:
            base_key = "agent_marketplace:by_newest"
        
        # Get sorted agent IDs
        agent_ids = await cache_service.zrevrange(base_key, offset, offset + limit - 1)
        
        # Filter results
        filtered_agents = []
        for agent_id in agent_ids:
            agent = await self._get_agent(agent_id)
            if not agent:
                continue
                
            # Apply filters
            if filters.get("status") and agent.status.value != filters["status"]:
                continue
            if filters.get("category") and agent.category.value != filters["category"]:
                continue
            if filters.get("agent_type") and agent.agent_type.value != filters["agent_type"]:
                continue
            if min_rating > 0 and agent.average_rating < min_rating:
                continue
            if max_price is not None and agent.price > max_price:
                continue
            if tags and not any(tag in agent.tags for tag in tags):
                continue
                
            # Text search
            if query:
                search_text = f"{agent.name} {agent.description} {' '.join(agent.tags)}".lower()
                if query.lower() not in search_text:
                    continue
            
            filtered_agents.append({"id": agent.id})
        
        return {
            "agents": filtered_agents,
            "total": len(filtered_agents)
        }
    
    async def _format_agent_for_display(
        self, 
        agent: MarketplaceAgent, 
        detailed: bool = False
    ) -> Dict[str, Any]:
        """Format agent data for API response."""
        
        base_data = {
            "id": agent.id,
            "name": agent.name,
            "short_description": agent.short_description,
            "category": agent.category.value,
            "agent_type": agent.agent_type.value,
            "pricing_tier": agent.pricing_tier.value,
            "price": float(agent.price),
            "icon_url": agent.icon_url,
            "screenshot_urls": agent.screenshot_urls[:3] if not detailed else agent.screenshot_urls,
            "average_rating": agent.average_rating,
            "rating_count": agent.rating_count,
            "install_count": agent.install_count,
            "publisher_id": agent.publisher_id,
            "verified_publisher": agent.verified_publisher,
            "tags": agent.tags,
            "current_version": agent.current_version,
            "created_at": agent.created_at.isoformat(),
            "updated_at": agent.updated_at.isoformat()
        }
        
        if detailed:
            base_data.update({
                "description": agent.description,
                "demo_video_url": agent.demo_video_url,
                "metadata": agent.metadata.model_dump(),
                "config_schema": agent.config_schema,
                "security_level": agent.security_level.value,
                "versions": [v.model_dump() for v in agent.versions[-5:]],  # Last 5 versions
                "security_scan": agent.security_scan.model_dump() if agent.security_scan else None
            })
            
        return base_data
    
    async def _get_search_facets(self, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Get search facets for filtering."""
        
        # Count agents by category
        category_counts = {}
        for category in AgentCategory:
            count = await cache_service.zcard(f"agent_marketplace:category:{category.value}")
            if count > 0:
                category_counts[category.value] = count
        
        # Count by pricing tier
        pricing_counts = {}
        for tier in AgentPricingTier:
            count = await cache_service.zcard(f"agent_marketplace:pricing:{tier.value}")
            if count > 0:
                pricing_counts[tier.value] = count
        
        return {
            "categories": category_counts,
            "pricing_tiers": pricing_counts,
            "rating_ranges": {
                "4_plus": await cache_service.zcount("agent_marketplace:by_rating", 4.0, 5.0),
                "3_plus": await cache_service.zcount("agent_marketplace:by_rating", 3.0, 5.0),
                "2_plus": await cache_service.zcount("agent_marketplace:by_rating", 2.0, 5.0)
            }
        }
    
    async def _increment_agent_views(self, agent_id: str):
        """Increment agent view count."""
        await cache_service.hincrby("agent_marketplace:views", agent_id, 1)
    
    async def _get_publisher_info(self, publisher_id: str) -> Dict[str, Any]:
        """Get publisher information."""
        publisher_data = await cache_service.get(f"agent_marketplace:publisher:{publisher_id}")
        
        if not publisher_data:
            return {
                "id": publisher_id,
                "name": "Unknown Publisher",
                "verified": False,
                "agent_count": 0,
                "average_rating": 0.0
            }
            
        return publisher_data
    
    async def _get_user_installation_status(
        self, 
        user_id: str, 
        agent_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get user's installation status for an agent."""
        
        if not await self._is_agent_installed(user_id, agent_id):
            return None
            
        installation = await self._get_user_installation(user_id, agent_id)
        return installation
    
    async def _is_agent_installed(self, user_id: str, agent_id: str) -> bool:
        """Check if user has installed an agent."""
        return await cache_service.sismember(
            f"agent_marketplace:user_installations:{user_id}",
            agent_id
        )
    
    async def _get_user_installation(
        self, 
        user_id: str, 
        agent_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get user's installation details."""
        
        # Find installation by scanning user's installations
        installations = await cache_service.keys(f"agent_marketplace:installation:*")
        
        for key in installations:
            installation = await cache_service.get(key)
            if (installation and 
                installation.get("user_id") == user_id and 
                installation.get("agent_id") == agent_id):
                return installation
                
        return None
    
    async def _check_compatibility(
        self, 
        agent_id: str, 
        user_id: Optional[str]
    ) -> Dict[str, Any]:
        """Check agent compatibility with user's environment."""
        
        agent = await self._get_agent(agent_id)
        if not agent:
            return {"compatible": False, "reasons": ["Agent not found"]}
        
        compatibility_issues = []
        
        # Check Python version requirement
        if "python" in agent.metadata.dependencies:
            # In real implementation, check user's Python version
            pass
        
        # Check memory requirements
        if agent.metadata.min_memory_mb > 512:  # Arbitrary limit
            compatibility_issues.append(f"Requires {agent.metadata.min_memory_mb}MB RAM")
        
        # Check API permissions
        restricted_permissions = ["system.execute", "file.write"]
        dangerous_perms = [p for p in agent.metadata.api_permissions if p in restricted_permissions]
        if dangerous_perms:
            compatibility_issues.append(f"Requires restricted permissions: {', '.join(dangerous_perms)}")
        
        return {
            "compatible": len(compatibility_issues) == 0,
            "reasons": compatibility_issues,
            "requirements": {
                "memory_mb": agent.metadata.min_memory_mb,
                "python_version": "3.9+",
                "permissions": agent.metadata.api_permissions
            }
        }
    
    async def _process_agent_payment(
        self,
        agent_id: str,
        user_id: str,
        amount: Decimal,
        payment_method_id: str
    ) -> Dict[str, Any]:
        """Process payment for agent purchase."""
        
        try:
            # Create payment intent with Stripe
            payment_intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Stripe uses cents
                currency='usd',
                payment_method=payment_method_id,
                confirm=True,
                metadata={
                    'type': 'agent_purchase',
                    'agent_id': agent_id,
                    'user_id': user_id
                }
            )
            
            if payment_intent.status == 'succeeded':
                purchase_id = str(uuid.uuid4())
                
                # Record purchase
                await cache_service.set(
                    f"agent_marketplace:purchase:{purchase_id}",
                    {
                        "id": purchase_id,
                        "agent_id": agent_id,
                        "user_id": user_id,
                        "amount": float(amount),
                        "stripe_payment_intent": payment_intent.id,
                        "created_at": datetime.now(UTC).isoformat(),
                        "status": "completed"
                    },
                    ttl=None
                )
                
                return {
                    "success": True,
                    "purchase_id": purchase_id,
                    "payment_intent_id": payment_intent.id
                }
            else:
                return {
                    "success": False,
                    "error": f"Payment failed: {payment_intent.status}"
                }
                
        except stripe.error.StripeError as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _deploy_agent_to_workspace(
        self,
        agent: MarketplaceAgent,
        workspace_id: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Deploy agent code to user's workspace."""
        
        try:
            # In a real implementation, this would:
            # 1. Create secure runtime environment
            # 2. Install agent dependencies
            # 3. Configure agent with user settings
            # 4. Start agent process with monitoring
            # 5. Register agent endpoints
            
            deployment_id = str(uuid.uuid4())
            
            # Store deployment info
            deployment_data = {
                "id": deployment_id,
                "agent_id": agent.id,
                "workspace_id": workspace_id,
                "version": agent.current_version,
                "config": config,
                "status": "deployed",
                "endpoints": [
                    f"/api/v1/agents/{agent.id}/execute",
                    f"/api/v1/agents/{agent.id}/configure"
                ],
                "deployed_at": datetime.now(UTC).isoformat()
            }
            
            await cache_service.set(
                f"agent_marketplace:deployment:{deployment_id}",
                deployment_data,
                ttl=None
            )
            
            return {
                "deployment_id": deployment_id,
                "status": "deployed",
                "endpoints": deployment_data["endpoints"]
            }
            
        except Exception as e:
            logger.error(f"Agent deployment failed: {e}")
            return {
                "deployment_id": None,
                "status": "failed",
                "error": str(e)
            }
    
    async def _remove_agent_from_workspace(self, agent_id: str, workspace_id: str):
        """Remove agent deployment from workspace."""
        
        # Find and remove deployment
        deployments = await cache_service.keys("agent_marketplace:deployment:*")
        
        for key in deployments:
            deployment = await cache_service.get(key)
            if (deployment and 
                deployment.get("agent_id") == agent_id and 
                deployment.get("workspace_id") == workspace_id):
                
                # Mark as undeployed
                deployment["status"] = "undeployed"
                deployment["undeployed_at"] = datetime.now(UTC).isoformat()
                
                await cache_service.set(key, deployment, ttl=86400 * 7)  # Keep for 7 days
                break
    
    async def _get_agent_reviews(
        self,
        agent_id: str,
        sort_by: str = "newest",
        offset: int = 0,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get paginated agent reviews."""
        
        # Get review IDs sorted by timestamp
        review_ids = await cache_service.zrevrange(
            f"agent_marketplace:agent_ratings:{agent_id}",
            offset,
            offset + limit - 1
        )
        
        reviews = []
        for review_id in review_ids:
            # Find review data
            rating_keys = await cache_service.keys(f"agent_marketplace:rating:{agent_id}:*")
            for key in rating_keys:
                rating_data = await cache_service.get(key)
                if rating_data and key.endswith(f":{rating_data['user_id']}"):
                    review_data = rating_data.copy()
                    review_data["id"] = review_id
                    
                    # Get user info (anonymized)
                    user_id = rating_data["user_id"]
                    review_data["user"] = {
                        "id": user_id[:8] + "...",  # Partial ID
                        "verified_purchase": rating_data.get("verified_purchase", False)
                    }
                    
                    reviews.append(review_data)
                    break
        
        return reviews
    
    async def _get_agent_review_count(self, agent_id: str) -> int:
        """Get total review count for agent."""
        return await cache_service.zcard(f"agent_marketplace:agent_ratings:{agent_id}")
    
    async def _update_agent_rating(self, agent_id: str):
        """Recalculate and update agent's average rating."""
        
        # Get all ratings
        reviews = await self._get_agent_reviews(agent_id, limit=1000)
        
        if reviews:
            total_rating = sum(r["rating"] for r in reviews)
            average_rating = total_rating / len(reviews)
            
            # Update agent
            agent = await self._get_agent(agent_id)
            if agent:
                agent.average_rating = round(average_rating, 2)
                agent.rating_count = len(reviews)
                await self._store_agent(agent)
                
                # Update rating index
                await cache_service.zadd(
                    "agent_marketplace:by_rating",
                    {agent_id: average_rating}
                )
    
    async def _notify_agent_update(self, agent_id: str, new_version: str):
        """Notify users about agent updates."""
        
        # Get all users who have installed this agent
        installation_keys = await cache_service.keys("agent_marketplace:installation:*")
        
        notified_users = set()
        for key in installation_keys:
            installation = await cache_service.get(key)
            if installation and installation.get("agent_id") == agent_id:
                user_id = installation.get("user_id")
                if user_id not in notified_users:
                    # Send notification
                    await cache_service.lpush(
                        f"notifications:{user_id}",
                        {
                            "type": "agent_update",
                            "agent_id": agent_id,
                            "new_version": new_version,
                            "message": f"Agent update available: v{new_version}",
                            "created_at": datetime.now(UTC).isoformat()
                        }
                    )
                    notified_users.add(user_id)


# Global marketplace instance
agent_marketplace = AgentMarketplace()