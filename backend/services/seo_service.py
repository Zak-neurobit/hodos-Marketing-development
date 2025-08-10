"""
SEO Service
Comprehensive search engine optimization features
"""

import httpx
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc
import json
from bs4 import BeautifulSoup
import re
from urllib.parse import urlparse, urljoin

from models import Workspace
from models.seo import (
    SEOProject, Keyword, RankHistory, SiteAudit, AuditIssue,
    Backlink, SEOPage, ContentOptimization, SearchConsoleData,
    KeywordDifficulty, RankChangeDirection
)
from services.ai_content_service import AIContentService
from core.config import settings


class SEOService:
    """Service for SEO operations"""
    
    def __init__(self):
        self.ai_service = AIContentService()
        self.serp_api_key = getattr(settings, "SERP_API_KEY", "")
        self.moz_api_key = getattr(settings, "MOZ_API_KEY", "")
        self.ahrefs_api_key = getattr(settings, "AHREFS_API_KEY", "")
        
    # Project Management
    
    async def create_seo_project(
        self,
        workspace_id: str,
        name: str,
        domain: str,
        competitors: List[str] = None,
        target_location: str = "United States",
        db: AsyncSession = None
    ) -> SEOProject:
        """Create a new SEO project"""
        
        # Normalize domain
        domain = self._normalize_domain(domain)
        
        project = SEOProject(
            workspace_id=workspace_id,
            name=name,
            domain=domain,
            competitors=competitors or [],
            target_location=target_location
        )
        
        db.add(project)
        await db.commit()
        
        # Initial site crawl
        await self.crawl_website(str(project.id), db)
        
        return project
    
    # Keyword Research & Tracking
    
    async def keyword_research(
        self,
        seed_keywords: List[str],
        project_id: Optional[str] = None,
        include_questions: bool = True,
        include_related: bool = True,
        db: AsyncSession = None
    ) -> List[Dict[str, Any]]:
        """Perform keyword research"""
        
        keywords_data = []
        
        for seed in seed_keywords:
            # Get keyword suggestions from multiple sources
            suggestions = await self._get_keyword_suggestions(seed)
            
            # Get search volume and metrics
            for keyword in suggestions:
                metrics = await self._get_keyword_metrics(keyword)
                
                # Calculate difficulty
                difficulty = self._calculate_keyword_difficulty(metrics)
                
                keyword_data = {
                    "keyword": keyword,
                    "search_volume": metrics.get("search_volume", 0),
                    "cpc": metrics.get("cpc", 0.0),
                    "competition": metrics.get("competition", 0.0),
                    "difficulty": difficulty,
                    "trend": metrics.get("trend", []),
                    "serp_features": metrics.get("serp_features", [])
                }
                
                keywords_data.append(keyword_data)
                
                # Save to project if specified
                if project_id and db:
                    await self.add_keyword_to_project(
                        project_id=project_id,
                        keyword=keyword,
                        search_volume=keyword_data["search_volume"],
                        cpc=keyword_data["cpc"],
                        difficulty=difficulty,
                        db=db
                    )
        
        # Get questions if requested
        if include_questions:
            questions = await self._get_question_keywords(seed_keywords)
            keywords_data.extend(questions)
        
        # Get related keywords
        if include_related:
            related = await self._get_related_keywords(seed_keywords)
            keywords_data.extend(related)
        
        # Sort by search volume
        keywords_data.sort(key=lambda x: x.get("search_volume", 0), reverse=True)
        
        return keywords_data
    
    async def add_keyword_to_project(
        self,
        project_id: str,
        keyword: str,
        search_volume: int = 0,
        cpc: float = 0.0,
        difficulty: str = KeywordDifficulty.MEDIUM,
        keyword_group: Optional[str] = None,
        db: AsyncSession = None
    ) -> Keyword:
        """Add keyword to track"""
        
        keyword_obj = Keyword(
            project_id=project_id,
            keyword=keyword.lower(),
            keyword_group=keyword_group,
            search_volume=search_volume,
            cpc=cpc,
            difficulty=difficulty
        )
        
        db.add(keyword_obj)
        await db.commit()
        
        # Get initial ranking
        await self.check_keyword_ranking(str(keyword_obj.id), db)
        
        return keyword_obj
    
    async def check_keyword_ranking(
        self,
        keyword_id: str,
        db: AsyncSession
    ) -> Optional[int]:
        """Check current ranking for a keyword"""
        
        # Get keyword and project
        result = await db.execute(
            select(Keyword).where(Keyword.id == keyword_id)
        )
        keyword = result.scalar_one_or_none()
        
        if not keyword:
            return None
        
        result = await db.execute(
            select(SEOProject).where(SEOProject.id == keyword.project_id)
        )
        project = result.scalar_one_or_none()
        
        # Check SERP
        ranking_data = await self._check_serp_position(
            keyword.keyword,
            project.domain,
            project.target_location
        )
        
        if ranking_data:
            # Update keyword
            keyword.previous_position = keyword.current_position
            keyword.current_position = ranking_data["position"]
            keyword.ranking_url = ranking_data["url"]
            keyword.serp_features = ranking_data.get("serp_features", [])
            keyword.last_updated = datetime.utcnow()
            
            if not keyword.best_position or ranking_data["position"] < keyword.best_position:
                keyword.best_position = ranking_data["position"]
            
            # Add to history
            change_direction = self._get_rank_change_direction(
                keyword.previous_position,
                keyword.current_position
            )
            
            history = RankHistory(
                project_id=keyword.project_id,
                keyword_id=keyword_id,
                position=ranking_data["position"],
                url=ranking_data["url"],
                serp_features=ranking_data.get("serp_features", []),
                change_direction=change_direction,
                change_amount=abs((keyword.previous_position or 0) - ranking_data["position"])
            )
            
            db.add(history)
            await db.commit()
            
            return ranking_data["position"]
        
        return None
    
    # Site Audit
    
    async def crawl_website(
        self,
        project_id: str,
        db: AsyncSession
    ) -> SiteAudit:
        """Crawl website and perform SEO audit"""
        
        # Create audit record
        audit = SiteAudit(
            project_id=project_id,
            crawl_status="running",
            started_at=datetime.utcnow()
        )
        
        db.add(audit)
        await db.commit()
        
        # Get project
        result = await db.execute(
            select(SEOProject).where(SEOProject.id == project_id)
        )
        project = result.scalar_one_or_none()
        
        try:
            # Crawl pages
            pages = await self._crawl_pages(project.domain, limit=500)
            audit.pages_crawled = len(pages)
            
            # Analyze each page
            issues = []
            for page_url, page_data in pages.items():
                # Create page record
                page = await self._analyze_page(
                    project_id=project_id,
                    url=page_url,
                    content=page_data.get("content", ""),
                    db=db
                )
                
                # Check for issues
                page_issues = await self._check_page_issues(page, page_data)
                issues.extend(page_issues)
            
            # Categorize issues
            critical_issues = [i for i in issues if i["severity"] == "critical"]
            warnings = [i for i in issues if i["severity"] == "warning"]
            notices = [i for i in issues if i["severity"] == "notice"]
            
            # Update audit
            audit.issues_found = len(critical_issues)
            audit.warnings_found = len(warnings)
            audit.notices_found = len(notices)
            audit.critical_issues = critical_issues[:10]  # Top 10
            audit.warnings = warnings[:10]
            audit.notices = notices[:10]
            
            # Calculate health score
            audit.health_score = self._calculate_health_score(
                pages_crawled=audit.pages_crawled,
                critical=len(critical_issues),
                warnings=len(warnings)
            )
            
            # Save individual issues
            for issue_data in issues:
                issue = AuditIssue(
                    audit_id=str(audit.id),
                    issue_type=issue_data["type"],
                    severity=issue_data["severity"],
                    url=issue_data.get("url"),
                    element=issue_data.get("element"),
                    title=issue_data["title"],
                    description=issue_data["description"],
                    recommendation=issue_data["recommendation"],
                    details=issue_data.get("details", {})
                )
                db.add(issue)
            
            audit.crawl_status = "completed"
            audit.completed_at = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Site audit failed: {str(e)}")
            audit.crawl_status = "failed"
            audit.completed_at = datetime.utcnow()
        
        # Update project
        project.last_crawled_at = datetime.utcnow()
        
        await db.commit()
        return audit
    
    # Content Optimization
    
    async def optimize_content(
        self,
        page_id: str,
        target_keyword: str,
        db: AsyncSession
    ) -> ContentOptimization:
        """Generate AI-powered content optimization suggestions"""
        
        # Get page data
        result = await db.execute(
            select(SEOPage).where(SEOPage.id == page_id)
        )
        page = result.scalar_one_or_none()
        
        if not page:
            raise ValueError("Page not found")
        
        # Get keyword data
        result = await db.execute(
            select(Keyword).where(
                and_(
                    Keyword.project_id == page.project_id,
                    Keyword.keyword == target_keyword.lower()
                )
            )
        )
        keyword = result.scalar_one_or_none()
        
        # Analyze current content
        content_analysis = self._analyze_content_optimization(
            page.title or "",
            page.meta_description or "",
            page.h1 or "",
            page.word_count or 0,
            target_keyword
        )
        
        # Get competitor data
        competitor_analysis = await self._analyze_competitors(
            target_keyword,
            page.project_id,
            db
        )
        
        # Generate suggestions using AI
        optimization_suggestions = await self._generate_optimization_suggestions(
            page=page,
            keyword=target_keyword,
            current_analysis=content_analysis,
            competitor_data=competitor_analysis
        )
        
        # Create optimization record
        optimization = ContentOptimization(
            page_id=page_id,
            keyword_id=str(keyword.id) if keyword else None,
            keyword_density=content_analysis["keyword_density"],
            recommended_density=content_analysis["recommended_density"],
            title_suggestions=optimization_suggestions["titles"],
            meta_description_suggestions=optimization_suggestions["meta_descriptions"],
            h1_suggestions=optimization_suggestions["h1s"],
            content_suggestions=optimization_suggestions["content"],
            lsi_keywords=optimization_suggestions["lsi_keywords"],
            related_keywords=optimization_suggestions["related_keywords"],
            competitor_avg_word_count=competitor_analysis.get("avg_word_count", 0),
            competitor_common_topics=competitor_analysis.get("common_topics", []),
            optimization_score=self._calculate_optimization_score(
                content_analysis,
                competitor_analysis
            )
        )
        
        db.add(optimization)
        await db.commit()
        
        return optimization
    
    # Backlink Analysis
    
    async def analyze_backlinks(
        self,
        project_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Analyze backlink profile"""
        
        # Get project
        result = await db.execute(
            select(SEOProject).where(SEOProject.id == project_id)
        )
        project = result.scalar_one_or_none()
        
        # Fetch backlinks from API
        backlinks_data = await self._fetch_backlinks(project.domain)
        
        # Process and save backlinks
        new_backlinks = 0
        lost_backlinks = 0
        
        for link_data in backlinks_data:
            # Check if exists
            result = await db.execute(
                select(Backlink).where(
                    and_(
                        Backlink.project_id == project_id,
                        Backlink.source_url == link_data["source_url"],
                        Backlink.target_url == link_data["target_url"]
                    )
                )
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                # New backlink
                backlink = Backlink(
                    project_id=project_id,
                    source_url=link_data["source_url"],
                    target_url=link_data["target_url"],
                    anchor_text=link_data.get("anchor_text"),
                    is_follow=link_data.get("is_follow", True),
                    source_domain=urlparse(link_data["source_url"]).netloc,
                    domain_authority=link_data.get("domain_authority", 0),
                    page_authority=link_data.get("page_authority", 0),
                    spam_score=link_data.get("spam_score", 0)
                )
                db.add(backlink)
                new_backlinks += 1
            else:
                # Update existing
                existing.last_seen = datetime.utcnow()
                existing.status = "live"
        
        # Check for lost backlinks
        result = await db.execute(
            select(Backlink).where(
                and_(
                    Backlink.project_id == project_id,
                    Backlink.status == "live",
                    Backlink.last_seen < datetime.utcnow() - timedelta(days=7)
                )
            )
        )
        lost = result.scalars().all()
        
        for backlink in lost:
            backlink.status = "lost"
            lost_backlinks += 1
        
        await db.commit()
        
        # Generate summary
        result = await db.execute(
            select(
                func.count(Backlink.id).label("total"),
                func.count(func.distinct(Backlink.source_domain)).label("referring_domains"),
                func.avg(Backlink.domain_authority).label("avg_da")
            ).where(
                and_(
                    Backlink.project_id == project_id,
                    Backlink.status == "live"
                )
            )
        )
        summary = result.first()
        
        return {
            "total_backlinks": summary.total,
            "referring_domains": summary.referring_domains,
            "average_domain_authority": round(summary.avg_da or 0, 1),
            "new_backlinks_7d": new_backlinks,
            "lost_backlinks_7d": lost_backlinks,
            "top_anchors": await self._get_top_anchors(project_id, db),
            "top_pages": await self._get_top_linked_pages(project_id, db)
        }
    
    # Competitor Analysis
    
    async def analyze_competitor(
        self,
        project_id: str,
        competitor_domain: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Analyze competitor SEO performance"""
        
        competitor_domain = self._normalize_domain(competitor_domain)
        
        # Get their top keywords
        top_keywords = await self._get_competitor_keywords(competitor_domain)
        
        # Get their top pages
        top_pages = await self._get_competitor_top_pages(competitor_domain)
        
        # Get backlink profile
        backlink_profile = await self._get_competitor_backlinks(competitor_domain)
        
        # Content gap analysis
        content_gaps = await self._find_content_gaps(project_id, competitor_domain, db)
        
        return {
            "domain": competitor_domain,
            "estimated_traffic": top_keywords.get("total_traffic", 0),
            "total_keywords": len(top_keywords.get("keywords", [])),
            "top_keywords": top_keywords.get("keywords", [])[:20],
            "top_pages": top_pages[:10],
            "backlink_summary": backlink_profile,
            "content_gaps": content_gaps[:20],
            "recommendations": await self._generate_competitor_recommendations(
                project_id,
                competitor_domain,
                content_gaps,
                db
            )
        }
    
    # Reporting
    
    async def generate_seo_report(
        self,
        project_id: str,
        date_range: int = 30,  # days
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate comprehensive SEO report"""
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=date_range)
        
        # Get project
        result = await db.execute(
            select(SEOProject).where(SEOProject.id == project_id)
        )
        project = result.scalar_one_or_none()
        
        # Rankings summary
        rankings = await self._get_rankings_summary(project_id, start_date, end_date, db)
        
        # Traffic data (from Search Console if connected)
        traffic = await self._get_traffic_data(project_id, start_date, end_date, db)
        
        # Technical health
        result = await db.execute(
            select(SiteAudit)
            .where(SiteAudit.project_id == project_id)
            .order_by(desc(SiteAudit.created_at))
            .limit(1)
        )
        latest_audit = result.scalar_one_or_none()
        
        # Backlinks
        backlinks = await self.analyze_backlinks(project_id, db)
        
        return {
            "project": {
                "name": project.name,
                "domain": project.domain,
                "report_period": f"{start_date.date()} to {end_date.date()}"
            },
            "rankings": rankings,
            "traffic": traffic,
            "technical_health": {
                "score": latest_audit.health_score if latest_audit else 0,
                "critical_issues": latest_audit.issues_found if latest_audit else 0,
                "warnings": latest_audit.warnings_found if latest_audit else 0,
                "last_audit": latest_audit.created_at.isoformat() if latest_audit else None
            },
            "backlinks": backlinks,
            "top_opportunities": await self._identify_opportunities(project_id, db),
            "action_items": await self._generate_action_items(project_id, db)
        }
    
    # Helper methods
    
    def _normalize_domain(self, domain: str) -> str:
        """Normalize domain format"""
        domain = domain.lower().strip()
        domain = re.sub(r'^https?://', '', domain)
        domain = re.sub(r'^www\.', '', domain)
        domain = domain.rstrip('/')
        return domain
    
    async def _get_keyword_suggestions(self, seed: str) -> List[str]:
        """Get keyword suggestions from various sources"""
        suggestions = [seed]
        
        # Google Suggest API simulation
        # In production, use actual APIs
        
        # Add variations
        suggestions.extend([
            f"{seed} near me",
            f"best {seed}",
            f"{seed} services",
            f"{seed} company",
            f"top {seed}",
            f"{seed} reviews",
            f"affordable {seed}",
            f"{seed} cost",
            f"how to {seed}",
            f"{seed} guide"
        ])
        
        return suggestions
    
    async def _get_keyword_metrics(self, keyword: str) -> Dict[str, Any]:
        """Get keyword metrics from API"""
        # In production, use actual keyword data APIs
        # Simulated data for demo
        
        import random
        
        return {
            "search_volume": random.randint(10, 10000),
            "cpc": round(random.uniform(0.5, 25.0), 2),
            "competition": round(random.random(), 2),
            "trend": [random.randint(50, 150) for _ in range(12)],
            "serp_features": random.sample(
                ["featured_snippet", "local_pack", "knowledge_panel", "people_also_ask"],
                k=random.randint(0, 3)
            )
        }
    
    def _calculate_keyword_difficulty(self, metrics: Dict[str, Any]) -> str:
        """Calculate keyword difficulty based on metrics"""
        competition = metrics.get("competition", 0)
        
        if competition < 0.2:
            return KeywordDifficulty.EASY
        elif competition < 0.5:
            return KeywordDifficulty.MEDIUM
        elif competition < 0.8:
            return KeywordDifficulty.HARD
        else:
            return KeywordDifficulty.VERY_HARD
    
    async def _check_serp_position(
        self,
        keyword: str,
        domain: str,
        location: str
    ) -> Optional[Dict[str, Any]]:
        """Check SERP position for keyword"""
        # In production, use SERP API
        # Simulated for demo
        
        import random
        if random.random() > 0.3:  # 70% chance of ranking
            position = random.randint(1, 100)
            return {
                "position": position,
                "url": f"https://{domain}/{keyword.replace(' ', '-')}",
                "serp_features": []
            }
        return None
    
    def _get_rank_change_direction(
        self,
        previous: Optional[int],
        current: Optional[int]
    ) -> str:
        """Determine rank change direction"""
        if not previous and current:
            return RankChangeDirection.NEW
        elif previous and not current:
            return RankChangeDirection.LOST
        elif not previous or not current:
            return RankChangeDirection.STABLE
        elif current < previous:
            return RankChangeDirection.UP
        elif current > previous:
            return RankChangeDirection.DOWN
        else:
            return RankChangeDirection.STABLE
    
    async def _crawl_pages(
        self,
        domain: str,
        limit: int = 500
    ) -> Dict[str, Dict[str, Any]]:
        """Crawl website pages"""
        # In production, use proper web crawler
        # Simplified for demo
        
        pages = {}
        base_url = f"https://{domain}"
        
        # Simulate crawling
        sample_pages = [
            "/",
            "/about",
            "/services",
            "/contact",
            "/blog",
            "/pricing",
            "/team",
            "/testimonials"
        ]
        
        for path in sample_pages[:limit]:
            url = urljoin(base_url, path)
            pages[url] = {
                "status_code": 200,
                "content": "<html>...</html>",  # Would be actual HTML
                "headers": {},
                "load_time": 1.2
            }
        
        return pages
    
    async def _analyze_page(
        self,
        project_id: str,
        url: str,
        content: str,
        db: AsyncSession
    ) -> SEOPage:
        """Analyze individual page SEO"""
        # Parse HTML
        soup = BeautifulSoup(content, 'html.parser') if content else None
        
        # Extract SEO elements
        title = soup.find('title').text if soup and soup.find('title') else ""
        meta_desc = soup.find('meta', {'name': 'description'})
        meta_desc = meta_desc.get('content', '') if meta_desc else ""
        h1 = soup.find('h1').text if soup and soup.find('h1') else ""
        
        # Count elements
        word_count = len(content.split()) if content else 0
        images = len(soup.find_all('img')) if soup else 0
        
        # Create or update page
        result = await db.execute(
            select(SEOPage).where(
                and_(
                    SEOPage.project_id == project_id,
                    SEOPage.url == url
                )
            )
        )
        page = result.scalar_one_or_none()
        
        if not page:
            page = SEOPage(project_id=project_id, url=url)
            db.add(page)
        
        page.title = title[:500]
        page.meta_description = meta_desc
        page.h1 = h1[:500]
        page.word_count = word_count
        page.images = images
        page.last_crawled = datetime.utcnow()
        
        # Calculate scores
        page.content_score = self._calculate_content_score(page)
        page.technical_score = 85  # Simplified
        page.overall_score = (page.content_score + page.technical_score) // 2
        
        await db.commit()
        return page
    
    def _calculate_content_score(self, page: SEOPage) -> int:
        """Calculate content quality score"""
        score = 100
        
        # Title checks
        if not page.title:
            score -= 20
        elif len(page.title) > 60:
            score -= 10
        
        # Meta description
        if not page.meta_description:
            score -= 15
        elif len(page.meta_description) > 160:
            score -= 5
        
        # H1
        if not page.h1:
            score -= 15
        
        # Content length
        if page.word_count < 300:
            score -= 20
        elif page.word_count < 600:
            score -= 10
        
        return max(0, score)
    
    async def _check_page_issues(
        self,
        page: SEOPage,
        page_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Check page for SEO issues"""
        issues = []
        
        # Title issues
        if not page.title:
            issues.append({
                "type": "missing_title",
                "severity": "critical",
                "url": page.url,
                "element": "title",
                "title": "Missing Page Title",
                "description": "This page has no title tag",
                "recommendation": "Add a unique, descriptive title tag under 60 characters"
            })
        elif len(page.title) > 60:
            issues.append({
                "type": "long_title",
                "severity": "warning",
                "url": page.url,
                "element": "title",
                "title": "Title Too Long",
                "description": f"Title is {len(page.title)} characters (recommended: under 60)",
                "recommendation": "Shorten the title to ensure it displays properly in search results"
            })
        
        # Meta description issues
        if not page.meta_description:
            issues.append({
                "type": "missing_meta_description",
                "severity": "warning",
                "url": page.url,
                "element": "meta_description",
                "title": "Missing Meta Description",
                "description": "No meta description found",
                "recommendation": "Add a compelling meta description under 160 characters"
            })
        
        # H1 issues
        if not page.h1:
            issues.append({
                "type": "missing_h1",
                "severity": "critical",
                "url": page.url,
                "element": "h1",
                "title": "Missing H1 Tag",
                "description": "No H1 heading found on the page",
                "recommendation": "Add one H1 tag that describes the page content"
            })
        
        # Content issues
        if page.word_count < 300:
            issues.append({
                "type": "thin_content",
                "severity": "warning",
                "url": page.url,
                "element": "content",
                "title": "Thin Content",
                "description": f"Page has only {page.word_count} words",
                "recommendation": "Add more valuable content (aim for at least 600 words)"
            })
        
        return issues
    
    def _calculate_health_score(
        self,
        pages_crawled: int,
        critical: int,
        warnings: int
    ) -> int:
        """Calculate overall site health score"""
        if pages_crawled == 0:
            return 0
        
        # Start with perfect score
        score = 100
        
        # Deduct for issues
        score -= (critical * 5)  # 5 points per critical issue
        score -= (warnings * 2)  # 2 points per warning
        
        # Factor in issue density
        issue_density = (critical + warnings) / pages_crawled
        if issue_density > 0.5:
            score -= 10
        
        return max(0, min(100, score))
    
    async def _generate_optimization_suggestions(
        self,
        page: SEOPage,
        keyword: str,
        current_analysis: Dict[str, Any],
        competitor_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate AI-powered optimization suggestions"""
        
        # Use AI to generate suggestions
        title_prompt = f"Generate 3 SEO-optimized title tags for a page about '{keyword}'. Current title: '{page.title}'. Keep under 60 characters."
        titles = await self.ai_service.generate_content({
            "prompt": title_prompt,
            "max_tokens": 200
        })
        
        meta_prompt = f"Generate 3 compelling meta descriptions for a page about '{keyword}'. Keep under 160 characters."
        meta_descriptions = await self.ai_service.generate_content({
            "prompt": meta_prompt,
            "max_tokens": 300
        })
        
        # Parse AI responses (simplified)
        suggestions = {
            "titles": titles.split('\n')[:3],
            "meta_descriptions": meta_descriptions.split('\n')[:3],
            "h1s": [
                f"Expert {keyword} Services",
                f"Professional {keyword} Solutions",
                f"Top-Rated {keyword} Provider"
            ],
            "content": [
                f"Add a section about '{keyword} benefits'",
                f"Include case studies related to {keyword}",
                f"Expand on {keyword} process/methodology",
                f"Add FAQ section about {keyword}"
            ],
            "lsi_keywords": [
                f"{keyword} services",
                f"{keyword} company",
                f"professional {keyword}",
                f"{keyword} near me",
                f"best {keyword}"
            ],
            "related_keywords": competitor_data.get("common_keywords", [])
        }
        
        return suggestions
    
    def _analyze_content_optimization(
        self,
        title: str,
        meta_desc: str,
        h1: str,
        word_count: int,
        keyword: str
    ) -> Dict[str, Any]:
        """Analyze current content optimization"""
        
        # Calculate keyword density
        all_text = f"{title} {meta_desc} {h1}".lower()
        keyword_count = all_text.count(keyword.lower())
        total_words = len(all_text.split())
        
        keyword_density = (keyword_count / total_words * 100) if total_words > 0 else 0
        
        return {
            "keyword_density": round(keyword_density, 2),
            "recommended_density": 2.5,  # 2-3% is generally good
            "keyword_in_title": keyword.lower() in title.lower(),
            "keyword_in_meta": keyword.lower() in meta_desc.lower(),
            "keyword_in_h1": keyword.lower() in h1.lower(),
            "word_count": word_count,
            "recommended_word_count": 1500
        }
    
    async def _analyze_competitors(
        self,
        keyword: str,
        project_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Analyze competitor content for keyword"""
        # In production, scrape actual competitor data
        # Simplified for demo
        
        return {
            "avg_word_count": 1800,
            "common_topics": [
                "Benefits and advantages",
                "Process explanation",
                "Pricing information",
                "Case studies",
                "FAQ section"
            ],
            "common_keywords": [
                f"professional {keyword}",
                f"{keyword} experts",
                f"certified {keyword}",
                f"{keyword} consultation",
                f"{keyword} strategy"
            ]
        }
    
    def _calculate_optimization_score(
        self,
        content_analysis: Dict[str, Any],
        competitor_analysis: Dict[str, Any]
    ) -> int:
        """Calculate content optimization score"""
        score = 50  # Base score
        
        # Keyword placement
        if content_analysis["keyword_in_title"]:
            score += 15
        if content_analysis["keyword_in_meta"]:
            score += 10
        if content_analysis["keyword_in_h1"]:
            score += 10
        
        # Content length
        word_ratio = content_analysis["word_count"] / competitor_analysis["avg_word_count"]
        if word_ratio >= 0.9:
            score += 15
        elif word_ratio >= 0.7:
            score += 10
        elif word_ratio >= 0.5:
            score += 5
        
        return min(100, score)
    
    async def _get_question_keywords(self, seeds: List[str]) -> List[Dict[str, Any]]:
        """Get question-based keywords"""
        questions = []
        question_words = ["what", "how", "why", "when", "where", "who", "which"]
        
        for seed in seeds:
            for q_word in question_words:
                questions.append({
                    "keyword": f"{q_word} {seed}",
                    "search_volume": 100,  # Would use real data
                    "difficulty": "easy",
                    "intent": "informational"
                })
        
        return questions
    
    async def _get_related_keywords(self, seeds: List[str]) -> List[Dict[str, Any]]:
        """Get semantically related keywords"""
        # In production, use LSI/semantic analysis
        related = []
        
        for seed in seeds:
            # Add variations
            related.extend([
                {"keyword": f"{seed} tips", "search_volume": 200},
                {"keyword": f"{seed} guide", "search_volume": 300},
                {"keyword": f"{seed} checklist", "search_volume": 150},
                {"keyword": f"{seed} mistakes", "search_volume": 250}
            ])
        
        return related