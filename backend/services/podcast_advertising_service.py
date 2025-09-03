"""Podcast Advertising Service.

Provides podcast network identification, sponsorship management, and performance tracking
for legal advertising campaigns.
"""

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

try:
    import aiohttp
    from bs4 import BeautifulSoup
    WEB_SCRAPING_AVAILABLE = True
except ImportError:
    WEB_SCRAPING_AVAILABLE = False

try:
    from core.config import settings
    CONFIG_AVAILABLE = True
except ImportError:
    settings = None
    CONFIG_AVAILABLE = False

logger = logging.getLogger(__name__)


class PodcastAdvertisingService:
    """Service for managing podcast advertising and sponsorship campaigns."""
    
    def __init__(self):
        """Initialize the service."""
        self.base_url = "https://api.podcastadvertising.com" if CONFIG_AVAILABLE else None
        self.api_key = getattr(settings, "PODCAST_API_KEY", None) if settings else None
        
        # Mock podcast database for testing
        self.mock_podcasts = [
            {
                "id": "legal_talk_network",
                "name": "Legal Talk Network - Personal Injury",
                "host": "Jim Adler",
                "category": "legal",
                "audience_size": 15000,
                "demographics": {
                    "age_range": "35-65",
                    "income": "$75k+",
                    "profession": "Legal professionals, potential clients"
                },
                "topics": ["Personal Injury", "Medical Malpractice", "Car Accidents"],
                "sponsorship_cost": 2500.00,
                "contact_info": {
                    "email": "sponsors@legaltalknetwork.com",
                    "media_kit": "https://legaltalknetwork.com/mediakit"
                }
            },
            {
                "id": "lawyer_to_lawyer",
                "name": "Lawyer 2 Lawyer Podcast",
                "host": "Sarah Thompson",
                "category": "legal",
                "audience_size": 8500,
                "demographics": {
                    "age_range": "30-60",
                    "income": "$60k+",
                    "profession": "Legal professionals, business owners"
                },
                "topics": ["General Legal", "Business Law", "Criminal Defense"],
                "sponsorship_cost": 1200.00,
                "interview_opportunities": True,
                "contact_info": {
                    "email": "bookings@lawyer2lawyer.com",
                    "guest_booking": True
                }
            },
            {
                "id": "legal_marketing_show",
                "name": "Legal Marketing Podcast",
                "host": "Mike Johnson",
                "category": "legal_marketing",
                "audience_size": 5200,
                "demographics": {
                    "age_range": "28-55",
                    "income": "$80k+",
                    "profession": "Law firm owners, legal marketers"
                },
                "topics": ["Law Firm Marketing", "Client Development", "Digital Marketing"],
                "sponsorship_cost": 800.00,
                "contact_info": {
                    "email": "sponsors@legalmarketingshow.com",
                    "phone": "+1-555-0123"
                }
            }
        ]
    
    async def identify_podcasts(
        self,
        practice_areas: list[str],
        min_audience: int = 1000,
        location: str | None = None,
        budget_range: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Identify relevant legal podcasts for advertising opportunities.
        
        Args:
            practice_areas: List of legal practice areas to target
            min_audience: Minimum audience size requirement
            location: Geographic preference for local shows
            budget_range: Budget constraints for sponsorships
            
        Returns:
            Dictionary with identified podcasts and opportunities
        """
        try:
            # Filter mock podcasts based on criteria
            filtered_podcasts = []
            
            for podcast in self.mock_podcasts:
                # Check audience size
                if podcast["audience_size"] < min_audience:
                    continue
                
                # Check budget constraints
                if budget_range:
                    min_budget = budget_range.get("min", 0)
                    max_budget = budget_range.get("max", float("inf"))
                    if not (min_budget <= podcast["sponsorship_cost"] <= max_budget):
                        continue
                
                # Check topic relevance
                topic_match = any(
                    area.lower() in [topic.lower() for topic in podcast["topics"]]
                    for area in practice_areas
                )
                
                if topic_match or "legal" in podcast["category"]:
                    # Add relevance score
                    relevance_score = self._calculate_relevance_score(
                        podcast, practice_areas, location
                    )
                    podcast_copy = podcast.copy()
                    podcast_copy["relevance_score"] = relevance_score
                    podcast_copy["match_reasons"] = self._get_match_reasons(
                        podcast, practice_areas
                    )
                    filtered_podcasts.append(podcast_copy)
            
            # Sort by relevance score
            filtered_podcasts.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            # Calculate total reach and recommendations
            total_reach = sum(p["audience_size"] for p in filtered_podcasts)
            estimated_budget = sum(p["sponsorship_cost"] for p in filtered_podcasts[:3])
            
            recommendations = self._generate_recommendations(
                filtered_podcasts, practice_areas, budget_range
            )
            
            return {
                "identified_podcasts": filtered_podcasts,
                "total_opportunities": len(filtered_podcasts),
                "estimated_reach": total_reach,
                "estimated_monthly_budget": estimated_budget,
                "recommendations": recommendations,
                "search_criteria": {
                    "practice_areas": practice_areas,
                    "min_audience": min_audience,
                    "location": location,
                    "budget_range": budget_range
                }
            }
            
        except Exception as e:
            logger.error(f"Error identifying podcasts: {e}")
            raise
    
    async def create_sponsorship_campaign(
        self, campaign_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Create and manage a podcast sponsorship campaign.
        
        Args:
            campaign_data: Campaign configuration and details
            
        Returns:
            Created campaign with tracking and management details
        """
        try:
            # Enhance campaign data with additional details
            enhanced_campaign = {
                **campaign_data,
                "campaign_status": "draft",
                "created_timestamp": datetime.now(UTC).isoformat(),
                "estimated_reach": self._estimate_campaign_reach(campaign_data),
                "performance_tracking": {
                    "tracking_urls": self._generate_tracking_urls(campaign_data),
                    "metrics_to_track": [
                        "impressions",
                        "clicks", 
                        "conversions",
                        "cost_per_lead",
                        "roi"
                    ],
                    "attribution_window": "30_days"
                },
                "content_requirements": {
                    "audio_length": self._get_audio_requirements(campaign_data["type"]),
                    "compliance_notes": [
                        "Include attorney advertising disclaimer",
                        "State bar compliance verification required",
                        "Professional responsibility standards must be met"
                    ],
                    "creative_guidelines": self._get_creative_guidelines(campaign_data)
                },
                "timeline": self._generate_campaign_timeline(campaign_data),
                "budget_breakdown": self._calculate_budget_breakdown(campaign_data)
            }
            
            # Simulate campaign creation in external system
            if self.api_key and self.base_url:
                # Would make actual API call here
                pass
            
            return enhanced_campaign
            
        except Exception as e:
            logger.error(f"Error creating sponsorship campaign: {e}")
            raise
    
    async def manage_host_relationship(
        self, relationship_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Manage relationships with podcast hosts and networks.
        
        Args:
            relationship_data: Host relationship information and actions
            
        Returns:
            Updated relationship management data
        """
        try:
            action = relationship_data.get("action")
            
            if action == "add_contact":
                relationship_data.update({
                    "crm_integration": {
                        "contact_created": True,
                        "lead_score": self._calculate_host_lead_score(relationship_data),
                        "next_action": "send_introduction_email",
                        "priority": "medium"
                    },
                    "communication_plan": {
                        "initial_outreach": "within_24_hours",
                        "follow_up_sequence": [
                            {"days": 3, "action": "follow_up_email"},
                            {"days": 7, "action": "phone_call"},
                            {"days": 14, "action": "final_email"}
                        ]
                    }
                })
            
            elif action == "schedule_outreach":
                relationship_data.update({
                    "outreach_scheduled": True,
                    "email_template": self._get_host_outreach_template(relationship_data),
                    "personalization_data": self._gather_personalization_data(
                        relationship_data
                    ),
                    "success_metrics": {
                        "response_rate_target": "25%",
                        "meeting_booking_rate": "10%",
                        "conversion_to_partnership": "5%"
                    }
                })
            
            elif action == "track_interaction":
                relationship_data.update({
                    "interaction_logged": True,
                    "relationship_stage": self._determine_relationship_stage(
                        relationship_data
                    ),
                    "next_best_action": self._recommend_next_action(relationship_data),
                    "engagement_score": self._calculate_engagement_score(
                        relationship_data
                    )
                })
            
            return relationship_data
            
        except Exception as e:
            logger.error(f"Error managing host relationship: {e}")
            raise
    
    async def track_campaign_roi(
        self, campaign_id: str, metrics_period: str
    ) -> dict[str, Any]:
        """Track ROI and performance metrics for podcast campaigns.
        
        Args:
            campaign_id: Campaign identifier
            metrics_period: Time period for analysis
            
        Returns:
            ROI analysis and performance metrics
        """
        try:
            # Mock performance data - would integrate with analytics systems
            performance_data = {
                "campaign_id": campaign_id,
                "reporting_period": metrics_period,
                "data_sources": [
                    "Google Analytics",
                    "Call tracking system",
                    "CRM conversion data",
                    "Podcast analytics"
                ],
                "attribution_model": "first_touch_with_assisted_conversions",
                "performance_breakdown": {
                    "impressions": {
                        "total": 45000,
                        "unique": 38000,
                        "frequency": 1.18
                    },
                    "engagement": {
                        "completion_rate": "85%",
                        "skip_rate": "15%",
                        "interaction_rate": "12%"
                    },
                    "conversion_funnel": {
                        "website_visits": 320,
                        "consultation_forms": 28,
                        "phone_calls": 18,
                        "consultations_booked": 24,
                        "new_clients": 4
                    }
                },
                "financial_analysis": {
                    "total_spend": 5000.00,
                    "cost_per_impression": 0.111,
                    "cost_per_visit": 15.63,
                    "cost_per_lead": 208.33,
                    "cost_per_client": 1250.00,
                    "revenue_generated": 60000.00,
                    "roi_percentage": 1100.0,
                    "payback_period": "45_days"
                },
                "competitive_benchmarks": {
                    "industry_cpm": 25.00,
                    "our_cpm": 22.22,
                    "industry_ctr": "0.8%",
                    "our_ctr": "1.05%",
                    "performance_vs_industry": "+31% better"
                },
                "recommendations": [
                    {
                        "action": "increase_budget",
                        "reason": "Strong ROI performance indicates opportunity for scaling",
                        "expected_impact": "40% more leads with proportional spend increase"
                    },
                    {
                        "action": "optimize_creative",
                        "reason": "15% skip rate suggests room for improvement",
                        "expected_impact": "5-8% improvement in completion rate"
                    }
                ]
            }
            
            return performance_data
            
        except Exception as e:
            logger.error(f"Error tracking campaign ROI: {e}")
            raise
    
    async def schedule_interviews(
        self, interview_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Schedule and manage podcast interview appearances.
        
        Args:
            interview_data: Interview scheduling and management information
            
        Returns:
            Interview management and booking details
        """
        try:
            # Enhance interview data with booking management
            enhanced_data = {
                **interview_data,
                "booking_management": {
                    "target_shows_analysis": self._analyze_target_shows(
                        interview_data.get("target_shows", [])
                    ),
                    "pitch_customization": self._customize_pitches(interview_data),
                    "calendar_integration": {
                        "availability_synced": True,
                        "booking_link": "https://calendly.com/attorney-interviews",
                        "timezone_handling": "automatic"
                    }
                },
                "preparation_support": {
                    "research_briefings": True,
                    "talking_points_customized": True,
                    "mock_interview_sessions": "available_upon_request",
                    "follow_up_materials": [
                        "Show notes contribution",
                        "Social media assets",
                        "Guest bio and headshot"
                    ]
                },
                "success_tracking": {
                    "interviews_booked": 0,
                    "interviews_completed": 0,
                    "audience_reached": 0,
                    "leads_generated": 0,
                    "brand_mentions": 0
                },
                "relationship_building": {
                    "host_follow_up": "automated",
                    "thank_you_sequence": "enabled",
                    "future_opportunities": "tracked",
                    "referral_requests": "scheduled"
                }
            }
            
            return enhanced_data
            
        except Exception as e:
            logger.error(f"Error scheduling interviews: {e}")
            raise
    
    async def create_audio_content(
        self, content_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Create audio content for podcast advertising and interviews.
        
        Args:
            content_data: Content creation specifications
            
        Returns:
            Created audio content with production details
        """
        try:
            content_type = content_data.get("type")
            
            # Add production details based on content type
            production_specs = {
                "audio_format": "WAV, 44.1kHz, 16-bit",
                "delivery_format": "MP3, 320kbps",
                "noise_floor": "-60dB or lower",
                "peak_levels": "-6dB maximum",
                "compliance_review": True,
                "revision_rounds": 2
            }
            
            if content_type == "ad_script":
                content_data.update({
                    "production_notes": {
                        "voice_talent": "professional_male_attorney_voice",
                        "music": "subtle_professional_background",
                        "sound_effects": "minimal_legal_ambiance",
                        "pacing": "conversational_but_authoritative"
                    },
                    "versions_created": [
                        {"duration": "15s", "format": "pre_roll"},
                        {"duration": "30s", "format": "mid_roll"},
                        {"duration": "60s", "format": "full_spot"}
                    ],
                    **production_specs
                })
            
            elif content_type == "sponsorship_read":
                content_data.update({
                    "host_guidelines": {
                        "read_style": "conversational_endorsement",
                        "personalization_allowed": True,
                        "compliance_requirements": [
                            "Must include attorney disclaimer",
                            "Cannot guarantee specific outcomes"
                        ]
                    },
                    "script_variations": [
                        "Version A: Direct approach",
                        "Version B: Story-based approach", 
                        "Version C: Problem-solution approach"
                    ],
                    **production_specs
                })
            
            elif content_type == "interview_prep":
                content_data.update({
                    "preparation_package": {
                        "one_sheet": "attorney_expertise_summary",
                        "bio_versions": ["50_words", "100_words", "200_words"],
                        "headshots": ["high_res_professional", "casual_professional"],
                        "sample_topics": self._generate_interview_topics(content_data)
                    },
                    "media_training": {
                        "key_messaging": "developed",
                        "soundbites": "prepared",
                        "difficult_questions": "anticipated",
                        "call_to_action": "natural_integration"
                    }
                })
            
            return content_data
            
        except Exception as e:
            logger.error(f"Error creating audio content: {e}")
            raise
    
    async def analyze_performance(
        self,
        analysis_period: str,
        include_competitor_analysis: bool,
        practice_area_focus: str | None,
    ) -> dict[str, Any]:
        """Analyze overall podcast advertising performance and opportunities.
        
        Args:
            analysis_period: Time period for analysis
            include_competitor_analysis: Whether to include competitor data
            practice_area_focus: Specific practice area focus
            
        Returns:
            Comprehensive performance analysis
        """
        try:
            analysis = {
                "analysis_metadata": {
                    "period": analysis_period,
                    "focus_area": practice_area_focus,
                    "competitor_analysis": include_competitor_analysis,
                    "generated_at": datetime.now(UTC).isoformat()
                },
                "market_intelligence": {
                    "total_legal_podcasts": 156,
                    "active_advertisers": 23,
                    "average_sponsorship_cost": 1850.00,
                    "growth_rate": "+12% QoQ",
                    "emerging_opportunities": [
                        "Immigration law podcasts (+45% growth)",
                        "Elder law shows (underserved market)",
                        "Legal tech podcasts (high engagement)"
                    ]
                },
                "performance_trends": {
                    "cost_efficiency": "+15% improvement over last quarter",
                    "audience_quality": "Higher income demographics acquired",
                    "conversion_rates": "+8% improvement in lead quality",
                    "brand_awareness": "+22% unaided recall in target market"
                },
                "optimization_opportunities": [
                    {
                        "opportunity": "Expand to video podcasts",
                        "potential_impact": "+25% reach",
                        "investment_required": "$3,500/month"
                    },
                    {
                        "opportunity": "Interview thought leadership",
                        "potential_impact": "+40% brand authority",
                        "investment_required": "Time commitment only"
                    },
                    {
                        "opportunity": "Podcast network partnerships",
                        "potential_impact": "+60% efficiency",
                        "investment_required": "Relationship building"
                    }
                ],
                "competitive_positioning": {
                    "market_share": "12%",
                    "share_of_voice": "8%",
                    "competitive_advantages": [
                        "Higher conversion rates than average",
                        "Better cost efficiency",
                        "Strong host relationships"
                    ],
                    "areas_for_improvement": [
                        "Expand to more shows",
                        "Increase frequency in top performers",
                        "Develop thought leadership content"
                    ]
                } if include_competitor_analysis else {}
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing performance: {e}")
            raise
    
    def _calculate_relevance_score(
        self, podcast: dict, practice_areas: list[str], location: str | None
    ) -> float:
        """Calculate relevance score for a podcast."""
        score = 0.0
        
        # Topic relevance (40% weight)
        topic_matches = sum(
            1 for area in practice_areas
            if any(area.lower() in topic.lower() for topic in podcast["topics"])
        )
        topic_score = min(topic_matches / len(practice_areas), 1.0) * 40
        score += topic_score
        
        # Audience size (30% weight)
        audience_score = min(podcast["audience_size"] / 20000, 1.0) * 30
        score += audience_score
        
        # Cost efficiency (20% weight)
        cost_per_listener = podcast["sponsorship_cost"] / podcast["audience_size"]
        cost_score = max(0, (0.20 - cost_per_listener) / 0.20) * 20
        score += cost_score
        
        # Additional factors (10% weight)
        if podcast.get("interview_opportunities"):
            score += 5
        if "legal" in podcast["category"]:
            score += 5
        
        return round(score, 2)
    
    def _get_match_reasons(self, podcast: dict, practice_areas: list[str]) -> list[str]:
        """Get reasons why this podcast matches the criteria."""
        reasons = []
        
        # Topic matches
        for area in practice_areas:
            matching_topics = [
                topic for topic in podcast["topics"]
                if area.lower() in topic.lower()
            ]
            if matching_topics:
                reasons.append(f"Covers {area}: {', '.join(matching_topics)}")
        
        # Category match
        if "legal" in podcast["category"]:
            reasons.append("Legal industry focus")
        
        # Special features
        if podcast.get("interview_opportunities"):
            reasons.append("Guest interview opportunities available")
        
        # Audience quality
        if "$75k+" in podcast["demographics"].get("income", ""):
            reasons.append("High-income audience demographic")
        
        return reasons
    
    def _generate_recommendations(
        self,
        podcasts: list[dict],
        practice_areas: list[str],
        budget_range: dict[str, float] | None,
    ) -> list[str]:
        """Generate strategic recommendations."""
        recommendations = []
        
        if not podcasts:
            return ["No suitable podcasts found. Consider expanding criteria."]
        
        # Budget-based recommendations
        if budget_range:
            affordable_count = len([
                p for p in podcasts
                if p["sponsorship_cost"] <= budget_range.get("max", float("inf"))
            ])
            if affordable_count < len(podcasts):
                recommendations.append(
                    f"Consider {affordable_count} podcasts within budget range"
                )
        
        # Top performer recommendation
        if podcasts:
            top_podcast = podcasts[0]
            recommendations.append(
                f"Start with {top_podcast['name']} - highest relevance score"
            )
        
        # Interview opportunities
        interview_shows = [p for p in podcasts if p.get("interview_opportunities")]
        if interview_shows:
            recommendations.append(
                f"Pursue guest appearances on {len(interview_shows)} shows for thought leadership"
            )
        
        # Reach optimization
        total_reach = sum(p["audience_size"] for p in podcasts[:3])
        recommendations.append(
            f"Top 3 shows provide {total_reach:,} combined audience reach"
        )
        
        return recommendations
    
    def _estimate_campaign_reach(self, campaign_data: dict) -> dict[str, Any]:
        """Estimate reach for campaign."""
        campaign_type = campaign_data.get("type", "mid_roll")
        duration_weeks = int(campaign_data.get("duration", "4 weeks").split()[0])
        
        # Base impressions by campaign type
        weekly_impressions = {
            "pre_roll": 2500,
            "mid_roll": 3200,
            "post_roll": 1800,
            "host_read": 2800,
            "full_sponsorship": 4500
        }.get(campaign_type, 2500)
        
        total_impressions = weekly_impressions * duration_weeks
        
        return {
            "estimated_impressions": total_impressions,
            "estimated_unique_listeners": int(total_impressions * 0.85),
            "estimated_completion_rate": "85%",
            "projected_website_visits": int(total_impressions * 0.008),
            "projected_leads": int(total_impressions * 0.0005)
        }
    
    def _generate_tracking_urls(self, campaign_data: dict) -> dict[str, str]:
        """Generate tracking URLs for campaign."""
        campaign_id = campaign_data.get("campaign_id", "unknown")
        
        return {
            "website_landing": f"https://lawfirm.com/podcast-{campaign_id}",
            "consultation_booking": f"https://lawfirm.com/consult?utm_source=podcast&utm_campaign={campaign_id}",
            "phone_tracking": "+1-555-PODCAST",
            "social_media": f"https://social.com/legal?ref=podcast-{campaign_id}"
        }
    
    def _get_audio_requirements(self, campaign_type: str) -> dict[str, Any]:
        """Get audio requirements by campaign type."""
        requirements = {
            "pre_roll": {"duration": "15-20 seconds", "style": "attention_grabbing"},
            "mid_roll": {"duration": "30-60 seconds", "style": "conversational"},
            "post_roll": {"duration": "15-30 seconds", "style": "call_to_action"},
            "host_read": {"duration": "60-90 seconds", "style": "endorsement"},
            "full_sponsorship": {"duration": "multiple_spots", "style": "comprehensive"}
        }
        
        return requirements.get(campaign_type, requirements["mid_roll"])
    
    def _get_creative_guidelines(self, campaign_data: dict) -> list[str]:
        """Get creative guidelines for campaign."""
        return [
            "Professional tone appropriate for legal services",
            "Clear value proposition for potential clients",
            "Compliance with attorney advertising regulations",
            "Natural integration with podcast content",
            "Strong but not aggressive call-to-action",
            "Emphasis on expertise and trustworthiness"
        ]
    
    def _generate_campaign_timeline(self, campaign_data: dict) -> dict[str, str]:
        """Generate campaign timeline."""
        start_date = datetime.now() + timedelta(days=7)
        
        return {
            "campaign_approval": (start_date - timedelta(days=5)).strftime("%Y-%m-%d"),
            "creative_development": (start_date - timedelta(days=3)).strftime("%Y-%m-%d"),
            "campaign_launch": start_date.strftime("%Y-%m-%d"),
            "mid_campaign_review": (start_date + timedelta(days=14)).strftime("%Y-%m-%d"),
            "campaign_completion": (start_date + timedelta(days=28)).strftime("%Y-%m-%d"),
            "final_reporting": (start_date + timedelta(days=35)).strftime("%Y-%m-%d")
        }
    
    def _calculate_budget_breakdown(self, campaign_data: dict) -> dict[str, float]:
        """Calculate budget breakdown for campaign."""
        total_budget = campaign_data.get("budget", 5000.00)
        
        return {
            "media_spend": total_budget * 0.70,
            "creative_production": total_budget * 0.15,
            "tracking_and_analytics": total_budget * 0.10,
            "management_fee": total_budget * 0.05
        }
    
    def _calculate_host_lead_score(self, relationship_data: dict) -> int:
        """Calculate lead score for host relationship."""
        score = 50  # Base score
        
        # Audience size factor
        if "audience_size" in str(relationship_data):
            score += 20
        
        # Interview opportunities
        if "interview" in str(relationship_data).lower():
            score += 15
        
        # Contact quality
        if "email" in str(relationship_data).get("contact_details", {}):
            score += 10
        
        return min(score, 100)
    
    def _get_host_outreach_template(self, relationship_data: dict) -> str:
        """Get personalized host outreach template."""
        host_name = relationship_data.get("host_name", "[Host Name]")
        podcast_name = relationship_data.get("podcast_name", "[Podcast Name]")
        
        return f"""
Subject: Partnership Opportunity - Legal Expertise for {podcast_name}

Dear {host_name},

I hope this message finds you well. I've been following {podcast_name} and am impressed by the valuable content you provide to the legal community.

I represent a respected law firm that specializes in [Practice Areas], and I believe there's a strong alignment between your audience and our services. We're interested in exploring partnership opportunities that could provide value to your listeners while supporting your excellent show.

Specifically, we're interested in:
• Sponsorship opportunities (various formats available)
• Potential guest appearances to share legal insights
• Long-term partnership development

Would you be open to a brief conversation to discuss how we might work together?

Best regards,
[Your Name]
[Law Firm Name]
[Contact Information]
        """.strip()
    
    def _gather_personalization_data(self, relationship_data: dict) -> dict[str, Any]:
        """Gather data for personalizing outreach."""
        return {
            "recent_episodes": "Research last 3 episodes for relevant topics",
            "host_background": "Review LinkedIn and show bio",
            "audience_engagement": "Check social media interaction levels",
            "sponsorship_history": "Identify current and past sponsors",
            "interview_style": "Note conversational approach and topics"
        }
    
    def _determine_relationship_stage(self, relationship_data: dict) -> str:
        """Determine current relationship stage."""
        notes = relationship_data.get("interaction_notes", "").lower()
        
        if "interested" in notes or "yes" in notes:
            return "qualified_prospect"
        elif "maybe" in notes or "considering" in notes:
            return "nurturing_required"
        elif "not interested" in notes or "no" in notes:
            return "not_qualified"
        else:
            return "initial_contact"
    
    def _recommend_next_action(self, relationship_data: dict) -> str:
        """Recommend next best action."""
        stage = self._determine_relationship_stage(relationship_data)
        
        action_map = {
            "qualified_prospect": "Schedule partnership discussion call",
            "nurturing_required": "Send value-add content and follow up in 2 weeks",
            "not_qualified": "Add to long-term nurture sequence",
            "initial_contact": "Send personalized follow-up email"
        }
        
        return action_map.get(stage, "Review interaction notes and plan next step")
    
    def _calculate_engagement_score(self, relationship_data: dict) -> int:
        """Calculate engagement score for relationship."""
        base_score = 30
        
        notes = relationship_data.get("interaction_notes", "").lower()
        
        # Positive indicators
        positive_words = ["interested", "yes", "sounds good", "tell me more"]
        positive_count = sum(1 for word in positive_words if word in notes)
        base_score += positive_count * 15
        
        # Negative indicators
        negative_words = ["not interested", "no", "busy", "not now"]
        negative_count = sum(1 for word in negative_words if word in notes)
        base_score -= negative_count * 10
        
        return max(0, min(base_score, 100))
    
    def _analyze_target_shows(self, target_shows: list[str]) -> dict[str, Any]:
        """Analyze target shows for interview opportunities."""
        if not target_shows:
            return {"analysis": "No specific targets provided"}
        
        return {
            "total_targets": len(target_shows),
            "research_completed": f"0/{len(target_shows)}",
            "contact_info_found": f"0/{len(target_shows)}",
            "outreach_ready": f"0/{len(target_shows)}",
            "next_steps": [
                "Research each target show's format and audience",
                "Identify host contact information",
                "Customize pitch for each show's style",
                "Begin outreach sequence"
            ]
        }
    
    def _customize_pitches(self, interview_data: dict) -> dict[str, str]:
        """Customize pitches for different shows."""
        expertise_areas = interview_data.get("expertise_areas", [])
        attorney_name = interview_data.get("attorney_profile", {}).get("name", "[Attorney Name]")
        
        return {
            "general_pitch": f"Expert legal insights from {attorney_name}",
            "expertise_focus": f"Specializing in {', '.join(expertise_areas)}",
            "value_proposition": "Practical advice your audience can use immediately",
            "unique_angle": "Real-world experience with complex legal matters"
        }
    
    def _generate_interview_topics(self, content_data: dict) -> list[str]:
        """Generate relevant interview topics."""
        base_topics = [
            "Common legal mistakes and how to avoid them",
            "When to hire an attorney vs. handling issues yourself",
            "Understanding your legal rights in various situations",
            "Navigating the legal system effectively"
        ]
        
        # Add expertise-specific topics if available
        expertise = content_data.get("preparation_materials", {}).get("key_talking_points", [])
        for area in expertise:
            if "personal_injury" in area.lower():
                base_topics.append("What to do immediately after an accident")
            elif "family_law" in area.lower():
                base_topics.append("Protecting your interests during divorce")
            elif "criminal" in area.lower():
                base_topics.append("Your rights during police interactions")
        
        return base_topics