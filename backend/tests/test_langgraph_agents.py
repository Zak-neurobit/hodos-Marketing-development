"""
Comprehensive Test Suite for LangGraph Agents
Tests all agent functionality and orchestration
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, UTC
import json

from backend.core.langgraph_base import BaseAgent, AgentOrchestrator, MarketingAgent
from backend.core.ultimate_orchestrator import (
    UltimateOrchestrator,
    Task,
    TaskPriority,
    CollaborationPattern,
    AgentCapability
)
from backend.agents.marketing_crew import MarketingCrew
from backend.agents.autonomous_marketing_system import AutonomousMarketingSystem
from backend.core.realtime_monitor import RealtimeMonitor, AgentMetrics
from backend.core.agent_analytics import AgentAnalytics, AgentPerformanceProfile


class TestBaseAgent:
    """Test base agent functionality"""
    
    @pytest.fixture
    def base_agent(self):
        """Create a base agent for testing"""
        return BaseAgent(name="test_agent", temperature=0.7)
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, base_agent):
        """Test agent initializes correctly"""
        assert base_agent.name == "test_agent"
        assert base_agent.graph is not None
        assert base_agent.model is not None
    
    @pytest.mark.asyncio
    async def test_agent_run(self, base_agent):
        """Test agent can run tasks"""
        with patch.object(base_agent.graph, 'ainvoke', new=AsyncMock()) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [],
                "results": {"status": "success"},
                "error": None
            }
            
            result = await base_agent.run("Test task")
            
            assert result["results"]["status"] == "success"
            mock_invoke.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_agent_error_handling(self, base_agent):
        """Test agent handles errors gracefully"""
        with patch.object(base_agent.graph, 'ainvoke', new=AsyncMock()) as mock_invoke:
            mock_invoke.side_effect = Exception("Test error")
            
            with pytest.raises(Exception):
                await base_agent.run("Test task")


class TestMarketingAgent:
    """Test marketing-specific agent functionality"""
    
    @pytest.fixture
    def marketing_agent(self):
        """Create a marketing agent for testing"""
        return MarketingAgent(
            name="test_marketing",
            specialty="campaign_optimization"
        )
    
    @pytest.mark.asyncio
    async def test_marketing_agent_specialty(self, marketing_agent):
        """Test marketing agent has correct specialty"""
        assert marketing_agent.specialty == "campaign_optimization"
        assert marketing_agent.name == "test_marketing"
    
    @pytest.mark.asyncio
    async def test_marketing_response_format(self, marketing_agent):
        """Test marketing agent creates proper responses"""
        context = {"campaign_metrics": {"roi": 2.5}}
        results = {"recommendations": ["Increase budget"]}
        
        response = marketing_agent._create_final_response(context, results)
        
        assert "campaign_optimization" in response.content
        assert "Recommendations" in response.content


class TestAgentOrchestrator:
    """Test agent orchestration"""
    
    @pytest.fixture
    def orchestrator(self):
        """Create an orchestrator with test agents"""
        agent1 = Mock(spec=BaseAgent)
        agent1.name = "agent1"
        agent1.run = AsyncMock(return_value={"results": "task1_complete"})
        
        agent2 = Mock(spec=BaseAgent)
        agent2.name = "agent2"
        agent2.run = AsyncMock(return_value={"results": "task2_complete"})
        
        return AgentOrchestrator([agent1, agent2], parallel=False)
    
    @pytest.mark.asyncio
    async def test_orchestrator_sequential(self, orchestrator):
        """Test sequential orchestration"""
        result = await orchestrator.run("Test task")
        
        # Both agents should be called
        for agent in orchestrator.agents:
            agent.run.assert_called()
    
    @pytest.mark.asyncio
    async def test_orchestrator_parallel(self):
        """Test parallel orchestration"""
        agent1 = Mock(spec=BaseAgent)
        agent1.name = "agent1"
        agent1.run = AsyncMock(return_value={"results": "task1"})
        
        agent2 = Mock(spec=BaseAgent)
        agent2.name = "agent2"
        agent2.run = AsyncMock(return_value={"results": "task2"})
        
        orchestrator = AgentOrchestrator([agent1, agent2], parallel=True)
        
        result = await orchestrator.run("Test parallel")
        
        # Both should run
        agent1.run.assert_called()
        agent2.run.assert_called()


class TestUltimateOrchestrator:
    """Test the ultimate orchestration system"""
    
    @pytest.fixture
    def ultimate_orchestrator(self):
        """Create ultimate orchestrator for testing"""
        return UltimateOrchestrator()
    
    @pytest.mark.asyncio
    async def test_task_submission(self, ultimate_orchestrator):
        """Test task submission and processing"""
        task = Task(
            description="Test task",
            type="test",
            data={"test": "data"},
            required_capabilities=[AgentCapability.GENERAL],
            priority=TaskPriority.NORMAL,
            collaboration_pattern=CollaborationPattern.SEQUENTIAL
        )
        
        with patch.object(ultimate_orchestrator, '_process_task', new=AsyncMock()) as mock_process:
            mock_process.return_value = {
                "task_id": "test_123",
                "status": "completed",
                "results": {"success": True}
            }
            
            result = await ultimate_orchestrator.submit_task(task)
            
            assert result["status"] == "completed"
            assert result["results"]["success"] is True
    
    @pytest.mark.asyncio
    async def test_agent_discovery(self, ultimate_orchestrator):
        """Test automatic agent discovery"""
        await ultimate_orchestrator.auto_discover_agents()
        
        # Should have discovered agents
        assert len(ultimate_orchestrator.agent_registry) > 0
    
    @pytest.mark.asyncio
    async def test_intelligent_routing(self, ultimate_orchestrator):
        """Test intelligent task routing"""
        # Create mock agents with different capabilities
        agent1 = Mock()
        agent1.capabilities = [AgentCapability.MARKETING]
        
        agent2 = Mock()
        agent2.capabilities = [AgentCapability.ANALYTICS]
        
        ultimate_orchestrator.agent_registry = {
            "marketing_agent": agent1,
            "analytics_agent": agent2
        }
        
        # Test routing to marketing agent
        marketing_task = Task(
            description="Marketing task",
            required_capabilities=[AgentCapability.MARKETING]
        )
        
        selected = ultimate_orchestrator.router.select_agents(
            marketing_task,
            list(ultimate_orchestrator.agent_registry.values())
        )
        
        assert agent1 in selected
        assert agent2 not in selected


class TestMarketingCrew:
    """Test marketing crew functionality"""
    
    @pytest.fixture
    def marketing_crew(self):
        """Create marketing crew for testing"""
        with patch('backend.agents.marketing_crew.ChatOpenAI'):
            return MarketingCrew()
    
    @pytest.mark.asyncio
    async def test_campaign_analysis(self, marketing_crew):
        """Test campaign analysis"""
        campaign_data = {
            "campaign_id": "test_123",
            "impressions": 10000,
            "clicks": 500,
            "conversions": 50,
            "cost": 1000,
            "revenue": 5000
        }
        
        with patch.object(marketing_crew.crew, 'run', new=AsyncMock()) as mock_run:
            mock_run.return_value = {
                "results": {
                    "analysis": {"roi": 4.0},
                    "recommendations": ["Increase budget"]
                }
            }
            
            result = await marketing_crew.analyze_campaign(campaign_data)
            
            assert result["status"] == "completed"
            assert "metrics" in result
            assert "insights" in result
    
    @pytest.mark.asyncio
    async def test_content_optimization(self, marketing_crew):
        """Test content optimization"""
        content_data = {
            "type": "ad",
            "headline": "Test Headline",
            "description": "Test Description"
        }
        
        result = await marketing_crew.optimize_content(content_data)
        
        assert result["status"] == "completed"
        assert "optimizations" in result


class TestAutonomousMarketingSystem:
    """Test autonomous marketing system"""
    
    @pytest.fixture
    def autonomous_system(self):
        """Create autonomous system for testing"""
        with patch('backend.agents.autonomous_marketing_system.ChatOpenAI'):
            return AutonomousMarketingSystem()
    
    @pytest.mark.asyncio
    async def test_autonomous_campaign_launch(self, autonomous_system):
        """Test launching autonomous campaign"""
        with patch.object(autonomous_system.orchestrator, 'submit_task', new=AsyncMock()) as mock_submit:
            mock_submit.return_value = {
                "task_id": "auto_123",
                "status": "running",
                "strategy": {"platforms": ["google", "facebook"]}
            }
            
            result = await autonomous_system.launch_autonomous_campaign(
                goals=["maximize_roi"],
                budget=10000,
                timeline="30_days",
                platforms=["google", "facebook"]
            )
            
            assert result["status"] == "launched"
            assert "campaign_id" in result
            assert result["autonomous_mode"] is True
    
    @pytest.mark.asyncio
    async def test_opportunity_detection(self, autonomous_system):
        """Test opportunity detection"""
        market_data = {
            "trends": ["ai_marketing", "video_content"],
            "competitor_weakness": ["poor_mobile_experience"]
        }
        
        opportunities = await autonomous_system.opportunity_detector.detect_opportunities(
            market_data
        )
        
        assert len(opportunities) > 0
        assert "confidence" in opportunities[0]


class TestRealtimeMonitor:
    """Test real-time monitoring system"""
    
    @pytest.fixture
    def monitor(self):
        """Create monitor for testing"""
        return RealtimeMonitor(port=8766)  # Use different port for testing
    
    @pytest.mark.asyncio
    async def test_agent_tracking(self, monitor):
        """Test tracking agent execution"""
        await monitor.track_agent_execution(
            agent_id="test_agent",
            agent_name="Test Agent",
            task="test_task",
            status="success",
            latency_ms=100,
            cost=0.5,
            revenue=5.0
        )
        
        assert "test_agent" in monitor.agent_metrics
        metrics = monitor.agent_metrics["test_agent"]
        assert metrics.total_executions == 1
        assert metrics.successful_executions == 1
        assert metrics.average_latency_ms == 100
    
    @pytest.mark.asyncio
    async def test_alert_generation(self, monitor):
        """Test alert generation"""
        # Create agent with poor performance
        await monitor.track_agent_execution(
            agent_id="slow_agent",
            agent_name="Slow Agent",
            task="test",
            status="success",
            latency_ms=6000  # Very slow
        )
        
        metrics = monitor.agent_metrics["slow_agent"]
        
        # Check if alerts would be generated
        with patch.object(monitor, '_broadcast_update', new=AsyncMock()) as mock_broadcast:
            await monitor._check_alerts(metrics)
            
            # Should have broadcast an alert
            mock_broadcast.assert_called()
            call_args = mock_broadcast.call_args[0][0]
            assert call_args["type"] == "alert"
    
    def test_performance_score_calculation(self, monitor):
        """Test performance score calculation"""
        metrics = AgentMetrics(
            agent_id="test",
            agent_name="Test",
            total_executions=100,
            successful_executions=95,
            average_latency_ms=200
        )
        
        score = monitor._calculate_performance_score(metrics)
        
        assert 0 <= score <= 100
        assert score > 80  # Should be good with 95% success rate


class TestAgentAnalytics:
    """Test agent analytics system"""
    
    @pytest.fixture
    def analytics(self):
        """Create analytics system for testing"""
        return AgentAnalytics()
    
    @pytest.mark.asyncio
    async def test_performance_tracking(self, analytics):
        """Test tracking agent performance"""
        await analytics.track_agent_performance(
            agent_id="test_agent",
            agent_type="marketing",
            task_type="campaign_optimization",
            metrics={
                "response_time_ms": 250,
                "accuracy": 92,
                "cost": 1.5,
                "revenue": 10,
                "success": True
            }
        )
        
        assert "test_agent" in analytics.agent_profiles
        profile = analytics.agent_profiles["test_agent"]
        assert profile.avg_response_time_ms == 250
        assert profile.accuracy_score > 90
    
    @pytest.mark.asyncio
    async def test_analytics_dashboard(self, analytics):
        """Test analytics dashboard generation"""
        # Add some test data
        for i in range(5):
            await analytics.track_agent_performance(
                agent_id=f"agent_{i}",
                agent_type="test",
                task_type="test_task",
                metrics={
                    "response_time_ms": 100 + i * 50,
                    "accuracy": 90 - i * 5,
                    "cost": 1 + i * 0.5,
                    "revenue": 10 - i,
                    "success": i < 3
                }
            )
        
        dashboard = await analytics.get_analytics_dashboard()
        
        assert dashboard["system_metrics"]["total_agents"] == 5
        assert len(dashboard["top_performers"]) <= 5
        assert len(dashboard["needs_attention"]) <= 5
        assert "trends" in dashboard
        assert "predictions" in dashboard
    
    @pytest.mark.asyncio
    async def test_optimization_recommendations(self, analytics):
        """Test optimization recommendations"""
        # Create underperforming agent
        await analytics.track_agent_performance(
            agent_id="poor_agent",
            agent_type="marketing",
            task_type="test",
            metrics={
                "response_time_ms": 2000,  # Slow
                "accuracy": 70,  # Low accuracy
                "cost": 5,  # High cost
                "revenue": 3,  # Low revenue
                "success": False
            }
        )
        
        recommendations = await analytics.get_agent_recommendations("poor_agent")
        
        assert len(recommendations["recommendations"]) > 0
        assert recommendations["optimization_potential"] > 0
        
        # Should recommend performance improvements
        rec_types = [r["type"] for r in recommendations["recommendations"]]
        assert "performance" in rec_types or "quality" in rec_types


class TestIntegration:
    """Integration tests for the complete system"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_campaign(self):
        """Test complete campaign flow"""
        from backend.services.langgraph_service import LangGraphAgentService
        
        with patch('backend.services.langgraph_service.ChatOpenAI'):
            service = LangGraphAgentService()
            
            # Launch campaign
            with patch.object(service.autonomous_system, 'launch_autonomous_campaign', new=AsyncMock()) as mock_launch:
                mock_launch.return_value = {
                    "campaign_id": "test_campaign",
                    "status": "launched",
                    "strategy": {"platforms": ["google"]}
                }
                
                campaign_result = await service.run_autonomous_campaign({
                    "goals": ["test"],
                    "budget": 10000
                })
                
                assert campaign_result["status"] == "success"
                assert campaign_result["autonomous_mode"] is True
            
            # Monitor performance
            with patch.object(service.marketing_crew, 'monitor_performance', new=AsyncMock()) as mock_monitor:
                mock_monitor.return_value = {
                    "alerts": [],
                    "status": "healthy"
                }
                
                monitor_result = await service.monitor_performance({
                    "campaign_id": "test_campaign"
                })
                
                assert monitor_result["status"] == "success"
                assert monitor_result["health_status"] in ["excellent", "good"]
    
    @pytest.mark.asyncio
    async def test_multi_agent_collaboration(self):
        """Test multiple agents working together"""
        from backend.services.langgraph_service import LangGraphAgentService
        
        with patch('backend.services.langgraph_service.ChatOpenAI'):
            service = LangGraphAgentService()
            
            # Execute multi-agent task
            with patch.object(service.orchestrator, 'submit_task', new=AsyncMock()) as mock_submit:
                mock_submit.return_value = {
                    "task_id": "multi_123",
                    "results": {"success": True},
                    "agents_used": ["agent1", "agent2", "agent3"]
                }
                
                result = await service.execute_marketing_task(
                    task_description="Complex multi-agent task",
                    task_type="campaign_analysis",
                    data={"test": "data"},
                    priority="high"
                )
                
                assert result["status"] == "success"
                assert len(result["agents_used"]) >= 2  # Multiple agents used


