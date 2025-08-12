"""
CrewAI Agents Tests
Test suite for all CrewAI agent implementations
"""

import pytest
import pytest_asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from agents.autonomous_marketing_system import AutonomousMarketingSystem
from agents.marketing_crew import MarketingCrew
from agents.ghl_email_agent import GHLEmailAgent, GHLEmailAutomationAgent
from agents.youtube_ads_agent import (
    YouTubeAdsAgent, YouTubeCreativeAgent,
    YouTubeAnalyticsAgent, YouTubeMarketingOrchestrator
)
from agents.ghl_automation_agent import GHLAutomationAgent


class TestAutonomousMarketingSystem:
    """Test the 30+ agent autonomous marketing system."""
    
    @pytest.mark.asyncio
    async def test_system_initialization(self, db_session: AsyncSession):
        """Test autonomous system initialization."""
        system = AutonomousMarketingSystem()
        
        # Verify all agent categories are created
        assert hasattr(system, 'strategic_crew')
        assert hasattr(system, 'creative_crew')
        assert hasattr(system, 'performance_crew')
        assert hasattr(system, 'platform_crew')
        assert hasattr(system, 'optimization_crew')
        assert hasattr(system, 'guardian_crew')
        assert hasattr(system, 'execution_crew')
        
        # Check agent count
        total_agents = (
            len(system.strategic_crew.agents) +
            len(system.creative_crew.agents) +
            len(system.performance_crew.agents) +
            len(system.platform_crew.agents) +
            len(system.optimization_crew.agents) +
            len(system.guardian_crew.agents) +
            len(system.execution_crew.agents)
        )
        assert total_agents >= 30
    
    @pytest.mark.asyncio
    @patch('agents.autonomous_marketing_system.Crew')
    async def test_launch_campaign(
        self,
        mock_crew,
        db_session: AsyncSession
    ):
        """Test launching autonomous campaign."""
        system = AutonomousMarketingSystem()
        
        # Mock crew execution
        mock_crew_instance = Mock()
        mock_crew_instance.kickoff.return_value = {
            "strategy": "Test strategy",
            "creative_concepts": ["Concept 1", "Concept 2"],
            "campaign_plan": "Detailed plan"
        }
        mock_crew.return_value = mock_crew_instance
        
        result = await system.launch_autonomous_campaign(
            business_profile={
                "name": "Test Business",
                "industry": "Technology",
                "target_audience": "B2B SaaS buyers"
            },
            campaign_goals={
                "primary": "lead_generation",
                "kpis": {"leads": 100, "cpl": 50}
            },
            budget=10000,
            platforms=["facebook", "google", "linkedin"]
        )
        
        assert result["status"] == "launched"
        assert "campaign_id" in result
    
    @pytest.mark.asyncio
    async def test_agent_collaboration(self, db_session: AsyncSession):
        """Test agent collaboration and delegation."""
        system = AutonomousMarketingSystem()
        
        # Test that agents can delegate to each other
        strategist = system.strategic_crew.agents[0]  # Chief Marketing Strategist
        creative_director = system.creative_crew.agents[0]  # Creative Director
        
        assert strategist.allow_delegation == True
        assert creative_director.allow_delegation == True
        
        # Verify memory sharing
        assert strategist.memory == True
        assert creative_director.memory == True


class TestMarketingCrew:
    """Test the marketing crew implementation."""
    
    @pytest.mark.asyncio
    async def test_crew_setup(self, db_session: AsyncSession):
        """Test marketing crew setup."""
        crew = MarketingCrew()
        
        # Check all required agents exist
        assert crew.content_strategist is not None
        assert crew.copywriter is not None
        assert crew.designer is not None
        assert crew.social_media_manager is not None
        assert crew.seo_specialist is not None
        assert crew.analyst is not None
    
    @pytest.mark.asyncio
    @patch('agents.marketing_crew.Crew')
    async def test_create_campaign(
        self,
        mock_crew,
        db_session: AsyncSession
    ):
        """Test campaign creation with crew."""
        crew = MarketingCrew()
        
        mock_crew_instance = Mock()
        mock_crew_instance.kickoff.return_value = {
            "content_strategy": "Strategy document",
            "ad_copy": {"headlines": ["H1", "H2"], "descriptions": ["D1"]},
            "visuals": ["image1.jpg", "image2.jpg"],
            "social_posts": ["Post 1", "Post 2"]
        }
        mock_crew.return_value = mock_crew_instance
        
        result = crew.create_campaign(
            business_name="Test Business",
            target_audience="Young professionals",
            campaign_goal="Brand awareness",
            budget=5000,
            platforms=["facebook", "instagram"]
        )
        
        assert "content_strategy" in result
        assert "ad_copy" in result
        assert len(result["social_posts"]) > 0


