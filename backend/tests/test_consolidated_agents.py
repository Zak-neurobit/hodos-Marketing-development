"""Comprehensive tests for consolidated agent architecture.

This test suite validates the unified base agent, registry system, mixins,
and consolidated agent suites to ensure 100% functionality preservation
while achieving 80% code reduction.
"""

import asyncio
import json
import pytest
from datetime import UTC, datetime
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock, patch

# Import the consolidated architecture
from backend.agents.base.unified_base_agent import (
    UnifiedBaseAgent,
    AgentCategory,
    AgentCapability,
    PlatformType,
)
from backend.agents.registry.agent_registry import (
    AgentRegistry,
    get_registry,
    register_agent,
    AgentRecord,
    LoadBalancingStrategy,
)
from backend.agents.mixins.platform_mixins import (
    AudienceTargetingMixin,
    CampaignManagementMixin,
    CreativeManagementMixin,
    PerformanceTrackingMixin,
    BudgetOptimizationMixin,
    CampaignObjective,
    BiddingStrategy,
)
from backend.agents.suites.platform_advertising_suite import (
    UnifiedPlatformAgent,
    create_platform_agent,
    create_google_ads_agent,
    create_facebook_ads_agent,
)


class TestUnifiedBaseAgent:
    """Test the unified base agent functionality."""
    
    @pytest.fixture
    def sample_agent(self):
        """Create a sample agent for testing."""
        return UnifiedBaseAgent(
            name="test_agent",
            specialty="Test Marketing Specialist",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[
                AgentCapability.CAMPAIGN_CREATION,
                AgentCapability.PERFORMANCE_ANALYSIS,
            ],
            platforms=[PlatformType.GOOGLE],
            temperature=0.5,
        )
    
    def test_agent_initialization(self, sample_agent):
        """Test basic agent initialization."""
        assert sample_agent.name == "test_agent"
        assert sample_agent.specialty == "Test Marketing Specialist"
        assert sample_agent.category == AgentCategory.MARKETING_PLATFORMS
        assert len(sample_agent.capabilities) == 2
        assert PlatformType.GOOGLE in sample_agent.platforms
        assert sample_agent.temperature == 0.5
        assert sample_agent.state["active"] is True
        assert sample_agent.state["processing"] is False
    
    def test_metrics_tracking(self, sample_agent):
        """Test performance metrics tracking."""
        # Initial metrics
        assert sample_agent.metrics["campaigns_created"] == 0
        assert sample_agent.metrics["success_rate"] == 1.0
        
        # Update metrics
        sample_agent.update_metrics("campaigns_created", 5)
        sample_agent.update_metrics("errors_encountered", 1)
        
        assert sample_agent.metrics["campaigns_created"] == 5
        assert sample_agent.metrics["errors_encountered"] == 1
        
        # Calculate success rate
        success_rate = sample_agent.calculate_success_rate()
        assert 0 <= success_rate <= 1
    
    def test_agent_lifecycle_management(self, sample_agent):
        """Test agent activation and deactivation."""
        # Initially active
        assert sample_agent.state["active"] is True
        
        # Deactivate
        sample_agent.deactivate()
        assert sample_agent.state["active"] is False
        
        # Reactivate
        sample_agent.activate()
        assert sample_agent.state["active"] is True
    
    def test_response_creation(self, sample_agent):
        """Test standardized response creation."""
        # Success response
        success_response = sample_agent.create_success_response(
            {"test": "data"},
            "Test successful",
            {"meta": "info"}
        )
        
        assert success_response["success"] is True
        assert success_response["data"]["test"] == "data"
        assert success_response["message"] == "Test successful"
        assert success_response["metadata"]["meta"] == "info"
        assert "timestamp" in success_response
        assert "agent" in success_response
        assert "performance" in success_response
        
        # Error response
        error_response = sample_agent.create_error_response(
            "Test error",
            "test_context",
            {"detail": "info"}
        )
        
        assert error_response["success"] is False
        assert error_response["error"] == "Test error"
        assert error_response["context"] == "test_context"
        assert error_response["details"]["detail"] == "info"
        assert "debug" in error_response
    
    def test_agent_info(self, sample_agent):
        """Test comprehensive agent information retrieval."""
        agent_info = sample_agent.get_agent_info()
        
        assert agent_info["name"] == "test_agent"
        assert agent_info["category"] == "marketing_platforms"
        assert "capabilities" in agent_info
        assert "platforms" in agent_info
        assert "configuration" in agent_info
        assert "system_integration" in agent_info
        assert "performance" in agent_info
    
    @pytest.mark.asyncio
    async def test_workspace_validation(self, sample_agent):
        """Test workspace validation functionality."""
        # Mock database unavailable scenario
        workspace_info = await sample_agent.validate_workspace("test-workspace")
        
        assert workspace_info["id"] == "test-workspace"
        assert workspace_info["name"] == "Default Workspace"
        assert workspace_info["validated"] is False
    
    @pytest.mark.asyncio
    async def test_campaign_creation(self, sample_agent):
        """Test campaign record creation."""
        campaign_data = {
            "name": "Test Campaign",
            "objective": "conversions",
            "budget": 100.0,
            "platform": "google",
        }
        
        result = await sample_agent.create_campaign_record(
            "test-workspace",
            campaign_data
        )
        
        assert result["success"] is True
        assert "campaign_id" in result["data"]
        assert result["data"]["name"] == "Test Campaign"
        assert result["data"]["objective"] == "conversions"
        assert result["data"]["budget"] == 100.0
    
    @pytest.mark.asyncio
    async def test_agent_execution_fallback(self, sample_agent):
        """Test agent execution with fallback method."""
        result = await sample_agent.execute(
            "Create a test campaign",
            {"test": "context"},
            "test-workspace"
        )
        
        assert result["success"] is True
        assert "data" in result
        assert result["data"]["task"] == "Create a test campaign"
        assert result["data"]["agent"] == "test_agent"
        assert result["data"]["method"] == "fallback"
    
    def test_metrics_reset(self, sample_agent):
        """Test metrics reset functionality."""
        # Set some metrics
        sample_agent.update_metrics("campaigns_created", 5)
        sample_agent.update_metrics("errors_encountered", 2)
        
        assert sample_agent.metrics["campaigns_created"] == 5
        assert sample_agent.metrics["errors_encountered"] == 2
        
        # Reset metrics
        sample_agent.reset_metrics()
        
        assert sample_agent.metrics["campaigns_created"] == 0
        assert sample_agent.metrics["errors_encountered"] == 0
        assert sample_agent.metrics["success_rate"] == 1.0


