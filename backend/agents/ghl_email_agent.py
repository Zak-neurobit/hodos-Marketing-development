"""
GoHighLevel Email Marketing Agent
CrewAI agent specialized in email campaign automation and optimization
"""

from crewai import Agent, Task, Crew
from crewai.tools import BaseTool
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import asyncio
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from ..services.ghl_email_service import GHLEmailService
from ..services.gohighlevel_service import GoHighLevelService
from ..models.ghl_integration import GHLCampaign, GHLContact


class GHLEmailCampaignTool(BaseTool):
    """Tool for creating and managing GHL email campaigns"""
    
    name: str = "ghl_email_campaign"
    description: str = "Create, send, and optimize email campaigns through GoHighLevel CRM"
    
    def __init__(self, db: AsyncSession):
        super().__init__()
        self.db = db
        self.email_service = GHLEmailService(db)
        self.ghl_service = GoHighLevelService()
    
    async def _arun(
        self,
        action: str,
        campaign_data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Execute email campaign actions asynchronously"""
        
        try:
            if action == "create_campaign":
                return await self._create_campaign(campaign_data)
            elif action == "generate_content":
                return await self._generate_content(campaign_data)
            elif action == "optimize_send_time":
                return await self._optimize_send_time(campaign_data)
            elif action == "send_campaign":
                return await self._send_campaign(campaign_data)
            elif action == "analyze_performance":
                return await self._analyze_performance(campaign_data)
            else:
                return {"error": f"Unknown action: {action}"}
                
        except Exception as e:
            logger.error(f"GHL Email Campaign Tool error: {e}")
            return {"error": str(e)}
    
    def _run(self, action: str, campaign_data: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        """Synchronous wrapper for async operations"""
        return asyncio.run(self._arun(action, campaign_data, **kwargs))
    
    async def _create_campaign(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new email campaign"""
        
        result = await self.email_service.create_email_campaign(
            workspace_id=data["workspace_id"],
            name=data["name"],
            subject=data["subject"],
            content=data["content"],
            from_email=data["from_email"],
            reply_to=data.get("reply_to"),
            tags=data.get("tags"),
            segment_filters=data.get("segment_filters"),
            schedule_time=data.get("schedule_time")
        )
        
        return {
            "status": "success",
            "campaign_id": result["campaign"].id,
            "message": f"Email campaign '{data['name']}' created successfully"
        }
    
    async def _generate_content(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate AI-optimized email content"""
        
        content = await self.email_service.generate_email_content(
            business_info=data["business_info"],
            campaign_goal=data["campaign_goal"],
            target_audience=data["target_audience"],
            tone=data.get("tone", "professional"),
            include_images=data.get("include_images", False)
        )
        
        return {
            "status": "success",
            "content": content,
            "message": "Email content generated successfully"
        }
    
    async def _optimize_send_time(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize send times for contacts"""
        
        send_times = await self.email_service.optimize_send_time(
            contact_ids=data["contact_ids"],
            timezone_preference=data.get("timezone_preference", "recipient")
        )
        
        return {
            "status": "success",
            "optimized_times": send_times,
            "message": f"Send times optimized for {len(send_times)} contacts"
        }
    
    async def _send_campaign(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send email campaign"""
        
        result = await self.email_service.send_email_campaign(
            campaign_id=data["campaign_id"],
            contact_filters=data.get("contact_filters"),
            test_mode=data.get("test_mode", False)
        )
        
        return {
            "status": "success",
            "result": result,
            "message": f"Campaign sent to {result['recipients']} recipients"
        }
    
    async def _analyze_performance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze email campaign performance"""
        
        analytics = await self.email_service.track_email_performance(
            campaign_id=data["campaign_id"]
        )
        
        return {
            "status": "success",
            "analytics": analytics,
            "message": "Campaign performance analysis completed"
        }


class GHLEmailAgent:
    """CrewAI agent for GoHighLevel email marketing automation"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_tool = GHLEmailCampaignTool(db)
        
        # Define the email marketing specialist agent
        self.agent = Agent(
            role="Email Marketing Specialist",
            goal="Create and optimize high-converting email campaigns through GoHighLevel CRM",
            backstory="""You are an expert email marketing specialist with 15+ years of experience
            in creating campaigns that generate millions in revenue. You understand deliverability,
            segmentation, personalization, and conversion optimization. You use GoHighLevel CRM
            to orchestrate multi-touch email sequences that nurture leads into customers.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.email_tool],
            max_iter=3,
            memory=True
        )
    
    def create_campaign_strategy_task(
        self,
        business_info: Dict[str, Any],
        campaign_objective: str,
        target_audience: Dict[str, Any],
        budget: float,
        timeline: str
    ) -> Task:
        """Create task for developing email campaign strategy"""
        
        return Task(
            description=f"""
            Develop a comprehensive email marketing campaign strategy for:
            
            Business: {business_info.get('name')} ({business_info.get('industry')})
            Objective: {campaign_objective}
            Target Audience: {target_audience.get('description')}
            Budget: ${budget}
            Timeline: {timeline}
            
            Create a detailed strategy that includes:
            1. Campaign sequence design (welcome, nurture, conversion, retention)
            2. Segmentation strategy for different audience groups
            3. Personalization tactics and dynamic content
            4. A/B testing plan for subject lines and content
            5. Deliverability optimization recommendations
            6. Integration with GHL workflows and automation
            7. Success metrics and KPIs to track
            8. Budget allocation across campaign sequences
            """,
            agent=self.agent,
            expected_output="Comprehensive email marketing strategy document with actionable campaign plan"
        )
    
    def create_content_generation_task(
        self,
        campaign_type: str,
        business_context: Dict[str, Any],
        audience_persona: Dict[str, Any],
        campaign_goals: List[str]
    ) -> Task:
        """Create task for generating email campaign content"""
        
        return Task(
            description=f"""
            Generate high-converting email campaign content for:
            
            Campaign Type: {campaign_type}
            Business Context: {business_context}
            Audience Persona: {audience_persona}
            Goals: {', '.join(campaign_goals)}
            
            Create compelling email content including:
            1. Subject line variations (5-7 options) optimized for high open rates
            2. Preview text that creates curiosity and urgency
            3. Email body content (HTML and text versions)
            4. Strong call-to-action buttons and copy
            5. Mobile-optimized design recommendations
            6. Personalization merge tags and dynamic content
            7. Follow-up sequence emails (3-5 emails)
            8. Social proof and testimonial integration
            
            Use the ghl_email_campaign tool to generate AI-optimized content.
            """,
            agent=self.agent,
            expected_output="Complete email campaign content package with multiple variations"
        )
    
    def create_automation_setup_task(
        self,
        workspace_id: str,
        campaign_data: Dict[str, Any],
        trigger_conditions: Dict[str, Any],
        automation_rules: List[Dict[str, Any]]
    ) -> Task:
        """Create task for setting up email automation in GHL"""
        
        return Task(
            description=f"""
            Set up email automation workflow in GoHighLevel CRM:
            
            Workspace ID: {workspace_id}
            Campaign Data: {campaign_data}
            Triggers: {trigger_conditions}
            Automation Rules: {automation_rules}
            
            Configure the following automation elements:
            1. Create email campaigns using ghl_email_campaign tool
            2. Set up trigger conditions and workflow logic
            3. Configure segmentation and tagging rules
            4. Implement send time optimization for each contact
            5. Set up A/B testing for subject lines and content
            6. Configure bounce and unsubscribe handling
            7. Set up conversion tracking and analytics
            8. Test the complete automation workflow
            
            Ensure all campaigns are created properly in GHL and ready to send.
            """,
            agent=self.agent,
            expected_output="Fully configured email automation workflow with campaign confirmation"
        )
    
    def create_optimization_task(
        self,
        campaign_ids: List[str],
        performance_data: Dict[str, Any],
        optimization_goals: List[str]
    ) -> Task:
        """Create task for optimizing email campaign performance"""
        
        return Task(
            description=f"""
            Optimize email campaign performance based on data:
            
            Campaign IDs: {campaign_ids}
            Current Performance: {performance_data}
            Optimization Goals: {', '.join(optimization_goals)}
            
            Analyze and optimize the following:
            1. Use ghl_email_campaign tool to analyze campaign performance
            2. Identify underperforming elements (subject lines, content, CTAs)
            3. A/B test new variations for improvement opportunities
            4. Optimize send times based on individual contact behavior
            5. Refine audience segments for better targeting
            6. Improve deliverability by analyzing bounce/spam rates
            7. Enhance personalization and dynamic content
            8. Recommend budget reallocation for better ROI
            
            Provide specific, actionable recommendations with expected impact.
            """,
            agent=self.agent,
            expected_output="Detailed optimization report with implementation plan and expected improvements"
        )
    
    async def execute_campaign_workflow(
        self,
        business_info: Dict[str, Any],
        campaign_objective: str,
        target_audience: Dict[str, Any],
        budget: float,
        timeline: str,
        workspace_id: str
    ) -> Dict[str, Any]:
        """Execute complete email campaign workflow"""
        
        try:
            # Create tasks
            strategy_task = self.create_campaign_strategy_task(
                business_info, campaign_objective, target_audience, budget, timeline
            )
            
            content_task = self.create_content_generation_task(
                "lead_nurture", business_info, target_audience, [campaign_objective]
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.agent],
                tasks=[strategy_task, content_task],
                verbose=2,
                memory=True
            )
            
            result = crew.kickoff()
            
            return {
                "status": "success",
                "workflow_result": result,
                "message": "Email campaign workflow executed successfully"
            }
            
        except Exception as e:
            logger.error(f"Email campaign workflow error: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    async def create_nurture_sequence(
        self,
        workspace_id: str,
        lead_source: str,
        product_info: Dict[str, Any],
        sequence_length: int = 7
    ) -> Dict[str, Any]:
        """Create AI-powered lead nurture email sequence"""
        
        try:
            # Use the email tool to generate nurture sequence
            result = await self.email_tool._arun(
                action="generate_content",
                campaign_data={
                    "business_info": product_info,
                    "campaign_goal": f"Nurture {lead_source} leads to purchase",
                    "target_audience": f"Leads from {lead_source}",
                    "tone": "helpful",
                    "include_images": True
                }
            )
            
            # Create multiple campaigns for the sequence
            campaigns = []
            for i in range(sequence_length):
                day_num = i + 1
                campaign = await self.email_tool._arun(
                    action="create_campaign",
                    campaign_data={
                        "workspace_id": workspace_id,
                        "name": f"Nurture Day {day_num} - {product_info['name']}",
                        "subject": f"Day {day_num}: {result['content']['subject']}",
                        "content": result['content']['html_content'],
                        "from_email": product_info.get('from_email', 'hello@example.com'),
                        "tags": [lead_source, "nurture_sequence"],
                        "schedule_time": datetime.now() + timedelta(days=day_num)
                    }
                )
                campaigns.append(campaign)
            
            return {
                "status": "success",
                "sequence_campaigns": campaigns,
                "message": f"Created {sequence_length}-day nurture sequence"
            }
            
        except Exception as e:
            logger.error(f"Nurture sequence creation error: {e}")
            return {
                "status": "error",
                "message": str(e)
            }