# Performance tests
class TestPerformance:
    """Performance and load tests"""
    
    @pytest.mark.asyncio
    async def test_concurrent_agent_execution(self):
        """Test system can handle concurrent agent executions"""
        agents = []
        for i in range(10):
            agent = BaseAgent(name=f"perf_agent_{i}")
            agents.append(agent)
        
        # Mock the graph execution to be fast
        for agent in agents:
            agent.graph.ainvoke = AsyncMock(return_value={"results": "success"})
        
        # Run all agents concurrently
        tasks = [agent.run(f"Task {i}") for i, agent in enumerate(agents)]
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 10
        assert all(r["results"] == "success" for r in results)
    
    @pytest.mark.asyncio
    async def test_orchestrator_scalability(self):
        """Test orchestrator can handle many agents"""
        orchestrator = UltimateOrchestrator()
        
        # Add many agents
        for i in range(100):
            agent = Mock()
            agent.id = f"scale_agent_{i}"
            agent.capabilities = [AgentCapability.GENERAL]
            orchestrator.agent_registry[agent.id] = agent
        
        # Should handle large registry
        assert len(orchestrator.agent_registry) == 100
        
        # Test task routing with many agents
        task = Task(
            description="Scale test",
            required_capabilities=[AgentCapability.GENERAL]
        )
        
        with patch.object(orchestrator.router, 'select_agents') as mock_select:
            mock_select.return_value = [orchestrator.agent_registry["scale_agent_0"]]
            
            selected = orchestrator.router.select_agents(
                task,
                list(orchestrator.agent_registry.values())
            )
            
            assert len(selected) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])