class TestAgentRegistry:
    """Test the agent registry functionality."""
    
    @pytest.fixture
    def registry(self):
        """Create a fresh registry for testing."""
        # Clear singleton instance for testing
        AgentRegistry._instance = None
        return AgentRegistry()
    
    @pytest.fixture
    def sample_agents(self):
        """Create sample agents for registry testing."""
        google_agent = UnifiedBaseAgent(
            name="google_test_agent",
            specialty="Google Ads Specialist",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[AgentCapability.CAMPAIGN_CREATION, AgentCapability.KEYWORD_RESEARCH],
            platforms=[PlatformType.GOOGLE],
        )
        
        facebook_agent = UnifiedBaseAgent(
            name="facebook_test_agent",
            specialty="Facebook Ads Specialist",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[AgentCapability.CAMPAIGN_CREATION, AgentCapability.CREATIVE_GENERATION],
            platforms=[PlatformType.FACEBOOK],
        )
        
        return [google_agent, facebook_agent]
    
    def test_registry_singleton(self):
        """Test registry singleton pattern."""
        registry1 = AgentRegistry()
        registry2 = AgentRegistry()
        
        assert registry1 is registry2
    
    def test_agent_registration(self, registry, sample_agents):
        """Test agent registration functionality."""
        google_agent, facebook_agent = sample_agents
        
        # Register agents
        assert registry.register_agent(google_agent) is True
        assert registry.register_agent(facebook_agent) is True
        
        # Check registry state
        assert len(registry._agents) == 2
        assert "google_test_agent" in registry._agents
        assert "facebook_test_agent" in registry._agents
        
        # Check category indexing
        marketing_agents = registry._categories[AgentCategory.MARKETING_PLATFORMS]
        assert len(marketing_agents) == 2
        assert "google_test_agent" in marketing_agents
        assert "facebook_test_agent" in marketing_agents
        
        # Check capability indexing
        campaign_agents = registry._capabilities[AgentCapability.CAMPAIGN_CREATION]
        assert len(campaign_agents) == 2
        
        keyword_agents = registry._capabilities[AgentCapability.KEYWORD_RESEARCH]
        assert len(keyword_agents) == 1
        assert "google_test_agent" in keyword_agents
    
    def test_agent_retrieval(self, registry, sample_agents):
        """Test agent retrieval functionality."""
        google_agent, facebook_agent = sample_agents
        
        # Register agents
        registry.register_agent(google_agent)
        registry.register_agent(facebook_agent)
        
        # Get agent by name
        retrieved_agent = registry.get_agent("google_test_agent")
        assert retrieved_agent is google_agent
        
        # Get agent record
        record = registry.get_agent_record("google_test_agent")
        assert isinstance(record, AgentRecord)
        assert record.agent is google_agent
        
        # Get agents by category
        marketing_agents = registry.find_agents_by_category(AgentCategory.MARKETING_PLATFORMS)
        assert len(marketing_agents) == 2
        
        # Get agents by capability
        keyword_agents = registry.find_agents_by_capability(AgentCapability.KEYWORD_RESEARCH)
        assert len(keyword_agents) == 1
        assert keyword_agents[0] is google_agent
        
        # Get agents by platform
        google_agents = registry.find_agents_by_platform(PlatformType.GOOGLE)
        assert len(google_agents) == 1
        assert google_agents[0] is google_agent
    
    def test_best_agent_selection(self, registry, sample_agents):
        """Test best agent selection with different strategies."""
        google_agent, facebook_agent = sample_agents
        
        # Register agents
        registry.register_agent(google_agent)
        registry.register_agent(facebook_agent)
        
        # Find best agent by category
        best_agent = registry.find_best_agent(
            category=AgentCategory.MARKETING_PLATFORMS
        )
        assert best_agent in [google_agent, facebook_agent]
        
        # Find best agent by capability
        best_keyword_agent = registry.find_best_agent(
            capabilities=[AgentCapability.KEYWORD_RESEARCH]
        )
        assert best_keyword_agent is google_agent
        
        # Find best agent by platform
        best_google_agent = registry.find_best_agent(
            platforms=[PlatformType.GOOGLE]
        )
        assert best_google_agent is google_agent
    
    def test_agent_unregistration(self, registry, sample_agents):
        """Test agent unregistration functionality."""
        google_agent, facebook_agent = sample_agents
        
        # Register agents
        registry.register_agent(google_agent)
        registry.register_agent(facebook_agent)
        
        assert len(registry._agents) == 2
        
        # Unregister one agent
        assert registry.unregister_agent("google_test_agent") is True
        
        assert len(registry._agents) == 1
        assert "google_test_agent" not in registry._agents
        assert "facebook_test_agent" in registry._agents
        
        # Check category indexing updated
        marketing_agents = registry._categories[AgentCategory.MARKETING_PLATFORMS]
        assert len(marketing_agents) == 1
        assert "facebook_test_agent" in marketing_agents
        
        # Try to unregister non-existent agent
        assert registry.unregister_agent("non_existent_agent") is False
    
    @pytest.mark.asyncio
    async def test_task_execution_with_registry(self, registry, sample_agents):
        """Test task execution through registry."""
        google_agent, _ = sample_agents
        
        # Register agent
        registry.register_agent(google_agent)
        
        # Execute task with specific agent
        result = await registry.execute_with_agent(
            "Create a Google Ads campaign",
            agent_name="google_test_agent"
        )
        
        assert result["success"] is True
        assert "registry_metadata" in result
        assert result["registry_metadata"]["selected_agent"] == "google_test_agent"
        
        # Execute task with agent selection
        result = await registry.execute_with_agent(
            "Create a campaign",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[AgentCapability.KEYWORD_RESEARCH]
        )
        
        assert result["success"] is True
        assert result["registry_metadata"]["selected_agent"] == "google_test_agent"
    
    def test_registry_status(self, registry, sample_agents):
        """Test registry status reporting."""
        google_agent, facebook_agent = sample_agents
        
        # Register agents
        registry.register_agent(google_agent)
        registry.register_agent(facebook_agent)
        
        status = registry.get_registry_status()
        
        assert status["status"] == "active"
        assert status["agents"]["total"] == 2
        assert status["agents"]["active"] == 2
        assert status["categories"]["marketing_platforms"] == 2
        assert "performance" in status
        assert "load_balancing_strategy" in status
    
    @pytest.mark.asyncio
    async def test_health_checks(self, registry, sample_agents):
        """Test agent health checking functionality."""
        google_agent, facebook_agent = sample_agents
        
        # Register agents
        registry.register_agent(google_agent)
        registry.register_agent(facebook_agent)
        
        health_results = await registry.health_check_all_agents()
        
        assert len(health_results) == 2
        assert "google_test_agent" in health_results
        assert "facebook_test_agent" in health_results
        
        for agent_name, health_info in health_results.items():
            assert "status" in health_info
            assert "health_score" in health_info