class GHLEmailAutomationAgent:
    """High-level orchestrator for GHL email automation"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_agent = GHLEmailAgent(db)
    
    async def launch_complete_email_campaign(
        self,
        business_profile: Dict[str, Any],
        campaign_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Launch complete email marketing campaign with full automation"""
        
        try:
            logger.info(f"Launching email campaign for {business_profile.get('name')}")
            
            # Execute the complete workflow
            result = await self.email_agent.execute_campaign_workflow(
                business_info=business_profile,
                campaign_objective=campaign_config["objective"],
                target_audience=campaign_config["target_audience"],
                budget=campaign_config["budget"],
                timeline=campaign_config["timeline"],
                workspace_id=campaign_config["workspace_id"]
            )
            
            # Create nurture sequence if requested
            if campaign_config.get("create_nurture_sequence"):
                nurture_result = await self.email_agent.create_nurture_sequence(
                    workspace_id=campaign_config["workspace_id"],
                    lead_source=campaign_config.get("lead_source", "Website"),
                    product_info=business_profile,
                    sequence_length=campaign_config.get("sequence_length", 7)
                )
                result["nurture_sequence"] = nurture_result
            
            return result
            
        except Exception as e:
            logger.error(f"Complete email campaign launch error: {e}")
            return {
                "status": "error",
                "message": str(e)
            }