class TestGHLEmailAgent:
    """Test GoHighLevel email agent."""
    
    @pytest.mark.asyncio
    async def test_email_agent_initialization(self, db_session: AsyncSession):
        """Test GHL email agent setup."""
        agent = GHLEmailAgent(db_session)
        
        assert agent.agent.role == "Email Marketing Specialist"
        assert agent.email_tool is not None
        assert len(agent.agent.tools) > 0
    
    @pytest.mark.asyncio
    async def test_create_campaign_strategy_task(self, db_session: AsyncSession):
        """Test email campaign strategy task creation."""
        agent = GHLEmailAgent(db_session)
        
        task = agent.create_campaign_strategy_task(
            business_info={"name": "Test Co", "industry": "SaaS"},
            campaign_objective="Lead nurturing",
            target_audience={"description": "B2B decision makers"},
            budget=1000.0,
            timeline="2 weeks"
        )
        
        assert task is not None
        assert "email marketing campaign strategy" in task.description
        assert "segmentation strategy" in task.description
        assert "A/B testing plan" in task.description
    
    @pytest.mark.asyncio
    @patch('agents.ghl_email_agent.GHLEmailCampaignTool._arun')
    async def test_nurture_sequence_creation(
        self,
        mock_tool_run,
        db_session: AsyncSession
    ):
        """Test nurture sequence creation."""
        agent = GHLEmailAgent(db_session)
        
        # Mock tool responses
        mock_tool_run.side_effect = [
            # generate_content response
            {
                "status": "success",
                "content": {
                    "subject": "Welcome!",
                    "html_content": "<p>Welcome email</p>"
                }
            },
            # create_campaign responses (7 times for 7-day sequence)
            *[{"status": "success", "campaign_id": f"camp_{i}"} for i in range(7)]
        ]
        
        result = await agent.create_nurture_sequence(
            workspace_id="ws_123",
            lead_source="Website",
            product_info={"name": "Test Product"},
            sequence_length=7
        )
        
        assert result["status"] == "success"
        assert len(result["sequence_campaigns"]) == 7
        assert "7-day nurture sequence" in result["message"]


class TestYouTubeAdsAgent:
    """Test YouTube Ads agent."""
    
    @pytest.mark.asyncio
    async def test_youtube_agent_setup(self, db_session: AsyncSession):
        """Test YouTube agent initialization."""
        agent = YouTubeAdsAgent(db_session)
        
        assert agent.agent.role == "YouTube Advertising Specialist"
        assert agent.youtube_tool is not None
        assert agent.script_tool is not None
    
    @pytest.mark.asyncio
    async def test_video_production_task(self, db_session: AsyncSession):
        """Test video production task creation."""
        agent = YouTubeAdsAgent(db_session)
        
        task = agent.create_video_production_task(
            campaign_type="skippable_instream",
            business_context={"name": "Test Brand", "product": "SaaS Platform"},
            creative_brief={"message": "Simplify your workflow", "tone": "professional"}
        )
        
        assert "video ad content" in task.description
        assert "3 different video scripts" in task.description
        assert "optimize hooks" in task.description.lower()
        assert "A/B testing strategy" in task.description
    
    @pytest.mark.asyncio
    @patch('agents.youtube_ads_agent.Crew')
    async def test_launch_video_campaign(
        self,
        mock_crew,
        db_session: AsyncSession
    ):
        """Test launching video campaign with agent."""
        agent = YouTubeAdsAgent(db_session)
        
        mock_crew_instance = Mock()
        mock_crew_instance.kickoff.return_value = {
            "strategy": "Video campaign strategy",
            "scripts": ["Script 1", "Script 2"],
            "targeting": {"demographics": ["25-34"], "interests": ["technology"]}
        }
        mock_crew.return_value = mock_crew_instance
        
        result = await agent.launch_video_campaign(
            business_profile={"name": "Tech Co", "industry": "Technology"},
            campaign_config={
                "objective": "Brand Awareness",
                "daily_budget": 100,
                "target_audience": {"description": "Tech enthusiasts"},
                "customer_id": "123456",
                "auto_launch": False
            }
        )
        
        assert result["status"] == "success"
        assert "campaign_strategy" in result