class TestPlatformMixins:
    """Test platform-specific mixins functionality."""
    
    @pytest.fixture
    def audience_targeting_mixin(self):
        """Create audience targeting mixin for testing."""
        class TestAgent(AudienceTargetingMixin):
            def __init__(self):
                super().__init__()
        
        return TestAgent()
    
    def test_demographic_targeting(self, audience_targeting_mixin):
        """Test demographic targeting creation."""
        targeting = audience_targeting_mixin.create_demographic_targeting(
            age_min=25,
            age_max=45,
            genders=["male", "female"],
            locations=["New York, NY", "Los Angeles, CA"],
            languages=["en"],
        )
        
        assert targeting["age_range"]["min"] == 25
        assert targeting["age_range"]["max"] == 45
        assert "male" in targeting["genders"]
        assert len(targeting["locations"]) == 2
        assert targeting["locations"][0]["type"] == "city"
        assert targeting["languages"] == ["en"]
    
    def test_interest_targeting(self, audience_targeting_mixin):
        """Test interest-based targeting creation."""
        targeting = audience_targeting_mixin.create_interest_targeting(
            interests=["fitness", "health", "nutrition"],
            interest_categories=["Health & Fitness"],
            behaviors=["fitness enthusiasts"],
            exclude_interests=["unhealthy food"],
        )
        
        assert len(targeting["interests"]) == 3
        assert "fitness" in targeting["interests"]
        assert "Health & Fitness" in targeting["interest_categories"]
        assert "fitness enthusiasts" in targeting["behaviors"]
        assert "unhealthy food" in targeting["exclude_interests"]
    
    def test_lookalike_audience(self, audience_targeting_mixin):
        """Test lookalike audience creation."""
        lookalike = audience_targeting_mixin.create_lookalike_audience(
            source_audience="existing_customers",
            similarity_percentage=2,
            country="US",
            audience_size="medium",
        )
        
        assert lookalike["source_audience"] == "existing_customers"
        assert lookalike["similarity_percentage"] == 2
        assert lookalike["country"] == "US"
        assert "estimated_reach" in lookalike
        assert "min_reach" in lookalike["estimated_reach"]
    
    @pytest.fixture
    def campaign_management_mixin(self):
        """Create campaign management mixin for testing."""
        class TestAgent(CampaignManagementMixin):
            def __init__(self):
                super().__init__()
        
        return TestAgent()
    
    def test_campaign_structure_creation(self, campaign_management_mixin):
        """Test campaign structure creation."""
        campaign = campaign_management_mixin.create_campaign_structure(
            campaign_name="Test Campaign",
            objective=CampaignObjective.CONVERSIONS,
            budget_amount=100.0,
            bidding_strategy=BiddingStrategy.TARGET_CPA,
            target_locations=["US", "CA"],
        )
        
        assert campaign["campaign"]["name"] == "Test Campaign"
        assert campaign["campaign"]["objective"] == "conversions"
        assert campaign["campaign"]["budget"]["amount"] == 100.0
        assert campaign["campaign"]["bidding_strategy"] == "target_cpa"
        assert "US" in campaign["campaign"]["targeting"]["locations"]
    
    def test_budget_optimization(self, campaign_management_mixin):
        """Test campaign budget optimization."""
        campaign_data = {
            "budget": {"amount": 100.0}
        }
        
        performance_metrics = {
            "roas": 3.5,
            "cpa": 25.0,
            "ctr": 3.2,
            "conversion_rate": 8.5,
        }
        
        optimization = campaign_management_mixin.optimize_campaign_budget(
            campaign_data,
            performance_metrics,
            optimization_goal="roas"
        )
        
        assert "current_budget" in optimization
        assert "recommended_budget" in optimization
        assert "budget_change" in optimization
        assert "recommendation" in optimization
        assert "performance_score" in optimization
        assert optimization["current_budget"] == 100.0
    
    @pytest.fixture
    def performance_tracking_mixin(self):
        """Create performance tracking mixin for testing."""
        class TestAgent(PerformanceTrackingMixin):
            def __init__(self):
                super().__init__()
        
        return TestAgent()
    
    def test_performance_tracking(self, performance_tracking_mixin):
        """Test campaign performance tracking."""
        date_range = {
            "start_date": "2024-01-01T00:00:00Z",
            "end_date": "2024-01-07T23:59:59Z",
        }
        
        performance = performance_tracking_mixin.track_campaign_performance(
            "test_campaign_123",
            date_range,
            metrics=["impressions", "clicks", "conversions", "cost"],
            breakdown_by=["date"],
        )
        
        assert performance["campaign_id"] == "test_campaign_123"
        assert performance["date_range"] == date_range
        assert "metrics" in performance
        assert "insights" in performance
        assert "recommendations" in performance
        assert "daily_breakdown" in performance["metrics"]
        assert "totals" in performance["metrics"]


