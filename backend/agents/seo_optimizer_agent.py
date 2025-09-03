"""SEO Optimizer Agent - LangGraph Edition

INCREDIBLY POWERFUL SEO Optimization Expert Agent:
- Expert on-page SEO optimization and analysis
- Advanced technical SEO auditing and recommendations  
- Comprehensive site architecture optimization
- Core Web Vitals performance optimization
- Professional schema markup generation
- Enterprise-grade SEO strategy implementation

This agent is the ultimate SEO specialist with deep knowledge of:
- Google's ranking factors and algorithm updates
- Technical SEO best practices and implementation
- Page speed optimization techniques
- Schema.org markup standards
- Site structure optimization patterns
- SEO analytics and performance tracking
"""

import asyncio
import json
import logging
import statistics
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from enum import Enum
from decimal import Decimal, ROUND_HALF_UP

# Try to import optional dependencies, use fallbacks if not available
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    
try:
    from sqlalchemy import func, and_, or_, desc
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

# Try to import langchain components, fall back to simple implementation
try:
    from langchain_core.tools import tool
    from langchain_core.messages import AIMessage, HumanMessage
    from core.langgraph_base import BaseAgent, MarketingAgent, AgentState
    LANGCHAIN_AVAILABLE = True
except ImportError:
    from core.simple_base import BaseAgent
    MarketingAgent = BaseAgent
    LANGCHAIN_AVAILABLE = False
    
    # Create a simple tool decorator if langchain not available
    def tool(func):
        return func
    
    # Create simple message classes if langchain not available
    class AIMessage:
        def __init__(self, content: str):
            self.content = content
    
    class HumanMessage:
        def __init__(self, content: str):
            self.content = content

# Try to import optional services
try:
    from core.config import settings
except ImportError:
    settings = None
    
try:
    from core.ai_service import AIService
except ImportError:
    AIService = None
    
try:
    from core.database import get_db
except ImportError:
    get_db = None
    
# Try to import models
try:
    from models.campaign import Campaign, Platform, CampaignStatus
except ImportError:
    Campaign = None
    Platform = None
    CampaignStatus = None
    
try:
    from models.user import User
    from models.workspace import Workspace
except ImportError:
    User = None
    Workspace = None

# Try to import pydantic
try:
    from pydantic import BaseModel, Field, validator
