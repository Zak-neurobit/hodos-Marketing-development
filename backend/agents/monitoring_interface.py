import gradio as gr
import asyncio
from typing import Dict, List, Any
import json
from datetime import datetime
import pandas as pd

from agents.marketing_crew import MarketingCrew
from core.database import get_db
from models import Campaign, Workspace
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class AIMonitoringInterface:
    """Gradio interface for monitoring AI marketing agents"""
    
    def __init__(self):
        self.crew = MarketingCrew()
        self.interface = self._create_interface()
    
    def _create_interface(self) -> gr.Blocks:
        """Create the Gradio interface"""
        
        with gr.Blocks(title="HODOS AI Agent Monitor", theme=gr.themes.Soft()) as interface:
            gr.Markdown("# 🤖 HODOS AI Marketing Agent Monitor")
            gr.Markdown("Monitor and control AI agents optimizing your marketing campaigns")
            
            with gr.Tabs():
                # Campaign Analysis Tab
                with gr.Tab("Campaign Analysis"):
                    with gr.Row():
                        with gr.Column(scale=1):
                            campaign_id = gr.Textbox(
                                label="Campaign ID",
                                placeholder="Enter campaign ID to analyze"
                            )
                            analyze_btn = gr.Button("🔍 Analyze Campaign", variant="primary")
                        
                        with gr.Column(scale=2):
                            analysis_output = gr.Markdown(
                                label="Analysis Results",
                                value="*Analysis results will appear here*"
                            )
                    
                    # Sample campaign data for testing
                    with gr.Accordion("Sample Campaign Data", open=False):
                        sample_data = gr.JSON(
                            value={
                                "id": "camp_123",
                                "name": "Summer Sale 2025",
                                "platform": "Facebook",
                                "impressions": 150000,
                                "clicks": 4500,
                                "conversions": 225,
                                "spend": 3000,
                                "ctr": 3.0,
                                "cpa": 13.33,
                                "roas": 3.75
                            }
                        )
                        use_sample_btn = gr.Button("Use Sample Data")
                
                # Real-time Monitoring Tab
                with gr.Tab("Real-time Monitoring"):
                    with gr.Row():
                        monitoring_status = gr.Markdown("## 🟢 Monitoring Active")
                        refresh_btn = gr.Button("🔄 Refresh", scale=0)
                    
                    alerts_df = gr.Dataframe(
                        headers=["Campaign", "Alert Type", "Severity", "Message", "Timestamp"],
                        label="Active Alerts",
                        interactive=False
                    )
                    
                    with gr.Row():
                        auto_refresh = gr.Checkbox(label="Auto-refresh (30s)", value=True)
                        clear_alerts_btn = gr.Button("Clear Resolved Alerts", variant="secondary")
                
                # Optimization Planner Tab
                with gr.Tab("Optimization Planner"):
                    with gr.Row():
                        with gr.Column():
                            workspace_stats = gr.JSON(
                                label="Workspace Statistics",
                                value={
                                    "workspace_id": "ws_001",
                                    "total_campaigns": 12,
                                    "total_spend": 45000,
                                    "average_roas": 3.2
                                }
                            )
                            generate_plan_btn = gr.Button("🎯 Generate Optimization Plan", variant="primary")
                        
                        with gr.Column():
                            optimization_plan = gr.Markdown(
                                label="Optimization Plan",
                                value="*Click generate to create optimization plan*"
                            )
                
                # Agent Performance Tab
                with gr.Tab("Agent Performance"):
                    gr.Markdown("## 📊 AI Agent Performance Metrics")
                    
                    with gr.Row():
                        agent_metrics = gr.DataFrame(
                            value=pd.DataFrame({
                                "Agent": ["Campaign Analyst", "Content Optimizer", "Performance Monitor", "Strategy Advisor"],
                                "Tasks Completed": [152, 89, 1247, 43],
                                "Avg Response Time": ["2.3s", "3.1s", "0.8s", "4.5s"],
                                "Success Rate": ["98%", "94%", "99.5%", "91%"]
                            }),
                            label="Agent Performance Stats"
                        )
                    
                    with gr.Row():
                        agent_logs = gr.TextArea(
                            label="Agent Activity Logs",
                            lines=10,
                            max_lines=20,
                            value="[2025-08-08 15:30:00] Campaign Analyst: Completed analysis for campaign 'Summer Sale 2025'\n"
                        )
            
            # Status Bar
            with gr.Row():
                status_message = gr.Markdown("**Status:** Ready")
            
            # Event Handlers
            analyze_btn.click(
                fn=self.analyze_campaign,
                inputs=[campaign_id],
                outputs=[analysis_output, status_message]
            )
            
            use_sample_btn.click(
                fn=lambda data: self.analyze_campaign_data(data),
                inputs=[sample_data],
                outputs=[analysis_output, status_message]
            )
            
            refresh_btn.click(
                fn=self.get_monitoring_alerts,
                outputs=[alerts_df, monitoring_status]
            )
            
            generate_plan_btn.click(
                fn=self.generate_optimization_plan,
                inputs=[workspace_stats],
                outputs=[optimization_plan, status_message]
            )
            
            clear_alerts_btn.click(
                fn=self.clear_resolved_alerts,
                outputs=[alerts_df, status_message]
            )
            
            # Auto-refresh functionality
            # Note: Auto-refresh disabled due to API changes
            # if auto_refresh:
            #     interface.load(
            #         fn=self.get_monitoring_alerts,
            #         outputs=[alerts_df, monitoring_status],
            #         every=30
            #     )
        
        return interface
    
    def analyze_campaign(self, campaign_id: str) -> tuple:
        """Analyze a campaign by ID"""
        try:
            status = "**Status:** 🔄 Analyzing campaign..."
            
            # In real implementation, fetch from database
            # For now, use sample data
            campaign_data = {
                "id": campaign_id,
                "name": f"Campaign {campaign_id}",
                "platform": "Facebook",
                "impressions": 100000,
                "clicks": 3000,
                "conversions": 150,
                "spend": 2000,
                "ctr": 3.0,
                "cpa": 13.33,
                "roas": 3.75
            }
            
            result = self.crew.analyze_campaign(campaign_data)
            
            # Format the results for display
            analysis_text = f"""
## 📊 Campaign Analysis Results

**Campaign:** {campaign_data['name']}  
**Platform:** {campaign_data['platform']}  
**Analysis Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

### Key Metrics
- **Impressions:** {campaign_data['impressions']:,}
- **Clicks:** {campaign_data['clicks']:,}
- **Conversions:** {campaign_data['conversions']:,}
- **Spend:** ${campaign_data['spend']:,.2f}
- **CTR:** {campaign_data['ctr']:.2f}%
- **CPA:** ${campaign_data['cpa']:.2f}
- **ROAS:** {campaign_data['roas']:.2f}x

### AI Analysis

{result.get('analysis_results', 'Analysis in progress...')}
            """
            
            status = "**Status:** ✅ Analysis complete"
            return analysis_text, status
            
        except Exception as e:
            status = f"**Status:** ❌ Error: {str(e)}"
            return "*Analysis failed*", status
    
    def analyze_campaign_data(self, campaign_data: dict) -> tuple:
        """Analyze provided campaign data"""
        try:
            status = "**Status:** 🔄 Analyzing campaign data..."
            result = self.crew.analyze_campaign(campaign_data)
            
            analysis_text = f"""
## 📊 Campaign Analysis Results

**Campaign:** {campaign_data.get('name', 'Unknown')}  
**Platform:** {campaign_data.get('platform', 'Unknown')}  

### AI-Generated Insights

{result.get('analysis_results', 'Analysis in progress...')}
            """
            
            status = "**Status:** ✅ Analysis complete"
            return analysis_text, status
            
        except Exception as e:
            status = f"**Status:** ❌ Error: {str(e)}"
            return "*Analysis failed*", status
    
    def get_monitoring_alerts(self) -> tuple:
        """Get current monitoring alerts"""
        try:
            # Simulate monitoring alerts
            alerts_data = {
                "Campaign": ["Summer Sale 2025", "Back to School", "Holiday Preview"],
                "Alert Type": ["Performance Drop", "Budget Pacing", "High Performance"],
                "Severity": ["High", "Medium", "Info"],
                "Message": [
                    "CTR dropped 25% in last hour",
                    "Campaign will exhaust budget 3 hours early",
                    "ROAS increased 40% - consider scaling"
                ],
                "Timestamp": [
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ]
            }
            
            df = pd.DataFrame(alerts_data)
            status = f"## 🟢 Monitoring Active\n*Last updated: {datetime.now().strftime('%H:%M:%S')}*"
            
            return df, status
            
        except Exception as e:
            return pd.DataFrame(), f"## 🔴 Monitoring Error\n{str(e)}"
    
    def generate_optimization_plan(self, workspace_stats: dict) -> tuple:
        """Generate optimization plan for workspace"""
        try:
            status = "**Status:** 🔄 Generating optimization plan..."
            result = self.crew.generate_optimization_plan(workspace_stats)
            
            plan_text = f"""
## 🎯 AI-Generated Optimization Plan

**Generated at:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Workspace Statistics:**
- Total Campaigns: {workspace_stats.get('total_campaigns', 0)}
- Total Spend: ${workspace_stats.get('total_spend', 0):,.2f}
- Average ROAS: {workspace_stats.get('average_roas', 0):.2f}x

### Optimization Recommendations

{result.get('optimization_plan', 'Generating recommendations...')}
            """
            
            status = "**Status:** ✅ Optimization plan generated"
            return plan_text, status
            
        except Exception as e:
            status = f"**Status:** ❌ Error: {str(e)}"
            return "*Failed to generate plan*", status
    
    def clear_resolved_alerts(self) -> tuple:
        """Clear resolved alerts"""
        # Return empty dataframe and success message
        return pd.DataFrame(columns=["Campaign", "Alert Type", "Severity", "Message", "Timestamp"]), \
               "**Status:** ✅ Resolved alerts cleared"
    
    def launch(self, share: bool = False, port: int = 7860):
        """Launch the Gradio interface"""
        self.interface.launch(
            share=share,
            server_port=port,
            server_name="0.0.0.0"
        )


# Standalone function to launch the interface
def launch_monitoring_interface():
    """Launch the AI monitoring interface"""
    interface = AIMonitoringInterface()
    interface.launch(share=False, port=7860)