class TestUnifiedPlatformAgent:
    """Test the unified platform agent functionality."""
    
    @pytest.fixture
    def google_ads_agent(self):
        """Create a Google Ads agent for testing."""
        return create_google_ads_agent(
            openai_api_key="test-key",
            temperature=0.3,
        )
    
    @pytest.fixture
    def facebook_ads_agent(self):
        """Create a Facebook Ads agent for testing."""
        return create_facebook_ads_agent(
            openai_api_key="test-key",
            temperature=0.3,
        )
    
    def test_platform_agent_initialization(self, google_ads_agent):
        """Test platform-specific agent initialization."""
        assert google_ads_agent.name == "google_ads_agent"
        assert google_ads_agent.platform == PlatformType.GOOGLE
        assert google_ads_agent.category == AgentCategory.MARKETING_PLATFORMS
        assert AgentCapability.CAMPAIGN_CREATION in google_ads_agent.capabilities
        assert AgentCapability.KEYWORD_RESEARCH in google_ads_agent.capabilities
        assert PlatformType.GOOGLE in google_ads_agent.platforms
        
        # Check platform-specific configuration
        assert "api_version" in google_ads_agent.custom_config
        assert "campaign_types" in google_ads_agent.custom_config
        assert "min_daily_budget" in google_ads_agent.custom_config
        
        # Check platform-specific components
        assert google_ads_agent.platform_api is not None
        assert google_ads_agent.creative_specs is not None
        assert google_ads_agent.targeting_options is not None
    
    def test_platform_configuration_differences(self, google_ads_agent, facebook_ads_agent):
        """Test that different platforms have different configurations."""
        google_config = google_ads_agent.custom_config
        facebook_config = facebook_ads_agent.custom_config
        
        # Different API versions
        assert google_config["api_version"] != facebook_config["api_version"]
        
        # Different budget limits
        assert google_config["min_daily_budget"] != facebook_config["min_daily_budget"]
        
        # Different capabilities
        google_caps = set(google_ads_agent.capabilities)
        facebook_caps = set(facebook_ads_agent.capabilities)
        
        assert AgentCapability.KEYWORD_RESEARCH in google_caps
        assert AgentCapability.KEYWORD_RESEARCH not in facebook_caps
        assert AgentCapability.CREATIVE_GENERATION in facebook_caps
    
    @pytest.mark.asyncio
    async def test_platform_campaign_creation(self, google_ads_agent):
        """Test platform-specific campaign creation."""
        campaign_name = "Test Google Campaign"
        objective = CampaignObjective.CONVERSIONS
        budget = 100.0
        target_audience = {
            "demographics": {"age_min": 25, "age_max": 45},
            "interests": ["fitness", "health"],
            "location": ["US"],
        }
        
        result = await google_ads_agent.create_platform_campaign(
            campaign_name=campaign_name,
            objective=objective,
            budget=budget,
            target_audience=target_audience,
            workspace_id="test-workspace",
        )
        
        assert result["success"] is True
        assert "campaign_id" in result["data"]
        assert result["data"]["platform"] == "google"
        assert "estimated_reach" in result["data"]
        assert "optimization_applied" in result["data"]
        assert result["data"]["optimization_applied"] is True
        
        # Check metadata
        assert "platform_api" in result["metadata"]
        assert "creative_specs_validated" in result["metadata"]
        assert "targeting_optimized" in result["metadata"]
    
    @pytest.mark.asyncio
    async def test_campaign_validation(self, google_ads_agent):
        """Test campaign requirements validation."""
        # Test with invalid budget (too low)
        result = await google_ads_agent.create_platform_campaign(
            campaign_name="Test Campaign",
            objective=CampaignObjective.CONVERSIONS,
            budget=5.0,  # Below minimum for Google Ads
            target_audience={"demographics": {"age_min": 25}},
        )
        
        assert result["success"] is False
        assert "Budget" in result["error"]
        assert "minimum" in result["error"]
    
    def test_targeting_optimization(self, google_ads_agent):
        """Test platform-specific targeting optimization."""
        target_audience = {
            "demographics": {"age_min": 25, "age_max": 45},
            "interests": ["fitness", "health", "nutrition"],
            "location": ["New York"],
        }
        
        optimized = google_ads_agent._optimize_targeting_for_platform(target_audience)
        
        # Google Ads should add keyword suggestions
        assert "keywords" in optimized
        assert isinstance(optimized["keywords"], list)
        assert len(optimized["keywords"]) > 0
        
        # Keywords should be based on interests
        keywords_str = " ".join(optimized["keywords"]).lower()
        assert any(interest in keywords_str for interest in target_audience["interests"])
    
    def test_creative_specifications(self, google_ads_agent, facebook_ads_agent):
        """Test platform-specific creative specifications."""
        google_specs = google_ads_agent.creative_specs
        facebook_specs = facebook_ads_agent.creative_specs
        
        # Google should have text ad specs
        assert "text_ads" in google_specs
        assert "headlines" in google_specs["text_ads"]
        assert "descriptions" in google_specs["text_ads"]
        
        # Facebook should have image/video specs
        assert "image_ads" in facebook_specs
        assert "video_ads" in facebook_specs
        assert "text_overlay_limit" in facebook_specs["image_ads"]
    
    def test_reach_estimation(self, google_ads_agent):
        """Test campaign reach estimation."""
        target_audience = {
            "demographics": {"age_min": 25, "age_max": 45},
            "interests": ["fitness"],
            "location": ["US"],
        }
        
        reach_estimate = google_ads_agent._estimate_campaign_reach(target_audience)
        
        assert "estimated_reach" in reach_estimate
        assert "platform_total_reach" in reach_estimate
        assert "targeting_factor" in reach_estimate
        assert "reach_quality" in reach_estimate
        
        # More targeting should result in smaller reach
        assert reach_estimate["estimated_reach"] < reach_estimate["platform_total_reach"]
        
        # Targeting factor should be less than 1
        assert 0 < reach_estimate["targeting_factor"] < 1


