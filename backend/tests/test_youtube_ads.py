"""
YouTube Ads API Tests
Comprehensive test suite for YouTube advertising functionality
"""

import pytest
import pytest_asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from models.campaign import Campaign, CampaignType, CampaignStatus
from services.youtube_ads_service import YouTubeAdsService
from schemas.youtube_ads import (
    YouTubeVideoCampaignCreate,
    YouTubeVideoAdCreate,
    YouTubeTargetingCreate,
    YouTubeOptimizationRequest
)


class TestYouTubeAdsAPI:
    """Test YouTube Ads API endpoints."""
    
    @pytest.mark.asyncio
    async def test_create_youtube_campaign(
        self,
        authenticated_client: AsyncClient,
        test_workspace,
        sample_youtube_campaign_data
    ):
        """Test creating a YouTube video campaign."""
        with patch('services.youtube_ads_service.GoogleAdsClient') as mock_client:
            # Mock Google Ads API responses
            mock_service = Mock()
            mock_service.mutate_campaigns.return_value = Mock(
                results=[Mock(resource_name="customers/123/campaigns/456")]
            )
            mock_client.return_value.get_service.return_value = mock_service
            
            response = await authenticated_client.post(
                "/api/v1/youtube/campaigns",
                json=sample_youtube_campaign_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "campaign_id" in data
            assert data["status"] == "created"
            assert data["google_campaign_id"] == "456"
    
    @pytest.mark.asyncio
    async def test_create_video_ad(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        test_workspace,
        sample_youtube_campaign_data
    ):
        """Test creating a video ad in campaign."""
        # Create test campaign first
        campaign = await create_test_campaign(
            db_session,
            test_workspace,
            type=CampaignType.YOUTUBE,
            platform_campaign_id="123456"
        )
        
        ad_data = {
            "customer_id": "1234567890",
            "name": "Test Video Ad",
            "video_type": "skippable_instream",
            "video_id": "dQw4w9WgXcQ",
            "headline": "Test Headline",
            "cta_text": "Learn More",
            "landing_url": "https://example.com"
        }
        
        with patch('services.youtube_ads_service.GoogleAdsClient') as mock_client:
            mock_service = Mock()
            mock_service.mutate_ad_group_ads.return_value = Mock(
                results=[Mock(resource_name="customers/123/adGroupAds/789")]
            )
            mock_client.return_value.get_service.return_value = mock_service
            
            response = await authenticated_client.post(
                f"/api/v1/youtube/campaigns/{campaign.id}/ads",
                json=ad_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "ad_id" in data
            assert data["status"] == "created"
    
    @pytest.mark.asyncio
    async def test_set_youtube_targeting(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test setting advanced targeting for YouTube campaign."""
        campaign = await create_test_campaign(
            db_session,
            test_workspace,
            type=CampaignType.YOUTUBE,
            platform_campaign_id="123456"
        )
        
        targeting_data = {
            "customer_id": "1234567890",
            "demographics": {
                "age_ranges": ["25-34", "35-44"],
                "genders": ["male", "female"]
            },
            "interests": {
                "affinity_audiences": ["technology_enthusiasts", "business_professionals"]
            },
            "keywords": [
                {"text": "marketing software", "match_type": "broad"},
                {"text": "video advertising", "match_type": "phrase"}
            ]
        }
        
        with patch('services.youtube_ads_service.GoogleAdsClient') as mock_client:
            mock_service = Mock()
            mock_service.mutate_campaign_criteria.return_value = Mock(
                results=[Mock() for _ in range(6)]  # 6 criteria added
            )
            mock_client.return_value.get_service.return_value = mock_service
            
            response = await authenticated_client.post(
                f"/api/v1/youtube/campaigns/{campaign.id}/targeting",
                json=targeting_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["criteria_added"] == 6
    
    @pytest.mark.asyncio
    async def test_get_campaign_performance(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test getting YouTube campaign performance metrics."""
        campaign = await create_test_campaign(
            db_session,
            test_workspace,
            type=CampaignType.YOUTUBE,
            platform_campaign_id="123456",
            settings={"customer_id": "1234567890"}
        )
        
        with patch('services.youtube_ads_service.GoogleAdsClient') as mock_client:
            # Mock performance data
            mock_row = Mock()
            mock_row.metrics.impressions = 10000
            mock_row.metrics.video_views = 3000
            mock_row.metrics.video_view_rate = 30.0
            mock_row.metrics.average_cpv = 0.05
            mock_row.metrics.clicks = 150
            mock_row.metrics.conversions = 10
            mock_row.metrics.cost_micros = 150000000  # $150
            
            mock_batch = Mock()
            mock_batch.results = [mock_row]
            
            mock_service = Mock()
            mock_service.search_stream.return_value = [mock_batch]
            mock_client.return_value.get_service.return_value = mock_service
            
            response = await authenticated_client.get(
                f"/api/v1/youtube/campaigns/{campaign.id}/performance",
                params={
                    "start_date": "2025-01-01T00:00:00Z",
                    "end_date": "2025-01-31T00:00:00Z"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "total_metrics" in data
            assert data["total_metrics"]["video_views"] == 3000
            assert data["total_metrics"]["video_view_rate"] == 30.0
    
    @pytest.mark.asyncio
    async def test_optimize_campaign(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test AI-powered campaign optimization."""
        campaign = await create_test_campaign(
            db_session,
            test_workspace,
            type=CampaignType.YOUTUBE,
            platform_campaign_id="123456",
            settings={"customer_id": "1234567890"}
        )
        
        optimization_request = {
            "target_cpv": 0.10,
            "optimization_goals": ["views", "conversions"],
            "auto_apply": False
        }
        
        with patch('services.youtube_ads_service.YouTubeAdsService.optimize_video_campaign') as mock_optimize:
            mock_optimize.return_value = {
                "status": "analyzed",
                "recommendations": [
                    {
                        "type": "creative",
                        "priority": "high",
                        "issue": "Low view rate: 15%",
                        "recommendation": "Test new video creative",
                        "expected_impact": "Increase view rate by 5-10pp"
                    }
                ],
                "performance_summary": {
                    "video_view_rate": 15.0,
                    "average_cpv": 0.12
                }
            }
            
            response = await authenticated_client.post(
                f"/api/v1/youtube/campaigns/{campaign.id}/optimize",
                json=optimization_request
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "analyzed"
            assert len(data["recommendations"]) > 0
            assert data["recommendations"][0]["priority"] == "high"
    
    @pytest.mark.asyncio
    async def test_generate_video_script(
        self,
        authenticated_client: AsyncClient,
        mock_openai_response
    ):
        """Test AI video script generation."""
        request_data = {
            "business_info": {
                "name": "HODOS Marketing",
                "industry": "Marketing Technology"
            },
            "campaign_goal": "Generate leads for marketing platform",
            "video_type": "skippable_instream",
            "target_audience": {
                "description": "Marketing managers at mid-size companies"
            },
            "duration": 30
        }
        
        with patch('core.ai_service.AsyncOpenAI') as mock_openai:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.choices = [Mock(message=Mock(content='{"scenes": [{"timestamp": "0-5s", "visual": "Hook scene"}], "hooks": ["Hook 1"], "ctas": ["Get Started"]}'))]
            mock_client.chat.completions.create.return_value = mock_response
            mock_openai.return_value = mock_client
            
            response = await authenticated_client.post(
                "/api/v1/youtube/ai/generate-video-script",
                json=request_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert "script" in data
            assert "scenes" in data["script"]


class TestYouTubeAdsService:
    """Test YouTube Ads service layer."""
    
    @pytest.mark.asyncio
    async def test_create_video_campaign_service(
        self,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test video campaign creation at service level."""
        service = YouTubeAdsService(db_session)
        
        with patch.object(service, '_init_google_ads_client') as mock_init:
            mock_client = Mock()
            mock_init.return_value = mock_client
            
            # Reinitialize service with mocked client
            service.client = mock_client
            
            # Mock campaign budget creation
            mock_budget_service = Mock()
            mock_budget_service.mutate_campaign_budgets.return_value = Mock(
                results=[Mock(resource_name="customers/123/budgets/456")]
            )
            
            # Mock campaign creation
            mock_campaign_service = Mock()
            mock_campaign_service.mutate_campaigns.return_value = Mock(
                results=[Mock(resource_name="customers/123/campaigns/789")]
            )
            
            mock_client.get_service.side_effect = lambda x: {
                "CampaignBudgetService": mock_budget_service,
                "CampaignService": mock_campaign_service
            }.get(x)
            
            mock_client.get_type.return_value = Mock(create=Mock())
            mock_client.enums = Mock(
                BudgetDeliveryMethodEnum=Mock(STANDARD=1),
                AdvertisingChannelTypeEnum=Mock(VIDEO=6),
                AdvertisingChannelSubTypeEnum=Mock(VIDEO_CUSTOM=1)
            )
            
            campaign_data = {
                "workspace_id": test_workspace.id,
                "name": "Test Campaign",
                "video_type": "skippable_instream",
                "daily_budget": 100.0,
                "bidding_strategy": "target_cpa",
                "target_cpa": 10.0,
                "start_date": datetime.now() + timedelta(days=1)
            }
            
            result = await service.create_video_campaign(
                customer_id="1234567890",
                campaign_data=campaign_data
            )
            
            assert "campaign" in result
            assert result["google_campaign_id"] == "789"
            assert result["status"] == "created"
    
    @pytest.mark.asyncio
    async def test_video_targeting_setup(self, db_session: AsyncSession):
        """Test advanced video targeting configuration."""
        service = YouTubeAdsService(db_session)
        
        with patch.object(service, 'client') as mock_client:
            mock_service = Mock()
            mock_service.mutate_campaign_criteria.return_value = Mock(
                results=[Mock() for _ in range(5)]
            )
            mock_client.get_service.return_value = mock_service
            mock_client.get_type.return_value = Mock(create=Mock())
            
            # Mock enums
            mock_client.enums = Mock()
            
            targeting_data = {
                "demographics": {
                    "age_ranges": ["18-24", "25-34"],
                    "genders": ["male"]
                },
                "interests": {
                    "affinity_audiences": ["tech_enthusiasts"]
                },
                "keywords": [
                    {"text": "marketing", "match_type": "broad"}
                ]
            }
            
            result = await service.set_video_targeting(
                customer_id="1234567890",
                campaign_id="789",
                targeting_data=targeting_data
            )
            
            assert result["status"] == "success"
            assert result["criteria_added"] == 5
    
    @pytest.mark.asyncio
    async def test_performance_insights_generation(self, db_session: AsyncSession):
        """Test performance insights generation."""
        service = YouTubeAdsService(db_session)
        
        # Test insight generation logic
        total_metrics = {
            "video_view_rate": 8.5,  # Low view rate
            "average_cpv": 0.20,     # High CPV
            "ctr": 0.3               # Low CTR
        }
        
        daily_metrics = [
            {"video_quartile_25": 40, "video_quartile_100": 10}  # Poor completion
        ]
        
        insights = service._generate_video_insights(total_metrics, daily_metrics)
        
        assert len(insights) >= 3
        assert any(i["type"] == "critical" for i in insights)  # Low view rate is critical
        assert any(i["metric"] == "cpv" for i in insights)     # High CPV warning
        assert any(i["metric"] == "completion_rate" for i in insights)  # Completion issue


class TestYouTubeAdsAgent:
    """Test YouTube Ads CrewAI agent."""
    
    @pytest.mark.asyncio
    async def test_agent_campaign_strategy(self, db_session: AsyncSession):
        """Test agent campaign strategy generation."""
        from agents.youtube_ads_agent import YouTubeAdsAgent
        
        agent = YouTubeAdsAgent(db_session)
        
        # Create strategy task
        task = agent.create_campaign_strategy_task(
            business_info={"name": "Test Business", "industry": "SaaS"},
            campaign_objective="Lead Generation",
            budget=500.0,
            target_audience={"description": "B2B decision makers"}
        )
        
        assert task.description is not None
        assert "YouTube advertising strategy" in task.description
        assert "Lead Generation" in task.description
        assert "$500/day" in task.description
    
    @pytest.mark.asyncio
    @patch('agents.youtube_ads_agent.Crew')
    async def test_launch_video_campaign(
        self,
        mock_crew,
        db_session: AsyncSession
    ):
        """Test full campaign launch with agent."""
        from agents.youtube_ads_agent import YouTubeAdsAgent
        
        agent = YouTubeAdsAgent(db_session)
        
        # Mock crew execution
        mock_crew_instance = Mock()
        mock_crew_instance.kickoff.return_value = {
            "strategy": "Test strategy",
            "video_assets": {"scripts": ["Script 1"]}
        }
        mock_crew.return_value = mock_crew_instance
        
        result = await agent.launch_video_campaign(
            business_profile={"name": "Test Business"},
            campaign_config={
                "objective": "Brand Awareness",
                "daily_budget": 200.0,
                "target_audience": {"description": "General consumers"},
                "customer_id": "1234567890",
                "auto_launch": False
            }
        )
        
        assert result["status"] == "success"
        assert "campaign_strategy" in result


@pytest.mark.integration
class TestYouTubeAdsIntegration:
    """Integration tests for YouTube Ads."""
    
    @pytest.mark.asyncio
    async def test_full_campaign_workflow(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        test_workspace
    ):
        """Test complete campaign creation workflow."""
        # This would test the full integration if Google Ads API was available
        # For now, we mock the entire flow
        
        with patch('services.youtube_ads_service.GoogleAdsClient'):
            # 1. Create campaign
            campaign_response = await authenticated_client.post(
                "/api/v1/youtube/campaigns",
                json={
                    "customer_id": "1234567890",
                    "name": "Integration Test Campaign",
                    "video_type": "skippable_instream",
                    "daily_budget": 50.0,
                    "bidding_strategy": "maximize_conversions",
                    "start_date": "2025-02-01T00:00:00Z"
                }
            )
            
            assert campaign_response.status_code == 200
            
            # 2. Set targeting
            # 3. Create ads
            # 4. Monitor performance
            # etc.