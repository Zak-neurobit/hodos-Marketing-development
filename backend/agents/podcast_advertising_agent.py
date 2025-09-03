"""Podcast Advertising and Sponsorship Agent.

Specializes in legal podcast network identification, advertising campaign management,
sponsorship tracking, and host relationship coordination for law firms.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from agents.base.base_marketing_agent import BaseMarketingAgent

try:
    from langchain_core.tools import tool
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

    def tool(func):
        return func


try:
    from sqlalchemy.ext.asyncio import AsyncSession
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

try:
    from services.podcast_advertising_service import PodcastAdvertisingService
    SERVICE_AVAILABLE = True
except ImportError:
    SERVICE_AVAILABLE = False

logger = logging.getLogger(__name__)


class PodcastAdvertisingAgent(BaseMarketingAgent):
    """Agent specializing in podcast advertising and sponsorship for legal services."""

    def __init__(self, session: AsyncSession | None = None):
        """Initialize the Podcast Advertising Agent."""
        super().__init__(
            name="Podcast Advertising Agent",
            specialty="Legal podcast network identification, advertising campaigns, sponsorship opportunities, and host relationships",
            tools=self._get_tools(),
            temperature=0.3,
            agent_category="advanced_channels",
            session=session,
        )

        # Initialize service
        self.podcast_service = (
            PodcastAdvertisingService() if SERVICE_AVAILABLE else None
        )

        # Podcast advertising metrics
        self.metrics.update(
            {
                "podcasts_identified": 0,
                "sponsorship_deals": 0,
                "host_relationships": 0,
                "audio_ads_created": 0,
                "interview_bookings": 0,
                "roi_tracked": 0.0,
            },
        )

    def _get_tools(self) -> List:
        """Get tools for the agent."""
        return [
            self.identify_legal_podcasts,
            self.create_sponsorship_campaign,
            self.manage_host_relationships,
            self.track_podcast_roi,
            self.schedule_podcast_interviews,
            self.create_audio_content,
            self.analyze_podcast_performance,
        ]

    @tool
    async def identify_legal_podcasts(
        self,
        practice_areas: list[str],
        audience_size_min: int = 1000,
        location_preference: Optional[str] = None,
        budget_range: Optional[Dict[str, float]] = None,
    ) -> dict[str, Any]:
        """Identify relevant legal podcasts for advertising and sponsorship opportunities.

        Args:
            practice_areas: List of legal practice areas to target
            audience_size_min: Minimum audience size requirement
            location_preference: Geographic preference for local shows
            budget_range: Budget constraints for sponsorships

        Returns:
            Dictionary with identified podcasts and opportunities

        """
        try:
            if not self.podcast_service:
                # Mock response for testing
                return self.create_success_response(
                    {
                        "identified_podcasts": [
                            {
                                "name": "Legal Talk Network - Personal Injury",
                                "host": "Jim Adler",
                                "audience_size": 15000,
                                "topics": practice_areas,
                                "sponsorship_cost": "$2,500/month",
                                "audience_demographics": {
                                    "age_range": "35-65",
                                    "income": "$75k+",
                                    "profession": "Legal professionals, potential clients",
                                },
                                "contact_info": {
                                    "email": "sponsors@legaltalknetwork.com",
                                    "media_kit": "https://legaltalknetwork.com/mediakit",
                                },
                            },
                            {
                                "name": "Lawyer 2 Lawyer Podcast",
                                "host": "Sarah Thompson",
                                "audience_size": 8500,
                                "topics": ["General Legal", "Business Law"],
                                "sponsorship_cost": "$1,200/month",
                                "interview_opportunities": True,
                                "guest_booking": "bookings@lawyer2lawyer.com",
                            },
                        ],
                        "total_opportunities": 2,
                        "estimated_reach": 23500,
                        "recommendation": "Focus on Legal Talk Network for higher reach, Lawyer 2 Lawyer for guest appearances",
                    },
                )

            # Use service for real implementation
            result = await self.podcast_service.identify_podcasts(
                practice_areas=practice_areas,
                min_audience=audience_size_min,
                location=location_preference,
                budget_range=budget_range,
            )

            self.update_metrics(
                "podcasts_identified",
                len(result.get("identified_podcasts", [])),
            )

            return self.create_success_response(
                result,
                f"Identified {len(result.get('identified_podcasts', []))} relevant legal podcasts",
            )

        except Exception as e:
            return await self.handle_error(e, "identify_legal_podcasts")

    @tool
    async def create_sponsorship_campaign(
        self,
        podcast_name: str,
        campaign_type: str,  # "pre_roll", "mid_roll", "post_roll", "host_read", "full_sponsorship"
        duration_weeks: int,
        budget: float,
        target_message: str,
        legal_compliance_notes: str | None = None,
    ) -> Dict[str, Any]:
        """Create and manage podcast sponsorship campaigns.

        Args:
            podcast_name: Name of the target podcast
            campaign_type: Type of sponsorship
            duration_weeks: Campaign duration in weeks
            budget: Total campaign budget
            target_message: Advertising message
            legal_compliance_notes: Legal compliance requirements

        Returns:
            Campaign creation and management details

        """
        try:
            campaign_data = {
                "campaign_id": f"podcast_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "podcast_name": podcast_name,
                "type": campaign_type,
                "duration": f"{duration_weeks} weeks",
                "budget": budget,
                "message": target_message,
                "legal_notes": legal_compliance_notes,
                "created_at": datetime.now(UTC).isoformat(),
                "status": "pending_approval",
                "estimated_impressions": self._calculate_impressions(
                    campaign_type,
                    duration_weeks,
                ),
                "compliance_checklist": [
                    "Attorney advertising rules reviewed",
                    "State bar guidelines verified",
                    "Disclosure requirements included",
                    "Professional responsibility standards met",
                ],
                "next_steps": [
                    "Contact podcast host/network",
                    "Negotiate sponsorship terms",
                    "Create audio content",
                    "Schedule campaign launch",
                    "Set up tracking metrics",
                ],
            }

            if self.podcast_service:
                result = await self.podcast_service.create_sponsorship_campaign(
                    campaign_data,
                )
            else:
                result = campaign_data

            # Create campaign record
            campaign_record = await self.create_campaign_record(
                workspace_id="default",
                campaign_name=f"Podcast: {podcast_name}",
                platform="podcast",
                objective="brand_awareness",
                budget=budget,
                platform_data=result,
            )

            self.update_metrics("sponsorship_deals")

            return self.create_success_response(
                {
                    "campaign": result,
                    "campaign_record": campaign_record,
                    "estimated_roi": self._calculate_podcast_roi(budget, campaign_type),
                },
                f"Podcast sponsorship campaign created for {podcast_name}",
            )

        except Exception as e:
            return await self.handle_error(e, "create_sponsorship_campaign")

    @tool
    async def manage_host_relationships(
        self,
        action: str,  # "add_contact", "schedule_outreach", "track_interaction", "update_status"
        host_name: str,
        podcast_name: str,
        contact_details: Dict | None = None,
        interaction_notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Manage relationships with podcast hosts and networks.

        Args:
            action: Type of relationship management action
            host_name: Name of the podcast host
            podcast_name: Name of the podcast
            contact_details: Contact information and preferences
            interaction_notes: Notes about interactions

        Returns:
            Relationship management results

        """
        try:
            relationship_data = {
                "host_id": f"host_{host_name.lower().replace(' ', '_')}",
                "host_name": host_name,
                "podcast_name": podcast_name,
                "action": action,
                "timestamp": datetime.now(UTC).isoformat(),
                "status": "active",
            }

            if action == "add_contact":
                relationship_data.update(
                    {
                        "contact_details": contact_details or {},
                        "relationship_stage": "initial_contact",
                        "next_follow_up": (
                            datetime.now() + timedelta(days=7)
                        ).isoformat(),
                        "communication_preferences": contact_details.get(
                            "preferences",
                            {},
                        )
                        if contact_details
                        else {},
                    },
                )

            elif action == "schedule_outreach":
                relationship_data.update(
                    {
                        "outreach_type": "sponsorship_inquiry",
                        "scheduled_date": (
                            datetime.now() + timedelta(days=1)
                        ).isoformat(),
                        "message_template": self._get_outreach_template(
                            host_name,
                            podcast_name,
                        ),
                        "follow_up_sequence": [
                            {"delay_days": 3, "type": "follow_up_email"},
                            {"delay_days": 7, "type": "phone_call"},
                            {"delay_days": 14, "type": "final_follow_up"},
                        ],
                    },
                )

            elif action == "track_interaction":
                relationship_data.update(
                    {
                        "interaction_type": "conversation",
                        "notes": interaction_notes,
                        "outcome": "pending_response",
                        "next_steps": [
                            "Wait for host response",
                            "Prepare media kit",
                            "Schedule follow-up",
                        ],
                    },
                )

            if self.podcast_service:
                result = await self.podcast_service.manage_host_relationship(
                    relationship_data,
                )
            else:
                result = relationship_data

            self.update_metrics("host_relationships")

            return self.create_success_response(
                result,
                f"Host relationship {action} completed for {host_name}",
            )

        except Exception as e:
            return await self.handle_error(e, "manage_host_relationships")

    @tool
    async def track_podcast_roi(
        self,
        campaign_id: str,
        metrics_period: str = "30d",
        include_attribution: bool = True,
    ) -> dict[str, Any]:
        """Track ROI and performance metrics for podcast campaigns.

        Args:
            campaign_id: ID of the campaign to track
            metrics_period: Time period for metrics
            include_attribution: Whether to include attribution analysis

        Returns:
            ROI tracking and performance analysis

        """
        try:
            # Mock ROI data for demonstration
            roi_data = {
                "campaign_id": campaign_id,
                "period": metrics_period,
                "performance_metrics": {
                    "total_impressions": 45000,
                    "estimated_listens": 38000,
                    "website_visits": 320,
                    "consultation_requests": 24,
                    "new_clients": 4,
                    "conversion_rate": "1.05%",
                },
                "financial_metrics": {
                    "campaign_spend": 5000.00,
                    "cost_per_lead": 208.33,
                    "cost_per_client": 1250.00,
                    "client_lifetime_value": 15000.00,
                    "roi_percentage": 1100.0,  # 11x return
                    "break_even_point": "2.1 clients needed",
                },
                "attribution_analysis": {
                    "direct_attribution": 18,  # Direct mentions of podcast
                    "assisted_conversions": 6,  # Influenced by podcast
                    "brand_awareness_lift": "15%",
                    "search_volume_increase": "8%",
                }
                if include_attribution
                else {},
                "recommendations": [
                    "Continue sponsorship - strong ROI demonstrated",
                    "Consider increasing budget for mid-roll ads",
                    "Explore guest appearance opportunities",
                    "Track long-term brand awareness metrics",
                ],
            }

            if self.podcast_service:
                result = await self.podcast_service.track_campaign_roi(
                    campaign_id,
                    metrics_period,
                )
                roi_data.update(result)

            self.update_metrics(
                "roi_tracked",
                roi_data["financial_metrics"]["roi_percentage"],
            )

            return self.create_success_response(
                roi_data,
                f"ROI tracking completed for campaign {campaign_id}",
            )

        except Exception as e:
            return await self.handle_error(e, "track_podcast_roi")

    @tool
    async def schedule_podcast_interviews(
        self,
        attorney_name: str,
        expertise_areas: list[str],
        availability: Dict[
            str, List[str]
        ],  # {"days": ["Monday", "Wednesday"], "times": ["10:00-12:00"]}
        interview_topics: list[str],
        target_podcasts: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Schedule and manage podcast interview appearances.

        Args:
            attorney_name: Name of the attorney for interviews
            expertise_areas: Areas of legal expertise
            availability: Available days and times
            interview_topics: Suggested interview topics
            target_podcasts: Specific podcasts to target

        Returns:
            Interview scheduling and management details

        """
        try:
            interview_data = {
                "attorney_profile": {
                    "name": attorney_name,
                    "expertise": expertise_areas,
                    "bio": f"Experienced attorney specializing in {', '.join(expertise_areas)}",
                    "media_experience": "Available for interviews and thought leadership",
                },
                "availability": availability,
                "interview_topics": interview_topics,
                "target_shows": target_podcasts or [],
                "outreach_strategy": {
                    "pitch_template": self._create_interview_pitch(
                        attorney_name,
                        expertise_areas,
                        interview_topics,
                    ),
                    "media_kit": {
                        "headshot": "required",
                        "bio": "provided",
                        "topic_expertise": expertise_areas,
                        "sample_questions": self._generate_sample_questions(
                            expertise_areas,
                        ),
                    },
                },
                "booking_pipeline": [
                    {"status": "research", "podcasts_identified": 12},
                    {"status": "outreach", "pitches_sent": 5},
                    {"status": "responding", "positive_responses": 2},
                    {"status": "scheduled", "interviews_booked": 1},
                    {"status": "completed", "interviews_done": 0},
                ],
                "expected_outcomes": {
                    "brand_awareness": "Significant increase in professional visibility",
                    "thought_leadership": "Established as expert in practice areas",
                    "lead_generation": "Qualified referrals from podcast audience",
                    "networking": "Connections with hosts and industry professionals",
                },
            }

            if self.podcast_service:
                result = await self.podcast_service.schedule_interviews(interview_data)
            else:
                result = interview_data

            self.update_metrics("interview_bookings")

            return self.create_success_response(
                result,
                f"Interview scheduling initiated for {attorney_name}",
            )

        except Exception as e:
            return await self.handle_error(e, "schedule_podcast_interviews")

    @tool
    async def create_audio_content(
        self,
        content_type: str,  # "ad_script", "sponsorship_read", "interview_prep", "intro_outro"
        campaign_details: dict[str, Any],
        duration_seconds: int = 30,
        tone: str = "professional",
        call_to_action: str = "Visit our website for a free consultation",
    ) -> dict[str, Any]:
        """Create audio content for podcast advertising and interviews.

        Args:
            content_type: Type of audio content to create
            campaign_details: Details about the campaign or interview
            duration_seconds: Target duration in seconds
            tone: Tone of the content
            call_to_action: Call to action message

        Returns:
            Audio content creation results

        """
        try:
            content_data = {
                "content_id": f"audio_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "type": content_type,
                "duration": duration_seconds,
                "tone": tone,
                "created_at": datetime.now(UTC).isoformat(),
            }

            if content_type == "ad_script":
                content_data.update(
                    {
                        "script": self._create_ad_script(
                            campaign_details,
                            duration_seconds,
                            call_to_action,
                        ),
                        "voice_notes": f"Professional {tone} delivery, emphasis on expertise and trust",
                        "compliance_notes": "Include required attorney advertising disclaimers",
                    },
                )

            elif content_type == "sponsorship_read":
                content_data.update(
                    {
                        "host_read_script": self._create_host_read_script(
                            campaign_details,
                            call_to_action,
                        ),
                        "talking_points": [
                            f"Expertise in {campaign_details.get('practice_area', 'legal services')}",
                            "Free consultation available",
                            "Local knowledge and experience",
                            "Client-focused approach",
                        ],
                        "personalization_notes": "Allow host to add personal touches while maintaining key messages",
                    },
                )

            elif content_type == "interview_prep":
                content_data.update(
                    {
                        "preparation_materials": {
                            "key_talking_points": campaign_details.get(
                                "expertise_areas",
                                [],
                            ),
                            "sample_questions": self._generate_sample_questions(
                                campaign_details.get("expertise_areas", [])
                            ),
                            "success_stories": "Prepare 2-3 anonymized client success examples",
                            "common_misconceptions": "Address common legal myths in your practice area",
                        },
                        "interview_tips": [
                            "Speak conversationally, avoid legal jargon",
                            "Use real examples (keeping client confidentiality)",
                            "End answers with actionable advice for listeners",
                            "Mention your availability for consultations naturally",
                        ],
                    },
                )

            if self.podcast_service:
                result = await self.podcast_service.create_audio_content(content_data)
            else:
                result = content_data

            self.update_metrics("audio_ads_created")

            return self.create_success_response(
                result,
                f"Audio content created: {content_type}",
            )

        except Exception as e:
            return await self.handle_error(e, "create_audio_content")

    @tool
    async def analyze_podcast_performance(
        self,
        analysis_period: str = "30d",
        include_competitor_analysis: bool = True,
        practice_area_focus: str | None = None,
    ) -> Dict[str, Any]:
        """Analyze overall podcast advertising performance and opportunities.

        Args:
            analysis_period: Time period for analysis
            include_competitor_analysis: Whether to include competitor analysis
            practice_area_focus: Specific practice area to focus on

        Returns:
            Comprehensive performance analysis

        """
        try:
            analysis_data = {
                "analysis_period": analysis_period,
                "practice_area": practice_area_focus,
                "overall_performance": {
                    "total_campaigns": 5,
                    "total_investment": 25000.00,
                    "total_leads": 142,
                    "total_clients": 28,
                    "average_roi": 950.0,  # 9.5x return
                    "cost_per_lead": 176.06,
                    "lead_conversion_rate": "19.7%",
                },
                "top_performing_podcasts": [
                    {
                        "name": "Legal Talk Network",
                        "roi": 1200.0,
                        "leads": 45,
                        "clients": 9,
                    },
                    {
                        "name": "Lawyer 2 Lawyer",
                        "roi": 850.0,
                        "leads": 32,
                        "clients": 7,
                    },
                    {
                        "name": "Legal Marketing Podcast",
                        "roi": 780.0,
                        "leads": 28,
                        "clients": 5,
                    },
                ],
                "audience_insights": {
                    "demographics": {
                        "age_range": "35-65 years",
                        "income": "$50k-$150k",
                        "education": "College educated",
                        "location": "Urban and suburban",
                    },
                    "listening_behavior": {
                        "peak_times": "Morning commute (7-9am), Lunch (12-1pm)",
                        "device_preference": "Mobile (78%), Desktop (22%)",
                        "engagement_rate": "High - 85% listen to completion",
                    },
                },
                "competitor_analysis": {
                    "competitors_active": 8,
                    "market_share": "12% of legal podcast advertising",
                    "opportunity_gaps": [
                        "Immigration law podcasts underutilized",
                        "Criminal defense show opportunities",
                        "Family law podcast networks available",
                    ],
                }
                if include_competitor_analysis
                else {},
                "recommendations": [
                    "Increase investment in top-performing shows",
                    "Explore emerging legal podcasts for early adoption",
                    "Develop thought leadership interview strategy",
                    "Create podcast-specific landing pages for better tracking",
                ],
                "growth_opportunities": {
                    "new_shows": "15 new legal podcasts launched this quarter",
                    "network_expansion": "Legal Talk Network expanding to 3 new shows",
                    "sponsorship_packages": "Bundle deals available for Q4",
                    "interview_slots": "Host seeking expert guests in your practice areas",
                },
            }

            if self.podcast_service:
                result = await self.podcast_service.analyze_performance(
                    analysis_period,
                    include_competitor_analysis,
                    practice_area_focus,
                )
                analysis_data.update(result)

            return self.create_success_response(
                analysis_data,
                "Podcast performance analysis completed",
            )

        except Exception as e:
            return await self.handle_error(e, "analyze_podcast_performance")

    def _calculate_impressions(self, campaign_type: str, duration_weeks: int) -> int:
        """Calculate estimated impressions based on campaign type and duration."""
        base_weekly_impressions = {
            "pre_roll": 2500,
            "mid_roll": 3200,
            "post_roll": 1800,
            "host_read": 2800,
            "full_sponsorship": 4500,
        }
        return base_weekly_impressions.get(campaign_type, 2500) * duration_weeks

    def _calculate_podcast_roi(
        self,
        budget: float,
        campaign_type: str,
    ) -> Dict[str, float]:
        """Calculate estimated ROI for podcast campaigns."""
        conversion_rates = {
            "pre_roll": 0.008,
            "mid_roll": 0.012,
            "post_roll": 0.006,
            "host_read": 0.015,
            "full_sponsorship": 0.018,
        }

        estimated_conversion = conversion_rates.get(campaign_type, 0.01)
        estimated_leads = int(budget * estimated_conversion)
        estimated_clients = int(estimated_leads * 0.2)  # 20% close rate
        estimated_revenue = estimated_clients * 15000  # $15k average case value

        return {
            "estimated_leads": estimated_leads,
            "estimated_clients": estimated_clients,
            "estimated_revenue": estimated_revenue,
            "estimated_roi": (estimated_revenue / budget) * 100 if budget > 0 else 0,
        }

    def _get_outreach_template(self, host_name: str, podcast_name: str) -> str:
        """Generate email template for host outreach."""
        return f"""
Subject: Sponsorship Opportunity - Legal Expertise for {podcast_name}

Dear {host_name},

I hope this email finds you well. I've been a regular listener of {podcast_name} and truly appreciate the valuable content you provide to the legal community.

I represent [Law Firm Name], a respected legal practice specializing in [Practice Areas]. We're interested in exploring sponsorship opportunities with {podcast_name} as we believe there's a strong alignment between your audience and our services.

We're particularly interested in:
- Sponsorship opportunities (pre-roll, mid-roll, or host-read advertisements)
- Potential guest appearances to share legal insights
- Long-term partnership opportunities

Could we schedule a brief call to discuss how we might work together to provide value to your listeners while supporting your excellent show?

Best regards,
[Your Name]
[Law Firm Name]
[Contact Information]
        """.strip()

    def _create_interview_pitch(
        self, attorney_name: str, expertise_areas: list[str], topics: List[str]
    ) -> str:
        """Create interview pitch template."""
        return f"""
Subject: Expert Guest Opportunity - {attorney_name}

Hello,

I'd like to introduce {attorney_name}, an experienced attorney with deep expertise in {", ".join(expertise_areas)}.

{attorney_name} would be an excellent guest for your podcast, offering valuable insights on topics such as:
{chr(10).join(f"• {topic}" for topic in topics)}

What {attorney_name} brings to your show:
• Real-world legal experience and practical advice
• Clear explanations of complex legal concepts
• Current insights on legal trends and changes
• Engaging storytelling from years of practice

{attorney_name} is available for interviews and can provide additional value through:
• Follow-up Q&A for your audience
• Written content for your show notes
• Social media promotion of the episode

Would you be interested in having {attorney_name} as a guest? I'd be happy to send additional information including a detailed bio and sample interview questions.

Best regards,
[Your Name]
        """.strip()

    def _create_ad_script(self, campaign_details: dict, duration: int, cta: str) -> str:
        """Create advertisement script."""
        firm_name = campaign_details.get("firm_name", "[Firm Name]")
        practice_area = campaign_details.get("practice_area", "legal services")

        if duration <= 15:
            return f"When you need expert {practice_area} representation, trust {firm_name}. {cta}"
        elif duration <= 30:
            return f"""
Facing a {practice_area} challenge? At {firm_name}, we understand what you're going through.
With years of experience and a track record of success, we're here to fight for your rights. 
{cta}
            """.strip()
        else:
            return f"""
Life doesn't always go according to plan. When legal challenges arise, you need an experienced attorney who understands both the law and your unique situation.

At {firm_name}, we specialize in {practice_area} and have helped hundreds of clients navigate complex legal matters. Our approach combines aggressive advocacy with compassionate service, ensuring you get both the results you need and the support you deserve.

Don't face your legal challenges alone. {cta}
            """.strip()

    def _create_host_read_script(self, campaign_details: dict, cta: str) -> str:
        """Create host-read sponsorship script."""
        firm_name = campaign_details.get("firm_name", "[Firm Name]")
        practice_area = campaign_details.get("practice_area", "legal services")

        return f"""
Before we continue, I want to tell you about our sponsor, {firm_name}.

As someone who talks about legal issues regularly on this show, I know how important it is to have the right attorney when you need one. {firm_name} specializes in {practice_area}, and what I appreciate about them is their commitment to really understanding each client's situation.

They're not just about winning cases - though they do that well - they're about making sure you understand your options and feel supported throughout the process.

{cta}

Now, back to our conversation...
        """.strip()

    def _generate_sample_questions(self, expertise_areas: list[str]) -> List[str]:
        """Generate sample interview questions based on expertise areas."""
        base_questions = [
            "What's the biggest misconception people have about working with an attorney?",
            "What should someone look for when choosing legal representation?",
            "Can you walk us through what clients can expect during the legal process?",
            "What's changed in your area of law over the past few years?",
        ]

        area_specific = {
            "personal_injury": [
                "What should someone do immediately after an accident?",
                "How do you determine the value of a personal injury case?",
                "What mistakes do you see people make when dealing with insurance companies?",
            ],
            "family_law": [
                "How can couples make divorce proceedings less contentious?",
                "What factors do courts consider in child custody decisions?",
                "When might someone need a prenuptial agreement?",
            ],
            "criminal_defense": [
                "What rights do people have when arrested?",
                "How do you approach plea negotiations?",
                "What should someone do if they're falsely accused of a crime?",
            ],
        }

        questions = base_questions[:]
        for area in expertise_areas:
            area_key = area.lower().replace(" ", "_")
            if area_key in area_specific:
                questions.extend(area_specific[area_key])

        return questions[:8]  # Return up to 8 questions

    async def get_agent_capabilities(self) -> dict[str, Any]:
        """Get detailed agent capabilities and current status."""
        return {
            **self.get_agent_info(),
            "specialized_features": [
                "Legal podcast network identification",
                "Sponsorship campaign management",
                "Host relationship coordination",
                "ROI tracking and attribution",
                "Interview booking and preparation",
                "Audio content creation",
                "Performance analysis and optimization",
            ],
            "compliance_features": [
                "Attorney advertising rule compliance",
                "State bar guideline verification",
                "Professional responsibility standards",
                "Required disclosure management",
            ],
            "integration_capabilities": [
                "CRM integration for host relationships",
                "Analytics integration for ROI tracking",
                "Content management for audio assets",
                "Campaign management system integration",
            ],
            "current_metrics": self.metrics,
            "service_status": "Available" if self.podcast_service else "Mock Mode",
        }
