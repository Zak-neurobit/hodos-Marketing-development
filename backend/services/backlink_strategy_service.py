"""
Backlink Strategy Service
Aggressive link building automation with AI
"""

import asyncio
import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import aiohttp
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from openai import AsyncOpenAI
import uuid
from collections import defaultdict
import re

from models.backlink_strategy import (
    BacklinkStrategy, LinkBuildingCampaign, LinkTarget,
    LinkProspect, OutreachMessage, ContentAsset,
    LinkMonitoring, CompetitorBacklinks,
    LinkType, OutreachStatus, LinkQuality
)
from models import Workspace
from core.config import settings


class BacklinkStrategyService:
    """Aggressive backlink building with AI automation"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
    # Strategy Creation
    
    async def create_backlink_strategy(
        self,
        workspace_id: str,
        business_data: Dict[str, Any],
        db: AsyncSession
    ) -> BacklinkStrategy:
        """Create aggressive backlink strategy"""
        
        # Create strategy
        strategy = BacklinkStrategy(
            workspace_id=workspace_id,
            business_name=business_data['name'],
            business_type=business_data.get('type', 'attorney'),
            target_keywords=business_data.get('keywords', []),
            competitors=business_data.get('competitors', [])
        )
        
        # Set aggressive targets based on business type
        if business_data.get('type') == 'attorney':
            strategy.monthly_link_target = 75  # Aggressive for attorneys
            strategy.legal_directories = await self._get_legal_directories()
            strategy.bar_associations = await self._get_bar_associations(
                business_data.get('location')
            )
            strategy.legal_publications = await self._get_legal_publications()
        else:
            strategy.monthly_link_target = 50
            
        # Configure quality distribution
        strategy.quality_distribution = {
            "premium": 15,   # DR 70+ sites
            "high": 35,      # DR 50-69
            "medium": 35,    # DR 30-49
            "low": 15        # DR 10-29
        }
        
        db.add(strategy)
        await db.commit()
        
        # Create initial campaigns
        await self._create_initial_campaigns(strategy, business_data, db)
        
        return strategy
    
    async def _get_legal_directories(self) -> List[Dict[str, Any]]:
        """Get high-value legal directories"""
        return [
            {"name": "Avvo", "dr": 91, "type": "profile", "cost": 0},
            {"name": "Martindale-Hubbell", "dr": 84, "type": "profile", "cost": 0},
            {"name": "FindLaw", "dr": 83, "type": "profile", "cost": 299},
            {"name": "Justia", "dr": 90, "type": "profile", "cost": 0},
            {"name": "Lawyers.com", "dr": 78, "type": "profile", "cost": 0},
            {"name": "Super Lawyers", "dr": 85, "type": "profile", "cost": 0},
            {"name": "Best Lawyers", "dr": 77, "type": "profile", "cost": 0},
            {"name": "Legal500", "dr": 74, "type": "profile", "cost": 0},
            {"name": "Chambers and Partners", "dr": 76, "type": "profile", "cost": 0},
            {"name": "NOLO", "dr": 86, "type": "content", "cost": 0}
        ]
    
    async def _get_bar_associations(self, location: str) -> List[Dict[str, Any]]:
        """Get bar association link opportunities"""
        # This would integrate with a database of bar associations
        return [
            {"name": f"{location} State Bar", "dr": 65, "type": "member_profile"},
            {"name": f"{location} County Bar", "dr": 45, "type": "member_profile"},
            {"name": "American Bar Association", "dr": 89, "type": "author_bio"},
            {"name": f"{location} Trial Lawyers Association", "dr": 55, "type": "member"}
        ]
    
    async def _get_legal_publications(self) -> List[Dict[str, Any]]:
        """Get legal publication opportunities"""
        return [
            {"name": "Law360", "dr": 88, "type": "expert_commentary"},
            {"name": "The National Law Review", "dr": 77, "type": "guest_post"},
            {"name": "Above the Law", "dr": 82, "type": "guest_post"},
            {"name": "JD Supra", "dr": 76, "type": "syndication"},
            {"name": "Legal Reader", "dr": 65, "type": "guest_post"},
            {"name": "The Legal Examiner", "dr": 68, "type": "contributor"}
        ]
    
    async def _create_initial_campaigns(
        self,
        strategy: BacklinkStrategy,
        business_data: Dict[str, Any],
        db: AsyncSession
    ) -> None:
        """Create initial link building campaigns"""
        
        campaigns = []
        
        if business_data.get('type') == 'attorney':
            # Attorney-specific campaigns
            campaigns.extend([
                {
                    "name": "Legal Directory Domination",
                    "campaign_type": "directory",
                    "target_link_type": LinkType.CITATION,
                    "target_domains": [d['name'] for d in strategy.legal_directories],
                    "budget_allocated": 2000
                },
                {
                    "name": "Legal Publication Guest Posts",
                    "campaign_type": "guest_post",
                    "target_link_type": LinkType.GUEST_POST,
                    "target_domains": [p['name'] for p in strategy.legal_publications],
                    "budget_allocated": 3000
                },
                {
                    "name": "Bar Association Profiles",
                    "campaign_type": "association",
                    "target_link_type": LinkType.CITATION,
                    "target_domains": [b['name'] for b in strategy.bar_associations],
                    "budget_allocated": 500
                },
                {
                    "name": "Legal Scholarship Program",
                    "campaign_type": "scholarship",
                    "target_link_type": LinkType.SCHOLARSHIP,
                    "budget_allocated": 5000
                },
                {
                    "name": "Case Study Publications",
                    "campaign_type": "case_study",
                    "target_link_type": LinkType.CASE_STUDY,
                    "budget_allocated": 2000
                }
            ])
        
        # Universal campaigns
        campaigns.extend([
            {
                "name": "HARO Legal Expert",
                "campaign_type": "haro",
                "target_link_type": LinkType.HARO,
                "budget_allocated": 1000
            },
            {
                "name": "Local Citation Building",
                "campaign_type": "citation",
                "target_link_type": LinkType.CITATION,
                "budget_allocated": 1500
            },
            {
                "name": "Resource Page Link Building",
                "campaign_type": "resource",
                "target_link_type": LinkType.RESOURCE_PAGE,
                "budget_allocated": 2000
            },
            {
                "name": "Broken Link Recovery",
                "campaign_type": "broken_link",
                "target_link_type": LinkType.BROKEN_LINK,
                "budget_allocated": 1500
            },
            {
                "name": "Strategic Partnerships",
                "campaign_type": "partnership",
                "target_link_type": LinkType.PARTNERSHIP,
                "budget_allocated": 3000
            }
        ])
        
        # Create campaigns
        for campaign_data in campaigns:
            campaign = LinkBuildingCampaign(
                strategy_id=strategy.id,
                **campaign_data
            )
            db.add(campaign)
        
        await db.commit()
    
    # Link Prospecting
    
    async def find_link_prospects(
        self,
        campaign_id: str,
        db: AsyncSession
    ) -> List[LinkTarget]:
        """Find high-value link prospects"""
        
        campaign = await db.get(LinkBuildingCampaign, campaign_id)
        strategy = await db.get(BacklinkStrategy, campaign.strategy_id)
        
        prospects = []
        
        if campaign.campaign_type == "guest_post":
            prospects = await self._find_guest_post_opportunities(strategy, campaign)
        elif campaign.campaign_type == "broken_link":
            prospects = await self._find_broken_link_opportunities(strategy, campaign)
        elif campaign.campaign_type == "resource":
            prospects = await self._find_resource_pages(strategy, campaign)
        elif campaign.campaign_type == "haro":
            prospects = await self._find_haro_opportunities(strategy)
        elif campaign.campaign_type == "scholarship":
            prospects = await self._find_scholarship_pages(strategy)
        
        # Score and prioritize prospects
        scored_prospects = await self._score_prospects(prospects, strategy)
        
        # Save to database
        for prospect_data in scored_prospects[:50]:  # Top 50 prospects
            target = LinkTarget(
                strategy_id=strategy.id,
                **prospect_data
            )
            db.add(target)
        
        await db.commit()
        return scored_prospects
    
    async def _find_guest_post_opportunities(
        self,
        strategy: BacklinkStrategy,
        campaign: LinkBuildingCampaign
    ) -> List[Dict[str, Any]]:
        """Find guest posting opportunities"""
        
        search_queries = []
        
        if strategy.business_type == "attorney":
            search_queries = [
                f'"{strategy.business_name.split()[0]} law" "write for us"',
                '"legal advice" "guest post"',
                '"law blog" "contribute"',
                '"attorney" "submit article"',
                f'intitle:"write for us" {strategy.business_name.split()[0]} law'
            ]
        else:
            # Generic queries for other businesses
            search_queries = [
                f'"{strategy.business_type}" "write for us"',
                f'"{strategy.business_type}" "guest post"',
                f'intitle:"write for us" {strategy.business_type}'
            ]
        
        # Simulate finding opportunities (would use actual search API)
        opportunities = []
        for query in search_queries:
            # Add mock data - in production, this would search Google
            opportunities.extend([
                {
                    "domain": f"example-{i}.com",
                    "domain_rating": 50 + i * 5,
                    "relevance_score": 80 + i,
                    "link_opportunities": ["guest-post"],
                    "contact_found": True,
                    "quality_tier": LinkQuality.HIGH
                }
                for i in range(5)
            ])
        
        return opportunities
    
    async def _find_broken_link_opportunities(
        self,
        strategy: BacklinkStrategy,
        campaign: LinkBuildingCampaign
    ) -> List[Dict[str, Any]]:
        """Find broken link building opportunities"""
        
        # Find resource pages with broken links in the niche
        opportunities = []
        
        # Check competitor backlinks for broken links
        broken_links = await self._check_competitor_broken_links(strategy.competitors)
        
        for link in broken_links:
            opportunities.append({
                "domain": link['domain'],
                "domain_rating": link['dr'],
                "link_opportunities": [link['broken_url']],
                "relevance_score": 90,  # High relevance if competitor had it
                "quality_tier": self._determine_quality_tier(link['dr'])
            })
        
        return opportunities
    
    async def _check_competitor_broken_links(
        self,
        competitors: List[str]
    ) -> List[Dict[str, Any]]:
        """Check competitor backlinks for broken opportunities"""
        
        # This would integrate with Ahrefs/SEMrush API
        # For now, return mock data
        return [
            {
                "domain": "legalresource.com",
                "dr": 65,
                "broken_url": "/attorney-directory/old-page",
                "linking_page": "/resources/find-attorney"
            },
            {
                "domain": "businesslaw.org",
                "dr": 72,
                "broken_url": "/guides/startup-legal",
                "linking_page": "/resources/business-guides"
            }
        ]
    
    async def _find_resource_pages(
        self,
        strategy: BacklinkStrategy,
        campaign: LinkBuildingCampaign
    ) -> List[Dict[str, Any]]:
        """Find resource page link opportunities"""
        
        resource_queries = []
        
        if strategy.business_type == "attorney":
            resource_queries = [
                '"legal resources" inurl:resources',
                '"attorney directory" inurl:links',
                '"law firm" inurl:resources -inurl:pdf',
                f'"{strategy.business_name.split()[0]} law" resources'
            ]
        
        # Find relevant resource pages
        opportunities = []
        
        # Mock data - would use search API
        opportunities = [
            {
                "domain": "university.edu",
                "domain_rating": 78,
                "link_opportunities": ["/law-school/resources"],
                "relevance_score": 95,
                "quality_tier": LinkQuality.PREMIUM,
                "is_legal_site": True
            },
            {
                "domain": "chamber.org",
                "domain_rating": 55,
                "link_opportunities": ["/business-directory/legal"],
                "relevance_score": 85,
                "quality_tier": LinkQuality.HIGH
            }
        ]
        
        return opportunities
    
    async def _find_haro_opportunities(
        self,
        strategy: BacklinkStrategy
    ) -> List[Dict[str, Any]]:
        """Find HARO (Help a Reporter Out) opportunities"""
        
        # This would connect to HARO API or parse emails
        # Return relevant journalist queries
        
        opportunities = [
            {
                "domain": "forbes.com",
                "domain_rating": 95,
                "query": "Looking for legal experts on startup law",
                "deadline": datetime.utcnow() + timedelta(days=2),
                "relevance_score": 90,
                "quality_tier": LinkQuality.PREMIUM
            },
            {
                "domain": "entrepreneur.com",
                "domain_rating": 92,
                "query": "Need attorney insights on business formation",
                "deadline": datetime.utcnow() + timedelta(days=3),
                "relevance_score": 88,
                "quality_tier": LinkQuality.PREMIUM
            }
        ]
        
        return opportunities
    
    async def _find_scholarship_pages(
        self,
        strategy: BacklinkStrategy
    ) -> List[Dict[str, Any]]:
        """Find .edu scholarship link opportunities"""
        
        # Search for universities with scholarship pages
        opportunities = [
            {
                "domain": "lawschool.edu",
                "domain_rating": 82,
                "link_opportunities": ["/scholarships", "/financial-aid/external"],
                "relevance_score": 100,
                "quality_tier": LinkQuality.PREMIUM,
                "requirements": {
                    "scholarship_amount": 1000,
                    "annual_commitment": True
                }
            }
        ]
        
        return opportunities
    
    async def _score_prospects(
        self,
        prospects: List[Dict[str, Any]],
        strategy: BacklinkStrategy
    ) -> List[Dict[str, Any]]:
        """Score and prioritize link prospects with AI"""
        
        for prospect in prospects:
            # Calculate base score
            dr_score = prospect.get('domain_rating', 0) / 100 * 40
            relevance_score = prospect.get('relevance_score', 0) / 100 * 30
            
            # Quality tier bonus
            quality_bonus = {
                LinkQuality.PREMIUM: 20,
                LinkQuality.HIGH: 15,
                LinkQuality.MEDIUM: 10,
                LinkQuality.LOW: 5
            }.get(prospect.get('quality_tier'), 0)
            
            # Attorney-specific bonuses
            attorney_bonus = 0
            if strategy.business_type == "attorney":
                if prospect.get('is_legal_site'):
                    attorney_bonus += 10
                if prospect.get('bar_affiliated'):
                    attorney_bonus += 5
            
            # Calculate final score
            prospect['priority_score'] = (
                dr_score + relevance_score + quality_bonus + attorney_bonus
            )
            
            # AI success probability
            prospect['ai_success_probability'] = await self._predict_outreach_success(
                prospect, strategy
            )
        
        # Sort by priority score
        return sorted(prospects, key=lambda x: x['priority_score'], reverse=True)
    
    async def _predict_outreach_success(
        self,
        prospect: Dict[str, Any],
        strategy: BacklinkStrategy
    ) -> float:
        """Predict outreach success with AI"""
        
        prompt = f"""
        Predict the success probability of getting a backlink from this prospect:
        
        Domain: {prospect.get('domain')}
        Domain Rating: {prospect.get('domain_rating')}
        Site Type: {"Legal" if prospect.get('is_legal_site') else "General"}
        Our Business: {strategy.business_name} ({strategy.business_type})
        
        Consider:
        1. Domain authority and relevance
        2. Typical response rates for this site type
        3. Our value proposition strength
        4. Competition for this link
        
        Return a probability between 0-100.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        try:
            probability = float(response.choices[0].message.content.strip().replace('%', ''))
            return min(max(probability, 0), 100)
        except:
            return 50.0  # Default probability
    
    def _determine_quality_tier(self, dr: int) -> LinkQuality:
        """Determine link quality tier based on DR"""
        if dr >= 70:
            return LinkQuality.PREMIUM
        elif dr >= 50:
            return LinkQuality.HIGH
        elif dr >= 30:
            return LinkQuality.MEDIUM
        else:
            return LinkQuality.LOW
    
    # Outreach Automation
    
    async def create_outreach_campaign(
        self,
        campaign_id: str,
        target_ids: List[str],
        db: AsyncSession
    ) -> List[LinkProspect]:
        """Create automated outreach campaign"""
        
        campaign = await db.get(LinkBuildingCampaign, campaign_id)
        prospects = []
        
        for target_id in target_ids:
            target = await db.get(LinkTarget, target_id)
            
            # Find contact information
            contact_info = await self._find_contact_information(target.domain)
            
            # Create prospect
            prospect = LinkProspect(
                campaign_id=campaign_id,
                target_url=target.link_opportunities[0] if target.link_opportunities else target.domain,
                domain=target.domain,
                contact_email=contact_info.get('email'),
                contact_name=contact_info.get('name'),
                contact_found_via=contact_info.get('source'),
                page_authority=target.domain_rating,
                domain_authority=target.domain_rating,
                ai_quality_score=target.relevance_score
            )
            
            # Generate personalized outreach
            outreach_strategy = await self._generate_outreach_strategy(
                prospect, target, campaign
            )
            prospect.ai_recommended_approach = outreach_strategy
            
            prospects.append(prospect)
            db.add(prospect)
        
        await db.commit()
        return prospects
    
    async def _find_contact_information(
        self,
        domain: str
    ) -> Dict[str, Any]:
        """Find contact information for domain"""
        
        # This would integrate with Hunter.io, Apollo.io, etc.
        # For now, return mock data
        return {
            "email": f"editor@{domain}",
            "name": "Content Editor",
            "source": "hunter.io",
            "confidence": 85
        }
    
    async def _generate_outreach_strategy(
        self,
        prospect: LinkProspect,
        target: LinkTarget,
        campaign: LinkBuildingCampaign
    ) -> str:
        """Generate personalized outreach strategy with AI"""
        
        prompt = f"""
        Create a personalized outreach strategy for:
        
        Target Site: {target.domain}
        Campaign Type: {campaign.campaign_type}
        Our Business: Law firm specializing in {campaign.name}
        
        Consider:
        1. Site's content style and audience
        2. Value we can provide
        3. Personalization opportunities
        4. Best approach for this site type
        
        Provide specific recommendations for:
        - Subject line
        - Opening hook
        - Value proposition
        - Call to action
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        return response.choices[0].message.content
    
    async def send_outreach_emails(
        self,
        prospect_ids: List[str],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Send personalized outreach emails"""
        
        results = {
            "sent": 0,
            "failed": 0,
            "emails": []
        }
        
        for prospect_id in prospect_ids:
            prospect = await db.get(LinkProspect, prospect_id)
            campaign = await db.get(LinkBuildingCampaign, prospect.campaign_id)
            
            # Generate personalized email
            email_content = await self._generate_outreach_email(
                prospect, campaign
            )
            
            # Create outreach message record
            message = OutreachMessage(
                prospect_id=prospect_id,
                subject_line=email_content['subject'],
                message_body=email_content['body'],
                message_type="initial",
                ai_generated=True,
                personalization_tokens=email_content['personalization']
            )
            
            # Send email (would integrate with email service)
            sent = await self._send_email(
                prospect.contact_email,
                email_content['subject'],
                email_content['body']
            )
            
            if sent:
                message.sent_at = datetime.utcnow()
                prospect.status = OutreachStatus.CONTACTED
                prospect.emails_sent = 1
                prospect.last_contact_date = datetime.utcnow()
                prospect.next_follow_up = datetime.utcnow() + timedelta(days=3)
                results["sent"] += 1
            else:
                results["failed"] += 1
            
            db.add(message)
            results["emails"].append({
                "prospect": prospect.domain,
                "sent": sent,
                "subject": email_content['subject']
            })
        
        await db.commit()
        return results
    
    async def _generate_outreach_email(
        self,
        prospect: LinkProspect,
        campaign: LinkBuildingCampaign
    ) -> Dict[str, Any]:
        """Generate personalized outreach email with AI"""
        
        # Get strategy for context
        strategy = await campaign.strategy
        
        prompt = f"""
        Write a personalized outreach email for link building.
        
        Campaign Type: {campaign.campaign_type}
        Target Site: {prospect.domain}
        Contact Name: {prospect.contact_name or "Editor"}
        Our Business: {strategy.business_name}
        
        Requirements:
        1. Highly personalized opening (mention specific content on their site)
        2. Clear value proposition
        3. Natural, conversational tone
        4. Specific next steps
        5. Keep under 150 words
        
        For attorney outreach:
        - Emphasize expertise and credentials
        - Mention specific practice areas
        - Offer unique legal insights
        
        Format as:
        Subject: [subject line]
        Body: [email body]
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Parse response
        content = response.choices[0].message.content
        lines = content.split('\n')
        
        subject = ""
        body = ""
        
        for i, line in enumerate(lines):
            if line.startswith("Subject:"):
                subject = line.replace("Subject:", "").strip()
            elif line.startswith("Body:"):
                body = '\n'.join(lines[i:]).replace("Body:", "").strip()
                break
        
        return {
            "subject": subject,
            "body": body,
            "personalization": {
                "contact_name": prospect.contact_name,
                "domain": prospect.domain,
                "business_name": strategy.business_name
            }
        }
    
    async def _send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:
        """Send email via email service"""
        
        # This would integrate with SendGrid, Mailgun, etc.
        # For now, simulate sending
        return True if to_email else False
    
    # Content Creation
    
    async def create_linkable_content(
        self,
        workspace_id: str,
        content_type: str,
        topic: str,
        db: AsyncSession
    ) -> ContentAsset:
        """Create AI-generated linkable content"""
        
        # Generate content based on type
        if content_type == "legal_guide":
            content = await self._generate_legal_guide(topic)
        elif content_type == "infographic_data":
            content = await self._generate_infographic_data(topic)
        elif content_type == "case_study":
            content = await self._generate_case_study(topic)
        elif content_type == "tool":
            content = await self._generate_interactive_tool(topic)
        else:
            content = await self._generate_article(topic)
        
        # Create content asset
        asset = ContentAsset(
            workspace_id=workspace_id,
            title=content['title'],
            content_type=content_type,
            content_body=content['body'],
            meta_description=content['meta_description'],
            target_keywords=content['keywords'],
            word_count=len(content['body'].split()),
            ai_generated=True,
            ai_optimization_score=content.get('optimization_score', 85),
            industries=content.get('industries', ['legal']),
            suitable_for=content.get('suitable_for', ['attorney'])
        )
        
        db.add(asset)
        await db.commit()
        return asset
    
    async def _generate_legal_guide(self, topic: str) -> Dict[str, Any]:
        """Generate comprehensive legal guide"""
        
        prompt = f"""
        Create a comprehensive legal guide on: {topic}
        
        Requirements:
        1. 2000+ words of authoritative content
        2. Include recent law changes and cases
        3. Practical advice and examples
        4. Clear sections and headings
        5. FAQ section
        6. Disclaimer
        
        Make it genuinely valuable for readers and link-worthy.
        
        Format:
        Title: [compelling title]
        Meta Description: [155 chars max]
        Keywords: [5-7 relevant keywords]
        Content: [full guide content]
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=4000
        )
        
        # Parse response
        content = response.choices[0].message.content
        
        return {
            "title": f"Complete Guide to {topic} [2024 Updated]",
            "body": content,
            "meta_description": f"Expert legal guide on {topic}. Free consultation available.",
            "keywords": [topic.lower(), "legal guide", "attorney advice"],
            "optimization_score": 90
        }
    
    async def _generate_infographic_data(self, topic: str) -> Dict[str, Any]:
        """Generate data for infographic"""
        
        prompt = f"""
        Create compelling data and statistics for an infographic about: {topic}
        
        Include:
        1. 10-15 powerful statistics
        2. Sources for each stat
        3. Visual suggestions
        4. Key takeaways
        5. Call to action
        
        Focus on data that journalists and bloggers would want to cite.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        return {
            "title": f"{topic} Statistics That Will Shock You [Infographic]",
            "body": response.choices[0].message.content,
            "meta_description": f"Shocking statistics about {topic}. See the data.",
            "keywords": [topic.lower(), "statistics", "infographic", "data"],
            "optimization_score": 95
        }
    
    async def _generate_case_study(self, topic: str) -> Dict[str, Any]:
        """Generate case study content"""
        
        prompt = f"""
        Create a compelling case study about: {topic}
        
        Structure:
        1. Client challenge (anonymized)
        2. Our approach
        3. Implementation details
        4. Results and outcomes
        5. Client testimonial
        6. Key lessons learned
        
        Make it specific, credible, and results-focused.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        return {
            "title": f"How We Achieved [Result] in {topic}: A Case Study",
            "body": response.choices[0].message.content,
            "meta_description": f"Real case study: {topic} success story with proven results.",
            "keywords": [topic.lower(), "case study", "success story", "results"],
            "optimization_score": 88
        }
    
    async def _generate_interactive_tool(self, topic: str) -> Dict[str, Any]:
        """Generate specs for interactive tool"""
        
        prompt = f"""
        Design an interactive tool/calculator for: {topic}
        
        Include:
        1. Tool purpose and value proposition
        2. Input fields needed
        3. Calculations/logic
        4. Output/results format
        5. Embed code for others to use
        6. Lead capture strategy
        
        Make it genuinely useful and share-worthy.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        return {
            "title": f"Free {topic} Calculator - Instant Results",
            "body": response.choices[0].message.content,
            "meta_description": f"Free {topic} calculator. Get instant personalized results.",
            "keywords": [topic.lower(), "calculator", "free tool", "interactive"],
            "optimization_score": 98  # Tools get linked to frequently
        }
    
    async def _generate_article(self, topic: str) -> Dict[str, Any]:
        """Generate standard article content"""
        
        prompt = f"""
        Write an expert article about: {topic}
        
        Requirements:
        1. 1500+ words
        2. Unique angle or perspective
        3. Actionable advice
        4. Expert quotes (attributed properly)
        5. Current information
        6. Natural keyword usage
        
        Make it the best resource on this topic online.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        return {
            "title": f"{topic}: What You Need to Know in 2024",
            "body": response.choices[0].message.content,
            "meta_description": f"Expert insights on {topic}. Updated guide for 2024.",
            "keywords": [topic.lower(), "guide", "expert advice", "2024"],
            "optimization_score": 85
        }
    
    # Link Monitoring
    
    async def monitor_backlinks(
        self,
        workspace_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Monitor acquired backlinks"""
        
        # Get all monitored links
        links = await db.execute(
            select(LinkMonitoring).where(
                and_(
                    LinkMonitoring.workspace_id == workspace_id,
                    LinkMonitoring.is_live == True
                )
            )
        )
        links = links.scalars().all()
        
        results = {
            "total_monitored": len(links),
            "live": 0,
            "lost": 0,
            "nofollowed": 0,
            "alerts": []
        }
        
        for link in links:
            # Check link status (would use actual crawler)
            status = await self._check_link_status(link.source_url, link.target_url)
            
            if not status['found']:
                link.is_live = False
                link.times_lost += 1
                results["lost"] += 1
                
                if link.alert_if_lost:
                    results["alerts"].append({
                        "type": "link_lost",
                        "source": link.source_url,
                        "anchor": link.anchor_text
                    })
            elif status['nofollow'] and link.is_dofollow:
                link.is_dofollow = False
                results["nofollowed"] += 1
                
                if link.alert_if_nofollowed:
                    results["alerts"].append({
                        "type": "link_nofollowed",
                        "source": link.source_url
                    })
            else:
                results["live"] += 1
            
            link.last_checked = datetime.utcnow()
        
        await db.commit()
        return results
    
    async def _check_link_status(
        self,
        source_url: str,
        target_url: str
    ) -> Dict[str, Any]:
        """Check if link still exists and is dofollow"""
        
        # This would actually crawl the page
        # For now, simulate
        return {
            "found": True,
            "nofollow": False,
            "anchor_text": "Example Law Firm"
        }
    
    # Competitor Analysis
    
    async def analyze_competitor_backlinks(
        self,
        workspace_id: str,
        competitor_domain: str,
        db: AsyncSession
    ) -> List[CompetitorBacklinks]:
        """Analyze competitor backlink profile"""
        
        # Get competitor backlinks (would use Ahrefs API)
        backlinks = await self._fetch_competitor_backlinks(competitor_domain)
        
        opportunities = []
        
        for link in backlinks:
            # Check if we can replicate
            can_replicate = await self._assess_replication_opportunity(link)
            
            competitor_link = CompetitorBacklinks(
                workspace_id=workspace_id,
                competitor_domain=competitor_domain,
                source_url=link['source_url'],
                source_domain=link['source_domain'],
                anchor_text=link['anchor_text'],
                source_dr=link['dr'],
                source_traffic=link['traffic'],
                can_replicate=can_replicate['possible'],
                difficulty_score=can_replicate['difficulty'],
                priority_score=can_replicate['priority']
            )
            
            opportunities.append(competitor_link)
            db.add(competitor_link)
        
        await db.commit()
        return opportunities
    
    async def _fetch_competitor_backlinks(
        self,
        domain: str
    ) -> List[Dict[str, Any]]:
        """Fetch competitor backlinks from API"""
        
        # Mock data - would use Ahrefs/SEMrush
        return [
            {
                "source_url": "https://legalnews.com/articles/startup-law",
                "source_domain": "legalnews.com",
                "anchor_text": "leading startup attorney",
                "dr": 75,
                "traffic": 50000,
                "link_type": "editorial"
            },
            {
                "source_url": "https://university.edu/law/resources",
                "source_domain": "university.edu",
                "anchor_text": "recommended law firms",
                "dr": 82,
                "traffic": 100000,
                "link_type": "resource"
            }
        ]
    
    async def _assess_replication_opportunity(
        self,
        link: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Assess if we can replicate competitor's link"""
        
        prompt = f"""
        Assess this link replication opportunity:
        
        Source: {link['source_domain']} (DR: {link['dr']})
        Link Type: {link['link_type']}
        Anchor: {link['anchor_text']}
        
        Can we realistically get a similar link? Consider:
        1. Site's linking patterns
        2. Content requirements
        3. Relationship needs
        4. Cost/effort required
        
        Return:
        - Possibility (0-100)
        - Difficulty (0-100)
        - Priority (0-100)
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Parse response
        return {
            "possible": True,
            "difficulty": 65,
            "priority": 80
        }