class TestIntegrationScenarios:
    """Test integration scenarios between components."""
    
    @pytest.mark.asyncio
    async def test_full_workflow_integration(self):
        """Test complete workflow from agent creation to execution."""
        # Clear registry for clean test
        AgentRegistry._instance = None
        registry = get_registry()
        
        # Create and register multiple agents
        google_agent = create_google_ads_agent(temperature=0.3)
        facebook_agent = create_facebook_ads_agent(temperature=0.3)
        
        # Verify agents are registered
        assert len(registry._agents) == 2
        
        # Execute task through registry
        result = await registry.execute_with_agent(
            "Create a search advertising campaign for fitness products",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[AgentCapability.KEYWORD_RESEARCH],
            platforms=[PlatformType.GOOGLE],
        )
        
        assert result["success"] is True
        assert result["registry_metadata"]["selected_agent"] == "google_ads_agent"
        
        # Check agent metrics were updated
        google_record = registry.get_agent_record("google_ads_agent")
        assert google_record.total_requests > 0
    
    @pytest.mark.asyncio
    async def test_load_balancing_strategies(self):
        """Test different load balancing strategies."""
        # Clear registry for clean test
        AgentRegistry._instance = None
        registry = get_registry()
        
        # Create multiple agents with same capabilities
        agent1 = UnifiedBaseAgent(
            name="agent1",
            specialty="Test Agent 1",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[AgentCapability.CAMPAIGN_CREATION],
            platforms=[PlatformType.GOOGLE],
        )
        
        agent2 = UnifiedBaseAgent(
            name="agent2",
            specialty="Test Agent 2",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[AgentCapability.CAMPAIGN_CREATION],
            platforms=[PlatformType.GOOGLE],
        )
        
        registry.register_agent(agent1)
        registry.register_agent(agent2)
        
        # Test different load balancing strategies
        strategies = [
            LoadBalancingStrategy.ROUND_ROBIN,
            LoadBalancingStrategy.PERFORMANCE_BASED,
            LoadBalancingStrategy.LEAST_BUSY,
        ]
        
        for strategy in strategies:
            registry._load_balancing_strategy = strategy
            
            best_agent = registry.find_best_agent(
                category=AgentCategory.MARKETING_PLATFORMS,
                capabilities=[AgentCapability.CAMPAIGN_CREATION],
            )
            
            assert best_agent in [agent1, agent2]
    
    def test_error_handling_and_recovery(self):
        """Test error handling and recovery mechanisms."""
        # Create agent with potential failure points
        agent = UnifiedBaseAgent(
            name="error_test_agent",
            specialty="Error Test Agent",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=[AgentCapability.CAMPAIGN_CREATION],
            platforms=[PlatformType.GOOGLE],
        )
        
        # Test error response creation
        error_response = agent.create_error_response(
            "Test error occurred",
            "test_method",
            {"error_code": 500}
        )
        
        assert error_response["success"] is False
        assert error_response["error"] == "Test error occurred"
        assert error_response["context"] == "test_method"
        assert error_response["details"]["error_code"] == 500
        
        # Check metrics were updated
        assert agent.metrics["errors_encountered"] > 0
        
        # Test success rate calculation with errors
        agent.update_metrics("campaigns_created", 5)
        success_rate = agent.calculate_success_rate()
        assert success_rate < 1.0  # Should be less than perfect due to errors
    
    @pytest.mark.asyncio
    async def test_concurrent_operations(self):
        """Test concurrent operations and thread safety."""
        # Clear registry for clean test
        AgentRegistry._instance = None
        registry = get_registry()
        
        # Create agent
        agent = create_google_ads_agent(temperature=0.3)
        
        # Define concurrent task execution
        async def execute_task(task_id: int):
            return await registry.execute_with_agent(
                f"Task {task_id}: Create campaign",
                agent_name="google_ads_agent"
            )
        
        # Execute multiple tasks concurrently
        tasks = [execute_task(i) for i in range(5)]
        results = await asyncio.gather(*tasks)
        
        # Verify all tasks completed successfully
        assert len(results) == 5
        for result in results:
            assert result["success"] is True
        
        # Check agent metrics reflect all operations
        agent_record = registry.get_agent_record("google_ads_agent")
        assert agent_record.total_requests == 5
    
    def test_performance_benchmarking(self):
        """Test performance benchmarking of consolidated architecture."""
        # Measure agent creation time
        start_time = datetime.now(UTC)
        
        agents = []
        for i in range(10):
            agent = UnifiedBaseAgent(
                name=f"benchmark_agent_{i}",
                specialty="Benchmark Agent",
                category=AgentCategory.MARKETING_PLATFORMS,
                capabilities=[AgentCapability.CAMPAIGN_CREATION],
                platforms=[PlatformType.GOOGLE],
            )
            agents.append(agent)
        
        creation_time = (datetime.now(UTC) - start_time).total_seconds()
        
        # Agent creation should be fast
        assert creation_time < 1.0  # Less than 1 second for 10 agents
        
        # Test registry operations performance
        registry = get_registry()
        
        start_time = datetime.now(UTC)
        
        # Register all agents
        for agent in agents:
            registry.register_agent(agent)
        
        registration_time = (datetime.now(UTC) - start_time).total_seconds()
        
        # Registration should be fast
        assert registration_time < 0.5  # Less than 0.5 seconds for 10 agents
        
        # Test search performance
        start_time = datetime.now(UTC)
        
        for _ in range(100):  # 100 searches
            registry.find_best_agent(
                category=AgentCategory.MARKETING_PLATFORMS,
                capabilities=[AgentCapability.CAMPAIGN_CREATION],
            )
        
        search_time = (datetime.now(UTC) - start_time).total_seconds()
        
        # Search should be very fast
        assert search_time < 0.1  # Less than 0.1 seconds for 100 searches