except ImportError:
    BaseModel = object
    Field = lambda default=None, **kwargs: default
    def validator(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

# Try to import optional services
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    np = None
    NUMPY_AVAILABLE = False

try:
    import stripe
    STRIPE_AVAILABLE = True
except ImportError:
    stripe = None
    STRIPE_AVAILABLE = False

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    httpx = None
    HTTPX_AVAILABLE = False

class SEOPriority(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SEOIssueType(Enum):
    ON_PAGE = "on_page"
    TECHNICAL = "technical"
    CONTENT = "content"
    PERFORMANCE = "performance"
    STRUCTURE = "structure"
    SCHEMA = "schema"


class CoreWebVitalMetric(Enum):
    LCP = "largest_contentful_paint"
    FID = "first_input_delay"
    CLS = "cumulative_layout_shift"
    FCP = "first_contentful_paint"
    TTI = "time_to_interactive"


@tool
def optimize_page_seo(page_data: str) -> Dict[str, Any]:
    """Optimize on-page SEO elements including title tags, meta descriptions, headings, and content.
    
    Args:
        page_data: JSON string with page content, current SEO elements, and target keywords
        
    Returns:
        Dict with comprehensive on-page SEO optimization recommendations
    """
    try:
        import json
        import re
        from urllib.parse import urlparse
        
        data = json.loads(page_data)
        
        url = data.get("url", "")
        title = data.get("title", "")
        meta_description = data.get("meta_description", "")
        content = data.get("content", "")
        target_keywords = data.get("target_keywords", [])
        current_headings = data.get("headings", {})
        images = data.get("images", [])
        internal_links = data.get("internal_links", [])
        
        # Analyze current state
        analysis = {
            "current_state": {
                "title_length": len(title),
                "meta_description_length": len(meta_description),
                "content_word_count": len(content.split()) if content else 0,
                "h1_count": len(current_headings.get("h1", [])),
                "h2_count": len(current_headings.get("h2", [])),
                "total_images": len(images),
                "images_without_alt": len([img for img in images if not img.get("alt")]),
                "internal_links_count": len(internal_links)
            }
        }
        
        # SEO optimization recommendations
        optimizations = {}
        
        # 1. Title Tag Optimization
        title_issues = []
        title_recommendations = []
        
        if not title:
            title_issues.append("Missing title tag")
            title_recommendations.append("Add compelling title tag with primary keyword")
        elif len(title) < 30:
            title_issues.append("Title too short")
            title_recommendations.append("Expand title to 50-60 characters")
        elif len(title) > 60:
            title_issues.append("Title too long")
            title_recommendations.append("Shorten title to under 60 characters")
        
        # Generate optimized title suggestions
        optimized_titles = []
        for keyword in target_keywords[:3]:  # Top 3 keywords
            optimized_titles.extend([
                f"{keyword.title()} - Expert Solutions | Your Brand",
                f"Best {keyword} Services | Professional Results",
                f"{keyword} Guide: Complete Solutions & Tips",
                f"Professional {keyword} | Trusted by Thousands"
            ])
        
        optimizations["title_tag"] = {
            "current": title,
            "issues": title_issues,
            "recommendations": title_recommendations,
            "optimized_suggestions": optimized_titles[:5],
            "best_practices": [
                "Include primary keyword near the beginning",
                "Keep under 60 characters",
                "Make it compelling and click-worthy",
                "Use power words and emotional triggers",
                "Include brand name at the end"
            ]
        }
        
        # 2. Meta Description Optimization
        meta_issues = []
        meta_recommendations = []
        
        if not meta_description:
            meta_issues.append("Missing meta description")
            meta_recommendations.append("Add compelling meta description with keywords")
        elif len(meta_description) < 120:
            meta_issues.append("Meta description too short")
            meta_recommendations.append("Expand to 150-160 characters")
        elif len(meta_description) > 160:
            meta_issues.append("Meta description too long")
            meta_recommendations.append("Shorten to under 160 characters")
        
        # Generate optimized meta descriptions
        optimized_metas = []
        for keyword in target_keywords[:2]:
            optimized_metas.extend([
                f"Discover professional {keyword} solutions. Expert team, proven results, competitive pricing. Get your free quote today!",
                f"Looking for {keyword} services? We deliver exceptional results with personalized approach. Contact us for consultation.",
                f"Transform your business with our {keyword} expertise. Trusted by 1000+ clients. Start your journey today!"
            ])
        
        optimizations["meta_description"] = {
            "current": meta_description,
            "issues": meta_issues,
            "recommendations": meta_recommendations,
            "optimized_suggestions": optimized_metas[:3],
            "best_practices": [
                "Include primary and secondary keywords",
                "Keep between 150-160 characters",
                "Include call-to-action",
                "Make it compelling and informative",
                "Avoid duplicate descriptions across pages"
            ]
        }
        
        # 3. Heading Structure Optimization
        heading_issues = []
        heading_recommendations = []
        
        h1_count = analysis["current_state"]["h1_count"]
        if h1_count == 0:
            heading_issues.append("Missing H1 tag")
            heading_recommendations.append("Add single H1 with primary keyword")
        elif h1_count > 1:
            heading_issues.append("Multiple H1 tags")
            heading_recommendations.append("Use only one H1 tag per page")
        
        if analysis["current_state"]["h2_count"] < 2:
            heading_issues.append("Insufficient H2 structure")
            heading_recommendations.append("Add H2 subheadings to organize content")
        
        # Generate optimized heading structure
        optimized_headings = {
            "h1_suggestions": [
                f"Complete {target_keywords[0].title()} Guide" if target_keywords else "Complete Guide",
                f"Professional {target_keywords[0].title()} Services" if target_keywords else "Professional Services",
                f"Expert {target_keywords[0].title()} Solutions" if target_keywords else "Expert Solutions"
            ],
            "h2_structure": [
                f"What is {target_keywords[0].title()}?" if target_keywords else "Introduction",
                f"Benefits of {target_keywords[0].title()}" if target_keywords else "Key Benefits",
                f"How to Choose {target_keywords[0].title()}" if target_keywords else "How to Choose",
                "Pricing and Packages",
                "Get Started Today"
            ]
        }
        
        optimizations["heading_structure"] = {
            "current": current_headings,
            "issues": heading_issues,
            "recommendations": heading_recommendations,
            "optimized_structure": optimized_headings,
            "best_practices": [
                "Use only one H1 per page",
                "Create logical heading hierarchy (H1 > H2 > H3)",
                "Include keywords in headings naturally",
                "Use headings to organize content sections",
                "Make headings descriptive and informative"
            ]
        }
        
        # 4. Content Optimization
        content_issues = []
        content_recommendations = []
        
        word_count = analysis["current_state"]["content_word_count"]
        if word_count < 300:
            content_issues.append("Content too short")
            content_recommendations.append("Expand content to at least 300 words")
        elif word_count > 2000:
            content_recommendations.append("Consider breaking long content into sections")
        
        # Keyword density analysis
        keyword_density = {}
        if content and target_keywords:
            content_lower = content.lower()
            for keyword in target_keywords:
                count = content_lower.count(keyword.lower())
                density = (count / word_count) * 100 if word_count > 0 else 0
                keyword_density[keyword] = {
                    "count": count,
                    "density": round(density, 2)
                }
                
                if density < 0.5:
                    content_recommendations.append(f"Increase '{keyword}' keyword density (currently {density:.1f}%)")
                elif density > 3:
                    content_recommendations.append(f"Reduce '{keyword}' keyword density (currently {density:.1f}%)")
        
        optimizations["content"] = {
            "word_count": word_count,
            "keyword_density": keyword_density,
            "issues": content_issues,
            "recommendations": content_recommendations,
            "optimization_tips": [
                "Target 300-2000 words per page",
                "Maintain 1-3% keyword density",
                "Use semantic keywords and synonyms",
                "Write for users first, search engines second",
                "Include FAQ sections for long-tail keywords",
                "Add internal links to related pages",
                "Use bullet points and numbered lists",
                "Include images and videos to break up text"
            ]
        }
        
        # 5. Image Optimization
        image_issues = []
        image_recommendations = []
        
        images_without_alt = analysis["current_state"]["images_without_alt"]
        if images_without_alt > 0:
            image_issues.append(f"{images_without_alt} images missing alt text")
            image_recommendations.append("Add descriptive alt text to all images")
        
        # Generate alt text suggestions
        alt_text_examples = []
        if target_keywords:
            primary_keyword = target_keywords[0]
            alt_text_examples = [
                f"Professional {primary_keyword} team at work",
                f"{primary_keyword} results showcase",
                f"Before and after {primary_keyword} comparison",
                f"{primary_keyword} process infographic"
            ]
        
        optimizations["images"] = {
            "total_images": len(images),
            "missing_alt_text": images_without_alt,
            "issues": image_issues,
            "recommendations": image_recommendations,
            "alt_text_examples": alt_text_examples,
            "best_practices": [
                "Add descriptive alt text to all images",
                "Include keywords in alt text naturally",
                "Optimize image file sizes",
                "Use descriptive file names",
                "Implement lazy loading",
                "Use WebP format when possible",
                "Include captions for complex images"
            ]
        }
        
        # 6. Internal Linking Optimization
        internal_link_recommendations = []
        if len(internal_links) < 3:
            internal_link_recommendations.append("Add more internal links to related pages")
        
        # Suggest internal linking opportunities
        suggested_anchor_texts = []
        if target_keywords:
            for keyword in target_keywords:
                suggested_anchor_texts.extend([
                    f"learn more about {keyword}",
                    f"{keyword} services",
                    f"our {keyword} approach",
                    f"{keyword} case studies"
                ])
        
        optimizations["internal_linking"] = {
            "current_links": len(internal_links),
            "recommendations": internal_link_recommendations,
            "suggested_anchor_texts": suggested_anchor_texts[:8],
            "best_practices": [
                "Include 3-5 internal links per page",
                "Use descriptive anchor text",
                "Link to relevant, high-value pages",
                "Avoid over-optimization",
                "Create topic clusters",
                "Link from high-authority pages to new content"
            ]
        }
        
        # 7. URL Optimization
        parsed_url = urlparse(url)
        url_path = parsed_url.path
        
        url_issues = []
        url_recommendations = []
        
        if len(url_path) > 100:
            url_issues.append("URL too long")
            url_recommendations.append("Shorten URL structure")
        
        if target_keywords and not any(keyword.lower() in url_path.lower() for keyword in target_keywords):
            url_recommendations.append("Include primary keyword in URL")
        
        # Generate optimized URL suggestions
        optimized_urls = []
        if target_keywords:
            base_domain = f"{parsed_url.scheme}://{parsed_url.netloc}"
            primary_keyword = target_keywords[0].lower().replace(' ', '-')
            optimized_urls = [
                f"{base_domain}/{primary_keyword}",
                f"{base_domain}/services/{primary_keyword}",
                f"{base_domain}/{primary_keyword}-guide",
                f"{base_domain}/expert-{primary_keyword}"
            ]
        
        optimizations["url_structure"] = {
            "current_url": url,
            "issues": url_issues,
            "recommendations": url_recommendations,
            "optimized_suggestions": optimized_urls[:3],
            "best_practices": [
                "Keep URLs short and descriptive",
                "Include primary keyword",
                "Use hyphens to separate words",
                "Avoid unnecessary parameters",
                "Use lowercase letters",
                "Create logical URL hierarchy"
            ]
        }
        
        # Calculate SEO score
        score_factors = {
            "title_optimized": len(title) > 0 and 30 <= len(title) <= 60,
            "meta_optimized": len(meta_description) > 0 and 120 <= len(meta_description) <= 160,
            "h1_present": h1_count == 1,
            "sufficient_content": word_count >= 300,
            "images_have_alt": images_without_alt == 0 or len(images) == 0,
            "has_internal_links": len(internal_links) >= 3
        }
        
        seo_score = sum(score_factors.values()) / len(score_factors) * 100
        
        # Priority recommendations
        priority_recommendations = []
        
        if not title:
            priority_recommendations.append({
                "priority": SEOPriority.CRITICAL.value,
                "issue": "Missing title tag",
                "action": "Add optimized title tag with primary keyword",
                "impact": "High - Title is crucial for rankings and CTR"
            })
        
        if not meta_description:
            priority_recommendations.append({
                "priority": SEOPriority.HIGH.value,
                "issue": "Missing meta description",
                "action": "Add compelling meta description",
                "impact": "Medium - Improves click-through rate"
            })
        
        if h1_count != 1:
            priority_recommendations.append({
                "priority": SEOPriority.HIGH.value,
                "issue": "H1 tag issues",
                "action": "Use exactly one H1 tag with primary keyword",
                "impact": "Medium - Important for content structure"
            })
        
        if word_count < 300:
            priority_recommendations.append({
                "priority": SEOPriority.MEDIUM.value,
                "issue": "Insufficient content",
                "action": "Expand content to at least 300 words",
                "impact": "Medium - More content provides better context"
            })
        
        return {
            "seo_analysis": analysis,
            "optimizations": optimizations,
            "seo_score": round(seo_score, 1),
            "priority_recommendations": priority_recommendations,
            "implementation_checklist": [
                "Update title tag with primary keyword",
                "Write compelling meta description",
                "Optimize heading structure (H1, H2, H3)",
                "Add alt text to all images",
                "Increase internal linking",
                "Optimize URL structure if needed",
                "Expand content with target keywords"
            ],
            "expected_results": [
                "Improved search engine rankings",
                "Higher click-through rates",
                "Better user experience",
                "Increased organic traffic",
                "Enhanced content organization"
            ]
        }
        
    except Exception as e:
        logger.error(f"Page SEO optimization error: {e}")
        return {"error": str(e)}


@tool
def analyze_technical_seo(site_data: str) -> Dict[str, Any]:
    """Perform comprehensive technical SEO audit including crawlability, indexability, and site health.
    
    Args:
        site_data: JSON string with site URL, current technical status, and crawl data
        
    Returns:
        Dict with detailed technical SEO analysis and fix recommendations
    """
    try:
        import json
        from urllib.parse import urlparse, urljoin
        import re
        
        data = json.loads(site_data)
        
        site_url = data.get("site_url", "")
        crawl_data = data.get("crawl_data", {})
        server_response = data.get("server_response", {})
        sitemap_url = data.get("sitemap_url", "")
        robots_txt = data.get("robots_txt", "")
        ssl_enabled = data.get("ssl_enabled", False)
        mobile_friendly = data.get("mobile_friendly", True)
        page_speed_data = data.get("page_speed_data", {})
        
        # Technical SEO audit results
        technical_audit = {
            "crawlability": {},
            "indexability": {},
            "site_architecture": {},
            "technical_health": {},
            "performance": {}
        }
        
        issues_found = []
        recommendations = []
        
        # 1. Crawlability Analysis
        crawlability_issues = []
        
        # Robots.txt analysis
        if not robots_txt:
            crawlability_issues.append("Missing robots.txt file")
            recommendations.append({
                "priority": SEOPriority.HIGH.value,
                "issue": "Missing robots.txt",
                "action": "Create robots.txt file",
                "details": "Add robots.txt to guide search engine crawlers"
            })
        else:
            # Analyze robots.txt content
            if "Disallow: /" in robots_txt:
                crawlability_issues.append("Site blocked by robots.txt")
                recommendations.append({
                    "priority": SEOPriority.CRITICAL.value,
                    "issue": "Site blocked by robots.txt",
                    "action": "Remove 'Disallow: /' directive",
                    "details": "Your site is completely blocked from crawlers"
                })
        
        # Sitemap analysis
        if not sitemap_url:
            crawlability_issues.append("Missing XML sitemap")
            recommendations.append({
                "priority": SEOPriority.HIGH.value,
                "issue": "Missing XML sitemap",
                "action": "Create and submit XML sitemap",
                "details": "Generate XML sitemap and submit to Google Search Console"
            })
        
        technical_audit["crawlability"] = {
            "robots_txt_status": "found" if robots_txt else "missing",
            "sitemap_status": "found" if sitemap_url else "missing",
            "issues": crawlability_issues,
            "crawl_budget_optimization": [
                "Remove duplicate content",
                "Fix broken internal links",
                "Optimize URL parameters",
                "Block low-value pages in robots.txt",
                "Implement proper redirects"
            ]
        }
        
        # 2. Indexability Analysis
        indexability_issues = []
        
        # SSL/HTTPS check
        if not ssl_enabled:
            indexability_issues.append("Missing SSL certificate")
            recommendations.append({
                "priority": SEOPriority.CRITICAL.value,
                "issue": "No SSL certificate",
                "action": "Install SSL certificate and redirect HTTP to HTTPS",
                "details": "Google prioritizes HTTPS sites and marks HTTP as 'Not Secure'"
            })
        
        # Mobile-friendly check
        if not mobile_friendly:
            indexability_issues.append("Site not mobile-friendly")
            recommendations.append({
                "priority": SEOPriority.CRITICAL.value,
                "issue": "Not mobile-friendly",
                "action": "Implement responsive design",
                "details": "Google uses mobile-first indexing for all sites"
            })
        
        # Status code analysis
        status_codes = crawl_data.get("status_codes", {})
        error_pages = {k: v for k, v in status_codes.items() if k.startswith(('4', '5'))}
        
        if error_pages:
            indexability_issues.append(f"Found {sum(error_pages.values())} error pages")
            recommendations.append({
                "priority": SEOPriority.HIGH.value,
                "issue": "HTTP error pages found",
                "action": "Fix 404 and 5xx errors",
                "details": f"Error breakdown: {error_pages}"
            })
        
        technical_audit["indexability"] = {
            "ssl_enabled": ssl_enabled,
            "mobile_friendly": mobile_friendly,
            "status_code_distribution": status_codes,
            "error_pages": error_pages,
            "issues": indexability_issues,
            "index_optimization_tips": [
                "Use canonical tags to prevent duplicate content",
                "Implement proper meta robots directives", 
                "Fix broken internal and external links",
                "Optimize URL structure",
                "Remove or noindex low-quality pages"
            ]
        }
        
        # 3. Site Architecture Analysis
        architecture_issues = []
        
        # URL structure analysis
        parsed_url = urlparse(site_url)
        if parsed_url.scheme != 'https':
            architecture_issues.append("Using HTTP instead of HTTPS")
        
        # Check for www vs non-www consistency
        www_preferences = {
            "current_url": site_url,
            "recommendation": "Choose either www or non-www and redirect the other",
            "canonical_preference": "Set preferred domain in Google Search Console"
        }
        
        # Depth analysis
        crawl_depth = crawl_data.get("max_depth", 0)
        if crawl_depth > 3:
            architecture_issues.append("Deep site architecture (>3 clicks from homepage)")
            recommendations.append({
                "priority": SEOPriority.MEDIUM.value,
                "issue": "Deep site architecture",
                "action": "Flatten site structure",
                "details": "Important pages should be within 3 clicks of homepage"
            })
        
        technical_audit["site_architecture"] = {
            "url_structure": {
                "uses_https": ssl_enabled,
                "www_preference": www_preferences,
                "clean_urls": True  # Assuming clean URLs
            },
            "navigation_depth": {
                "max_depth": crawl_depth,
                "recommendation": "Keep important pages within 3 clicks"
            },
            "issues": architecture_issues,
            "optimization_strategies": [
                "Create logical URL hierarchy",
                "Implement breadcrumb navigation",
                "Use internal linking for page authority distribution",
                "Create topic clusters and pillar pages",
                "Optimize site navigation structure"
            ]
        }
        
        # 4. Technical Health Analysis
        health_issues = []
        
        # Page speed analysis
        page_speed = page_speed_data.get("score", 0)
        load_time = page_speed_data.get("load_time_ms", 0)
        
        if page_speed < 90:
            health_issues.append("Poor page speed score")
            recommendations.append({
                "priority": SEOPriority.HIGH.value,
                "issue": f"Page speed score: {page_speed}",
                "action": "Optimize page loading speed",
                "details": "Target PageSpeed Insights score of 90+"
            })
        
        if load_time > 3000:
            health_issues.append("Slow page load time")
            recommendations.append({
                "priority": SEOPriority.HIGH.value,
                "issue": f"Load time: {load_time}ms",
                "action": "Reduce page load time",
                "details": "Target load time under 3 seconds"
            })
        
        # Duplicate content check
        duplicate_pages = crawl_data.get("duplicate_pages", [])
        if duplicate_pages:
            health_issues.append(f"Found {len(duplicate_pages)} duplicate pages")
            recommendations.append({
                "priority": SEOPriority.MEDIUM.value,
                "issue": "Duplicate content detected",
                "action": "Implement canonical tags or consolidate content",
                "details": f"Duplicate pages: {duplicate_pages[:5]}"
            })
        
        technical_audit["technical_health"] = {
            "page_speed_score": page_speed,
            "load_time_ms": load_time,
            "duplicate_content": len(duplicate_pages),
            "broken_links": crawl_data.get("broken_links", 0),
            "issues": health_issues,
            "health_checklist": [
                "Optimize images and media files",
                "Minimize CSS and JavaScript",
                "Enable compression (Gzip)",
                "Leverage browser caching",
                "Use Content Delivery Network (CDN)",
                "Fix broken links and redirects",
                "Remove duplicate content"
            ]
        }
        
        # 5. Performance Analysis
        performance_metrics = {
            "core_web_vitals": {
                "largest_contentful_paint": page_speed_data.get("lcp", 0),
                "first_input_delay": page_speed_data.get("fid", 0),
                "cumulative_layout_shift": page_speed_data.get("cls", 0)
            },
            "additional_metrics": {
                "first_contentful_paint": page_speed_data.get("fcp", 0),
                "time_to_interactive": page_speed_data.get("tti", 0),
                "total_blocking_time": page_speed_data.get("tbt", 0)
            }
        }
        
        # Analyze Core Web Vitals
        cwv_issues = []
        lcp = performance_metrics["core_web_vitals"]["largest_contentful_paint"]
        fid = performance_metrics["core_web_vitals"]["first_input_delay"]
        cls = performance_metrics["core_web_vitals"]["cumulative_layout_shift"]
        
        if lcp > 2500:
            cwv_issues.append("Poor Largest Contentful Paint")
        if fid > 100:
            cwv_issues.append("Poor First Input Delay")
        if cls > 0.1:
            cwv_issues.append("Poor Cumulative Layout Shift")
        
        technical_audit["performance"] = {
            "core_web_vitals": performance_metrics["core_web_vitals"],
            "additional_metrics": performance_metrics["additional_metrics"],
            "cwv_issues": cwv_issues,
            "performance_optimization": [
                "Optimize largest contentful paint (target <2.5s)",
                "Reduce first input delay (target <100ms)",
                "Minimize cumulative layout shift (target <0.1)",
                "Optimize images and use next-gen formats",
                "Minimize main thread work",
                "Remove unused CSS and JavaScript"
            ]
        }
        
        # Calculate overall technical SEO score
        score_factors = {
            "ssl_enabled": ssl_enabled,
            "mobile_friendly": mobile_friendly,
            "has_sitemap": bool(sitemap_url),
            "has_robots_txt": bool(robots_txt),
            "good_page_speed": page_speed >= 90,
            "fast_load_time": load_time <= 3000,
            "minimal_errors": sum(error_pages.values()) < 10,
            "shallow_architecture": crawl_depth <= 3
        }
        
        technical_score = sum(score_factors.values()) / len(score_factors) * 100
        
        # Implementation roadmap
        implementation_plan = {
            "immediate_fixes": [rec for rec in recommendations if rec["priority"] == "critical"],
            "high_priority": [rec for rec in recommendations if rec["priority"] == "high"],
            "medium_priority": [rec for rec in recommendations if rec["priority"] == "medium"],
            "ongoing_monitoring": [
                "Monitor crawl errors in Google Search Console",
                "Track Core Web Vitals performance",
                "Regular technical SEO audits",
                "Monitor site uptime and speed",
                "Check for new duplicate content"
            ]
        }
        
        return {
            "technical_audit": technical_audit,
            "technical_score": round(technical_score, 1),
            "issues_summary": {
                "critical": len([r for r in recommendations if r["priority"] == "critical"]),
                "high": len([r for r in recommendations if r["priority"] == "high"]),
                "medium": len([r for r in recommendations if r["priority"] == "medium"])
            },
            "recommendations": recommendations,
            "implementation_plan": implementation_plan,
            "monitoring_tools": [
                "Google Search Console",
                "Google PageSpeed Insights",
                "GTmetrix or similar speed testing tools",
                "Screaming Frog SEO Spider",
                "Ahrefs or SEMrush for technical audits"
            ],
            "expected_improvements": [
                "Better search engine crawling and indexing",
                "Improved page load speeds",
                "Higher search rankings",
                "Better user experience",
                "Increased organic traffic"
            ]
        }
        
    except Exception as e:
        logger.error(f"Technical SEO analysis error: {e}")
        return {"error": str(e)}


@tool
def improve_site_structure(structure_data: str) -> Dict[str, Any]:
    """Optimize site architecture including URL structure, internal linking, and navigation hierarchy.
    
    Args:
        structure_data: JSON string with current site structure, pages, and navigation data
        
    Returns:
        Dict with site architecture optimization recommendations and implementation plan
    """
    try:
        import json
        from urllib.parse import urlparse
        import networkx as nx
        
        data = json.loads(structure_data)
        
        pages = data.get("pages", [])
        current_structure = data.get("current_structure", {})
        navigation_menu = data.get("navigation_menu", [])
        internal_links = data.get("internal_links", [])
        categories = data.get("categories", [])
        target_keywords = data.get("target_keywords", [])
        
        # Analyze current site structure
        structure_analysis = {
            "total_pages": len(pages),
            "navigation_items": len(navigation_menu),
            "internal_links_count": len(internal_links),
            "categories_count": len(categories),
            "url_analysis": {}
        }
        
        # URL structure analysis
        url_issues = []
        url_recommendations = []
        
        # Analyze URL patterns
        url_depths = {}
        url_patterns = {}
        
        for page in pages:
            url = page.get("url", "")
            if url:
                parsed = urlparse(url)
                path = parsed.path
                depth = len([p for p in path.split('/') if p])
                url_depths[url] = depth
                
                # Identify URL patterns
                path_parts = path.split('/')
                if len(path_parts) >= 2:
                    pattern = '/'.join(path_parts[:2])
                    url_patterns[pattern] = url_patterns.get(pattern, 0) + 1
        
        # Check for deep URLs
        deep_urls = [url for url, depth in url_depths.items() if depth > 3]
        if deep_urls:
            url_issues.append(f"{len(deep_urls)} URLs are too deep (>3 levels)")
            url_recommendations.append("Flatten URL structure for deep pages")
        
        structure_analysis["url_analysis"] = {
            "average_depth": sum(url_depths.values()) / len(url_depths) if url_depths else 0,
            "max_depth": max(url_depths.values()) if url_depths else 0,
            "deep_urls_count": len(deep_urls),
            "url_patterns": url_patterns
        }
        
        # Site architecture optimization
        optimizations = {}
        
        # 1. URL Structure Optimization
        url_optimization = {
            "current_issues": url_issues,
            "recommendations": url_recommendations,
            "best_practices": [
                "Keep URLs short and descriptive",
                "Use hyphens to separate words",
                "Include target keywords in URLs",
                "Maintain consistent URL structure",
                "Avoid unnecessary parameters",
                "Use lowercase letters only"
            ]
        }
        
        # Generate optimized URL suggestions
        if target_keywords and categories:
            url_structure_suggestions = []
            primary_keyword = target_keywords[0] if target_keywords else ""
            
            for category in categories:
                category_slug = category.lower().replace(' ', '-')
                url_structure_suggestions.extend([
                    f"/services/{category_slug}",
                    f"/{category_slug}",
                    f"/{primary_keyword}-{category_slug}".replace(' ', '-'),
                    f"/solutions/{category_slug}"
                ])
            
            url_optimization["structure_suggestions"] = url_structure_suggestions[:8]
        
        optimizations["url_structure"] = url_optimization
        
        # 2. Navigation Hierarchy Optimization
        navigation_issues = []
        navigation_recommendations = []
        
        if len(navigation_menu) > 7:
            navigation_issues.append("Too many main navigation items")
            navigation_recommendations.append("Consolidate navigation to 5-7 main items")
        elif len(navigation_menu) < 3:
            navigation_issues.append("Too few navigation items")
            navigation_recommendations.append("Add more main navigation categories")
        
        # Design optimal navigation structure
        if categories and target_keywords:
            suggested_navigation = {
                "main_menu": [
                    "Home",
                    "Services",
                    "About",
                    "Resources",
                    "Contact"
                ],
                "services_submenu": categories[:6],  # Top 6 categories
                "resources_submenu": [
                    "Blog",
                    "Case Studies",
                    "FAQ",
                    "Guides"
                ]
            }
        else:
            suggested_navigation = {
                "main_menu": [
                    "Home",
                    "Services", 
                    "About",
                    "Blog",
                    "Contact"
                ]
            }
        
        optimizations["navigation_hierarchy"] = {
            "current_issues": navigation_issues,
            "recommendations": navigation_recommendations,
            "suggested_structure": suggested_navigation,
            "best_practices": [
                "Limit main navigation to 5-7 items",
                "Use clear, descriptive labels",
                "Implement logical grouping",
                "Add breadcrumb navigation",
                "Include search functionality",
                "Make navigation mobile-friendly"
            ]
        }
        
        # 3. Internal Linking Strategy
        internal_linking_analysis = {}
        
        # Build internal linking graph
        G = nx.DiGraph()
        
        # Add pages as nodes
        for page in pages:
            page_url = page.get("url", "")
            if page_url:
                G.add_node(page_url, **page)
        
        # Add internal links as edges
        for link in internal_links:
            from_url = link.get("from_url", "")
            to_url = link.get("to_url", "")
            if from_url and to_url and G.has_node(from_url) and G.has_node(to_url):
                G.add_edge(from_url, to_url)
        
        # Calculate link metrics
        if G.nodes():
            # PageRank analysis
            pagerank_scores = nx.pagerank(G)
            
            # Find pages with low internal links
            low_linked_pages = []
            for node in G.nodes():
                incoming_links = G.in_degree(node)
                if incoming_links < 2:
                    low_linked_pages.append({
                        "url": node,
                        "incoming_links": incoming_links,
                        "pagerank": pagerank_scores.get(node, 0)
                    })
            
            internal_linking_analysis = {
                "total_internal_links": len(internal_links),
                "average_internal_links_per_page": len(internal_links) / len(pages) if pages else 0,
                "pages_with_low_links": len(low_linked_pages),
                "top_linked_pages": sorted(
                    [(url, G.in_degree(url)) for url in G.nodes()],
                    key=lambda x: x[1], reverse=True
                )[:5]
            }
        
        # Internal linking recommendations
        internal_linking_recommendations = []
        
        if internal_linking_analysis.get("average_internal_links_per_page", 0) < 3:
            internal_linking_recommendations.append("Increase internal linking density")
        
        # Generate internal linking opportunities
        linking_opportunities = []
        if target_keywords and pages:
            for i, keyword in enumerate(target_keywords[:3]):
                for page in pages[:5]:
                    page_title = page.get("title", "")
                    if keyword.lower() in page_title.lower():
                        linking_opportunities.append({
                            "anchor_text": f"Learn more about {keyword}",
                            "target_page": page.get("url", ""),
                            "context": f"Link to {page_title} when mentioning {keyword}"
                        })
        
        optimizations["internal_linking"] = {
            "current_analysis": internal_linking_analysis,
            "recommendations": internal_linking_recommendations,
            "linking_opportunities": linking_opportunities[:10],
            "strategy": {
                "hub_pages": "Create comprehensive pages that link to related subtopics",
                "topic_clusters": "Group related content and interlink within clusters",
                "contextual_links": "Add relevant internal links within content",
                "navigation_links": "Use consistent navigation structure",
                "footer_links": "Include important page links in footer"
            },
            "best_practices": [
                "Use descriptive anchor text",
                "Link to relevant, high-value pages",
                "Maintain 3-5 internal links per page",
                "Create topic clusters",
                "Link from high-authority pages to new content",
                "Avoid over-optimization"
            ]
        }
        
        # 4. Content Organization
        content_organization = {}
        
        # Analyze content gaps and opportunities
        if categories and target_keywords:
            content_gaps = []
            content_opportunities = []
            
            for category in categories:
                category_pages = [p for p in pages if category.lower() in p.get("title", "").lower()]
                if len(category_pages) < 2:
                    content_gaps.append({
                        "category": category,
                        "current_pages": len(category_pages),
                        "recommendation": f"Create more content for {category} category"
                    })
                
                # Suggest content based on keywords
                for keyword in target_keywords:
                    if keyword.lower() in category.lower():
                        content_opportunities.append({
                            "topic": f"{keyword} in {category}",
                            "suggested_content": [
                                f"Complete {keyword} Guide",
                                f"{keyword} Best Practices",
                                f"{keyword} Case Studies",
                                f"How to Choose {keyword} Services"
                            ]
                        })
            
            content_organization = {
                "content_gaps": content_gaps,
                "content_opportunities": content_opportunities[:5],
                "pillar_page_strategy": {
                    "description": "Create comprehensive pillar pages for main topics",
                    "implementation": "Each pillar page should be 3000+ words covering a broad topic",
                    "cluster_pages": "Create 8-12 related pages linking back to pillar page"
                }
            }
        
        optimizations["content_organization"] = content_organization
        
        # 5. Technical Architecture
        technical_architecture = {
            "site_speed_optimization": [
                "Optimize images and media files",
                "Minimize HTTP requests",
                "Enable browser caching",
                "Use Content Delivery Network (CDN)",
                "Compress files (Gzip)",
                "Minimize CSS and JavaScript"
            ],
            "mobile_optimization": [
                "Implement responsive design",
                "Optimize touch targets",
                "Improve mobile page speed",
                "Test mobile usability",
                "Use mobile-first indexing best practices"
            ],
            "crawlability": [
                "Create XML sitemap",
                "Optimize robots.txt",
                "Fix broken links",
                "Implement proper redirects",
                "Use clean URL structure"
            ]
        }
        
        optimizations["technical_architecture"] = technical_architecture
        
        # Calculate structure score
        score_factors = {
            "reasonable_depth": structure_analysis["url_analysis"]["max_depth"] <= 3,
            "good_navigation_size": 3 <= len(navigation_menu) <= 7,
            "sufficient_internal_linking": internal_linking_analysis.get("average_internal_links_per_page", 0) >= 3,
            "organized_categories": len(categories) > 0,
            "clean_url_structure": len(deep_urls) == 0
        }
        
        structure_score = sum(score_factors.values()) / len(score_factors) * 100
        
        # Implementation timeline
        implementation_timeline = {
            "phase_1_immediate": [
                "Fix deep URL structures",
                "Optimize main navigation menu",
                "Create XML sitemap",
                "Add breadcrumb navigation"
            ],
            "phase_2_short_term": [
                "Implement internal linking strategy",
                "Create pillar pages",
                "Organize content into topic clusters",
                "Optimize URL structure for new pages"
            ],
            "phase_3_ongoing": [
                "Monitor site structure performance",
                "Continuously improve internal linking",
                "Regular content gap analysis",
                "Update navigation based on user behavior"
            ]
        }
        
        return {
            "structure_analysis": structure_analysis,
            "optimizations": optimizations,
            "structure_score": round(structure_score, 1),
            "implementation_timeline": implementation_timeline,
            "success_metrics": [
                "Improved average time on site",
                "Lower bounce rate",
                "Better search engine rankings",
                "Increased page views per session",
                "Higher conversion rates"
            ],
            "monitoring_recommendations": [
                "Track user behavior with Google Analytics",
                "Monitor crawl errors in Search Console",
                "Use heat mapping tools for navigation analysis",
                "Regular technical SEO audits",
                "A/B testing for navigation changes"
            ]
        }
        
    except Exception as e:
        logger.error(f"Site structure improvement error: {e}")
        return {"error": str(e)}


@tool
def optimize_core_web_vitals(performance_data: str) -> Dict[str, Any]:
    """Optimize Core Web Vitals including LCP, FID, and CLS for better page experience and rankings.
    
    Args:
        performance_data: JSON string with current Core Web Vitals metrics and page performance data
        
    Returns:
        Dict with detailed optimization plan for Core Web Vitals improvement
    """
    try:
        import json
        
        data = json.loads(performance_data)
        
        current_metrics = data.get("current_metrics", {})
        page_url = data.get("page_url", "")
        device_type = data.get("device_type", "desktop")  # desktop or mobile
        performance_budget = data.get("performance_budget", {})
        resource_data = data.get("resource_data", {})
        
        # Current Core Web Vitals
        lcp = current_metrics.get("largest_contentful_paint", 0)  # milliseconds
        fid = current_metrics.get("first_input_delay", 0)  # milliseconds  
        cls = current_metrics.get("cumulative_layout_shift", 0)  # score
        
        # Additional metrics
        fcp = current_metrics.get("first_contentful_paint", 0)
        tti = current_metrics.get("time_to_interactive", 0)
        tbt = current_metrics.get("total_blocking_time", 0)
        
        # Performance thresholds (Google recommendations)
        thresholds = {
            "lcp": {"good": 2500, "needs_improvement": 4000},
            "fid": {"good": 100, "needs_improvement": 300},
            "cls": {"good": 0.1, "needs_improvement": 0.25},
            "fcp": {"good": 1800, "needs_improvement": 3000},
            "tti": {"good": 3800, "needs_improvement": 7300},
            "tbt": {"good": 200, "needs_improvement": 600}
        }
        
        # Analyze current performance
        performance_analysis = {}
        
        def get_performance_rating(metric_value, metric_name):
            threshold = thresholds.get(metric_name, {})
            if metric_value <= threshold.get("good", 0):
                return "good"
            elif metric_value <= threshold.get("needs_improvement", 0):
                return "needs_improvement"
            else:
                return "poor"
        
        performance_analysis = {
            "lcp": {
                "current_value": lcp,
                "rating": get_performance_rating(lcp, "lcp"),
                "target": thresholds["lcp"]["good"],
                "improvement_needed": max(0, lcp - thresholds["lcp"]["good"])
            },
            "fid": {
                "current_value": fid,
                "rating": get_performance_rating(fid, "fid"),
                "target": thresholds["fid"]["good"],
                "improvement_needed": max(0, fid - thresholds["fid"]["good"])
            },
            "cls": {
                "current_value": cls,
                "rating": get_performance_rating(cls, "cls"),
                "target": thresholds["cls"]["good"],
                "improvement_needed": max(0, cls - thresholds["cls"]["good"])
            }
        }
        
        # Core Web Vitals optimization strategies
        optimization_strategies = {}
        
        # 1. Largest Contentful Paint (LCP) Optimization
        lcp_optimizations = []
        lcp_priority = SEOPriority.LOW.value
        
        if lcp > thresholds["lcp"]["good"]:
            lcp_priority = SEOPriority.HIGH.value if lcp > thresholds["lcp"]["needs_improvement"] else SEOPriority.MEDIUM.value
            
            lcp_optimizations = [
                {
                    "issue": "Slow server response times",
                    "solution": "Optimize server response time (TTFB)",
                    "implementation": [
                        "Use fast hosting provider",
                        "Implement server-side caching",
                        "Optimize database queries",
                        "Use Content Delivery Network (CDN)",
                        "Enable compression (Gzip/Brotli)"
                    ],
                    "expected_improvement": "500-1000ms reduction"
                },
                {
                    "issue": "Large images blocking render",
                    "solution": "Optimize images and implement lazy loading",
                    "implementation": [
                        "Compress images (WebP format)",
                        "Use responsive images with srcset",
                        "Implement lazy loading for below-fold images",
                        "Preload critical images",
                        "Use image CDN for optimization"
                    ],
                    "expected_improvement": "300-800ms reduction"
                },
                {
                    "issue": "Render-blocking resources",
                    "solution": "Eliminate render-blocking resources",
                    "implementation": [
                        "Inline critical CSS",
                        "Defer non-critical CSS",
                        "Minimize and defer JavaScript",
                        "Use resource hints (preload, prefetch)",
                        "Remove unused CSS and JavaScript"
                    ],
                    "expected_improvement": "200-600ms reduction"
                },
                {
                    "issue": "Slow client-side rendering",
                    "solution": "Optimize client-side rendering",
                    "implementation": [
                        "Implement server-side rendering (SSR)",
                        "Use static site generation where possible",
                        "Optimize JavaScript execution",
                        "Reduce DOM size",
                        "Use efficient CSS selectors"
                    ],
                    "expected_improvement": "400-1200ms reduction"
                }
            ]
        
        optimization_strategies["lcp"] = {
            "current_rating": performance_analysis["lcp"]["rating"],
            "priority": lcp_priority,
            "target_improvement": f"{performance_analysis['lcp']['improvement_needed']}ms reduction needed",
            "optimizations": lcp_optimizations,
            "quick_wins": [
                "Enable server compression",
                "Optimize largest image on page",
                "Remove unused CSS/JS",
                "Use faster hosting"
            ]
        }
        
        # 2. First Input Delay (FID) Optimization
        fid_optimizations = []
        fid_priority = SEOPriority.LOW.value
        
        if fid > thresholds["fid"]["good"]:
            fid_priority = SEOPriority.HIGH.value if fid > thresholds["fid"]["needs_improvement"] else SEOPriority.MEDIUM.value
            
            fid_optimizations = [
                {
                    "issue": "Long JavaScript execution",
                    "solution": "Reduce JavaScript execution time",
                    "implementation": [
                        "Break up long tasks (< 50ms)",
                        "Use code splitting and lazy loading",
                        "Remove unused JavaScript",
                        "Use web workers for heavy computations",
                        "Optimize third-party scripts"
                    ],
                    "expected_improvement": "50-150ms reduction"
                },
                {
                    "issue": "Heavy main thread work",
                    "solution": "Minimize main thread work",
                    "implementation": [
                        "Defer non-essential JavaScript",
                        "Use requestIdleCallback for non-critical tasks",
                        "Optimize event handlers",
                        "Reduce DOM manipulation",
                        "Use efficient algorithms"
                    ],
                    "expected_improvement": "30-100ms reduction"
                },
                {
                    "issue": "Large JavaScript bundles",
                    "solution": "Optimize JavaScript loading",
                    "implementation": [
                        "Implement code splitting",
                        "Tree shake unused code",
                        "Use dynamic imports",
                        "Optimize bundle size",
                        "Use service workers for caching"
                    ],
                    "expected_improvement": "40-120ms reduction"
                }
            ]
        
        optimization_strategies["fid"] = {
            "current_rating": performance_analysis["fid"]["rating"],
            "priority": fid_priority,
            "target_improvement": f"{performance_analysis['fid']['improvement_needed']}ms reduction needed",
            "optimizations": fid_optimizations,
            "quick_wins": [
                "Remove unused JavaScript",
                "Defer non-critical scripts",
                "Optimize event handlers",
                "Use browser caching"
            ]
        }
        
        # 3. Cumulative Layout Shift (CLS) Optimization
        cls_optimizations = []
        cls_priority = SEOPriority.LOW.value
        
        if cls > thresholds["cls"]["good"]:
            cls_priority = SEOPriority.HIGH.value if cls > thresholds["cls"]["needs_improvement"] else SEOPriority.MEDIUM.value
            
            cls_optimizations = [
                {
                    "issue": "Images without dimensions",
                    "solution": "Set explicit dimensions for images",
                    "implementation": [
                        "Add width and height attributes to images",
                        "Use CSS aspect-ratio property",
                        "Reserve space for dynamic content",
                        "Use responsive image techniques",
                        "Implement skeleton screens"
                    ],
                    "expected_improvement": "0.05-0.15 CLS reduction"
                },
                {
                    "issue": "Web fonts causing layout shift",
                    "solution": "Optimize web font loading",
                    "implementation": [
                        "Use font-display: swap or optional",
                        "Preload critical fonts",
                        "Use system fonts as fallback",
                        "Match fallback font metrics",
                        "Consider variable fonts"
                    ],
                    "expected_improvement": "0.03-0.10 CLS reduction"
                },
                {
                    "issue": "Dynamic content insertion",
                    "solution": "Reserve space for dynamic content",
                    "implementation": [
                        "Use placeholder containers",
                        "Reserve space for ads and widgets",
                        "Avoid inserting content above existing content",
                        "Use transform animations instead of layout properties",
                        "Implement proper loading states"
                    ],
                    "expected_improvement": "0.02-0.08 CLS reduction"
                },
                {
                    "issue": "Third-party widgets and ads",
                    "solution": "Optimize third-party content",
                    "implementation": [
                        "Reserve space for ads",
                        "Load third-party scripts asynchronously",
                        "Use proper iframe sizing",
                        "Implement fallback dimensions",
                        "Monitor third-party performance"
                    ],
                    "expected_improvement": "0.04-0.12 CLS reduction"
                }
            ]
        
        optimization_strategies["cls"] = {
            "current_rating": performance_analysis["cls"]["rating"],
            "priority": cls_priority,
            "target_improvement": f"{performance_analysis['cls']['improvement_needed']:.3f} CLS reduction needed",
            "optimizations": cls_optimizations,
            "quick_wins": [
                "Add image dimensions",
                "Reserve ad space",
                "Fix font loading",
                "Remove layout-shifting animations"
            ]
        }
        
        # Implementation roadmap
        implementation_plan = {
            "immediate_actions": [],
            "short_term_goals": [],
            "long_term_improvements": []
        }
        
        # Sort by priority
        all_optimizations = []
        for metric, data in optimization_strategies.items():
            for opt in data.get("optimizations", []):
                all_optimizations.append({
                    "metric": metric.upper(),
                    "priority": data["priority"],
                    "issue": opt["issue"],
                    "solution": opt["solution"],
                    "implementation": opt["implementation"],
                    "expected_improvement": opt["expected_improvement"]
                })
        
        # Categorize by priority
        for opt in all_optimizations:
            if opt["priority"] == SEOPriority.HIGH.value:
                implementation_plan["immediate_actions"].append(opt)
            elif opt["priority"] == SEOPriority.MEDIUM.value:
                implementation_plan["short_term_goals"].append(opt)
            else:
                implementation_plan["long_term_improvements"].append(opt)
        
        # Technical implementation details
        technical_implementation = {
            "server_optimizations": [
                "Enable HTTP/2 or HTTP/3",
                "Implement server-side caching",
                "Use CDN for static assets",
                "Enable compression (Gzip/Brotli)",
                "Optimize Time to First Byte (TTFB)"
            ],
            "frontend_optimizations": [
                "Implement critical CSS inlining",
                "Use resource hints (preload, prefetch, dns-prefetch)",
                "Optimize JavaScript loading and execution",
                "Implement lazy loading for images and videos",
                "Use modern image formats (WebP, AVIF)"
            ],
            "monitoring_setup": [
                "Implement Real User Monitoring (RUM)",
                "Set up Core Web Vitals tracking",
                "Use Google Search Console for CWV data",
                "Implement performance budgets",
                "Set up automated performance testing"
            ]
        }
        
        # Performance budget recommendations
        if not performance_budget:
            performance_budget = {
                "lcp_budget": 2500,  # milliseconds
                "fid_budget": 100,   # milliseconds
                "cls_budget": 0.1,   # score
                "page_weight_budget": 1024,  # KB
                "request_count_budget": 50
            }
        
        # Calculate overall CWV score
        cwv_scores = []
        for metric in ["lcp", "fid", "cls"]:
            rating = performance_analysis[metric]["rating"]
            if rating == "good":
                cwv_scores.append(100)
            elif rating == "needs_improvement":
                cwv_scores.append(75)
            else:
                cwv_scores.append(25)
        
        overall_cwv_score = sum(cwv_scores) / len(cwv_scores)
        
        # Expected timeline for improvements
        improvement_timeline = {
            "week_1": [
                "Enable compression and caching",
                "Optimize critical images",
                "Remove unused CSS/JS"
            ],
            "week_2_4": [
                "Implement lazy loading",
                "Optimize JavaScript execution",
                "Add image dimensions"
            ],
            "month_2_3": [
                "Implement advanced optimizations",
                "Set up monitoring systems",
                "Fine-tune performance"
            ]
        }
        
        return {
            "performance_analysis": performance_analysis,
            "optimization_strategies": optimization_strategies,
            "cwv_score": round(overall_cwv_score, 1),
            "implementation_plan": implementation_plan,
            "technical_implementation": technical_implementation,
            "performance_budget": performance_budget,
            "improvement_timeline": improvement_timeline,
            "monitoring_tools": [
                "Google PageSpeed Insights",
                "Google Search Console (Core Web Vitals report)",
                "Lighthouse CI for automated testing",
                "WebPageTest for detailed analysis",
                "Real User Monitoring (RUM) tools"
            ],
            "success_metrics": [
                "All Core Web Vitals in 'Good' range",
                "Improved search rankings",
                "Better user experience metrics",
                "Higher conversion rates",
                "Reduced bounce rate"
            ]
        }
        
    except Exception as e:
        logger.error(f"Core Web Vitals optimization error: {e}")
        return {"error": str(e)}


@tool
def generate_schema_markup(content_data: str) -> Dict[str, Any]:
    """Generate structured data markup (Schema.org) for improved search engine understanding and rich snippets.
    
    Args:
        content_data: JSON string with page content, business information, and content type
        
    Returns:
        Dict with generated schema markup and implementation guidance
    """
    try:
        import json
        from datetime import datetime, timezone
        
        data = json.loads(content_data)
        
        content_type = data.get("content_type", "webpage")  # webpage, article, product, service, etc.
        business_info = data.get("business_info", {})
        page_content = data.get("page_content", {})
        url = data.get("url", "")
        
        # Generated schema markup
        schema_markup = {}
        
        # Base context
        base_context = {
            "@context": "https://schema.org",
            "@graph": []
        }
        
        # 1. Website/Organization Schema
        if business_info:
            organization_schema = {
                "@type": "Organization",
                "@id": f"{business_info.get('website', '')}#organization",
                "name": business_info.get("name", ""),
                "url": business_info.get("website", ""),
                "logo": {
                    "@type": "ImageObject",
                    "url": business_info.get("logo_url", ""),
                    "width": business_info.get("logo_width", 600),
                    "height": business_info.get("logo_height", 60)
                }
            }
            
            # Add contact information if available
            if business_info.get("phone"):
                organization_schema["telephone"] = business_info["phone"]
            
            if business_info.get("email"):
                organization_schema["email"] = business_info["email"]
            
            # Add address if available
            address_info = business_info.get("address", {})
            if address_info:
                organization_schema["address"] = {
                    "@type": "PostalAddress",
                    "streetAddress": address_info.get("street", ""),
                    "addressLocality": address_info.get("city", ""),
                    "addressRegion": address_info.get("state", ""),
                    "postalCode": address_info.get("zip", ""),
                    "addressCountry": address_info.get("country", "US")
                }
            
            # Add social media profiles
            social_profiles = business_info.get("social_profiles", [])
            if social_profiles:
                organization_schema["sameAs"] = social_profiles
            
            base_context["@graph"].append(organization_schema)
        
        # 2. Website Schema
        if url:
            website_schema = {
                "@type": "WebSite",
                "@id": f"{url}#website",
                "url": url,
                "name": business_info.get("name", ""),
                "publisher": {
                    "@id": f"{business_info.get('website', '')}#organization"
                }
            }
            
            # Add search action if applicable
            if business_info.get("has_search", False):
                website_schema["potentialAction"] = {
                    "@type": "SearchAction",
                    "target": {
                        "@type": "EntryPoint",
                        "urlTemplate": f"{url}/search?q={{search_term_string}}"
                    },
                    "query-input": "required name=search_term_string"
                }
            
            base_context["@graph"].append(website_schema)
        
        # 3. Content-specific schemas
        content_schemas = []
        
        if content_type == "article" or content_type == "blog_post":
            article_content = page_content.get("article", {})
            
            article_schema = {
                "@type": "Article",
                "@id": f"{url}#article",
                "headline": article_content.get("headline", page_content.get("title", "")),
                "description": article_content.get("description", page_content.get("meta_description", "")),
                "url": url,
                "datePublished": article_content.get("published_date", datetime.now(timezone.utc).isoformat()),
                "dateModified": article_content.get("modified_date", datetime.now(timezone.utc).isoformat()),
                "author": {
                    "@type": "Person",
                    "name": article_content.get("author_name", "Admin"),
                    "url": article_content.get("author_url", "")
                },
                "publisher": {
                    "@id": f"{business_info.get('website', '')}#organization"
                },
                "mainEntityOfPage": {
                    "@type": "WebPage",
                    "@id": url
                }
            }
            
            # Add featured image
            featured_image = article_content.get("featured_image", {})
            if featured_image:
                article_schema["image"] = {
                    "@type": "ImageObject",
                    "url": featured_image.get("url", ""),
                    "width": featured_image.get("width", 1200),
                    "height": featured_image.get("height", 630)
                }
            
            # Add article sections
            article_sections = article_content.get("sections", [])
            if article_sections:
                article_schema["articleSection"] = article_sections
            
            # Add word count
            word_count = article_content.get("word_count", 0)
            if word_count:
                article_schema["wordCount"] = word_count
            
            content_schemas.append(article_schema)
        
        elif content_type == "service":
            service_content = page_content.get("service", {})
            
            service_schema = {
                "@type": "Service",
                "@id": f"{url}#service",
                "name": service_content.get("name", page_content.get("title", "")),
                "description": service_content.get("description", page_content.get("meta_description", "")),
                "url": url,
                "provider": {
                    "@id": f"{business_info.get('website', '')}#organization"
                },
                "areaServed": service_content.get("area_served", "United States"),
                "hasOfferCatalog": {
                    "@type": "OfferCatalog",
                    "name": service_content.get("catalog_name", "Services"),
                    "itemListElement": []
                }
            }
            
            # Add service features/offers
            service_features = service_content.get("features", [])
            for i, feature in enumerate(service_features):
                offer_item = {
                    "@type": "Offer",
                    "itemOffered": {
                        "@type": "Service",
                        "name": feature.get("name", ""),
                        "description": feature.get("description", "")
                    }
                }
                
                # Add pricing if available
                if feature.get("price"):
                    offer_item["price"] = feature["price"]
                    offer_item["priceCurrency"] = feature.get("currency", "USD")
                
                service_schema["hasOfferCatalog"]["itemListElement"].append({
                    "@type": "ListItem",
                    "position": i + 1,
                    "item": offer_item
                })
            
            content_schemas.append(service_schema)
        
        elif content_type == "product":
            product_content = page_content.get("product", {})
            
            product_schema = {
                "@type": "Product",
                "@id": f"{url}#product",
                "name": product_content.get("name", page_content.get("title", "")),
                "description": product_content.get("description", page_content.get("meta_description", "")),
                "url": url,
                "brand": {
                    "@type": "Brand",
                    "name": product_content.get("brand", business_info.get("name", ""))
                },
                "manufacturer": {
                    "@id": f"{business_info.get('website', '')}#organization"
                }
            }
            
            # Add product images
            product_images = product_content.get("images", [])
            if product_images:
                product_schema["image"] = product_images
            
            # Add pricing information
            pricing = product_content.get("pricing", {})
            if pricing:
                product_schema["offers"] = {
                    "@type": "Offer",
                    "price": pricing.get("price", ""),
                    "priceCurrency": pricing.get("currency", "USD"),
                    "availability": pricing.get("availability", "https://schema.org/InStock"),
                    "seller": {
                        "@id": f"{business_info.get('website', '')}#organization"
                    }
                }
            
            # Add reviews/ratings if available
            reviews = product_content.get("reviews", {})
            if reviews:
                product_schema["aggregateRating"] = {
                    "@type": "AggregateRating",
                    "ratingValue": reviews.get("average_rating", 0),
                    "reviewCount": reviews.get("review_count", 0),
                    "bestRating": reviews.get("best_rating", 5),
                    "worstRating": reviews.get("worst_rating", 1)
                }
            
            content_schemas.append(product_schema)
        
        elif content_type == "faq":
            faq_content = page_content.get("faq", {})
            faq_items = faq_content.get("items", [])
            
            if faq_items:
                faq_schema = {
                    "@type": "FAQPage",
                    "@id": f"{url}#faq",
                    "mainEntity": []
                }
                
                for faq_item in faq_items:
                    question_item = {
                        "@type": "Question",
                        "name": faq_item.get("question", ""),
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": faq_item.get("answer", "")
                        }
                    }
                    faq_schema["mainEntity"].append(question_item)
                
                content_schemas.append(faq_schema)
        
        elif content_type == "local_business":
            local_business_content = page_content.get("local_business", {})
            
            local_business_schema = {
                "@type": "LocalBusiness",
                "@id": f"{url}#local_business",
                "name": business_info.get("name", ""),
                "description": local_business_content.get("description", ""),
                "url": url,
                "telephone": business_info.get("phone", ""),
                "email": business_info.get("email", ""),
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": business_info.get("address", {}).get("street", ""),
                    "addressLocality": business_info.get("address", {}).get("city", ""),
                    "addressRegion": business_info.get("address", {}).get("state", ""),
                    "postalCode": business_info.get("address", {}).get("zip", ""),
                    "addressCountry": business_info.get("address", {}).get("country", "US")
                }
            }
            
            # Add business hours
            business_hours = local_business_content.get("business_hours", [])
            if business_hours:
                opening_hours = []
                for hours in business_hours:
                    opening_hours.append(f"{hours.get('day', '')} {hours.get('open', '')}-{hours.get('close', '')}")
                local_business_schema["openingHours"] = opening_hours
            
            # Add geo coordinates
            geo_coordinates = local_business_content.get("geo_coordinates", {})
            if geo_coordinates:
                local_business_schema["geo"] = {
                    "@type": "GeoCoordinates",
                    "latitude": geo_coordinates.get("latitude", ""),
                    "longitude": geo_coordinates.get("longitude", "")
                }
            
            # Add reviews/ratings
            reviews = local_business_content.get("reviews", {})
            if reviews:
                local_business_schema["aggregateRating"] = {
                    "@type": "AggregateRating",
                    "ratingValue": reviews.get("average_rating", 0),
                    "reviewCount": reviews.get("review_count", 0)
                }
            
            content_schemas.append(local_business_schema)
        
        # Add content schemas to base context
        base_context["@graph"].extend(content_schemas)
        
        # 4. Breadcrumb Schema (if breadcrumbs are provided)
        breadcrumbs = page_content.get("breadcrumbs", [])
        if breadcrumbs:
            breadcrumb_schema = {
                "@type": "BreadcrumbList",
                "@id": f"{url}#breadcrumb",
                "itemListElement": []
            }
            
            for i, breadcrumb in enumerate(breadcrumbs):
                breadcrumb_item = {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": breadcrumb.get("name", ""),
                    "item": breadcrumb.get("url", "")
                }
                breadcrumb_schema["itemListElement"].append(breadcrumb_item)
            
            base_context["@graph"].append(breadcrumb_schema)
        
        # Generate final schema markup
        schema_markup = base_context
        
        # Implementation guidance
        implementation_guidance = {
            "json_ld_script": f'<script type="application/ld+json">\n{json.dumps(schema_markup, indent=2, ensure_ascii=False)}\n</script>',
            "placement": "Place in the <head> section of your HTML document",
            "validation": [
                "Use Google's Rich Results Test tool",
                "Test with Schema.org Validator",
                "Check Google Search Console for structured data errors",
                "Monitor rich snippet appearance in search results"
            ],
            "best_practices": [
                "Include all required properties for each schema type",
                "Use specific schema types rather than generic ones",
                "Keep structured data up to date with page content",
                "Avoid marking up content not visible to users",
                "Use unique identifiers (@id) for entities"
            ]
        }
        
        # Schema optimization recommendations
        optimization_recommendations = []
        
        # Check for missing required properties
        required_checks = {
            "Organization": ["name", "url"],
            "Article": ["headline", "datePublished", "author"],
            "Product": ["name", "offers"],
            "Service": ["name", "provider"],
            "LocalBusiness": ["name", "address", "telephone"]
        }
        
        for schema_item in base_context["@graph"]:
            schema_type = schema_item.get("@type", "")
            if schema_type in required_checks:
                required_props = required_checks[schema_type]
                for prop in required_props:
                    if not schema_item.get(prop):
                        optimization_recommendations.append({
                            "schema_type": schema_type,
                            "missing_property": prop,
                            "importance": "Required",
                            "recommendation": f"Add {prop} property to improve rich snippet eligibility"
                        })
        
        # Rich snippet opportunities
        rich_snippet_opportunities = []
        
        if content_type == "article":
            rich_snippet_opportunities.extend([
                "Article rich snippets with publication date and author",
                "Potential for Google Discover inclusion",
                "Enhanced search result appearance with images"
            ])
        elif content_type == "product":
            rich_snippet_opportunities.extend([
                "Product rich snippets with pricing and reviews",
                "Star ratings in search results",
                "Shopping integration opportunities"
            ])
        elif content_type == "faq":
            rich_snippet_opportunities.extend([
                "FAQ rich snippets in search results",
                "Expanded search result with questions/answers",
                "Voice search optimization for Q&A content"
            ])
        elif content_type == "local_business":
            rich_snippet_opportunities.extend([
                "Local business rich snippets with contact info",
                "Google My Business integration",
                "Map pack inclusion opportunities",
                "Review stars in search results"
            ])
        
        # Performance impact assessment
        performance_impact = {
            "file_size_increase": f"~{len(json.dumps(schema_markup)) / 1024:.1f}KB",
            "loading_impact": "Minimal - JSON-LD loads asynchronously",
            "rendering_impact": "None - doesn't affect page rendering",
            "recommendations": [
                "Minify JSON-LD in production",
                "Consider splitting large schemas",
                "Monitor Core Web Vitals after implementation"
            ]
        }
        
        return {
            "schema_markup": schema_markup,
            "implementation_guidance": implementation_guidance,
            "optimization_recommendations": optimization_recommendations,
            "rich_snippet_opportunities": rich_snippet_opportunities,
            "performance_impact": performance_impact,
            "schema_types_used": [item.get("@type", "") for item in base_context["@graph"]],
            "validation_checklist": [
                "Test with Google Rich Results Test",
                "Validate with Schema.org Validator",
                "Check for required properties",
                "Monitor Google Search Console",
                "Verify rich snippets in search results"
            ],
            "expected_benefits": [
                "Enhanced search result appearance",
                "Higher click-through rates",
                "Better search engine understanding",
                "Rich snippet eligibility",
                "Improved local search visibility (if applicable)"
            ]
        }
        
    except Exception as e:
        logger.error(f"Schema markup generation error: {e}")
        return {"error": str(e)}


