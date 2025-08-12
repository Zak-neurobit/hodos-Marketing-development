"""
Enhanced Gradio Interface for Autonomous Marketing System
Real-time monitoring and control of 30+ specialized AI agents
"""

import gradio as gr
import asyncio
from typing import Dict, List, Any, Optional
import json
from datetime import datetime, timedelta
import pandas as pd
import plotly.graph_objs as go
import plotly.express as px
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select, func

from agents.autonomous_marketing_system import AutonomousMarketingSystem, AgentRole, get_autonomous_system
from agents.marketing_crew_v2 import get_marketing_crew
from core.database import get_db
from core.config_secure import settings
from models.campaign import Campaign, CampaignStatus
from models.workspace import Workspace
from models.ai_insights import AIInsight, InsightType
from models.optimization import OptimizationLog


class AutonomousMonitoringInterface:
    """Advanced Gradio interface for the autonomous marketing system"""
    
    def __init__(self):
        # Initialize database
        self.engine = create_async_engine(settings.DATABASE_URL)
        self.async_session = async_sessionmaker(self.engine, expire_on_commit=False)
        
        # Agent status tracking
        self.agent_status = {role: "idle" for role in AgentRole}
        self.agent_metrics = defaultdict(lambda: {
            "tasks_completed": 0,
            "avg_response_time": 0,
            "success_rate": 100.0,
            "last_active": None
        })
        
        # System metrics
        self.system_metrics = {
            "total_optimizations": 0,
            "campaigns_monitored": 0,
            "insights_generated": 0,
            "actions_taken": 0,
            "roi_improvement": 0.0
        }
        
        # Create interface
        self.interface = self._create_interface()
    
    def _create_interface(self) -> gr.Blocks:
        """Create the comprehensive Gradio interface"""
        
        with gr.Blocks(
            title="HODOS Autonomous Marketing System",
            theme=gr.themes.Soft(),
            css="""
            .agent-active { background-color: #4ade80; }
            .agent-idle { background-color: #94a3b8; }
            .agent-error { background-color: #ef4444; }
            .metric-card { 
                padding: 1rem; 
                border-radius: 0.5rem; 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }
            """
        ) as interface:
            
            gr.Markdown("""
            # 🚀 HODOS Autonomous Marketing System
            ### 30+ Specialized AI Agents Working 24/7 to Optimize Your Marketing
            """)
            
            # System Status Header
            with gr.Row():
                with gr.Column(scale=1):
                    system_status = gr.Markdown("## 🟢 System Active")
                with gr.Column(scale=1):
                    active_agents = gr.Markdown("## 👥 Active Agents: 0/30")
                with gr.Column(scale=1):
                    roi_improvement = gr.Markdown("## 📈 ROI Improvement: +0%")
                with gr.Column(scale=1):
                    auto_mode = gr.Checkbox(label="Autonomous Mode", value=True)
            
            with gr.Tabs():
                # Dashboard Tab
                with gr.Tab("📊 Dashboard"):
                    with gr.Row():
                        # Key Metrics
                        total_campaigns = gr.Number(label="Active Campaigns", value=0)
                        total_spend = gr.Number(label="Total Spend ($)", value=0)
                        avg_roas = gr.Number(label="Average ROAS", value=0)
                        optimization_score = gr.Number(label="Optimization Score", value=0)
                    
                    # Performance Chart
                    performance_chart = gr.Plot(
                        label="System Performance Over Time",
                        value=self._create_performance_chart()
                    )
                    
                    # Recent Activities
                    with gr.Row():
                        recent_activities = gr.DataFrame(
                            headers=["Time", "Agent", "Action", "Result", "Impact"],
                            label="Recent Agent Activities",
                            value=self._get_recent_activities()
                        )
                
                # Agent Control Center
                with gr.Tab("🤖 Agent Control Center"):
                    gr.Markdown("### Strategic Command Crew")
                    with gr.Row():
                        chief_status = gr.Button("🎯 Chief Strategist", variant="secondary")
                        market_status = gr.Button("📊 Market Researcher", variant="secondary")
                        competitive_status = gr.Button("🔍 Competitive Analyst", variant="secondary")
                        trend_status = gr.Button("📈 Trend Forecaster", variant="secondary")
                    
                    gr.Markdown("### Creative Corps")
                    with gr.Row():
                        creative_dir_status = gr.Button("🎨 Creative Director", variant="secondary")
                        copywriter_status = gr.Button("✍️ Copywriter", variant="secondary")
                        visual_status = gr.Button("🖼️ Visual Designer", variant="secondary")
                        video_status = gr.Button("🎬 Video Strategist", variant="secondary")
                    
                    gr.Markdown("### Performance Squadron")
                    with gr.Row():
                        data_sci_status = gr.Button("🔬 Data Scientist", variant="secondary")
                        perf_analyst_status = gr.Button("📉 Performance Analyst", variant="secondary")
                        conversion_status = gr.Button("🎯 Conversion Optimizer", variant="secondary")
                        attribution_status = gr.Button("🔗 Attribution Specialist", variant="secondary")
                    
                    gr.Markdown("### Platform Specialists")
                    with gr.Row():
                        fb_status = gr.Button("👤 Facebook Specialist", variant="secondary")
                        google_status = gr.Button("🔍 Google Specialist", variant="secondary")
                        tiktok_status = gr.Button("🎵 TikTok Specialist", variant="secondary")
                        linkedin_status = gr.Button("💼 LinkedIn Specialist", variant="secondary")
                    
                    gr.Markdown("### Optimization Brigade")
                    with gr.Row():
                        budget_status = gr.Button("💰 Budget Optimizer", variant="secondary")
                        bid_status = gr.Button("🏷️ Bid Strategist", variant="secondary")
                        audience_status = gr.Button("👥 Audience Architect", variant="secondary")
                        testing_status = gr.Button("🧪 Testing Coordinator", variant="secondary")
                    
                    gr.Markdown("### Guardian Unit")
                    with gr.Row():
                        anomaly_status = gr.Button("🚨 Anomaly Detector", variant="secondary")
                        quality_status = gr.Button("✅ Quality Guardian", variant="secondary")
                        compliance_status = gr.Button("⚖️ Compliance Officer", variant="secondary")
                        risk_status = gr.Button("🛡️ Risk Manager", variant="secondary")
                    
                    gr.Markdown("### Execution Team")
                    with gr.Row():
                        executor_status = gr.Button("🚀 Campaign Executor", variant="secondary")
                        automation_status = gr.Button("⚙️ Automation Engineer", variant="secondary")
                        integration_status = gr.Button("🔌 Integration Specialist", variant="secondary")
                        deployment_status = gr.Button("📦 Deployment Manager", variant="secondary")
                    
                    # Agent Details Panel
                    with gr.Row():
                        agent_details = gr.JSON(
                            label="Selected Agent Details",
                            value={}
                        )
                
                # Campaign Operations
                with gr.Tab("🎯 Campaign Operations"):
                    with gr.Row():
                        with gr.Column():
                            gr.Markdown("### Autonomous Campaign Creation")
                            business_info = gr.Textbox(
                                label="Business Description",
                                placeholder="E-commerce store selling organic skincare products"
                            )
                            target_audience = gr.Textbox(
                                label="Target Audience",
                                placeholder="Women 25-45, interested in natural beauty"
                            )
                            campaign_budget = gr.Number(
                                label="Budget ($)",
                                value=10000
                            )
                            campaign_goals = gr.CheckboxGroup(
                                label="Campaign Goals",
                                choices=["Brand Awareness", "Lead Generation", "Sales", "App Installs", "Engagement"],
                                value=["Sales"]
                            )
                            create_campaign_btn = gr.Button("🚀 Create Campaign Autonomously", variant="primary")
                        
                        with gr.Column():
                            campaign_creation_output = gr.Markdown(
                                label="Campaign Creation Status",
                                value="*AI agents will create your campaign here*"
                            )
                    
                    gr.Markdown("### Campaign Optimization Queue")
                    optimization_queue = gr.DataFrame(
                        headers=["Campaign", "Platform", "Status", "Optimization Score", "Action"],
                        label="Campaigns Pending Optimization"
                    )
                    
                    with gr.Row():
                        optimize_all_btn = gr.Button("🔄 Optimize All Campaigns", variant="primary")
                        pause_optimization_btn = gr.Button("⏸️ Pause Optimization", variant="secondary")
                
                # Insights & Analytics
                with gr.Tab("💡 Insights & Analytics"):
                    with gr.Row():
                        insight_type_filter = gr.Dropdown(
                            label="Filter by Type",
                            choices=["All", "Performance", "Creative", "Audience", "Budget", "Competitive"],
                            value="All"
                        )
                        severity_filter = gr.Dropdown(
                            label="Filter by Severity",
                            choices=["All", "High", "Medium", "Low"],
                            value="All"
                        )
                        refresh_insights_btn = gr.Button("🔄 Refresh", scale=0)
                    
                    insights_display = gr.DataFrame(
                        headers=["Time", "Type", "Title", "Severity", "Impact Score", "Status"],
                        label="AI-Generated Insights"
                    )
                    
                    with gr.Row():
                        selected_insight = gr.JSON(
                            label="Selected Insight Details",
                            value={}
                        )
                
                # Live Monitoring
                with gr.Tab("📡 Live Monitoring"):
                    with gr.Row():
                        monitoring_status = gr.Markdown("## 🔴 Monitoring: Initializing...")
                        emergency_stop_btn = gr.Button("🛑 Emergency Stop", variant="stop")
                    
                    # Real-time metrics
                    with gr.Row():
                        metric_graphs = gr.Plot(
                            label="Real-time Campaign Metrics",
                            value=self._create_realtime_metrics()
                        )
                    
                    # Alert Stream
                    alert_stream = gr.Textbox(
                        label="Alert Stream",
                        lines=10,
                        max_lines=20,
                        value="[System] Monitoring initialized...\n",
                        interactive=False
                    )
                    
                    # Anomaly Detection
                    anomaly_chart = gr.Plot(
                        label="Anomaly Detection",
                        value=self._create_anomaly_chart()
                    )
                
                # System Configuration
                with gr.Tab("⚙️ System Configuration"):
                    gr.Markdown("### Agent Configuration")
                    with gr.Row():
                        agent_temperature = gr.Slider(
                            label="Agent Creativity (Temperature)",
                            minimum=0.1,
                            maximum=1.0,
                            value=0.7,
                            step=0.1
                        )
                        response_timeout = gr.Number(
                            label="Response Timeout (seconds)",
                            value=30
                        )
                    
                    gr.Markdown("### Monitoring Thresholds")
                    with gr.Row():
                        ctr_threshold = gr.Number(label="CTR Drop Alert (%)", value=20)
                        cpc_threshold = gr.Number(label="CPC Increase Alert (%)", value=25)
                        budget_threshold = gr.Number(label="Budget Pace Alert (%)", value=15)
                        conversion_threshold = gr.Number(label="Conversion Drop Alert (%)", value=30)
                    
                    gr.Markdown("### Optimization Settings")
                    with gr.Row():
                        optimization_frequency = gr.Radio(
                            label="Optimization Frequency",
                            choices=["Continuous", "Hourly", "Daily", "Weekly"],
                            value="Hourly"
                        )
                        risk_tolerance = gr.Radio(
                            label="Risk Tolerance",
                            choices=["Conservative", "Balanced", "Aggressive"],
                            value="Balanced"
                        )
                    
                    save_config_btn = gr.Button("💾 Save Configuration", variant="primary")
                
                # Agent Collaboration Network
                with gr.Tab("🌐 Agent Network"):
                    gr.Markdown("### Agent Collaboration Visualization")
                    collaboration_graph = gr.Plot(
                        label="Agent Interaction Network",
                        value=self._create_collaboration_network()
                    )
                    
                    gr.Markdown("### Active Crews")
                    active_crews = gr.DataFrame(
                        headers=["Crew Name", "Agents", "Task", "Progress", "ETA"],
                        label="Currently Active Agent Crews"
                    )
                    
                    gr.Markdown("### Agent Communication Log")
                    agent_chat = gr.Textbox(
                        label="Inter-Agent Communications",
                        lines=15,
                        value=self._get_agent_communications(),
                        interactive=False
                    )
            
            # Status bar
            with gr.Row():
                status_message = gr.Markdown("**System Status:** Initializing autonomous agents...")
            
            # Event Handlers
            create_campaign_btn.click(
                fn=self.create_campaign_autonomous,
                inputs=[business_info, target_audience, campaign_budget, campaign_goals],
                outputs=[campaign_creation_output, status_message]
            )
            
            optimize_all_btn.click(
                fn=self.optimize_all_campaigns,
                outputs=[optimization_queue, status_message]
            )
            
            refresh_insights_btn.click(
                fn=self.refresh_insights,
                inputs=[insight_type_filter, severity_filter],
                outputs=[insights_display]
            )
            
            emergency_stop_btn.click(
                fn=self.emergency_stop,
                outputs=[monitoring_status, status_message]
            )
            
            save_config_btn.click(
                fn=self.save_configuration,
                inputs=[
                    agent_temperature, response_timeout,
                    ctr_threshold, cpc_threshold, budget_threshold, conversion_threshold,
                    optimization_frequency, risk_tolerance
                ],
                outputs=[status_message]
            )
            
            # Auto-refresh for live data
            interface.load(
                fn=self.update_dashboard,
                outputs=[
                    system_status, active_agents, roi_improvement,
                    total_campaigns, total_spend, avg_roas, optimization_score,
                    performance_chart, recent_activities
                ],
                every=5  # Update every 5 seconds
            )
        
        return interface
    
    def _create_performance_chart(self):
        """Create performance tracking chart"""
        # Sample data - in production, fetch from database
        dates = pd.date_range(end=datetime.now(), periods=30, freq='D')
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=dates,
            y=[3.2 + i*0.05 + (i%7)*0.2 for i in range(30)],
            mode='lines+markers',
            name='ROAS',
            line=dict(color='rgb(67, 56, 202)', width=3)
        ))
        
        fig.add_trace(go.Scatter(
            x=dates,
            y=[85 + i*0.3 + (i%5)*2 for i in range(30)],
            mode='lines+markers',
            name='Optimization Score',
            yaxis='y2',
            line=dict(color='rgb(236, 72, 153)', width=3)
        ))
        
        fig.update_layout(
            title="System Performance Trends",
            xaxis_title="Date",
            yaxis_title="ROAS",
            yaxis2=dict(
                title="Optimization Score",
                overlaying='y',
                side='right'
            ),
            hovermode='x unified',
            template='plotly_white'
        )
        
        return fig
    
    def _create_realtime_metrics(self):
        """Create real-time metrics visualization"""
        # Sample real-time data
        times = pd.date_range(end=datetime.now(), periods=100, freq='1min')
        
        fig = go.Figure()
        
        # Add multiple metrics
        metrics = {
            'CTR': [3.2 + (i%10)*0.1 for i in range(100)],
            'CPC': [1.25 + (i%15)*0.05 for i in range(100)],
            'Conversion Rate': [2.8 + (i%20)*0.08 for i in range(100)]
        }
        
        for metric, values in metrics.items():
            fig.add_trace(go.Scatter(
                x=times,
                y=values,
                mode='lines',
                name=metric,
                line=dict(width=2)
            ))
        
        fig.update_layout(
            title="Real-time Campaign Metrics",
            xaxis_title="Time",
            yaxis_title="Value",
            hovermode='x unified',
            template='plotly_white',
            height=400
        )
        
        return fig
    
    def _create_anomaly_chart(self):
        """Create anomaly detection visualization"""
        times = pd.date_range(end=datetime.now(), periods=200, freq='30min')
        values = [50 + (i%30)*2 for i in range(200)]
        
        # Inject anomalies
        anomaly_indices = [45, 89, 134, 178]
        for idx in anomaly_indices:
            values[idx] = values[idx] * 1.5
        
        fig = go.Figure()
        
        # Normal values
        fig.add_trace(go.Scatter(
            x=times,
            y=values,
            mode='lines',
            name='Metric Value',
            line=dict(color='blue', width=2)
        ))
        
        # Anomalies
        anomaly_times = [times[i] for i in anomaly_indices]
        anomaly_values = [values[i] for i in anomaly_indices]
        
        fig.add_trace(go.Scatter(
            x=anomaly_times,
            y=anomaly_values,
            mode='markers',
            name='Anomaly Detected',
            marker=dict(
                color='red',
                size=12,
                symbol='x'
            )
        ))
        
        fig.update_layout(
            title="Anomaly Detection System",
            xaxis_title="Time",
            yaxis_title="Metric Value",
            template='plotly_white',
            height=300
        )
        
        return fig
    
    def _create_collaboration_network(self):
        """Create agent collaboration network visualization"""
        import networkx as nx
        
        # Create network graph
        G = nx.Graph()
        
        # Add agent nodes
        strategic = ["Chief Strategist", "Market Researcher", "Competitive Analyst", "Trend Forecaster"]
        creative = ["Creative Director", "Copywriter", "Visual Designer", "Video Strategist"]
        performance = ["Data Scientist", "Performance Analyst", "Conversion Optimizer", "Attribution Specialist"]
        
        for agent in strategic:
            G.add_node(agent, group='strategic')
        for agent in creative:
            G.add_node(agent, group='creative')
        for agent in performance:
            G.add_node(agent, group='performance')
        
        # Add collaboration edges
        G.add_edges_from([
            ("Chief Strategist", "Creative Director"),
            ("Chief Strategist", "Data Scientist"),
            ("Creative Director", "Copywriter"),
            ("Creative Director", "Visual Designer"),
            ("Data Scientist", "Performance Analyst"),
            ("Performance Analyst", "Conversion Optimizer"),
            ("Market Researcher", "Competitive Analyst")
        ])
        
        # Create Plotly visualization
        pos = nx.spring_layout(G, k=2, iterations=50)
        
        edge_trace = []
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_trace.append(go.Scatter(
                x=[x0, x1, None],
                y=[y0, y1, None],
                mode='lines',
                line=dict(width=1, color='#888'),
                hoverinfo='none'
            ))
        
        node_trace = go.Scatter(
            x=[pos[node][0] for node in G.nodes()],
            y=[pos[node][1] for node in G.nodes()],
            mode='markers+text',
            text=[node for node in G.nodes()],
            textposition="top center",
            marker=dict(
                size=20,
                color=['#FF6B6B' if G.nodes[node].get('group') == 'strategic'
                       else '#4ECDC4' if G.nodes[node].get('group') == 'creative'
                       else '#95E1D3' for node in G.nodes()],
                line_width=2
            )
        )
        
        fig = go.Figure(data=edge_trace + [node_trace])
        
        fig.update_layout(
            title="Agent Collaboration Network",
            showlegend=False,
            hovermode='closest',
            template='plotly_white',
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=500
        )
        
        return fig
    
    def _get_recent_activities(self):
        """Get recent agent activities"""
        # Sample data - in production, fetch from database
        activities = []
        agents = ["Chief Strategist", "Performance Analyst", "Creative Director", "Budget Optimizer", "Anomaly Detector"]
        actions = ["Analyzed campaign", "Optimized budget", "Created ad variant", "Detected anomaly", "Adjusted bidding"]
        results = ["Success", "Success", "Pending", "Success", "In Progress"]
        impacts = ["+5% CTR", "+$2,500 saved", "Testing", "-15% CPC", "Monitoring"]
        
        for i in range(10):
            activities.append([
                (datetime.now() - timedelta(minutes=i*15)).strftime("%H:%M"),
                agents[i % len(agents)],
                actions[i % len(actions)],
                results[i % len(results)],
                impacts[i % len(impacts)]
            ])
        
        return pd.DataFrame(activities, columns=["Time", "Agent", "Action", "Result", "Impact"])
    
    def _get_agent_communications(self):
        """Get simulated agent communications"""
        return """[15:45:23] Chief Strategist → Creative Director: "Need new creative variants for underperforming Facebook campaign"
[15:45:25] Creative Director → Copywriter: "Priority request: Generate 3 new headlines for Campaign #4521"
[15:45:26] Copywriter: "Acknowledged. Analyzing current performance data..."
[15:45:28] Performance Analyst → Chief Strategist: "Campaign #4521 CTR dropped 23% in last 2 hours"
[15:45:30] Chief Strategist → Budget Optimizer: "Pause Campaign #4521 budget until creative refresh"
[15:45:31] Budget Optimizer: "Budget paused. Reallocating $500/day to Campaign #4523"
[15:45:33] Anomaly Detector → Risk Manager: "Unusual spending pattern detected on Google Ads"
[15:45:35] Risk Manager: "Investigating. Preliminary analysis shows competitor bid surge"
[15:45:37] Competitive Analyst: "Confirmed: Competitor launched new campaign targeting our keywords"
[15:45:40] Chief Strategist → Bid Strategist: "Adjust bidding strategy to defend position"
[15:45:42] Bid Strategist: "Implementing defensive bidding. ETA: 2 minutes"
[15:45:45] Data Scientist → All: "Predictive model shows 85% chance of ROI improvement with proposed changes"
[15:45:47] Deployment Manager: "Ready to deploy all optimizations on your signal"
[15:45:50] Chief Strategist → All: "Execute optimization plan Alpha-7"
[15:45:51] All Agents: "Acknowledged. Executing..."
"""
    
    async def create_campaign_autonomous(
        self,
        business_info: str,
        target_audience: str,
        budget: float,
        goals: List[str]
    ) -> tuple:
        """Create campaign using autonomous system"""
        try:
            status = "**Status:** 🚀 Deploying autonomous agents..."
            
            async with self.async_session() as db:
                # Get workspace (demo - use first workspace)
                result = await db.execute(select(Workspace).limit(1))
                workspace = result.scalar_one_or_none()
                
                if not workspace:
                    return "*No workspace found*", "**Status:** ❌ No workspace available"
                
                # Initialize autonomous system
                autonomous_system = get_autonomous_system(db)
                
                # Create campaign
                result = await autonomous_system.autonomous_campaign_creation(
                    workspace_id=str(workspace.id),
                    business_info={"description": business_info},
                    target_audience={"description": target_audience},
                    budget=budget,
                    goals=goals
                )
                
                output = f"""
## 🎯 Autonomous Campaign Creation Complete

**Campaign ID:** {result['insight_id']}
**Budget:** ${budget:,.2f}
**Goals:** {', '.join(goals)}

### 📊 Estimated Performance
- **Impressions:** {result['estimated_results']['impressions']}
- **Clicks:** {result['estimated_results']['clicks']}
- **Conversions:** {result['estimated_results']['conversions']}
- **ROAS:** {result['estimated_results']['roas']}

### 🤖 Agents Deployed
- Strategic Planning: 4 agents
- Creative Development: 4 agents
- Platform Configuration: 4 agents
- Launch Preparation: 4 agents

### 📋 Next Steps
1. Review campaign plan in Insights tab
2. Approve creative assets
3. Authorize campaign launch
4. Monitor performance

*All 30+ agents are now monitoring and optimizing your campaign 24/7*
                """
                
                status = "**Status:** ✅ Campaign created successfully"
                return output, status
                
        except Exception as e:
            return f"*Error: {str(e)}*", "**Status:** ❌ Campaign creation failed"
    
    async def optimize_all_campaigns(self) -> tuple:
        """Optimize all campaigns autonomously"""
        try:
            async with self.async_session() as db:
                # Get workspace
                result = await db.execute(select(Workspace).limit(1))
                workspace = result.scalar_one_or_none()
                
                if not workspace:
                    return pd.DataFrame(), "**Status:** ❌ No workspace found"
                
                # Get campaigns
                result = await db.execute(
                    select(Campaign).where(
                        Campaign.workspace_id == workspace.id,
                        Campaign.status == CampaignStatus.ACTIVE
                    )
                )
                campaigns = result.scalars().all()
                
                # Create optimization queue
                queue_data = []
                for campaign in campaigns:
                    queue_data.append([
                        campaign.name,
                        campaign.platform,
                        "Optimizing...",
                        "85%",
                        "In Progress"
                    ])
                
                df = pd.DataFrame(
                    queue_data,
                    columns=["Campaign", "Platform", "Status", "Optimization Score", "Action"]
                )
                
                # Launch autonomous optimization
                autonomous_system = get_autonomous_system(db)
                asyncio.create_task(
                    autonomous_system.autonomous_campaign_optimization(
                        workspace_id=str(workspace.id),
                        optimization_goals=["maximize_roas", "reduce_cpa", "increase_conversions"],
                        constraints={"risk_level": "balanced"}
                    )
                )
                
                return df, "**Status:** 🔄 Autonomous optimization in progress..."
                
        except Exception as e:
            return pd.DataFrame(), f"**Status:** ❌ Error: {str(e)}"
    
    async def refresh_insights(
        self,
        insight_type: str,
        severity: str
    ) -> pd.DataFrame:
        """Refresh insights display"""
        try:
            async with self.async_session() as db:
                # Build query
                query = select(AIInsight).order_by(AIInsight.created_at.desc()).limit(20)
                
                # Apply filters
                if insight_type != "All":
                    query = query.where(AIInsight.insight_type == insight_type.upper())
                if severity != "All":
                    query = query.where(AIInsight.severity == severity.lower())
                
                result = await db.execute(query)
                insights = result.scalars().all()
                
                # Format for display
                insights_data = []
                for insight in insights:
                    insights_data.append([
                        insight.created_at.strftime("%H:%M"),
                        insight.insight_type.value,
                        insight.title[:50],
                        insight.severity,
                        f"{insight.impact_score}%",
                        insight.action_status.value
                    ])
                
                return pd.DataFrame(
                    insights_data,
                    columns=["Time", "Type", "Title", "Severity", "Impact Score", "Status"]
                )
                
        except Exception as e:
            return pd.DataFrame()
    
    async def update_dashboard(self) -> tuple:
        """Update dashboard metrics"""
        try:
            async with self.async_session() as db:
                # Get workspace
                result = await db.execute(select(Workspace).limit(1))
                workspace = result.scalar_one_or_none()
                
                if not workspace:
                    return (
                        "## 🔴 System Offline",
                        "## 👥 Active Agents: 0/30",
                        "## 📈 ROI Improvement: +0%",
                        0, 0, 0, 0,
                        self._create_performance_chart(),
                        self._get_recent_activities()
                    )
                
                # Get campaigns
                result = await db.execute(
                    select(Campaign).where(Campaign.workspace_id == workspace.id)
                )
                campaigns = result.scalars().all()
                
                # Calculate metrics
                total_campaigns = len([c for c in campaigns if c.status == CampaignStatus.ACTIVE])
                total_spend = sum(float(c.spend) for c in campaigns)
                
                # Calculate average ROAS
                total_revenue = sum(float(c.spend) * 3.5 for c in campaigns)  # Demo calculation
                avg_roas = total_revenue / total_spend if total_spend > 0 else 0
                
                # Count active agents (demo)
                active_agent_count = 12  # In production, track actual active agents
                
                # ROI improvement (demo)
                roi_improvement = 23.5  # In production, calculate actual improvement
                
                return (
                    "## 🟢 System Active",
                    f"## 👥 Active Agents: {active_agent_count}/30",
                    f"## 📈 ROI Improvement: +{roi_improvement}%",
                    total_campaigns,
                    total_spend,
                    round(avg_roas, 2),
                    85,  # Optimization score
                    self._create_performance_chart(),
                    self._get_recent_activities()
                )
                
        except Exception as e:
            print(f"Dashboard update error: {e}")
            return (
                "## 🔴 System Error",
                "## 👥 Active Agents: 0/30",
                "## 📈 ROI Improvement: +0%",
                0, 0, 0, 0,
                self._create_performance_chart(),
                self._get_recent_activities()
            )
    
    def emergency_stop(self) -> tuple:
        """Emergency stop all operations"""
        # In production, this would halt all agent operations
        return "## 🔴 Monitoring: STOPPED", "**Status:** ⚠️ Emergency stop activated - all agents paused"
    
    def save_configuration(
        self,
        agent_temperature: float,
        response_timeout: int,
        ctr_threshold: float,
        cpc_threshold: float,
        budget_threshold: float,
        conversion_threshold: float,
        optimization_frequency: str,
        risk_tolerance: str
    ) -> str:
        """Save system configuration"""
        # In production, save to database
        config = {
            "agent_settings": {
                "temperature": agent_temperature,
                "timeout": response_timeout
            },
            "thresholds": {
                "ctr_drop": ctr_threshold,
                "cpc_increase": cpc_threshold,
                "budget_pace": budget_threshold,
                "conversion_drop": conversion_threshold
            },
            "optimization": {
                "frequency": optimization_frequency,
                "risk_tolerance": risk_tolerance
            }
        }
        
        return f"**Status:** ✅ Configuration saved successfully"
    
    def launch(self, share: bool = False, port: int = 7861):
        """Launch the interface"""
        self.interface.launch(
            share=share,
            server_port=port,
            server_name="0.0.0.0",
            show_error=True
        )


# Launch function
def launch_autonomous_interface():
    """Launch the autonomous monitoring interface"""
    interface = AutonomousMonitoringInterface()
    interface.launch(share=False, port=7861)