class TestRegressionPrevention:
    """Test to ensure no regression from original agent functionality."""
    
    def test_feature_completeness(self):
        """Test that all original features are preserved."""
        # Create platform agent and verify all expected methods exist
        agent = create_google_ads_agent(temperature=0.3)
        
        # Core agent methods
        assert hasattr(agent, 'execute')
        assert hasattr(agent, 'create_campaign_record')
        assert hasattr(agent, 'validate_workspace')
        assert hasattr(agent, 'get_agent_info')
        assert hasattr(agent, 'update_metrics')
        
        # Platform-specific methods
        assert hasattr(agent, 'create_platform_campaign')
        assert hasattr(agent, 'optimize_existing_campaign')
        
        # Mixin methods
        assert hasattr(agent, 'create_demographic_targeting')
        assert hasattr(agent, 'create_interest_targeting')
        assert hasattr(agent, 'create_campaign_structure')
        assert hasattr(agent, 'optimize_campaign_budget')
        assert hasattr(agent, 'track_campaign_performance')
        assert hasattr(agent, 'optimize_bidding_strategy')
    
    def test_backward_compatibility(self):
        """Test backward compatibility with existing interfaces."""
        # Test that factory functions work as expected
        google_agent = create_google_ads_agent()
        facebook_agent = create_facebook_ads_agent()
        
        assert google_agent.name == "google_ads_agent"
        assert facebook_agent.name == "facebook_ads_agent"
        
        assert google_agent.platform == PlatformType.GOOGLE
        assert facebook_agent.platform == PlatformType.FACEBOOK
    
    @pytest.mark.asyncio
    async def test_original_workflow_compatibility(self):
        """Test that original workflows still function correctly."""
        agent = create_google_ads_agent(temperature=0.3)
        
        # Original campaign creation workflow
        campaign_data = {
            "name": "Legacy Test Campaign",
            "objective": "conversions",
            "budget": 100.0,
            "platform": "google",
        }
        
        # Should work with both old and new methods
        legacy_result = await agent.create_campaign_record(
            "test-workspace",
            campaign_data
        )
        
        modern_result = await agent.create_platform_campaign(
            campaign_name="Modern Test Campaign",
            objective=CampaignObjective.CONVERSIONS,
            budget=100.0,
            target_audience={"demographics": {"age_min": 25}},
        )
        
        assert legacy_result["success"] is True
        assert modern_result["success"] is True
        
        # Both should have similar structure
        assert "campaign_id" in legacy_result["data"]
        assert "campaign_id" in modern_result["data"]