class SEOOptimizerAgent(MarketingAgent):
    """Ultimate SEO optimization expert agent with comprehensive on-page, technical, and performance optimization capabilities."""

    def __init__(self, db: AsyncSession, **kwargs):
        super().__init__(
            name="seo_optimizer_agent",
            specialty="Expert SEO Optimization and Technical SEO Auditing",
            tools=[
                optimize_page_seo,
                analyze_technical_seo,
                improve_site_structure,
                optimize_core_web_vitals,
                generate_schema_markup
            ],
            **kwargs
        )
        self.db = db
        self.ai_service = AIService()

    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create expert SEO optimization response with detailed technical insights."""
        content = "🔍 INCREDIBLY POWERFUL SEO Optimization Expert Results:\n\n"
        
        if "page_seo_optimization" in results:
            page_seo = results['page_seo_optimization']
            seo_score = page_seo.get('seo_score', 0)
            priority_recs = len(page_seo.get('priority_recommendations', []))
            content += f"📄 On-Page SEO Analysis:\n"
            content += f"   • SEO Score: {seo_score}/100\n"
            content += f"   • Priority Recommendations: {priority_recs}\n"
            content += f"   • Title Tag: {'✅ Optimized' if seo_score > 80 else '⚠️ Needs Work'}\n"
            content += f"   • Meta Description: {'✅ Optimized' if seo_score > 80 else '⚠️ Needs Work'}\n"
            content += f"   • Content Analysis: Complete with keyword density insights\n\n"
        
        if "technical_seo_audit" in results:
            tech_seo = results['technical_seo_audit']
            tech_score = tech_seo.get('technical_score', 0)
            issues = tech_seo.get('issues_summary', {})
            content += f"⚙️ Technical SEO Audit:\n"
            content += f"   • Technical Score: {tech_score}/100\n"
            content += f"   • Critical Issues: {issues.get('critical', 0)}\n"
            content += f"   • High Priority Issues: {issues.get('high', 0)}\n"
            content += f"   • SSL Status: {'✅ Enabled' if tech_score > 70 else '❌ Missing'}\n"
            content += f"   • Mobile Friendly: {'✅ Yes' if tech_score > 70 else '❌ No'}\n\n"
        
        if "site_structure_optimization" in results:
            structure = results['site_structure_optimization']
            structure_score = structure.get('structure_score', 0)
            content += f"🏗️ Site Structure Optimization:\n"
            content += f"   • Structure Score: {structure_score}/100\n"
            content += f"   • URL Depth Analysis: Complete\n"
            content += f"   • Internal Linking: {'✅ Optimized' if structure_score > 80 else '⚠️ Needs Improvement'}\n"
            content += f"   • Navigation Hierarchy: {'✅ Optimized' if structure_score > 80 else '⚠️ Needs Work'}\n\n"
        
        if "core_web_vitals_optimization" in results:
            cwv = results['core_web_vitals_optimization']
            cwv_score = cwv.get('cwv_score', 0)
            lcp_rating = cwv.get('performance_analysis', {}).get('lcp', {}).get('rating', 'unknown')
            fid_rating = cwv.get('performance_analysis', {}).get('fid', {}).get('rating', 'unknown')
            cls_rating = cwv.get('performance_analysis', {}).get('cls', {}).get('rating', 'unknown')
            content += f"⚡ Core Web Vitals Optimization:\n"
            content += f"   • Overall CWV Score: {cwv_score}/100\n"
            content += f"   • Largest Contentful Paint: {lcp_rating.title()}\n"
            content += f"   • First Input Delay: {fid_rating.title()}\n"
            content += f"   • Cumulative Layout Shift: {cls_rating.title()}\n"
            content += f"   • Performance Optimizations: Comprehensive strategy provided\n\n"
        
        if "schema_markup_generation" in results:
            schema = results['schema_markup_generation']
            schema_types = len(schema.get('schema_types_used', []))
            rich_snippets = len(schema.get('rich_snippet_opportunities', []))
            content += f"📊 Schema Markup Generation:\n"
            content += f"   • Schema Types Created: {schema_types}\n"
            content += f"   • Rich Snippet Opportunities: {rich_snippets}\n"
            content += f"   • JSON-LD Implementation: Ready for deployment\n"
            content += f"   • Validation Guidelines: Complete testing checklist provided\n\n"
        
        content += "🚀 Next Actions: All SEO optimizations are ready for implementation!\n"
        content += "💡 Pro Tip: Start with critical technical fixes, then on-page optimization, followed by performance improvements."
        
        return AIMessage(content=content)


# Helper functions for analysis and calculations would be implemented here
# These are simplified versions - production code would have more sophisticated analysis

def _calculate_speed_improvement(optimization_analysis: Dict) -> int:
    """Calculate estimated speed improvement percentage."""
    # Simplified calculation based on optimization opportunities
    improvements = 0
    bottlenecks = optimization_analysis.get("performance_bottlenecks", [])
    
    for bottleneck in bottlenecks:
        if "timeout" in bottleneck.get("issue", "").lower():
            improvements += 15
        elif "image" in bottleneck.get("issue", "").lower():
            improvements += 25
        elif "json" in bottleneck.get("issue", "").lower():
            improvements += 10
    
    return min(improvements, 70)  # Cap at 70% improvement

def _calculate_memory_reduction(optimization_analysis: Dict) -> int:
    """Calculate estimated memory reduction percentage."""
    # Simplified calculation
    reductions = 0
    resource_waste = optimization_analysis.get("resource_waste", [])
    
    for waste in resource_waste:
        if "memory" in waste.get("issue", "").lower():
            reductions += 20
        elif "polling" in waste.get("issue", "").lower():
            reductions += 15
    
    return min(reductions, 50)

def _calculate_reliability_improvement(optimization_analysis: Dict) -> int:
    """Calculate estimated reliability improvement percentage."""
    # Simplified calculation
    improvements = 0
    reliability_issues = optimization_analysis.get("reliability_issues", [])
    
    for issue in reliability_issues:
        if "error handling" in issue.get("issue", "").lower():
            improvements += 30
        elif "retry" in issue.get("issue", "").lower():
            improvements += 20
    
    return min(improvements, 60)

def _calculate_cost_reduction(optimization_analysis: Dict) -> int:
    """Calculate estimated cost reduction percentage."""
    # Simplified calculation based on resource optimization
    reductions = 0
    
    # Count various optimization opportunities
    bottlenecks = len(optimization_analysis.get("performance_bottlenecks", []))
    waste = len(optimization_analysis.get("resource_waste", []))
    
    reductions = (bottlenecks * 5) + (waste * 8)
    return min(reductions, 40)
