"""Specialized and Industry-Specific Agents Registry.

Registration for industry-specific agents including law firm marketing,
influencer marketing, affiliate marketing, and other specialized domains.
"""

from .types import AgentCapability, AgentCategory, AgentDict


def _register_law_firm_agents() -> AgentDict:
    """Register law firm specialist agents (19 agents)."""
    agents: AgentDict = {}

    # GENERAL LAW FIRM MARKETING
    agents["law_firm_marketing"] = {
        "name": "Law Firm Marketing Expert",
        "module": "law_firm_marketing_agent",
        "class": "LawFirmMarketingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "#1 Law firm marketing specialist in the world",
        "priority": 1,
    }

    # PERSONAL INJURY SPECIALISTS (4 agents)
    agents["pi_lead_generation"] = {
        "name": "Personal Injury Lead Generation Expert",
        "module": "personal_injury_lead_agent",
        "class": "PersonalInjuryLeadAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Elite PI lead generation - motor vehicle, slip/fall, malpractice",
        "priority": 1,
    }

    agents["pi_case_value"] = {
        "name": "PI Case Value Optimization Expert",
        "module": "pi_case_value_agent",
        "class": "PIValueOptimizationAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.PERFORMANCE_ANALYTICS,
        ],
        "description": "Elite settlement specialist - medical analysis, case prediction",
        "priority": 1,
    }

    agents["medical_keyword_targeting"] = {
        "name": "Medical Keyword Targeting Expert",
        "module": "medical_keyword_targeting_agent",
        "class": "MedicalKeywordTargetingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CONTENT_CREATION,
        ],
        "description": "Medical keyword specialist - injury-specific campaigns",
        "priority": 1,
    }

    # CRIMINAL DEFENSE SPECIALISTS (2 agents)
    agents["criminal_defense_emergency"] = {
        "name": "Criminal Defense Emergency Response Expert",
        "module": "criminal_defense_emergency_agent",
        "class": "CriminalDefenseEmergencyAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Elite emergency response for DUI/DWI, federal crimes",
        "priority": 1,
    }

    agents["local_criminal_seo"] = {
        "name": "Local Criminal SEO Expert",
        "module": "local_criminal_seo_agent",
        "class": "LocalCriminalSEOAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CONTENT_CREATION,
        ],
        "description": "Court-specific SEO, judge research, bail bondsman networks",
        "priority": 1,
    }

    # FAMILY LAW SPECIALISTS (2 agents)
    agents["divorce_family_law_lead"] = {
        "name": "Divorce & Family Law Lead Generation Expert",
        "module": "divorce_family_law_lead_agent",
        "class": "DivorceAndFamilyLawLeadAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Divorce mediation/litigation routing, custody campaigns",
        "priority": 1,
    }

    agents["family_law_lifecycle"] = {
        "name": "Family Law Lifecycle Management Expert",
        "module": "family_law_lifecycle_agent",
        "class": "FamilyLawLifecycleAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.PERFORMANCE_ANALYTICS,
        ],
        "description": "Multi-year client relationships, modification tracking",
        "priority": 1,
    }

    # IMMIGRATION LAW SPECIALISTS (4 agents)
    agents["immigration_case_targeting"] = {
        "name": "Immigration Case Targeting Expert",
        "module": "immigration_case_targeting_agent",
        "class": "ImmigrationCaseTargetingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Family/employment-based immigration, deportation defense",
        "priority": 1,
    }

    agents["immigration_crisis_response"] = {
        "name": "Immigration Crisis Response Expert",
        "module": "immigration_crisis_response_agent",
        "class": "ImmigrationCrisisResponseAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Emergency deportation response, ICE raid assistance",
        "priority": 1,
    }

    agents["business_immigration_specialist"] = {
        "name": "Business Immigration Specialist",
        "module": "business_immigration_specialist_agent",
        "class": "BusinessImmigrationSpecialistAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "H1B/L1 visa processing, investor visas, business immigration",
        "priority": 1,
    }

    agents["immigration_community_outreach"] = {
        "name": "Immigration Community Outreach Expert",
        "module": "immigration_community_outreach_agent",
        "class": "ImmigrationCommunityOutreachAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CONTENT_CREATION,
        ],
        "description": "Community trust building, multi-language campaigns",
        "priority": 1,
    }

    # BUSINESS LAW SPECIALISTS (2 agents)
    agents["corporate_business_law"] = {
        "name": "Corporate Business Law Expert",
        "module": "corporate_business_law_agent",
        "class": "CorporateBusinessLawAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Contract negotiation, corporate formations, business disputes",
        "priority": 1,
    }

    agents["employment_law_specialist"] = {
        "name": "Employment Law Specialist",
        "module": "employment_law_specialist_agent",
        "class": "EmploymentLawSpecialistAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Workplace discrimination, wrongful termination, wage disputes",
        "priority": 1,
    }

    # ESTATE/ELDER LAW SPECIALISTS (2 agents)
    agents["estate_planning_probate"] = {
        "name": "Estate Planning & Probate Expert",
        "module": "estate_planning_probate_agent",
        "class": "EstatePlanningProbateAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Will drafting, trust administration, probate litigation",
        "priority": 1,
    }

    agents["elder_law_healthcare"] = {
        "name": "Elder Law & Healthcare Expert",
        "module": "elder_law_healthcare_agent",
        "class": "ElderLawHealthcareAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Medicaid planning, long-term care, guardianship",
        "priority": 1,
    }

    # REAL ESTATE/BANKRUPTCY/IP LAW SPECIALISTS (3 agents)
    agents["real_estate_legal_services"] = {
        "name": "Real Estate Legal Services Expert",
        "module": "real_estate_legal_services_agent",
        "class": "RealEstateLegalServicesAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Property transactions, landlord-tenant disputes, title issues",
        "priority": 1,
    }

    agents["bankruptcy_debt_relief"] = {
        "name": "Bankruptcy & Debt Relief Expert",
        "module": "bankruptcy_debt_relief_agent",
        "class": "BankruptcyDebtReliefAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Chapter 7/13 bankruptcy, debt negotiation, foreclosure defense",
        "priority": 1,
    }

    agents["intellectual_property_technology"] = {
        "name": "Intellectual Property & Technology Expert",
        "module": "intellectual_property_technology_agent",
        "class": "IntellectualPropertyTechnologyAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Patent filing, trademark protection, copyright disputes",
        "priority": 1,
    }

    return agents


