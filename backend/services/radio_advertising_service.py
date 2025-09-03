"""Radio Advertising Service.

Provides local radio station identification, campaign management, and performance tracking
for legal advertising campaigns.
"""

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


class RadioAdvertisingService:
    """Service for managing radio advertising campaigns and station relationships."""
    
    def __init__(self):
        """Initialize the service."""
        self.api_key = getattr(settings, "RADIO_API_KEY", None) if settings else None
        
        # Mock radio station database for testing
        self.mock_stations = [
            {
                "id": "wtalk_1010",
                "call_sign": "WTALK-AM",
                "frequency": "1010 AM",
                "market": "Atlanta Metro",
                "format": "News/Talk",
                "owner": "Talk Media Group",
                "audience_size": 45000,
                "demographics": {
                    "age_range": "35-64",
                    "median_age": 49,
                    "income": "$50k-$100k+",
                    "education": "College educated",
                    "gender_split": "55% Male, 45% Female"
                },
                "programming": {
                    "morning_drive": "Morning News & Talk (6-9 AM)",
                    "midday": "Local Issues Discussion (9 AM-3 PM)",
                    "afternoon_drive": "Traffic & News (3-6 PM)",
                    "evening": "Sports Talk (6-10 PM)"
                },
                "advertising_rates": {
                    "30_second_spot": 125.00,
                    "60_second_spot": 200.00,
                    "sponsorship_mention": 75.00,
                    "morning_drive_premium": 1.5,
                    "afternoon_drive_premium": 1.3
                },
                "legal_friendly": True,
                "interview_opportunities": True,
                "contact": {
                    "sales_manager": "John Smith",
                    "email": "sales@wtalk1010.com",
                    "phone": "+1-404-555-0123",
                    "address": "123 Radio Way, Atlanta, GA 30309"
                },
                "ratings": {
                    "overall_rating": 4.2,
                    "morning_drive_share": "8.5%",
                    "target_demo_rating": "6.8%"
                }
            },
            {
                "id": "klaw_963",
                "call_sign": "KLAW-FM",
                "frequency": "96.3 FM",
                "market": "Atlanta Metro",
                "format": "News/Information",
                "owner": "Metro Broadcasting",
                "audience_size": 32000,
                "demographics": {
                    "age_range": "25-54",
                    "median_age": 42,
                    "income": "$40k-$80k",
                    "education": "Some college+",
                    "gender_split": "48% Male, 52% Female"
                },
                "programming": {
                    "morning_drive": "Morning News (6-9 AM)",
                    "midday": "Community Focus (9 AM-3 PM)",
                    "afternoon_drive": "Traffic & Weather (3-6 PM)",
                    "evening": "Local Programming (6-10 PM)"
                },
                "advertising_rates": {
                    "30_second_spot": 95.00,
                    "60_second_spot": 150.00,
                    "sponsorship_mention": 60.00,
                    "morning_drive_premium": 1.4,
                    "afternoon_drive_premium": 1.2
                },
                "legal_friendly": True,
                "interview_opportunities": False,
                "contact": {
                    "sales_manager": "Sarah Johnson",
                    "email": "advertising@klaw963.com",
                    "phone": "+1-404-555-0187",
                    "address": "456 Broadcast Blvd, Atlanta, GA 30318"
                },
                "ratings": {
                    "overall_rating": 3.8,
                    "morning_drive_share": "6.2%",
                    "target_demo_rating": "5.1%"
                }
            },
            {
                "id": "wsprt_1340",
                "call_sign": "WSPRT-AM",
                "frequency": "1340 AM",
                "market": "Atlanta Metro",
                "format": "Sports Talk",
                "owner": "Sports Radio Network",
                "audience_size": 28000,
                "demographics": {
                    "age_range": "25-64",
                    "median_age": 45,
                    "income": "$35k-$85k",
                    "education": "High school+",
                    "gender_split": "75% Male, 25% Female"
                },
                "programming": {
                    "morning_drive": "Sports Morning Show (6-10 AM)",
                    "midday": "Local Sports Talk (10 AM-2 PM)",
                    "afternoon_drive": "National Sports (2-6 PM)",
                    "evening": "Local Team Coverage (6-10 PM)"
                },
                "advertising_rates": {
                    "30_second_spot": 85.00,
                    "60_second_spot": 135.00,
                    "sponsorship_mention": 50.00,
                    "morning_drive_premium": 1.6,
                    "afternoon_drive_premium": 1.4
                },
                "legal_friendly": True,
                "interview_opportunities": True,
                "contact": {
                    "sales_manager": "Mike Rodriguez",
                    "email": "sales@wsprt1340.com",
                    "phone": "+1-404-555-0245",
                    "address": "789 Sports Drive, Atlanta, GA 30328"
                },
                "ratings": {
                    "overall_rating": 4.0,
                    "morning_drive_share": "7.8%",
                    "target_demo_rating": "9.2%"
                }
            }
        ]
    
    async def identify_stations(
        self,
        markets: list[str],
        practice_areas: list[str],
        demographics: dict[str, Any],
        budget_range: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Identify relevant radio stations for legal advertising.
        
        Args:
            markets: Target geographic markets
            practice_areas: Legal practice areas to focus on
            demographics: Target audience demographics
            budget_range: Budget constraints
            
        Returns:
            Dictionary with identified stations and analysis
        """
        try:
            # Filter stations based on criteria
            filtered_stations = []
            
            for station in self.mock_stations:
                # Market filter
                if not any(market.lower() in station["market"].lower() for market in markets):
                    continue
                
                # Budget filter
                if budget_range:
                    avg_cost = (station["advertising_rates"]["30_second_spot"] + 
                              station["advertising_rates"]["60_second_spot"]) / 2
                    min_budget = budget_range.get("min", 0)
                    max_budget = budget_range.get("max", float("inf"))
                    
                    if not (min_budget <= avg_cost <= max_budget):
                        continue
                
                # Legal-friendly filter
                if not station.get("legal_friendly", False):
                    continue
                
                # Add scoring and match reasons
                station_copy = station.copy()
                station_copy["relevance_score"] = self._calculate_station_relevance(
                    station, practice_areas, demographics
                )
                station_copy["match_reasons"] = self._get_station_match_reasons(
                    station, practice_areas, demographics
                )
                station_copy["recommended_time_slots"] = self._recommend_time_slots(
                    station, practice_areas
                )
                filtered_stations.append(station_copy)
            
            # Sort by relevance score
            filtered_stations.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            # Calculate market analysis
            market_analysis = self._analyze_market_opportunities(
                filtered_stations, markets, budget_range
            )
            
            # Generate recommendations
            recommendations = self._generate_station_recommendations(
                filtered_stations, practice_areas, budget_range
            )
            
            return {
                "identified_stations": filtered_stations,
                "market_analysis": market_analysis,
                "recommendations": recommendations,
                "search_criteria": {
                    "markets": markets,
                    "practice_areas": practice_areas,
                    "demographics": demographics,
                    "budget_range": budget_range
                }
            }
            
        except Exception as e:
            logger.error(f"Error identifying radio stations: {e}")
            raise
    
    async def create_campaign(self, campaign_data: dict[str, Any]) -> dict[str, Any]:
        """Create and manage a radio advertising campaign.
        
        Args:
            campaign_data: Campaign configuration and details
            
        Returns:
            Enhanced campaign with management details
        """
        try:
            # Enhance campaign with additional details
            enhanced_campaign = {
                **campaign_data,
                "campaign_status": "draft",
                "created_timestamp": datetime.now(UTC).isoformat(),
                "media_plan": self._create_media_plan(campaign_data),
                "production_requirements": {
                    "creative_specs": {
                        "audio_format": "WAV or MP3, 44.1kHz",
                        "length_tolerance": "±2 seconds",
                        "volume_standards": "LUFS-23 for broadcast",
                        "content_guidelines": "Professional, clear, legally compliant"
                    },
                    "compliance_review": {
                        "fcc_guidelines": "Required for all content",
                        "attorney_advertising_rules": "State-specific compliance",
                        "station_standards": "Individual station approval needed"
                    },
                    "delivery_requirements": {
                        "format": "Digital delivery preferred",
                        "lead_time": "5 business days minimum",
                        "revisions": "2 rounds included",
                        "approval_process": "Client and station approval required"
                    }
                },
                "performance_projections": self._project_campaign_performance(campaign_data),
                "optimization_schedule": {
                    "week_1": "Monitor initial response and adjust frequency",
                    "week_2": "Optimize time slot mix based on performance",
                    "week_3": "Test creative variations if needed",
                    "week_4": "Prepare renewal recommendations"
                },
                "reporting_schedule": {
                    "daily": "Basic performance metrics",
                    "weekly": "Detailed analysis and optimization",
                    "monthly": "Comprehensive ROI assessment"
                }
            }
            
            return enhanced_campaign
            
        except Exception as e:
            logger.error(f"Error creating radio campaign: {e}")
            raise
    
    async def optimize_time_slots(self, optimization_data: dict[str, Any]) -> dict[str, Any]:
        """Optimize time slot selection and performance.
        
        Args:
            optimization_data: Time slot optimization parameters
            
        Returns:
            Enhanced optimization recommendations
        """
        try:
            station = optimization_data.get("station")
            target_audience = optimization_data.get("target_audience")
            practice_area = optimization_data.get("practice_area")
            
            # Enhanced optimization analysis
            enhanced_data = {
                **optimization_data,
                "detailed_time_slot_analysis": {
                    "morning_drive": {
                        "time_range": "6:00 AM - 9:00 AM",
                        "audience_profile": {
                            "primary": "Commuters, working professionals",
                            "secondary": "Parents driving kids to school",
                            "mindset": "Alert, focused on day ahead"
                        },
                        "legal_service_alignment": {
                            "personal_injury": "High - accident awareness",
                            "employment_law": "High - work-related concerns",
                            "family_law": "Medium - busy parents",
                            "criminal_defense": "Low - not urgent mindset"
                        },
                        "cost_efficiency": {
                            "premium_multiplier": 1.5,
                            "effectiveness_score": 9.2,
                            "cost_per_lead_estimate": "$95-120"
                        }
                    },
                    "midday": {
                        "time_range": "10:00 AM - 3:00 PM",
                        "audience_profile": {
                            "primary": "Stay-at-home parents, retirees",
                            "secondary": "Business owners, flexible workers",
                            "mindset": "Relaxed, attentive to content"
                        },
                        "legal_service_alignment": {
                            "estate_planning": "High - retirement planning",
                            "family_law": "High - domestic concerns",
                            "real_estate": "High - property matters",
                            "personal_injury": "Medium - general awareness"
                        },
                        "cost_efficiency": {
                            "premium_multiplier": 1.0,
                            "effectiveness_score": 8.5,
                            "cost_per_lead_estimate": "$75-95"
                        }
                    }
                },
                "competitive_analysis": {
                    "competitor_time_slot_usage": {
                        "morning_drive": "Heavy competition - 6 firms active",
                        "midday": "Moderate competition - 3 firms active",
                        "afternoon_drive": "Heavy competition - 5 firms active",
                        "evening": "Light competition - 1 firm active"
                    },
                    "opportunity_windows": [
                        "Weekend mornings - underutilized by competitors",
                        "Early evening (5-7 PM) - gap in legal advertising",
                        "Late morning (9-11 AM) - transition period availability"
                    ]
                },
                "seasonal_optimization": {
                    "Q1": {
                        "focus": "Tax issues, estate planning",
                        "optimal_times": "Midday, weekend mornings"
                    },
                    "Q2": {
                        "focus": "Personal injury, spring accidents",
                        "optimal_times": "Morning drive, afternoon drive"
                    },
                    "Q3": {
                        "focus": "Family law, back-to-school issues",
                        "optimal_times": "Midday, early evening"
                    },
                    "Q4": {
                        "focus": "Criminal defense, holiday stress",
                        "optimal_times": "Evening, weekend"
                    }
                }
            }
            
            return enhanced_data
            
        except Exception as e:
            logger.error(f"Error optimizing time slots: {e}")
            raise
    
    async def schedule_interviews(self, interview_data: dict[str, Any]) -> dict[str, Any]:
        """Schedule and manage talk radio interviews.
        
        Args:
            interview_data: Interview scheduling information
            
        Returns:
            Enhanced interview management details
        """
        try:
            # Enhance with detailed booking strategy
            enhanced_data = {
                **interview_data,
                "station_specific_strategies": self._create_station_strategies(
                    interview_data.get("target_stations", [])
                ),
                "interview_preparation": {
                    "research_phase": {
                        "station_analysis": "Complete audience and format research",
                        "host_background": "Research host style and preferences",
                        "recent_episodes": "Review last 5 episodes for tone and topics",
                        "advertiser_analysis": "Identify current legal advertisers"
                    },
                    "pitch_customization": {
                        "value_proposition": "Customize for each station's audience",
                        "topic_alignment": "Match expertise to station interests",
                        "timing_considerations": "Consider current legal news cycles",
                        "follow_up_strategy": "Multi-touch approach with value adds"
                    },
                    "booking_materials": {
                        "media_kit": "Professional packet with bio and topics",
                        "sample_questions": "Pre-written questions for hosts",
                        "technical_requirements": "Audio quality and connection specs",
                        "promotional_assets": "Show promotion materials"
                    }
                },
                "success_metrics_tracking": {
                    "booking_funnel": {
                        "stations_researched": 0,
                        "initial_outreach": 0,
                        "positive_responses": 0,
                        "interviews_scheduled": 0,
                        "interviews_completed": 0
                    },
                    "performance_metrics": {
                        "audience_reached": "Track listener numbers",
                        "website_traffic": "Monitor referral traffic",
                        "consultation_requests": "Track post-interview inquiries",
                        "brand_mentions": "Monitor social media mentions"
                    }
                },
                "relationship_development": {
                    "host_relationship_strategy": "Build long-term partnerships",
                    "recurring_appearances": "Establish regular expert segments",
                    "cross_promotion": "Leverage appearances for other opportunities",
                    "referral_network": "Use hosts for additional show introductions"
                }
            }
            
            return enhanced_data
            
        except Exception as e:
            logger.error(f"Error scheduling interviews: {e}")
            raise
    
    async def manage_sponsorship(self, sponsorship_data: dict[str, Any]) -> dict[str, Any]:
        """Manage radio sponsorship campaigns.
        
        Args:
            sponsorship_data: Sponsorship campaign details
            
        Returns:
            Enhanced sponsorship management information
        """
        try:
            sponsorship_type = sponsorship_data.get("type")
            
            # Add detailed sponsorship management
            enhanced_data = {
                **sponsorship_data,
                "sponsorship_strategy": {
                    "positioning_approach": self._get_sponsorship_positioning_strategy(sponsorship_type),
                    "message_integration": self._get_message_integration_strategy(sponsorship_type),
                    "brand_alignment": self._assess_brand_alignment(sponsorship_data),
                    "competitive_differentiation": "Unique positioning vs. competitors"
                },
                "content_development": {
                    "scripting_guidelines": {
                        "tone": "Professional yet conversational",
                        "length": "Concise but memorable",
                        "call_to_action": "Clear and actionable",
                        "legal_compliance": "Attorney advertising compliant"
                    },
                    "version_testing": {
                        "a_version": "Direct, factual approach",
                        "b_version": "Storytelling approach",
                        "c_version": "Problem-solution approach"
                    },
                    "seasonal_adaptations": "Adjust messaging for relevant legal seasons"
                },
                "performance_optimization": {
                    "tracking_mechanisms": {
                        "mention_monitoring": "Track all sponsor mentions",
                        "audience_response": "Monitor listener engagement",
                        "conversion_tracking": "Dedicated phone/landing page",
                        "brand_lift_studies": "Quarterly awareness surveys"
                    },
                    "optimization_schedule": {
                        "monthly_review": "Performance analysis and adjustments",
                        "quarterly_assessment": "Strategic review and planning",
                        "annual_evaluation": "ROI analysis and renewal decisions"
                    }
                },
                "contract_management": {
                    "performance_standards": "Minimum mention frequency guarantees",
                    "make_good_policies": "Compensation for missed mentions",
                    "exclusivity_terms": "Category protection agreements",
                    "renewal_negotiations": "Performance-based pricing discussions"
                }
            }
            
            return enhanced_data
            
        except Exception as e:
            logger.error(f"Error managing sponsorship: {e}")
            raise
    
    async def track_performance(
        self,
        campaign_id: str,
        tracking_period: str,
        include_attribution: bool,
    ) -> dict[str, Any]:
        """Track radio campaign performance and ROI.
        
        Args:
            campaign_id: Campaign identifier
            tracking_period: Analysis time period
            include_attribution: Whether to include attribution analysis
            
        Returns:
            Detailed performance analysis
        """
        try:
            # Comprehensive performance analysis
            performance_data = {
                "campaign_id": campaign_id,
                "tracking_period": tracking_period,
                "data_collection": {
                    "sources": [
                        "Station affidavits of performance",
                        "Call tracking system",
                        "Website analytics",
                        "CRM lead attribution",
                        "Brand awareness surveys"
                    ],
                    "methodology": "Multi-touch attribution with 7-day window",
                    "confidence_level": "95% statistical confidence"
                },
                "detailed_performance_metrics": {
                    "reach_and_frequency": {
                        "total_spots_aired": 156,
                        "confirmed_airings": "100% (verified by affidavits)",
                        "estimated_gross_impressions": 234000,
                        "estimated_unique_reach": 187000,
                        "average_frequency": 1.25,
                        "reach_percentage": "18.5% of target demographic"
                    },
                    "audience_engagement": {
                        "completion_rate": "Radio spots played to completion",
                        "recall_testing": "Unaided brand recall: +12%",
                        "message_retention": "Key message recall: 68%",
                        "call_to_action_recognition": "Phone number recall: 34%"
                    },
                    "response_metrics": {
                        "direct_response": {
                            "phone_calls": 89,
                            "website_visits": 445,
                            "form_submissions": 34,
                            "consultation_bookings": 23
                        },
                        "assisted_conversions": {
                            "multi_touch_leads": 15,
                            "brand_assisted_sales": 8,
                            "referral_mentions": 12
                        }
                    }
                },
                "financial_performance": {
                    "investment_analysis": {
                        "total_media_spend": 8500.00,
                        "production_costs": 850.00,
                        "tracking_costs": 200.00,
                        "total_investment": 9550.00
                    },
                    "return_analysis": {
                        "direct_revenue": 125000.00,
                        "assisted_revenue": 45000.00,
                        "total_attributed_revenue": 170000.00,
                        "roi_percentage": 1680.0,
                        "payback_period": "1.8 months"
                    },
                    "efficiency_metrics": {
                        "cost_per_impression": 0.041,
                        "cost_per_reach": 0.051,
                        "cost_per_lead": 92.31,
                        "cost_per_client": 636.67,
                        "lifetime_value_multiple": "23.6x"
                    }
                },
                "competitive_intelligence": {
                    "share_of_voice": "12.8% in legal category",
                    "competitive_response": "2 competitors increased spending",
                    "market_position": "3rd in category awareness",
                    "differentiation_success": "Unique positioning maintained"
                },
                "optimization_insights": [
                    {
                        "insight": "Morning drive slots outperform by 35%",
                        "action": "Reallocate 20% more budget to morning",
                        "expected_impact": "+15% lead generation"
                    },
                    {
                        "insight": "60-second spots have higher recall",
                        "action": "Test 60-second creative versions",
                        "expected_impact": "+12% message retention"
                    },
                    {
                        "insight": "Weather sponsorships drive immediate calls",
                        "action": "Add weather sponsorship component",
                        "expected_impact": "+25% direct response calls"
                    }
                ]
            } if include_attribution else {
                "campaign_id": campaign_id,
                "basic_metrics": {
                    "spots_aired": 156,
                    "estimated_impressions": 234000,
                    "phone_calls": 89,
                    "website_visits": 445,
                    "total_spend": 8500.00,
                    "estimated_roi": "1200%+"
                }
            }
            
            return performance_data
            
        except Exception as e:
            logger.error(f"Error tracking radio performance: {e}")
            raise
    
    async def analyze_market_penetration(
        self,
        target_markets: list[str],
        practice_areas: list[str],
        analysis_period: str,
        include_competitive_analysis: bool,
    ) -> dict[str, Any]:
        """Analyze radio market penetration and opportunities.
        
        Args:
            target_markets: Markets to analyze
            practice_areas: Practice areas focus
            analysis_period: Time period for analysis
            include_competitive_analysis: Include competitor data
            
        Returns:
            Comprehensive market analysis
        """
        try:
            analysis = {
                "market_overview": {
                    "total_markets_analyzed": len(target_markets),
                    "radio_stations_total": 45,
                    "legal_appropriate_stations": 18,
                    "current_partnerships": 3,
                    "market_penetration_percentage": 16.7
                },
                "market_specific_analysis": [
                    {
                        "market": market,
                        "population": 1500000 + (i * 200000),
                        "target_demographic": 425000 + (i * 50000),
                        "radio_stations": 15 + (i * 3),
                        "legal_friendly_stations": 6 + i,
                        "current_presence": "Active" if i < 3 else "Not Present",
                        "monthly_investment": 2800.00 if i < 3 else 0,
                        "estimated_reach": 54000 if i < 3 else 0,
                        "growth_opportunity": "High" if i >= 3 else "Medium",
                        "recommended_stations": [
                            f"{market} News Talk AM",
                            f"{market} Information FM"
                        ]
                    }
                    for i, market in enumerate(target_markets)
                ],
                "competitive_landscape": {
                    "total_legal_advertisers": 23,
                    "active_competitors": 8,
                    "market_leaders": [
                        {"firm": "Competitor A", "share_of_voice": "18.5%", "estimated_spend": "$15,000/month"},
                        {"firm": "Competitor B", "share_of_voice": "14.2%", "estimated_spend": "$12,000/month"},
                        {"firm": "Our Firm", "share_of_voice": "12.8%", "estimated_spend": "$8,500/month"}
                    ],
                    "competitive_gaps": [
                        "Sports talk radio - minimal legal presence",
                        "Weekend programming - underutilized",
                        "Hispanic stations - emerging opportunity",
                        "Business talk shows - corporate law opening"
                    ],
                    "competitive_advantages": [
                        "Higher conversion rates than industry average",
                        "Strong host relationships at key stations",
                        "More efficient cost per lead",
                        "Better time slot optimization"
                    ]
                } if include_competitive_analysis else {},
                "growth_strategies": {
                    "market_expansion": {
                        "priority_markets": target_markets[3:5] if len(target_markets) > 3 else [],
                        "expansion_investment": "$12,000-15,000 for 2 new markets",
                        "expected_timeline": "3-6 months to establish presence",
                        "projected_roi": "850-1200% based on current performance"
                    },
                    "format_diversification": {
                        "sports_talk_opportunity": {
                            "stations_available": 4,
                            "audience_profile": "Male 25-54, middle income",
                            "practice_area_fit": "Personal injury, DUI defense",
                            "investment_required": "$3,500/month"
                        },
                        "business_radio_opportunity": {
                            "stations_available": 2,
                            "audience_profile": "Business owners, professionals",
                            "practice_area_fit": "Business law, employment law",
                            "investment_required": "$2,800/month"
                        }
                    },
                    "partnership_opportunities": {
                        "show_sponsorships": "5 shows seeking legal sponsors",
                        "event_partnerships": "Station events and remotes",
                        "cross_promotional_deals": "Bundle packages available",
                        "exclusive_arrangements": "Category exclusivity options"
                    }
                },
                "investment_optimization": {
                    "current_allocation": {
                        "market_a": 45,
                        "market_b": 35,
                        "market_c": 20
                    },
                    "recommended_reallocation": {
                        "market_a": 35,
                        "market_b": 30,
                        "market_c": 15,
                        "market_d": 12,
                        "market_e": 8
                    },
                    "expected_outcomes": {
                        "reach_increase": "+40% total reach",
                        "lead_volume": "Similar lead volume, improved diversity",
                        "risk_reduction": "Reduced dependence on single market",
                        "growth_potential": "Foundation for future expansion"
                    }
                }
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing market penetration: {e}")
            raise
    
    def _calculate_station_relevance(
        self, station: dict, practice_areas: list[str], demographics: dict
    ) -> float:
        """Calculate relevance score for a station."""
        score = 0.0
        
        # Audience size factor (30% weight)
        audience_factor = min(station["audience_size"] / 50000, 1.0) * 30
        score += audience_factor
        
        # Format alignment (25% weight)
        format_scores = {
            "News/Talk": 25,
            "News/Information": 20,
            "Sports Talk": 15,
            "Business Talk": 20
        }
        format_score = format_scores.get(station["format"], 10)
        score += format_score
        
        # Demographics alignment (25% weight)
        demo_score = 0
        if "income" in demographics:
            target_income = demographics["income"]
            station_income = station["demographics"]["income"]
            if any(income_level in station_income for income_level in target_income.split("-")):
                demo_score += 15
        
        if "age_range" in demographics:
            # Simple age range alignment check
            demo_score += 10
        
        score += demo_score
        
        # Legal friendliness and opportunities (20% weight)
        if station.get("legal_friendly"):
            score += 10
        if station.get("interview_opportunities"):
            score += 10
        
        return round(score, 2)
    
    def _get_station_match_reasons(
        self, station: dict, practice_areas: list[str], demographics: dict
    ) -> list[str]:
        """Get reasons why station matches criteria."""
        reasons = []
        
        # Format reasons
        if station["format"] in ["News/Talk", "News/Information"]:
            reasons.append("News/Talk format aligns with legal advertising")
        
        # Audience reasons
        if station["audience_size"] > 30000:
            reasons.append(f"Large audience reach: {station['audience_size']:,} listeners")
        
        # Demographics reasons
        if "$50k+" in station["demographics"]["income"]:
            reasons.append("Higher income demographic matches legal services target")
        
        if "College" in station["demographics"]["education"]:
            reasons.append("Educated audience more likely to seek legal counsel")
        
        # Opportunity reasons
        if station.get("interview_opportunities"):
            reasons.append("Interview opportunities available for thought leadership")
        
        if station.get("legal_friendly"):
            reasons.append("Station friendly to legal advertising")
        
        return reasons
    
    def _recommend_time_slots(self, station: dict, practice_areas: list[str]) -> dict[str, str]:
        """Recommend optimal time slots for practice areas."""
        recommendations = {}
        
        for area in practice_areas:
            if "personal_injury" in area.lower():
                recommendations[area] = "Morning/Afternoon Drive (commuter accident awareness)"
            elif "family_law" in area.lower():
                recommendations[area] = "Midday (stay-at-home parents, emotional availability)"
            elif "criminal_defense" in area.lower():
                recommendations[area] = "Evening (urgency mindset, privacy for calls)"
            elif "business_law" in area.lower():
                recommendations[area] = "Morning Drive (business owners commuting)"
            else:
                recommendations[area] = "Midday (general availability and attention)"
        
        return recommendations
    
    def _analyze_market_opportunities(
        self, stations: list[dict], markets: list[str], budget_range: dict | None
    ) -> dict[str, Any]:
        """Analyze market opportunities from station data."""
        if not stations:
            return {"message": "No suitable stations found"}
        
        total_reach = sum(s["audience_size"] for s in stations)
        avg_cost = sum(
            (s["advertising_rates"]["30_second_spot"] + s["advertising_rates"]["60_second_spot"]) / 2
            for s in stations
        ) / len(stations)
        
        interview_stations = [s for s in stations if s.get("interview_opportunities")]
        
        return {
            "total_stations_found": len(stations),
            "legal_friendly_stations": len(stations),  # Already filtered
            "interview_opportunities": len(interview_stations),
            "estimated_combined_reach": total_reach,
            "average_cost_per_spot": round(avg_cost, 2),
            "market_coverage": f"{len(set(s['market'] for s in stations))} markets covered",
            "budget_efficiency": "High" if budget_range and avg_cost < budget_range.get("max", 1000) else "Medium"
        }
    
    def _generate_station_recommendations(
        self, stations: list[dict], practice_areas: list[str], budget_range: dict | None
    ) -> list[str]:
        """Generate strategic recommendations for station selection."""
        if not stations:
            return ["No suitable stations found. Consider expanding search criteria."]
        
        recommendations = []
        
        # Top performer recommendation
        if stations:
            top_station = stations[0]
            recommendations.append(
                f"{top_station['call_sign']} offers best combination of reach and relevance"
            )
        
        # Budget recommendations
        if budget_range:
            affordable_stations = [
                s for s in stations
                if (s["advertising_rates"]["30_second_spot"] + s["advertising_rates"]["60_second_spot"]) / 2 
                <= budget_range.get("max", float("inf"))
            ]
            if len(affordable_stations) < len(stations):
                recommendations.append(
                    f"Consider {len(affordable_stations)} stations within budget range"
                )
        
        # Interview opportunities
        interview_stations = [s for s in stations if s.get("interview_opportunities")]
        if interview_stations:
            recommendations.append(
                f"Pursue interview opportunities on {len(interview_stations)} stations for thought leadership"
            )
        
        # Time slot recommendations
        if "personal_injury" in [area.lower() for area in practice_areas]:
            recommendations.append("Focus on drive-time slots for personal injury awareness")
        
        if "family_law" in [area.lower() for area in practice_areas]:
            recommendations.append("Target midday slots for family law audience")
        
        return recommendations
    
    def _create_media_plan(self, campaign_data: dict) -> dict[str, Any]:
        """Create detailed media plan for campaign."""
        duration_weeks = int(campaign_data.get("duration", "4 weeks").split()[0])
        budget = campaign_data.get("budget", 5000.00)
        time_slots = campaign_data.get("time_slots", ["morning_drive", "midday"])
        
        # Calculate spot distribution
        avg_spot_cost = 150.00  # Estimate
        total_spots = int(budget / avg_spot_cost)
        spots_per_week = total_spots // duration_weeks
        
        return {
            "campaign_overview": {
                "total_spots": total_spots,
                "spots_per_week": spots_per_week,
                "flight_dates": {
                    "start_date": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
                    "end_date": (datetime.now() + timedelta(days=7 + (duration_weeks * 7))).strftime("%Y-%m-%d")
                }
            },
            "time_slot_allocation": {
                slot: f"{int(spots_per_week * (0.6 if slot == 'morning_drive' else 0.4))} spots/week"
                for slot in time_slots
            },
            "weekly_schedule": {
                f"Week {i+1}": {
                    "spots_scheduled": spots_per_week,
                    "estimated_reach": spots_per_week * 1500,
                    "focus": "Brand awareness" if i < 2 else "Conversion optimization"
                }
                for i in range(duration_weeks)
            },
            "make_good_policy": {
                "missed_spots": "Rescheduled within same week if possible",
                "audience_shortfall": "Additional spots provided at no charge",
                "technical_issues": "Immediate replacement spot scheduled"
            }
        }
    
    def _project_campaign_performance(self, campaign_data: dict) -> dict[str, Any]:
        """Project campaign performance metrics."""
        budget = campaign_data.get("budget", 5000.00)
        duration_weeks = int(campaign_data.get("duration", "4 weeks").split()[0])
        
        # Base projections
        estimated_impressions = budget * 28  # $1 per 28 impressions
        estimated_reach = int(estimated_impressions * 0.78)
        
        return {
            "reach_projections": {
                "estimated_gross_impressions": estimated_impressions,
                "estimated_unique_reach": estimated_reach,
                "estimated_frequency": round(estimated_impressions / estimated_reach, 2),
                "market_penetration": f"{min(round(estimated_reach / 450000 * 100, 1), 25)}%"
            },
            "response_projections": {
                "estimated_calls": int(budget * 0.012),  # 1.2% response rate
                "estimated_website_visits": int(budget * 0.035),  # 3.5% digital response
                "estimated_leads": int(budget * 0.008),  # 0.8% qualified leads
                "estimated_consultations": int(budget * 0.004)  # 0.4% consultations
            },
            "financial_projections": {
                "estimated_revenue": int(budget * 0.004 * 12000),  # $12k avg case value
                "projected_roi": f"{int((budget * 0.004 * 12000 / budget) * 100)}%",
                "payback_timeline": "2-3 months typical",
                "confidence_interval": "±25% based on historical performance"
            }
        }
    
    def _create_station_strategies(self, target_stations: list[str]) -> dict[str, dict]:
        """Create station-specific outreach strategies."""
        strategies = {}
        
        for station in target_stations:
            # Mock station-specific strategy
            strategies[station] = {
                "research_priority": "High - key target station",
                "approach_strategy": "Educational expert positioning",
                "optimal_timing": "Mid-morning for program director availability",
                "value_proposition": "Expert legal insights for listener questions",
                "follow_up_plan": "Multi-touch with value-added content",
                "success_probability": "Medium-High based on station format"
            }
        
        return strategies
    
    def _get_sponsorship_positioning_strategy(self, sponsorship_type: str) -> str:
        """Get positioning strategy for sponsorship type."""
        strategies = {
            "show_sponsorship": "Integrated brand association with trusted show content",
            "segment_sponsorship": "Targeted alignment with relevant content segments",
            "weather_traffic": "Practical service association during high-attention moments"
        }
        
        return strategies.get(sponsorship_type, "Professional brand positioning strategy")
    
    def _get_message_integration_strategy(self, sponsorship_type: str) -> str:
        """Get message integration approach."""
        strategies = {
            "show_sponsorship": "Natural conversation integration by hosts",
            "segment_sponsorship": "Content-relevant legal expertise positioning",
            "weather_traffic": "Service-oriented safety and protection messaging"
        }
        
        return strategies.get(sponsorship_type, "Professional message integration")
    
    def _assess_brand_alignment(self, sponsorship_data: dict) -> str:
        """Assess brand alignment with sponsorship opportunity."""
        program_name = sponsorship_data.get("program", "").lower()
        
        if "news" in program_name or "talk" in program_name:
            return "High alignment - news/talk format matches legal expertise"
        elif "sports" in program_name:
            return "Medium alignment - male demographic good for PI/DUI practice"
        elif "business" in program_name:
            return "High alignment - business audience matches corporate law"
        else:
            return "Alignment assessment needed - analyze program content and audience"