class TestCreativeAgents:
    """Test creative specialist agents."""
    
    @pytest.mark.asyncio
    async def test_youtube_creative_agent(self, db_session: AsyncSession):
        """Test YouTube creative agent."""
        agent = YouTubeCreativeAgent()
        
        assert agent.agent.role == "Video Creative Director"
        assert "viral campaigns" in agent.agent.backstory
        
        task = agent.create_viral_video_task(
            brand_info={"name": "Viral Brand", "personality": "Bold and fun"},
            viral_objective="Generate 1M views",
            target_demographic={"age": "18-34", "interests": ["entertainment"]}
        )
        
        assert "viral video concept" in task.description
        assert "pattern interrupts" in task.description
        assert "social sharing elements" in task.description


class TestAnalyticsAgents:
    """Test analytics and optimization agents."""
    
    @pytest.mark.asyncio
    async def test_youtube_analytics_agent(self, db_session: AsyncSession):
        """Test YouTube analytics agent."""
        agent = YouTubeAnalyticsAgent(db_session)
        
        assert agent.agent.role == "YouTube Analytics Expert"
        
        task = agent.create_performance_audit_task(
            customer_id="123456",
            campaign_ids=["camp_1", "camp_2"],
            audit_period={
                "start_date": datetime(2025, 1, 1),
                "end_date": datetime(2025, 1, 31)
            }
        )
        
        assert "comprehensive YouTube campaign audit" in task.description
        assert "view funnel analysis" in task.description
        assert "top 3 opportunities" in task.description


class TestAgentOrchestration:
    """Test high-level agent orchestration."""
    
    @pytest.mark.asyncio
    @patch('agents.youtube_ads_agent.Crew')
    async def test_youtube_orchestrator(
        self,
        mock_crew,
        db_session: AsyncSession
    ):
        """Test YouTube marketing orchestrator."""
        orchestrator = YouTubeMarketingOrchestrator(db_session)
        
        mock_crew_instance = Mock()
        mock_crew_instance.kickoff.return_value = {
            "strategy": "Complete strategy",
            "creative": "Video concepts",
            "launch_status": {"campaign_id": "camp_123"}
        }
        mock_crew.return_value = mock_crew_instance
        
        result = await orchestrator.launch_full_youtube_strategy(
            business_profile={"name": "Test Business"},
            marketing_goals={
                "primary_objective": "Lead Generation",
                "target_audience": {"description": "B2B buyers"},
                "customer_id": "123456",
                "include_viral_strategy": True
            },
            budget=500.0
        )
        
        assert result["status"] == "success"
        assert "strategy_results" in result
    
    @pytest.mark.asyncio
    @patch('agents.ghl_email_agent.Crew')
    async def test_email_automation_agent(
        self,
        mock_crew,
        db_session: AsyncSession
    ):
        """Test email automation orchestrator."""
        agent = GHLEmailAutomationAgent(db_session)
        
        mock_crew_instance = Mock()
        mock_crew_instance.kickoff.return_value = {
            "workflow": "Email automation workflow",
            "sequences": ["Welcome", "Nurture", "Convert"]
        }
        mock_crew.return_value = mock_crew_instance
        
        result = await agent.launch_complete_email_campaign(
            business_profile={"name": "Email Business", "from_email": "hello@test.com"},
            campaign_config={
                "objective": "Lead Nurturing",
                "target_audience": {"description": "New subscribers"},
                "budget": 1000,
                "timeline": "30 days",
                "workspace_id": "ws_123",
                "create_nurture_sequence": True,
                "sequence_length": 5
            }
        )
        
        assert result["status"] == "success"


@pytest.mark.integration
class TestAgentIntegration:
    """Integration tests for agent systems."""
    
    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_multi_agent_collaboration(self, db_session: AsyncSession):
        """Test multiple agents working together."""
        # This would test real agent collaboration
        # For now, we ensure agents can be instantiated together
        
        youtube_agent = YouTubeAdsAgent(db_session)
        email_agent = GHLEmailAgent(db_session)
        ghl_automation = GHLAutomationAgent()
        
        # Verify agents have compatible tools
        assert len(youtube_agent.agent.tools) > 0
        assert len(email_agent.agent.tools) > 0
        assert len(ghl_automation.agent.tools) > 0
        
        # Verify memory is enabled for collaboration
        assert youtube_agent.agent.memory == True
        assert email_agent.agent.memory == True
        assert ghl_automation.agent.memory == True