def _register_core_marketing_agents() -> AgentDict:
    """Register core marketing agents (16 agents)."""
    agents: AgentDict = {}

    # STRATEGY AGENTS (3 agents)
    agents["campaign_strategy"] = {
        "name": "Campaign Strategy Agent",
        "module": "campaign_strategy_agent",
        "class": "CampaignStrategyAgent",
        "category": AgentCategory.CAMPAIGN_MANAGEMENT,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "Strategic campaign planning and execution",
        "priority": 2,
    }

    agents["marketing_analyst"] = {
        "name": "Marketing Analyst Agent",
        "module": "marketing_analyst_agent",
        "class": "MarketingAnalystAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Marketing data analysis and insights",
        "priority": 2,
    }

    agents["performance_analyst"] = {
        "name": "Performance Analyst Agent",
        "module": "performance_analyst_agent",
        "class": "PerformanceAnalystAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Campaign performance optimization and reporting",
        "priority": 2,
    }

    # CONTENT CREATION AGENTS (5 agents)
    agents["content_generator"] = {
        "name": "Content Generator Agent",
        "module": "content_generator_agent",
        "class": "ContentGeneratorAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Multi-format content generation and optimization",
        "priority": 2,
    }

    agents["copywriter"] = {
        "name": "Copywriter Agent",
        "module": "copywriter_agent",
        "class": "CopywriterAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "High-converting sales copy and marketing materials",
        "priority": 2,
    }

    agents["blog_writer"] = {
        "name": "Blog Writer Agent",
        "module": "blog_writer_agent",
        "class": "BlogWriterAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "SEO-optimized blog content and thought leadership articles",
        "priority": 2,
    }

    agents["video_script"] = {
        "name": "Video Script Agent",
        "module": "video_script_agent",
        "class": "VideoScriptAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Engaging video scripts for ads and marketing content",
        "priority": 2,
    }

    agents["social_media_content"] = {
        "name": "Social Media Content Agent",
        "module": "social_media_content_agent",
        "class": "SocialMediaContentAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [
            AgentCapability.CONTENT_CREATION,
            AgentCapability.MULTI_PLATFORM,
        ],
        "description": "Platform-optimized social media content creation",
        "priority": 2,
    }

    # ANALYTICS & TRACKING AGENTS (4 agents)
    agents["conversion_tracker"] = {
        "name": "Conversion Tracker Agent",
        "module": "conversion_tracker_agent",
        "class": "ConversionTrackerAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Conversion optimization and funnel analysis",
        "priority": 2,
    }

    agents["attribution_analyst"] = {
        "name": "Attribution Analyst Agent",
        "module": "attribution_analyst_agent",
        "class": "AttributionAnalystAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Multi-touch attribution modeling and analysis",
        "priority": 2,
    }

    agents["roi_maximizer"] = {
        "name": "ROI Maximizer Agent",
        "module": "roi_maximizer_agent",
        "class": "ROIMaximizerAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [
            AgentCapability.BUDGET_OPTIMIZATION,
            AgentCapability.PERFORMANCE_ANALYTICS,
        ],
        "description": "ROI optimization and budget allocation strategies",
        "priority": 2,
    }

    agents["keyword_research"] = {
        "name": "Keyword Research Agent",
        "module": "keyword_research_agent",
        "class": "KeywordResearchAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Advanced keyword research and competitive analysis",
        "priority": 2,
    }

    # EMAIL MARKETING AGENTS (2 agents)
    agents["email_copy"] = {
        "name": "Email Copy Agent",
        "module": "email_copy_agent",
        "class": "EmailCopyAgent",
        "category": AgentCategory.CONTENT,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "High-converting email copy and sequences",
        "priority": 2,
    }

    agents["email_marketing"] = {
        "name": "Email Marketing Agent",
        "module": "email_marketing_agent",
        "class": "EmailMarketingAgent",
        "category": AgentCategory.CAMPAIGN_MANAGEMENT,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "Email campaign strategy and automation",
        "priority": 2,
    }

    # SEO AGENTS (2 agents)
    agents["seo_optimizer"] = {
        "name": "SEO Optimizer Agent",
        "module": "seo_optimizer_agent",
        "class": "SEOOptimizerAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Comprehensive SEO strategy and implementation",
        "priority": 2,
    }

    agents["local_seo"] = {
        "name": "Local SEO Agent",
        "module": "local_seo_agent",
        "class": "LocalSEOAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [
            AgentCapability.CONTENT_CREATION,
            AgentCapability.LAW_FIRM_MARKETING,
        ],
        "description": "Local search optimization and Google My Business management",
        "priority": 2,
    }

    return agents


