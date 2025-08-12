"""
LSA Monitoring Agent
Autonomous agent for monitoring Google Local Services Ads calls
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import json
from crewai import Agent, Task, Crew
from langchain.tools import tool
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from models.lsa import LSAAccount, LSACallRecording, LSACallQuality
from services.google_lsa_service import GoogleLSAService, CallQualityIssue
from services.notification_service import NotificationService
from core.config import settings


class LSAMonitoringAgent:
    """Agent responsible for monitoring LSA call quality and compliance."""
    
    def __init__(self, db: AsyncSession, lsa_account_id: str):
        self.db = db
        self.lsa_account_id = lsa_account_id
        self.agent_id = f"lsa_monitor_{lsa_account_id}"
        self.lsa_service = GoogleLSAService(db)
        self.notification_service = NotificationService()
        
        # Define monitoring tools
        self.analyze_call_tool = self._create_analyze_call_tool()
        self.check_practice_area_tool = self._create_check_practice_area_tool()
        self.identify_quality_issues_tool = self._create_identify_quality_issues_tool()
        self.track_patterns_tool = self._create_track_patterns_tool()
        
        # Create the monitoring agent
        self.agent = Agent(
            role="LSA Quality Monitor",
            goal="Monitor Google LSA calls for quality, compliance, and refund opportunities",
            backstory="""You are an expert in legal marketing and Google Local Services Ads.
            You have deep knowledge of:
            - Legal practice areas and terminology
            - LSA quality guidelines and refund policies
            - Call quality assessment and pattern recognition
            - Identifying potential new clients vs non-qualified leads
            
            Your mission is to ensure every LSA dollar is well-spent by identifying
            low-quality calls and securing refunds when appropriate.""",
            tools=[
                self.analyze_call_tool,
                self.check_practice_area_tool,
                self.identify_quality_issues_tool,
                self.track_patterns_tool
            ],
            verbose=True,
            allow_delegation=False,
            memory=True
        )
    
    def _create_analyze_call_tool(self):
        """Create tool for analyzing call recordings."""
        
        @tool("Analyze LSA Call Recording")
        def analyze_call(call_id: str) -> Dict[str, Any]:
            """
            Analyze an LSA call recording for quality and compliance.
            
            Args:
                call_id: The ID of the call recording to analyze
                
            Returns:
                Analysis results including quality score and issues
            """
            # This would integrate with the actual analysis logic
            return {
                "call_id": call_id,
                "quality_score": 0.85,
                "practice_area_match": True,
                "is_potential_client": True,
                "duration": 180,
                "issues": []
            }
        
        return analyze_call
    
    def _create_check_practice_area_tool(self):
        """Create tool for checking practice area relevance."""
        
        @tool("Check Practice Area Match")
        def check_practice_area(transcript: str, expected_areas: List[str]) -> Dict[str, Any]:
            """
            Check if call content matches expected practice areas.
            
            Args:
                transcript: Call transcript text
                expected_areas: List of configured practice areas
                
            Returns:
                Match analysis with detected area and confidence
            """
            # This would use NLP to detect practice areas
            return {
                "matches": True,
                "detected_area": "personal_injury",
                "confidence": 0.92,
                "evidence": ["car accident", "injury", "compensation"]
            }
        
        return check_practice_area
    
    def _create_identify_quality_issues_tool(self):
        """Create tool for identifying quality issues."""
        
        @tool("Identify Call Quality Issues")
        def identify_issues(call_data: Dict[str, Any]) -> List[Dict[str, Any]]:
            """
            Identify quality issues that may warrant a refund.
            
            Args:
                call_data: Call recording data and analysis
                
            Returns:
                List of identified issues with severity
            """
            issues = []
            
            # Check various quality factors
            if call_data.get("duration", 0) < 30:
                issues.append({
                    "type": "short_duration",
                    "severity": "medium",
                    "description": "Call too short to be qualified lead"
                })
            
            if not call_data.get("is_potential_client", True):
                issues.append({
                    "type": CallQualityIssue.NOT_POTENTIAL_CLIENT,
                    "severity": "high",
                    "description": "Caller is not a potential new client"
                })
            
            return issues
        
        return identify_issues
    
    def _create_track_patterns_tool(self):
        """Create tool for tracking call patterns."""
        
        @tool("Track Call Patterns")
        def track_patterns(timeframe_days: int = 30) -> Dict[str, Any]:
            """
            Track patterns in call quality over time.
            
            Args:
                timeframe_days: Number of days to analyze
                
            Returns:
                Pattern analysis and insights
            """
            return {
                "total_calls": 150,
                "quality_rate": 0.78,
                "common_issues": [
                    {"issue": "wrong_practice_area", "frequency": 0.15},
                    {"issue": "existing_client", "frequency": 0.08}
                ],
                "peak_quality_hours": [10, 11, 14, 15],
                "recommendations": [
                    "Adjust ad targeting to reduce wrong practice area calls",
                    "Update ad copy to clarify 'new clients only'"
                ]
            }
        
        return track_patterns
    
    async def create_monitoring_task(
        self,
        frequency: str = "real-time",
        quality_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """Create automated monitoring task for LSA calls."""
        
        task_config = {
            "task_id": f"monitor_{self.lsa_account_id}_{datetime.utcnow().timestamp()}",
            "frequency": frequency,
            "quality_threshold": quality_threshold,
            "actions": [
                "analyze_quality",
                "check_compliance",
                "identify_refund_opportunities",
                "track_patterns"
            ]
        }
        
        # Create monitoring task
        monitoring_task = Task(
            description=f"""
            Monitor LSA calls for account {self.lsa_account_id} with the following objectives:
            
            1. Analyze each incoming call for quality (threshold: {quality_threshold})
            2. Verify practice area relevance
            3. Identify potential refund opportunities
            4. Track patterns and provide optimization insights
            5. Alert on urgent issues requiring immediate attention
            
            Focus on maximizing ROI by ensuring only quality leads are paid for.
            """,
            agent=self.agent,
            expected_output="Monitoring report with quality analysis and recommendations"
        )
        
        # Set up continuous monitoring if real-time
        if frequency == "real-time":
            asyncio.create_task(self._continuous_monitoring(task_config))
        
        return task_config
    
    async def _continuous_monitoring(self, task_config: Dict[str, Any]):
        """Run continuous monitoring for real-time analysis."""
        
        while True:
            try:
                # Check for new calls
                new_calls = await self._get_new_calls()
                
                for call in new_calls:
                    # Analyze call
                    analysis = await self.analyze_call(call)
                    
                    # Check if refund is warranted
                    if analysis["quality_score"] < task_config["quality_threshold"]:
                        await self._trigger_refund_review(call, analysis)
                    
                    # Update metrics
                    await self._update_quality_metrics(call, analysis)
                
                # Sleep before next check
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in continuous monitoring: {str(e)}")
                await asyncio.sleep(300)  # Wait 5 minutes on error
    
    async def analyze_call(self, call_recording: LSACallRecording) -> Dict[str, Any]:
        """Analyze a specific LSA call."""
        
        # Create analysis crew
        analysis_crew = Crew(
            agents=[self.agent],
            tasks=[
                Task(
                    description=f"""
                    Analyze LSA call {call_recording.google_call_id}:
                    
                    1. Review transcript for practice area relevance
                    2. Determine if caller is a potential new client
                    3. Check for spam or solicitation indicators
                    4. Assess overall call quality
                    5. Identify any refund-worthy issues
                    
                    Transcript preview: {call_recording.transcript[:500]}...
                    
                    Provide detailed analysis with evidence.
                    """,
                    agent=self.agent
                )
            ],
            verbose=True
        )
        
        # Run analysis
        result = analysis_crew.kickoff()
        
        # Parse results
        analysis = {
            "call_id": str(call_recording.id),
            "quality_score": 0.0,
            "issues": [],
            "recommendations": []
        }
        
        # Extract insights from agent response
        if "not a potential client" in str(result).lower():
            analysis["quality_score"] = 0.2
            analysis["issues"].append({
                "type": CallQualityIssue.NOT_POTENTIAL_CLIENT,
                "severity": "high"
            })
        
        if "wrong practice area" in str(result).lower():
            analysis["quality_score"] = 0.1
            analysis["issues"].append({
                "type": CallQualityIssue.WRONG_PRACTICE_AREA,
                "severity": "high"
            })
        
        return analysis
    
    async def generate_daily_report(self) -> Dict[str, Any]:
        """Generate daily LSA monitoring report."""
        
        # Get daily metrics
        metrics = await self._get_daily_metrics()
        
        # Create report generation task
        report_task = Task(
            description=f"""
            Generate comprehensive daily LSA monitoring report:
            
            Metrics:
            - Total calls: {metrics['total_calls']}
            - Quality rate: {metrics['quality_rate']:.1%}
            - Refunds requested: {metrics['refunds_requested']}
            - Cost saved: ${metrics['cost_saved']:,.2f}
            
            Analyze patterns and provide:
            1. Top quality issues and their frequency
            2. Recommendations for improving call quality
            3. Optimization opportunities
            4. Predicted savings from continued monitoring
            
            Be specific and actionable in recommendations.
            """,
            agent=self.agent,
            expected_output="Detailed daily report with insights and recommendations"
        )
        
        # Generate report
        crew = Crew(agents=[self.agent], tasks=[report_task])
        report = crew.kickoff()
        
        # Format and save report
        formatted_report = {
            "date": datetime.utcnow().date().isoformat(),
            "lsa_account_id": self.lsa_account_id,
            "metrics": metrics,
            "analysis": str(report),
            "generated_at": datetime.utcnow().isoformat()
        }
        
        # Send notification
        await self.notification_service.send_notification(
            user_id=await self._get_account_owner(),
            title="Daily LSA Monitoring Report",
            message=f"Quality rate: {metrics['quality_rate']:.1%}, Savings: ${metrics['cost_saved']:,.2f}",
            data=formatted_report
        )
        
        return formatted_report
    
    async def _get_new_calls(self) -> List[LSACallRecording]:
        """Get new unanalyzed calls."""
        
        query = select(LSACallRecording).where(
            and_(
                LSACallRecording.lsa_account_id == self.lsa_account_id,
                LSACallRecording.analyzed_at.is_(None)
            )
        ).limit(10)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def _trigger_refund_review(
        self,
        call: LSACallRecording,
        analysis: Dict[str, Any]
    ):
        """Trigger refund review for low-quality call."""
        
        # Log for refund specialist
        logger.info(
            f"Triggering refund review for call {call.google_call_id} "
            f"with quality score {analysis['quality_score']}"
        )
        
        # Update call record
        call.quality_score = analysis["quality_score"]
        call.analysis_results = analysis
        call.call_quality = "poor"
        call.refund_requested = True
        
        await self.db.commit()
    
    async def _update_quality_metrics(
        self,
        call: LSACallRecording,
        analysis: Dict[str, Any]
    ):
        """Update quality metrics based on analysis."""
        
        # Update call record
        call.quality_score = analysis["quality_score"]
        call.analysis_results = analysis
        call.analyzed_at = datetime.utcnow()
        
        # Determine quality category
        if analysis["quality_score"] >= 0.8:
            call.call_quality = "good"
        elif analysis["quality_score"] >= 0.5:
            call.call_quality = "fair"
        else:
            call.call_quality = "poor"
        
        await self.db.commit()
    
    async def _get_daily_metrics(self) -> Dict[str, Any]:
        """Get daily performance metrics."""
        
        # This would query actual data
        # Returning mock data for demonstration
        
        return {
            "total_calls": 45,
            "quality_rate": 0.78,
            "refunds_requested": 8,
            "refunds_approved": 6,
            "cost_saved": 1250.00,
            "avg_quality_score": 0.72,
            "top_issues": [
                {"issue": "wrong_practice_area", "count": 5},
                {"issue": "not_potential_client", "count": 3}
            ]
        }
    
    async def _get_account_owner(self) -> str:
        """Get the owner user ID for the LSA account."""
        
        query = select(LSAAccount).where(
            LSAAccount.id == self.lsa_account_id
        )
        result = await self.db.execute(query)
        account = result.scalar_one_or_none()
        
        if account:
            # Get workspace owner
            # This would query the actual relationship
            return account.workspace_id
        
        return None