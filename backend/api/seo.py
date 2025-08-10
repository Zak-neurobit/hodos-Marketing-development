"""
SEO API Endpoints
Comprehensive search engine optimization features
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from pydantic import BaseModel, Field, HttpUrl
import csv
import io

from core.database import get_db
from core.security import get_current_active_user
from models import User, Workspace
from services.seo_service import SEOService
from models.seo import SEOProject, Keyword, KeywordDifficulty

router = APIRouter()


# Request/Response Models

class SEOProjectCreate(BaseModel):
    """Create SEO project request"""
    name: str = Field(..., description="Project name")
    domain: str = Field(..., description="Domain to track (e.g., example.com)")
    competitors: Optional[List[str]] = Field(default=[], description="Competitor domains")
    target_location: str = Field(default="United States", description="Target location")
    target_language: str = Field(default="en", description="Target language")


class KeywordResearchRequest(BaseModel):
    """Keyword research request"""
    seed_keywords: List[str] = Field(..., description="Starting keywords")
    include_questions: bool = Field(default=True, description="Include question keywords")
    include_related: bool = Field(default=True, description="Include related keywords")
    project_id: Optional[str] = Field(None, description="Add to project")


class KeywordAddRequest(BaseModel):
    """Add keyword to track"""
    keyword: str
    keyword_group: Optional[str] = None
    preferred_url: Optional[str] = None


class ContentOptimizationRequest(BaseModel):
    """Content optimization request"""
    page_id: str
    target_keyword: str


class CompetitorAnalysisRequest(BaseModel):
    """Competitor analysis request"""
    competitor_domain: str


class AuditIssueUpdateRequest(BaseModel):
    """Update audit issue status"""
    is_fixed: bool
    notes: Optional[str] = None


# Project Management Endpoints

@router.post("/projects")
async def create_seo_project(
    request: SEOProjectCreate,
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new SEO project"""
    
    async with SEOService() as service:
        project = await service.create_seo_project(
            workspace_id=workspace_id,
            name=request.name,
            domain=request.domain,
            competitors=request.competitors,
            target_location=request.target_location,
            db=db
        )
    
    return {
        "project_id": str(project.id),
        "name": project.name,
        "domain": project.domain,
        "status": "active",
        "message": "SEO project created and initial crawl started"
    }