def _register_platform_specific_agents() -> AgentDict:
    """Register platform-specific agents (10 agents)."""
    agents: AgentDict = {}

    # SOCIAL MEDIA ADVERTISING (6 agents)
    agents["facebook_ads"] = {
        "name": "Facebook Ads Agent",
        "module": "facebook_ads_agent",
        "class": "FacebookAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Facebook advertising campaigns and optimization",
        "priority": 3,
    }

    agents["instagram_ads"] = {
        "name": "Instagram Ads Agent",
        "module": "instagram_ads_agent",
        "class": "InstagramAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Instagram advertising and visual content marketing",
        "priority": 3,
    }

    agents["tiktok_ads"] = {
        "name": "TikTok Ads Agent",
        "module": "tiktok_ads_agent",
        "class": "TikTokAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "TikTok advertising and viral content strategies",
        "priority": 3,
    }

    agents["twitter_ads"] = {
        "name": "Twitter Ads Agent",
        "module": "twitter_ads_agent",
        "class": "TwitterAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Twitter advertising and engagement campaigns",
        "priority": 3,
    }

    agents["pinterest_ads"] = {
        "name": "Pinterest Ads Agent",
        "module": "pinterest_ads_agent",
        "class": "PinterestAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Pinterest advertising and visual discovery marketing",
        "priority": 3,
    }

    agents["linkedin_ads"] = {
        "name": "LinkedIn Ads Agent",
        "module": "linkedin_ads_agent",
        "class": "LinkedInAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "LinkedIn B2B advertising and professional networking",
        "priority": 3,
    }

    # SEARCH & VIDEO ADVERTISING (2 agents)
    agents["google_ads"] = {
        "name": "Google Ads Agent",
        "module": "google_ads_agent",
        "class": "GoogleAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [
            AgentCapability.MULTI_PLATFORM,
            AgentCapability.LAW_FIRM_MARKETING,
        ],
        "description": "Google Ads campaigns and search marketing",
        "priority": 3,
    }

    agents["youtube_ads"] = {
        "name": "YouTube Ads Agent",
        "module": "youtube_ads_agent",
        "class": "YouTubeAdsAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "YouTube advertising and video marketing campaigns",
        "priority": 3,
    }

    # COMMUNICATION PLATFORMS (2 agents)
    agents["sms_marketing"] = {
        "name": "SMS Marketing Agent",
        "module": "sms_marketing_agent",
        "class": "SMSMarketingAgent",
        "category": AgentCategory.PLATFORM_SPECIFIC,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "SMS campaign management and mobile marketing",
        "priority": 3,
    }

    return agents


