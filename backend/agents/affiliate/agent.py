"""Main Affiliate Marketing Agent class."""

from typing import Any, Dict
from .base import AffiliateBaseAgent, AIMessage
from .program_setup import setup_affiliate_program
from .recruitment import recruit_affiliates
from .tracking import track_affiliate_sales
from .commission_calculator import calculate_commissions
from .optimization import optimize_affiliate_performance


class AffiliateMarketingAgent(AffiliateBaseAgent):
    """Ultimate affiliate marketing expert agent with comprehensive program management."""

    def __init__(self, db=None, **kwargs):
        """Initialize the Affiliate Marketing Agent."""
        super().__init__(
            db=db,
            name="affiliate_marketing_agent",
            specialty="Expert Affiliate Marketing and Performance Management",
            tools=[
                setup_affiliate_program,
                recruit_affiliates,
                track_affiliate_sales,
                calculate_commissions,
                optimize_affiliate_performance,
            ],
            **kwargs
        )

    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create expert affiliate marketing response with detailed insights."""
        content = "INCREDIBLY POWERFUL Affiliate Marketing Expert Results:\n\n"
        
        if "program_setup" in results:
            setup = results["program_setup"]
            architecture = setup.get("program_architecture", {})
            content += "Program Setup:\n"
            content += f"   • Commission Framework: {len(architecture.get('commission_framework', {}))}\n"
            content += f"   • Tier System: {len(architecture.get('tier_system', {}))}\n"
            content += f"   • Tracking System: {architecture.get('tracking_system', {}).get('platform', 'N/A')}\n"
            content += f"   • ROI Projection: {setup.get('roi_analysis', {}).get('projected_roi', 'N/A')}\n\n"
        
        if "affiliate_recruitment" in results:
            recruitment = results["affiliate_recruitment"]
            sourcing = recruitment.get("affiliate_sourcing", {})
            content += "Affiliate Recruitment:\n"
            content += f"   • Sourcing Channels: {len(sourcing)}\n"
            content += f"   • Qualification System: {len(recruitment.get('qualification_system', {}))}\n"
            content += f"   • Onboarding Modules: {len(recruitment.get('onboarding_system', {}))}\n"
            content += f"   • Success Projection: {recruitment.get('success_projections', {}).get('expected_affiliates', 'N/A')}\n\n"
        
        if "sales_tracking" in results:
            tracking = results["sales_tracking"]
            performance = tracking.get("performance_tracking", {})
            content += "Sales Tracking:\n"
            content += f"   • Total Revenue Tracked: {performance.get('revenue_tracking', {}).get('total_revenue', 0)}\n"
            
            # Safe access to top performer
            top_performers = tracking.get("affiliate_rankings", {}).get("top_performers", [])
            top_performer_name = "N/A"
            if top_performers and len(top_performers) > 0:
                top_performer_name = top_performers[0].get("name", "N/A")
            content += f"   • Top Performer: {top_performer_name}\n"
            
            content += f"   • Conversion Rate: {performance.get('conversion_analysis', {}).get('overall_conversion_rate', 'N/A')}%\n"
            content += f"   • Fraud Detection: {len(tracking.get('fraud_detection', {}).get('suspicious_activity_alerts', []))}\n\n"
        
        if "commission_calculation" in results:
            commissions = results["commission_calculation"]
            base_calc = commissions.get("base_calculations", {})
            content += "Commission Calculations:\n"
            content += f"   • Total Commissions: {base_calc.get('standard_commissions', {}).get('total_commissions', '$0')}\n"
            content += f"   • Tier Bonuses: {base_calc.get('tiered_bonuses', {}).get('total_bonuses', '$0')}\n"
            content += f"   • Volume Adjustments: {base_calc.get('volume_discounts', {}).get('total_volume_adjustments', '$0')}\n"
            content += f"   • Payment Optimization: {commissions.get('payment_optimization', {}).get('scheduling_optimized', 'N/A')}\n\n"
        
        if "performance_optimization" in results:
            optimization = results["performance_optimization"]
            analysis = optimization.get("performance_analysis", {})
            content += "Performance Optimization:\n"
            content += f"   • Performance Grade: {analysis.get('current_performance_audit', {}).get('performance_grade', 'N/A')}\n"
            content += f"   • Improvement Strategies: {len(optimization.get('improvement_strategies', {}))}\n"
            content += f"   • AI Insights: {len(optimization.get('ai_optimization', {}))}\n"
            content += f"   • ROI Projection: {optimization.get('roi_projections', {}).get('projected_roi', 'N/A')}\n\n"
        
        # Add expert insights and next steps
        content += "EXPERT INSIGHTS:\n"
        content += "• Affiliate programs with tier systems see 40% better retention\n"
        content += "• AI-driven personalization increases conversion rates by 25%\n"
        content += "• Top 10% of affiliates typically generate 60% of total revenue\n\n"
        
        content += "RECOMMENDED NEXT STEPS:\n"
        content += "1. Implement tier-based commission structures\n"
        content += "2. Launch targeted affiliate recruitment campaigns\n"
        content += "3. Set up advanced tracking and attribution systems\n"
        content += "4. Deploy AI-powered performance optimization\n"
        content += "5. Monitor KPIs and continuously optimize\n"
        
        return AIMessage(content=content)

    async def process_request(self, request: str, context: Dict[str, Any] = None) -> AIMessage:
        """Process affiliate marketing request with expert analysis."""
        if context is None:
            context = {}
            
        # Determine the type of request and route appropriately
        request_lower = request.lower()
        
        try:
            if "setup" in request_lower or "create program" in request_lower:
                # Handle program setup requests
                results = {"program_setup": setup_affiliate_program(request)}
                return self._create_final_response(context, results)
                
            elif "recruit" in request_lower or "find affiliates" in request_lower:
                # Handle recruitment requests
                results = {"affiliate_recruitment": recruit_affiliates(request)}
                return self._create_final_response(context, results)
                
            elif "track" in request_lower or "analytics" in request_lower:
                # Handle tracking requests
                results = {"sales_tracking": track_affiliate_sales(request)}
                return self._create_final_response(context, results)
                
            elif "commission" in request_lower or "calculate" in request_lower:
                # Handle commission calculation requests
                results = {"commission_calculation": calculate_commissions(request)}
                return self._create_final_response(context, results)
                
            elif "optimize" in request_lower or "improve" in request_lower:
                # Handle optimization requests
                results = {"performance_optimization": optimize_affiliate_performance(request)}
                return self._create_final_response(context, results)
                
            else:
                # General affiliate marketing guidance
                return AIMessage(
                    content="""AFFILIATE MARKETING EXPERT GUIDANCE:

I can help you with comprehensive affiliate marketing solutions:

PROGRAM SETUP:
• Design commission structures and tier systems
• Configure tracking and attribution systems
• Create compliance frameworks
• Build payment infrastructure

AFFILIATE RECRUITMENT:
• Source high-quality affiliates across channels
• Design qualification and onboarding processes  
• Create recruitment campaigns and incentives
• Build relationship management systems

SALES TRACKING:
• Monitor performance with advanced analytics
• Track attribution and customer journeys
• Implement fraud detection systems
• Generate comprehensive reports

COMMISSION MANAGEMENT:
• Calculate complex commission structures
• Handle multi-tier and performance bonuses
• Manage tax compliance and payments
• Optimize payout schedules

PERFORMANCE OPTIMIZATION:
• AI-driven performance analysis
• Personalized improvement strategies
• Training and development programs
• Technology and tool optimization

Please specify what aspect of affiliate marketing you'd like help with, or provide data for analysis."""
                )
                
        except Exception as e:
            return AIMessage(
                content=f"Error processing affiliate marketing request: {str(e)}\n\n"
                       "Please ensure your request includes proper JSON formatting for data analysis, "
                       "or ask for general affiliate marketing guidance."
            )