@router.get("/projects")
async def list_seo_projects(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """List all SEO projects"""
    
    result = await db.execute(
        select(SEOProject)
        .where(SEOProject.workspace_id == workspace_id)
        .order_by(desc(SEOProject.created_at))
    )
    projects = result.scalars().all()
    
    return {
        "projects": [
            {
                "id": str(p.id),
                "name": p.name,
                "domain": p.domain,
                "competitors": p.competitors,
                "last_crawled": p.last_crawled_at.isoformat() if p.last_crawled_at else None,
                "created_at": p.created_at.isoformat()
            }
            for p in projects
        ],
        "total": len(projects)
    }


@router.get("/projects/{project_id}/dashboard")
async def get_seo_dashboard(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get SEO dashboard for project"""
    
    # Get project
    result = await db.execute(
        select(SEOProject).where(SEOProject.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get metrics
    async with SEOService() as service:
        # Keywords summary
        result = await db.execute(
            select(Keyword).where(Keyword.project_id == project_id)
        )
        keywords = result.scalars().all()
        
        # Calculate rankings
        top_3 = len([k for k in keywords if k.current_position and k.current_position <= 3])
        top_10 = len([k for k in keywords if k.current_position and k.current_position <= 10])
        top_100 = len([k for k in keywords if k.current_position and k.current_position <= 100])
        
        # Get latest audit
        from models.seo import SiteAudit
        result = await db.execute(
            select(SiteAudit)
            .where(SiteAudit.project_id == project_id)
            .order_by(desc(SiteAudit.created_at))
            .limit(1)
        )
        latest_audit = result.scalar_one_or_none()
        
        # Get backlinks summary
        from models.seo import Backlink
        from sqlalchemy import func
        result = await db.execute(
            select(
                func.count(Backlink.id).label("total"),
                func.count(func.distinct(Backlink.source_domain)).label("domains")
            ).where(
                and_(
                    Backlink.project_id == project_id,
                    Backlink.status == "live"
                )
            )
        )
        backlinks = result.first()
    
    return {
        "project": {
            "id": str(project.id),
            "name": project.name,
            "domain": project.domain
        },
        "rankings": {
            "total_keywords": len(keywords),
            "top_3": top_3,
            "top_10": top_10,
            "top_100": top_100,
            "average_position": sum(k.current_position for k in keywords if k.current_position) / len([k for k in keywords if k.current_position]) if keywords else 0
        },
        "technical_health": {
            "score": latest_audit.health_score if latest_audit else 0,
            "issues": latest_audit.issues_found if latest_audit else 0,
            "warnings": latest_audit.warnings_found if latest_audit else 0,
            "last_audit": latest_audit.created_at.isoformat() if latest_audit else None
        },
        "backlinks": {
            "total": backlinks.total if backlinks else 0,
            "referring_domains": backlinks.domains if backlinks else 0
        },
        "recent_changes": {
            "rankings_up": len([k for k in keywords if k.current_position and k.previous_position and k.current_position < k.previous_position]),
            "rankings_down": len([k for k in keywords if k.current_position and k.previous_position and k.current_position > k.previous_position]),
            "new_keywords": len([k for k in keywords if k.current_position and not k.previous_position])
        }
    }


# Keyword Research & Tracking

@router.post("/keywords/research")
async def keyword_research(
    request: KeywordResearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Perform keyword research"""
    
    async with SEOService() as service:
        keywords = await service.keyword_research(
            seed_keywords=request.seed_keywords,
            project_id=request.project_id,
            include_questions=request.include_questions,
            include_related=request.include_related,
            db=db
        )
    
    return {
        "keywords": keywords[:100],  # Limit to 100 for response
        "total": len(keywords)
    }


@router.post("/projects/{project_id}/keywords")
async def add_keyword(
    project_id: str,
    request: KeywordAddRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Add keyword to track"""
    
    async with SEOService() as service:
        keyword = await service.add_keyword_to_project(
            project_id=project_id,
            keyword=request.keyword,
            keyword_group=request.keyword_group,
            db=db
        )
    
    return {
        "keyword_id": str(keyword.id),
        "keyword": keyword.keyword,
        "status": "tracking",
        "message": "Keyword added and initial ranking check started"
    }


@router.get("/projects/{project_id}/keywords")
async def list_keywords(
    project_id: str,
    group: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """List project keywords with current rankings"""
    
    query = select(Keyword).where(Keyword.project_id == project_id)
    
    if group:
        query = query.where(Keyword.keyword_group == group)
    
    result = await db.execute(query.order_by(Keyword.current_position.nullslast()))
    keywords = result.scalars().all()
    
    return {
        "keywords": [
            {
                "id": str(k.id),
                "keyword": k.keyword,
                "group": k.keyword_group,
                "current_position": k.current_position,
                "previous_position": k.previous_position,
                "change": (k.previous_position - k.current_position) if k.previous_position and k.current_position else 0,
                "search_volume": k.search_volume,
                "difficulty": k.difficulty,
                "ranking_url": k.ranking_url,
                "last_updated": k.last_updated.isoformat() if k.last_updated else None
            }
            for k in keywords
        ],
        "total": len(keywords)
    }


@router.post("/keywords/{keyword_id}/check-ranking")
async def check_keyword_ranking(
    keyword_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Check current ranking for a keyword"""
    
    async with SEOService() as service:
        position = await service.check_keyword_ranking(keyword_id, db)
    
    return {
        "keyword_id": keyword_id,
        "position": position,
        "checked_at": datetime.utcnow().isoformat()
    }


# Site Audit

@router.post("/projects/{project_id}/audit")
async def run_site_audit(
    project_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Run comprehensive site audit"""
    
    async def run_audit():
        async with SEOService() as service:
            await service.crawl_website(project_id, db)
    
    background_tasks.add_task(run_audit)
    
    return {
        "message": "Site audit started",
        "project_id": project_id,
        "status": "running"
    }


@router.get("/projects/{project_id}/audits")
async def list_audits(
    project_id: str,
    limit: int = Query(10, le=50),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """List site audits"""
    
    from models.seo import SiteAudit
    
    result = await db.execute(
        select(SiteAudit)
        .where(SiteAudit.project_id == project_id)
        .order_by(desc(SiteAudit.created_at))
        .limit(limit)
    )
    audits = result.scalars().all()
    
    return {
        "audits": [
            {
                "id": str(a.id),
                "health_score": a.health_score,
                "pages_crawled": a.pages_crawled,
                "issues_found": a.issues_found,
                "warnings_found": a.warnings_found,
                "crawl_status": a.crawl_status,
                "created_at": a.created_at.isoformat(),
                "completed_at": a.completed_at.isoformat() if a.completed_at else None
            }
            for a in audits
        ],
        "total": len(audits)
    }


@router.get("/audits/{audit_id}/issues")
async def get_audit_issues(
    audit_id: str,
    severity: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed audit issues"""
    
    from models.seo import AuditIssue
    
    query = select(AuditIssue).where(AuditIssue.audit_id == audit_id)
    
    if severity:
        query = query.where(AuditIssue.severity == severity)
    
    result = await db.execute(query)
    issues = result.scalars().all()
    
    return {
        "issues": [
            {
                "id": str(i.id),
                "type": i.issue_type,
                "severity": i.severity,
                "url": i.url,
                "title": i.title,
                "description": i.description,
                "recommendation": i.recommendation,
                "is_fixed": i.is_fixed
            }
            for i in issues
        ],
        "total": len(issues),
        "by_severity": {
            "critical": len([i for i in issues if i.severity == "critical"]),
            "warning": len([i for i in issues if i.severity == "warning"]),
            "notice": len([i for i in issues if i.severity == "notice"])
        }
    }


# Content Optimization

@router.post("/content/optimize")
async def optimize_content(
    request: ContentOptimizationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-powered content optimization suggestions"""
    
    async with SEOService() as service:
        optimization = await service.optimize_content(
            page_id=request.page_id,
            target_keyword=request.target_keyword,
            db=db
        )
    
    return {
        "optimization_id": str(optimization.id),
        "score": optimization.optimization_score,
        "suggestions": {
            "titles": optimization.title_suggestions,
            "meta_descriptions": optimization.meta_description_suggestions,
            "h1s": optimization.h1_suggestions,
            "content": optimization.content_suggestions
        },
        "keywords": {
            "lsi": optimization.lsi_keywords,
            "related": optimization.related_keywords
        },
        "competitor_insights": {
            "avg_word_count": optimization.competitor_avg_word_count,
            "common_topics": optimization.competitor_common_topics
        }
    }


@router.get("/projects/{project_id}/pages")
async def list_pages(
    project_id: str,
    min_score: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """List crawled pages with SEO scores"""
    
    from models.seo import SEOPage
    
    query = select(SEOPage).where(SEOPage.project_id == project_id)
    
    if min_score:
        query = query.where(SEOPage.overall_score >= min_score)
    
    result = await db.execute(query.order_by(SEOPage.overall_score))
    pages = result.scalars().all()
    
    return {
        "pages": [
            {
                "id": str(p.id),
                "url": p.url,
                "title": p.title,
                "scores": {
                    "content": p.content_score,
                    "technical": p.technical_score,
                    "overall": p.overall_score
                },
                "metrics": {
                    "word_count": p.word_count,
                    "load_time": p.load_time,
                    "images": p.images,
                    "images_without_alt": p.images_without_alt
                },
                "last_crawled": p.last_crawled.isoformat() if p.last_crawled else None
            }
            for p in pages
        ],
        "total": len(pages)
    }


# Backlink Analysis

@router.get("/projects/{project_id}/backlinks")
async def analyze_backlinks(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze backlink profile"""
    
    async with SEOService() as service:
        analysis = await service.analyze_backlinks(project_id, db)
    
    return analysis


@router.get("/projects/{project_id}/backlinks/list")
async def list_backlinks(
    project_id: str,
    status: Optional[str] = None,
    min_da: Optional[int] = None,
    limit: int = Query(50, le=200),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """List individual backlinks"""
    
    from models.seo import Backlink
    
    query = select(Backlink).where(Backlink.project_id == project_id)
    
    if status:
        query = query.where(Backlink.status == status)
    
    if min_da:
        query = query.where(Backlink.domain_authority >= min_da)
    
    result = await db.execute(
        query.order_by(desc(Backlink.domain_authority)).limit(limit)
    )
    backlinks = result.scalars().all()
    
    return {
        "backlinks": [
            {
                "id": str(b.id),
                "source_url": b.source_url,
                "target_url": b.target_url,
                "anchor_text": b.anchor_text,
                "source_domain": b.source_domain,
                "domain_authority": b.domain_authority,
                "is_follow": b.is_follow,
                "status": b.status,
                "first_seen": b.first_seen.isoformat()
            }
            for b in backlinks
        ],
        "total": len(backlinks)
    }


# Competitor Analysis

@router.post("/projects/{project_id}/competitors/analyze")
async def analyze_competitor(
    project_id: str,
    request: CompetitorAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze competitor SEO performance"""
    
    async with SEOService() as service:
        analysis = await service.analyze_competitor(
            project_id=project_id,
            competitor_domain=request.competitor_domain,
            db=db
        )
    
    return analysis


# Reporting

@router.get("/projects/{project_id}/report")
async def generate_seo_report(
    project_id: str,
    days: int = Query(30, description="Report period in days"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate comprehensive SEO report"""
    
    async with SEOService() as service:
        report = await service.generate_seo_report(
            project_id=project_id,
            date_range=days,
            db=db
        )
    
    return report


@router.get("/projects/{project_id}/export")
async def export_seo_data(
    project_id: str,
    format: str = Query("csv", regex="^(csv|json)$"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Export SEO data"""
    
    # Get all keywords with rankings
    result = await db.execute(
        select(Keyword).where(Keyword.project_id == project_id)
    )
    keywords = result.scalars().all()
    
    if format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            "keyword", "position", "previous_position", "change",
            "search_volume", "difficulty", "url", "last_updated"
        ])
        writer.writeheader()
        
        for k in keywords:
            writer.writerow({
                "keyword": k.keyword,
                "position": k.current_position or "",
                "previous_position": k.previous_position or "",
                "change": (k.previous_position - k.current_position) if k.previous_position and k.current_position else 0,
                "search_volume": k.search_volume,
                "difficulty": k.difficulty,
                "url": k.ranking_url or "",
                "last_updated": k.last_updated.isoformat() if k.last_updated else ""
            })
        
        from fastapi.responses import Response
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=seo_export_{project_id}.csv"}
        )
    
    else:
        # JSON export
        data = {
            "project_id": project_id,
            "export_date": datetime.utcnow().isoformat(),
            "keywords": [
                {
                    "keyword": k.keyword,
                    "position": k.current_position,
                    "search_volume": k.search_volume,
                    "difficulty": k.difficulty,
                    "url": k.ranking_url
                }
                for k in keywords
            ]
        }
        return data


# SEO Tools

@router.get("/tools/serp-preview")
async def serp_preview(
    title: str,
    meta_description: str,
    url: str,
    current_user: User = Depends(get_current_active_user)
):
    """Preview how page will appear in search results"""
    
    # Truncate if needed
    display_title = title[:60] + "..." if len(title) > 60 else title
    display_desc = meta_description[:160] + "..." if len(meta_description) > 160 else meta_description
    
    return {
        "preview": {
            "title": display_title,
            "description": display_desc,
            "url": url,
            "display_url": url.replace("https://", "").replace("http://", "")
        },
        "warnings": {
            "title_too_long": len(title) > 60,
            "description_too_long": len(meta_description) > 160,
            "title_length": len(title),
            "description_length": len(meta_description)
        }
    }


@router.post("/tools/robots-txt-validator")
async def validate_robots_txt(
    content: str,
    current_user: User = Depends(get_current_active_user)
):
    """Validate robots.txt content"""
    
    issues = []
    warnings = []
    
    lines = content.strip().split('\n')
    current_user_agent = None
    
    for i, line in enumerate(lines):
        line = line.strip()
        
        if not line or line.startswith('#'):
            continue
        
        if ':' not in line:
            issues.append(f"Line {i+1}: Invalid format - missing colon")
            continue
        
        directive, value = line.split(':', 1)
        directive = directive.strip().lower()
        value = value.strip()
        
        if directive == "user-agent":
            current_user_agent = value
        elif directive in ["disallow", "allow"]:
            if not current_user_agent:
                issues.append(f"Line {i+1}: {directive} without User-agent")
        elif directive == "sitemap":
            if not value.startswith(('http://', 'https://')):
                warnings.append(f"Line {i+1}: Sitemap URL should be absolute")
        elif directive == "crawl-delay":
            try:
                delay = float(value)
                if delay > 10:
                    warnings.append(f"Line {i+1}: Large crawl-delay ({delay}s) may hurt SEO")
            except:
                issues.append(f"Line {i+1}: Invalid crawl-delay value")
        else:
            warnings.append(f"Line {i+1}: Unknown directive '{directive}'")
    
    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "warnings": warnings
    }