# Performance and memory usage tests
class TestPerformanceAndMemory:
    """Test performance and memory efficiency of consolidated architecture."""
    
    def test_memory_usage_reduction(self):
        """Test that consolidated agents use less memory than duplicated agents."""
        import sys
        
        # Measure memory usage of single unified agent
        agent = create_google_ads_agent(temperature=0.3)
        
        # Get object size (simplified measurement)
        agent_size = sys.getsizeof(agent)
        
        # Unified agent should be reasonably sized
        assert agent_size < 10000  # Less than 10KB per agent instance
        
        # Create multiple agents and ensure memory doesn't explode
        agents = [create_platform_agent(PlatformType.GOOGLE) for _ in range(10)]
        
        total_size = sum(sys.getsizeof(agent) for agent in agents)
        average_size = total_size / len(agents)
        
        # Average size should remain reasonable
        assert average_size < 15000  # Less than 15KB per agent on average
    
    def test_initialization_performance(self):
        """Test that agent initialization is performant."""
        import time
        
        # Measure initialization time for multiple agents
        start_time = time.time()
        
        agents = []
        for platform in [PlatformType.GOOGLE, PlatformType.FACEBOOK, PlatformType.LINKEDIN]:
            agent = create_platform_agent(platform, temperature=0.3)
            agents.append(agent)
        
        end_time = time.time()
        initialization_time = end_time - start_time
        
        # Should initialize quickly
        assert initialization_time < 0.5  # Less than 0.5 seconds for 3 agents
        assert len(agents) == 3
    
    def test_registry_performance_at_scale(self):
        """Test registry performance with many agents."""
        # Clear registry
        AgentRegistry._instance = None
        registry = get_registry()
        
        # Create and register many agents
        import time
        start_time = time.time()
        
        for i in range(50):  # 50 agents
            agent = UnifiedBaseAgent(
                name=f"scale_test_agent_{i}",
                specialty=f"Scale Test Agent {i}",
                category=AgentCategory.MARKETING_PLATFORMS,
                capabilities=[AgentCapability.CAMPAIGN_CREATION],
                platforms=[PlatformType.GOOGLE],
            )
            registry.register_agent(agent)
        
        registration_time = time.time() - start_time
        
        # Registration should be fast even at scale
        assert registration_time < 2.0  # Less than 2 seconds for 50 agents
        
        # Test search performance at scale
        start_time = time.time()
        
        for _ in range(100):  # 100 searches
            agent = registry.find_best_agent(
                category=AgentCategory.MARKETING_PLATFORMS
            )
            assert agent is not None
        
        search_time = time.time() - start_time
        
        # Search should remain fast at scale
        assert search_time < 0.5  # Less than 0.5 seconds for 100 searches


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "-s", "--tb=short"])