def _register_specialized_marketing_agents() -> AgentDict:
    """Register specialized marketing agents (9 agents)."""
    agents: AgentDict = {}

    # GHL INTEGRATION AGENTS (2 agents)
    agents["ghl_email"] = {
        "name": "GHL Email Agent",
        "module": "ghl_email_agent",
        "class": "GHLEmailAgent",
        "category": AgentCategory.AUTOMATION,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "GoHighLevel email integration and automation",
        "priority": 3,
    }

    agents["ghl_automation"] = {
        "name": "GHL Automation Agent",
        "module": "ghl_automation_agent",
        "class": "GHLAutomationAgent",
        "category": AgentCategory.AUTOMATION,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "GoHighLevel workflow automation and CRM integration",
        "priority": 3,
    }

    # SPECIALIZED MARKETING AGENTS (6 agents)
    agents["influencer_marketing"] = {
        "name": "Influencer Marketing Agent",
        "module": "influencer_marketing_agent",
        "class": "InfluencerMarketingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LUXURY_BRAND,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Influencer partnership management and campaign orchestration",
        "priority": 3,
    }

    agents["affiliate_marketing"] = {
        "name": "Affiliate Marketing Agent",
        "module": "affiliate_marketing_agent",
        "class": "AffiliateMarketingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Affiliate program management and partnership optimization",
        "priority": 3,
    }

    agents["webinar_marketing"] = {
        "name": "Webinar Marketing Agent",
        "module": "webinar_marketing_agent",
        "class": "WebinarMarketingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Webinar campaign management and educational marketing",
        "priority": 3,
    }

    agents["audio_strategist"] = {
        "name": "Audio Advertising Strategist",
        "module": "audio_strategist_agent",
        "class": "AudioStrategistAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Audio advertising strategy for Spotify, podcasts, and radio",
        "priority": 3,
    }

    agents["retargeting_strategist"] = {
        "name": "Retargeting Strategist Agent",
        "module": "retargeting_strategist_agent",
        "class": "RetargetingStrategistAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.MULTI_PLATFORM,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Cross-platform retargeting campaigns and audience optimization",
        "priority": 3,
    }

    agents["brand_foundation"] = {
        "name": "Brand Foundation Agent",
        "module": "brand_foundation_agent",
        "class": "BrandFoundationAgent",
        "category": AgentCategory.BRAND_STRATEGY,
        "capabilities": [
            AgentCapability.BRAND_FOUNDATION,
            AgentCapability.CONTENT_CREATION,
        ],
        "description": "Brand strategy development and foundation building",
        "priority": 3,
    }

    # AUTOMATION & MONITORING AGENTS (4 agents)
    agents["n8n_automation"] = {
        "name": "N8N Automation Agent",
        "module": "n8n_automation_agent",
        "class": "N8NAutomationAgent",
        "category": AgentCategory.AUTOMATION,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "Workflow automation and integration management",
        "priority": 4,
    }

    agents["lsa_monitoring"] = {
        "name": "LSA Monitoring Agent",
        "module": "lsa_monitoring_agent",
        "class": "LSAMonitoringAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.PERFORMANCE_ANALYTICS,
        ],
        "description": "Local Services Ads monitoring and optimization",
        "priority": 4,
    }

    agents["backlink_strategy"] = {
        "name": "Backlink Strategy Agent",
        "module": "backlink_strategy_agent",
        "class": "BacklinkStrategyAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [AgentCapability.CONTENT_CREATION],
        "description": "Advanced backlink acquisition and SEO authority building",
        "priority": 4,
    }

    agents["refund_specialist"] = {
        "name": "Refund Specialist Agent",
        "module": "refund_specialist_agent",
        "class": "RefundSpecialistAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "Refund processing and customer dispute management",
        "priority": 4,
    }

    # ADDITIONAL LAW FIRM SPECIALIZED AGENTS
    agents["case_value_prediction_ai"] = {
        "name": "Case Value Prediction AI Agent",
        "module": "case_value_prediction_ai_agent",
        "class": "CaseValuePredictionAIAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.PERFORMANCE_ANALYTICS,
        ],
        "description": "AI-powered case value prediction and analysis",
        "priority": 2,
    }

    agents["comprehensive_law_firm"] = {
        "name": "Comprehensive Law Firm Agent",
        "module": "comprehensive_law_firm_agent",
        "class": "ComprehensiveLawFirmAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Full-service law firm marketing orchestration",
        "priority": 1,
    }

    agents["fee_optimization_intelligence"] = {
        "name": "Fee Optimization Intelligence Agent",
        "module": "fee_optimization_intelligence_agent",
        "class": "FeeOptimizationIntelligenceAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.LAW_FIRM_MARKETING,
            AgentCapability.BUDGET_OPTIMIZATION,
        ],
        "description": "Legal fee optimization and pricing strategy",
        "priority": 2,
    }

    agents["predictive_analytics_dashboard"] = {
        "name": "Predictive Analytics Dashboard Agent",
        "module": "predictive_analytics_dashboard_agent",
        "class": "PredictiveAnalyticsDashboardAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.PERFORMANCE_ANALYTICS,
            AgentCapability.LAW_FIRM_MARKETING,
        ],
        "description": "Predictive analytics and dashboard management",
        "priority": 2,
    }

    agents["revenue_impact_calculator"] = {
        "name": "Revenue Impact Calculator Agent",
        "module": "revenue_impact_calculator_agent",
        "class": "RevenueImpactCalculatorAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.PERFORMANCE_ANALYTICS,
            AgentCapability.BUDGET_OPTIMIZATION,
        ],
        "description": "Revenue impact analysis and ROI calculation",
        "priority": 3,
    }

    # TRADITIONAL MEDIA AGENTS
    agents["community_event_marketing"] = {
        "name": "Community Event Marketing Agent",
        "module": "community_event_marketing_agent",
        "class": "CommunityEventMarketingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.CAMPAIGN_ORCHESTRATION,
            AgentCapability.LAW_FIRM_MARKETING,
        ],
        "description": "Community event planning and local marketing",
        "priority": 3,
    }

    agents["direct_mail_campaign"] = {
        "name": "Direct Mail Campaign Agent",
        "module": "direct_mail_campaign_agent",
        "class": "DirectMailCampaignAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [AgentCapability.CAMPAIGN_ORCHESTRATION],
        "description": "Direct mail campaign management and tracking",
        "priority": 3,
    }

    agents["ott_ctv_advertising"] = {
        "name": "OTT/CTV Advertising Agent",
        "module": "ott_ctv_advertising_agent",
        "class": "OTTCTVAdvertisingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "OTT and Connected TV advertising campaigns",
        "priority": 3,
    }

    agents["podcast_advertising"] = {
        "name": "Podcast Advertising Agent",
        "module": "podcast_advertising_agent",
        "class": "PodcastAdvertisingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Podcast advertising and sponsorship management",
        "priority": 3,
    }

    agents["radio_advertising"] = {
        "name": "Radio Advertising Agent",
        "module": "radio_advertising_agent",
        "class": "RadioAdvertisingAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [AgentCapability.MULTI_PLATFORM],
        "description": "Radio advertising campaign management",
        "priority": 3,
    }

    agents["traditional_media_integration"] = {
        "name": "Traditional Media Integration Agent",
        "module": "traditional_media_integration_agent",
        "class": "TraditionalMediaIntegrationAgent",
        "category": AgentCategory.SPECIALIZED,
        "capabilities": [
            AgentCapability.MULTI_PLATFORM,
            AgentCapability.CAMPAIGN_ORCHESTRATION,
        ],
        "description": "Traditional media integration and coordination",
        "priority": 3,
    }

    return agents


def register_specialized_agents() -> AgentDict:
    """Register all specialized and industry-specific agents.

    Returns a complete registry of 54 HODOS marketing agents organized by:
    - Law firm specialists (19 agents) - Priority 1
    - Core marketing agents (16 agents) - Priority 2
    - Platform-specific agents (10 agents) - Priority 3
    - Specialized marketing agents (9 agents) - Priority 3-4

    Total: 54 production-ready marketing agents for PNC operations.
    """
    all_agents: AgentDict = {}

    # Combine all agent registries
    all_agents.update(_register_law_firm_agents())
    all_agents.update(_register_core_marketing_agents())
    all_agents.update(_register_platform_specific_agents())
    all_agents.update(_register_specialized_marketing_agents())

    return all_agents
