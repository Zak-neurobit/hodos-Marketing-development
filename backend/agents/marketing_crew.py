from crewai import Agent, Task, Crew, Process
from crewai_tools import SerperDevTool, WebsiteSearchTool
from langchain_openai import ChatOpenAI
from typing import List, Dict, Any
import os

from core.config import settings


class MarketingCrew:
    """AI Marketing Crew for monitoring and optimizing campaigns"""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.7
        )
        self.search_tool = SerperDevTool()
        self.web_tool = WebsiteSearchTool()
        
        # Initialize agents
        self.campaign_analyst = self._create_campaign_analyst()
        self.content_optimizer = self._create_content_optimizer()
        self.performance_monitor = self._create_performance_monitor()
        self.strategy_advisor = self._create_strategy_advisor()
    
    def _create_campaign_analyst(self) -> Agent:
        """Agent responsible for analyzing campaign performance"""
        return Agent(
            role="Campaign Performance Analyst",
            goal="Analyze marketing campaign metrics and identify optimization opportunities",
            backstory="""You are an expert data analyst specializing in digital marketing campaigns. 
            You have years of experience analyzing Facebook, Google, and TikTok campaign data. 
            Your insights have helped countless businesses improve their ROI.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[self.search_tool]
        )
    
    def _create_content_optimizer(self) -> Agent:
        """Agent responsible for optimizing content performance"""
        return Agent(
            role="Content Optimization Specialist",
            goal="Optimize ad copy, images, and targeting for maximum engagement",
            backstory="""You are a creative strategist with deep expertise in content optimization. 
            You understand what makes people click, convert, and engage across different platforms. 
            Your recommendations consistently improve CTR and conversion rates.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[self.web_tool]
        )
    
    def _create_performance_monitor(self) -> Agent:
        """Agent responsible for real-time performance monitoring"""
        return Agent(
            role="Real-time Performance Monitor",
            goal="Monitor campaigns in real-time and alert on significant changes or issues",
            backstory="""You are a vigilant guardian of campaign performance. You monitor metrics 
            24/7 and immediately flag any anomalies, opportunities, or issues that need attention. 
            Your alerts have saved campaigns from wasting budget and captured fleeting opportunities.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm
        )
    
    def _create_strategy_advisor(self) -> Agent:
        """Agent responsible for strategic recommendations"""
        return Agent(
            role="Marketing Strategy Advisor",
            goal="Provide strategic recommendations based on market trends and campaign data",
            backstory="""You are a seasoned marketing strategist with expertise across industries. 
            You combine data analysis with market insights to provide actionable strategic recommendations. 
            Your advice has helped businesses scale from startup to enterprise.""",
            verbose=True,
            allow_delegation=True,
            llm=self.llm,
            tools=[self.search_tool, self.web_tool]
        )
    
    def analyze_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a campaign and provide comprehensive insights"""
        
        # Task 1: Analyze performance metrics
        analysis_task = Task(
            description=f"""Analyze the following campaign data and provide insights:
            Campaign: {campaign_data.get('name')}
            Platform: {campaign_data.get('platform')}
            Impressions: {campaign_data.get('impressions')}
            Clicks: {campaign_data.get('clicks')}
            Conversions: {campaign_data.get('conversions')}
            Spend: ${campaign_data.get('spend')}
            
            Provide:
            1. Performance assessment
            2. Key insights
            3. Areas of concern
            4. Quick wins for improvement
            """,
            agent=self.campaign_analyst,
            expected_output="Detailed performance analysis with actionable insights"
        )
        
        # Task 2: Optimize content
        optimization_task = Task(
            description="""Based on the campaign analysis, provide specific recommendations for:
            1. Ad copy improvements
            2. Creative optimizations
            3. Targeting refinements
            4. Budget allocation suggestions
            """,
            agent=self.content_optimizer,
            expected_output="Specific optimization recommendations with expected impact"
        )
        
        # Task 3: Monitor for issues
        monitoring_task = Task(
            description="""Review the campaign for any critical issues or opportunities:
            1. Performance anomalies
            2. Budget pacing issues
            3. Competitive threats
            4. Emerging opportunities
            """,
            agent=self.performance_monitor,
            expected_output="Alert summary with priority actions"
        )
        
        # Task 4: Strategic recommendations
        strategy_task = Task(
            description="""Based on all analyses, provide strategic recommendations for:
            1. Long-term campaign strategy
            2. Platform diversification
            3. Audience expansion
            4. Creative testing roadmap
            """,
            agent=self.strategy_advisor,
            expected_output="Strategic roadmap with prioritized initiatives"
        )
        
        # Create and run the crew
        crew = Crew(
            agents=[
                self.campaign_analyst,
                self.content_optimizer,
                self.performance_monitor,
                self.strategy_advisor
            ],
            tasks=[analysis_task, optimization_task, monitoring_task, strategy_task],
            process=Process.sequential,
            verbose=True
        )
        
        result = crew.kickoff()
        
        return {
            "campaign_id": campaign_data.get('id'),
            "analysis_results": result,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def monitor_campaigns(self, campaigns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Monitor multiple campaigns and provide alerts"""
        
        monitoring_results = []
        
        for campaign in campaigns:
            # Create monitoring task for each campaign
            task = Task(
                description=f"""Monitor campaign '{campaign.get('name')}' for:
                1. Sudden performance changes (>20% in any metric)
                2. Budget pacing issues
                3. Quality score drops
                4. Competitive activity
                
                Current metrics:
                - CTR: {campaign.get('ctr', 0)}%
                - CPA: ${campaign.get('cpa', 0)}
                - ROAS: {campaign.get('roas', 0)}x
                
                Alert only on significant issues or opportunities.
                """,
                agent=self.performance_monitor,
                expected_output="Alert status and any critical findings"
            )
            
            crew = Crew(
                agents=[self.performance_monitor],
                tasks=[task],
                process=Process.sequential
            )
            
            result = crew.kickoff()
            
            monitoring_results.append({
                "campaign_id": campaign.get('id'),
                "campaign_name": campaign.get('name'),
                "monitoring_result": result,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        return monitoring_results
    
    def generate_optimization_plan(self, workspace_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a comprehensive optimization plan for all campaigns"""
        
        task = Task(
            description=f"""Create a comprehensive optimization plan for the workspace:
            Total Campaigns: {workspace_data.get('total_campaigns')}
            Total Spend: ${workspace_data.get('total_spend')}
            Average ROAS: {workspace_data.get('average_roas')}x
            
            Provide:
            1. Priority optimization opportunities
            2. Budget reallocation recommendations
            3. New campaign ideas
            4. Testing roadmap
            5. Expected impact of recommendations
            """,
            agent=self.strategy_advisor,
            expected_output="Detailed optimization plan with timeline and expected results"
        )
        
        crew = Crew(
            agents=[self.strategy_advisor],
            tasks=[task],
            process=Process.sequential
        )
        
        result = crew.kickoff()
        
        return {
            "workspace_id": workspace_data.get('workspace_id'),
            "optimization_plan": result,
            "generated_at": datetime.utcnow().isoformat()
        }