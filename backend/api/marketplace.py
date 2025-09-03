"""Marketplace API endpoints
Digital marketplace for marketing templates and integrations.
"""

import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user
from core.cache import cache_service
from core.database import get_db
from core.consolidated_rate_limiter import rate_limit
from models import User
from services.marketplace_service import (
    ItemCategory,
    ItemStatus,
    ItemType,
    LicenseType,
    marketplace_service,
)
from services.storage_service import storage_service

router = APIRouter(prefix="/api/v1/marketplace")


@router.post("/items")
@rate_limit(tier="premium")
async def create_marketplace_item(
    type: ItemType = Form(...),
    category: ItemCategory = Form(...),
    name: str = Form(..., min_length=5, max_length=100),
    description: str = Form(..., min_length=50, max_length=5000),
    price: float = Form(..., ge=0),
    license_type: LicenseType = Form(...),
    tags: str = Form(""),  # Comma-separated
    features: str = Form(""),  # Comma-separated
    requirements: str = Form("{}"),  # JSON string
    metadata: str = Form("{}"),  # JSON string
    images: list[UploadFile] = File(...),
    files: list[UploadFile] | None = File(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create a new marketplace item.

    Upload images and files for your marketplace listing
    """
    # Check seller status
    seller_data = await marketplace_service._validate_seller(str(current_user.id), db)
    if not seller_data:
        # First-time seller setup
        await marketplace_service.setup_seller(
            seller_id=str(current_user.id),
            business_name=current_user.name,
            email=current_user.email,
            db=db,
        )

    # Parse form data
    tags_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
    features_list = [feat.strip() for feat in features.split(",") if feat.strip()]

    try:
        requirements_dict = json.loads(requirements)
        metadata_dict = json.loads(metadata)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in requirements or metadata")

    # Upload images
    image_urls = []
    for image in images[:5]:  # Limit to 5 images
        if image.content_type not in ["image/jpeg", "image/png", "image/webp"]:
            raise HTTPException(status_code=400, detail=f"Invalid image type: {image.content_type}")

        image_url = await storage_service.upload_file(
            file=image,
            folder=f"marketplace/{current_user.id}/images",
            allowed_types=["image/jpeg", "image/png", "image/webp"],
            max_size_mb=5,
        )
        image_urls.append(image_url)

    # Upload files if provided with validation
    file_data = []
    if files:
        # Validate total file size
        total_size = sum(file.size if hasattr(file, 'size') else 0 for file in files)
        MAX_TOTAL_SIZE = 500 * 1024 * 1024  # 500MB total
        if total_size > MAX_TOTAL_SIZE:
            raise HTTPException(status_code=400, detail="Total file size exceeds 500MB limit")
        
        # Allowed file types for marketplace items
        ALLOWED_FILE_TYPES = {
            "application/zip", "application/x-zip-compressed",  # ZIP files
            "application/pdf",  # PDFs
            "text/plain", "text/csv", "text/html", "text/css",  # Text files
            "application/json", "application/xml",  # Data files
            "application/javascript", "text/javascript",  # JS files
            "image/svg+xml",  # SVG files
        }
        
        ALLOWED_EXTENSIONS = {
            '.zip', '.pdf', '.txt', '.csv', '.html', '.css', 
            '.js', '.json', '.xml', '.svg', '.md', '.py', 
            '.jsx', '.tsx', '.ts', '.yaml', '.yml'
        }
        
        for file in files[:10]:  # Limit to 10 files
            # Validate file extension
            if not any(file.filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS):
                raise HTTPException(
                    status_code=400, 
                    detail=f"File type not allowed: {file.filename}. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
                )
            
            # Validate MIME type if available
            if file.content_type and file.content_type not in ALLOWED_FILE_TYPES:
                # Allow some flexibility for text files with different MIME types
                if not file.content_type.startswith(('text/', 'application/')):
                    raise HTTPException(
                        status_code=400,
                        detail=f"File MIME type not allowed: {file.content_type}"
                    )
            
            file_url = await storage_service.upload_file(
                file=file,
                folder=f"marketplace/{current_user.id}/files",
                max_size_mb=100,
            )
            file_data.append({
                "name": file.filename,
                "path": file_url,
                "size": file.size if hasattr(file, 'size') else 0,
                "content_type": file.content_type,
            })

    # Create item
    try:
        item = await marketplace_service.create_item(
            seller_id=str(current_user.id),
            type=type,
            category=category,
            name=name,
            description=description,
            price=Decimal(str(price)),
            license_type=license_type,
            tags=tags_list,
            features=features_list,
            requirements=requirements_dict,
            files=file_data,
            images=image_urls,
            metadata=metadata_dict,
            db=db,
        )

        return {
            "status": "success",
            "data": item,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create marketplace item: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to create item")


@router.put("/items/{item_id}")
@rate_limit(tier="premium")
async def update_marketplace_item(
    item_id: str,
    updates: dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Update a marketplace item.

    Only draft and rejected items can be updated
    """
    try:
        result = await marketplace_service.update_item(
            item_id=item_id,
            seller_id=str(current_user.id),
            updates=updates,
            db=db,
        )

        return {
            "status": "success",
            "data": result,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update item {item_id}: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to update item")


@router.post("/items/{item_id}/submit")
@rate_limit(tier="premium")
async def submit_item_for_review(
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Submit item for marketplace review.

    Item must be complete with all required information
    """
    try:
        result = await marketplace_service.submit_for_review(
            item_id=item_id,
            seller_id=str(current_user.id),
            db=db,
        )

        return {
            "status": "success",
            "data": result,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to submit item {item_id}: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to submit item")


@router.get("/items/search")
@rate_limit(tier="standard")
async def search_marketplace(
    query: str | None = Query(None, description="Search query"),
    type: ItemType | None = Query(None, description="Filter by type"),
    category: ItemCategory | None = Query(None, description="Filter by category"),
    tags: str | None = Query(None, description="Comma-separated tags"),
    price_min: float | None = Query(None, ge=0, description="Minimum price"),
    price_max: float | None = Query(None, ge=0, description="Maximum price"),
    license_type: LicenseType | None = Query(None, description="License type"),
    sort_by: str = Query("relevance", pattern="^(relevance|price|rating|downloads)$"),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User | None = Depends(get_current_user),
) -> dict[str, Any]:
    """Search marketplace items.

    Find templates, integrations, and other marketing resources
    """
    tags_list = None
    if tags:
        tags_list = [tag.strip() for tag in tags.split(",") if tag.strip()]

    try:
        results = await marketplace_service.search_items(
            query=query,
            type=type,
            category=category,
            tags=tags_list,
            price_min=Decimal(str(price_min)) if price_min else None,
            price_max=Decimal(str(price_max)) if price_max else None,
            license_type=license_type,
            sort_by=sort_by,
            offset=offset,
            limit=limit,
        )

        return {
            "status": "success",
            "data": results,
        }

    except Exception as e:
        logger.error(f"Search failed: {e!s}")
        raise HTTPException(status_code=500, detail="Search failed")


@router.get("/items/{item_id}")
@rate_limit(tier="standard")
async def get_item_details(
    item_id: str,
    current_user: User | None = Depends(get_current_user),
) -> dict[str, Any]:
    """Get detailed information about a marketplace item.

    Includes seller info, reviews, and purchase status
    """
    try:
        item_details = await marketplace_service.get_item_details(
            item_id=item_id,
            user_id=str(current_user.id) if current_user else None,
        )

        return {
            "status": "success",
            "data": item_details,
        }

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to get item details: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get item details")


@router.post("/items/{item_id}/purchase")
@rate_limit(tier="premium")
async def purchase_item(
    item_id: str,
    workspace_id: str,
    payment_method_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Purchase a marketplace item.

    For paid items, requires a valid payment method
    """
    try:
        purchase_result = await marketplace_service.purchase_item(
            item_id=item_id,
            buyer_id=str(current_user.id),
            workspace_id=workspace_id,
            payment_method_id=payment_method_id,
            db=db,
        )

        return {
            "status": "success",
            "data": purchase_result,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Purchase failed: {e!s}")
        raise HTTPException(status_code=500, detail="Purchase failed")


@router.post("/items/{item_id}/reviews")
@rate_limit(tier="standard")
async def submit_review(
    item_id: str,
    rating: int = Query(..., ge=1, le=5),
    title: str = Query(..., min_length=5, max_length=100),
    comment: str = Query(..., min_length=20, max_length=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Submit a review for a purchased item.

    You must have purchased the item to review it
    """
    try:
        review_result = await marketplace_service.submit_review(
            item_id=item_id,
            user_id=str(current_user.id),
            rating=rating,
            title=title,
            comment=comment,
            db=db,
        )

        return {
            "status": "success",
            "data": review_result,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Review submission failed: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to submit review")


@router.get("/items/{item_id}/reviews")
@rate_limit(tier="standard")
async def get_item_reviews(
    item_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
) -> dict[str, Any]:
    """Get reviews for a marketplace item.

    Returns paginated list of reviews
    """
    try:
        reviews = await marketplace_service._get_item_reviews(
            item_id=item_id,
            offset=offset,
            limit=limit,
        )

        return {
            "status": "success",
            "data": {
                "reviews": reviews,
                "offset": offset,
                "limit": limit,
            },
        }

    except Exception as e:
        logger.error(f"Failed to get reviews: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get reviews")


@router.get("/seller/dashboard")
@rate_limit(tier="premium")
async def get_seller_dashboard(
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Get seller dashboard with analytics.

    View your sales, revenue, and item performance
    """
    try:
        dashboard = await marketplace_service.get_seller_dashboard(
            seller_id=str(current_user.id),
            start_date=start_date,
            end_date=end_date,
        )

        return {
            "status": "success",
            "data": dashboard,
        }

    except Exception as e:
        logger.error(f"Failed to get seller dashboard: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get dashboard")


@router.get("/seller/items")
@rate_limit(tier="premium")
async def get_seller_items(
    status: ItemStatus | None = None,
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Get all items for the current seller.

    View and manage your marketplace listings
    """
    try:
        items = await marketplace_service._get_seller_items(str(current_user.id))

        # Filter by status if requested
        if status:
            items = [item for item in items if item.status == status]

        # Format for display
        formatted_items = []
        for item in items:
            formatted_items.append(
                await marketplace_service._format_item_for_display(item),
            )

        return {
            "status": "success",
            "data": {
                "items": formatted_items,
                "total": len(formatted_items),
            },
        }

    except Exception as e:
        logger.error(f"Failed to get seller items: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get items")


@router.post("/seller/payout")
@rate_limit(tier="premium")
async def request_payout(
    amount: float = Query(..., gt=0),
    payout_method: str = Query("bank_transfer", pattern="^(bank_transfer|paypal|stripe)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Request a payout of marketplace earnings.

    Minimum payout amount is $50
    """
    try:
        payout_result = await marketplace_service.request_payout(
            seller_id=str(current_user.id),
            amount=Decimal(str(amount)),
            payout_method=payout_method,
            db=db,
        )

        return {
            "status": "success",
            "data": payout_result,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Payout request failed: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to request payout")


@router.get("/categories")
@rate_limit(tier="standard")
async def get_categories() -> dict[str, Any]:
    """Get all marketplace categories.

    Returns list of available categories with item counts
    """
    categories = []
    for category in ItemCategory:
        # Get item count for category
        count = 0  # In production, query from database

        categories.append({
            "id": category.value,
            "name": category.value.replace("_", " ").title(),
            "item_count": count,
        })

    return {
        "status": "success",
        "data": {
            "categories": categories,
        },
    }


@router.get("/featured")
@rate_limit(tier="standard")
async def get_featured_items(
    limit: int = Query(10, ge=1, le=20),
) -> dict[str, Any]:
    """Get featured marketplace items.

    Returns curated list of high-quality items
    """
    try:
        # Get top-rated items with high downloads
        featured = await marketplace_service.search_items(
            sort_by="rating",
            limit=limit,
        )

        return {
            "status": "success",
            "data": featured,
        }

    except Exception as e:
        logger.error(f"Failed to get featured items: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get featured items")


@router.get("/trending")
@rate_limit(tier="standard")
async def get_trending_items(
    period: str = Query("week", pattern="^(day|week|month)$"),
    limit: int = Query(10, ge=1, le=20),
) -> dict[str, Any]:
    """Get trending marketplace items.

    Returns items with highest recent activity
    """
    try:
        # Get items with most downloads in period
        trending = await marketplace_service.search_items(
            sort_by="downloads",
            limit=limit,
        )

        return {
            "status": "success",
            "data": {
                "items": trending["items"],
                "period": period,
            },
        }

    except Exception as e:
        logger.error(f"Failed to get trending items: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get trending items")


@router.get("/purchases")
@rate_limit(tier="standard")
async def get_user_purchases(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Get user's purchase history.

    View all marketplace items you've purchased
    """
    try:
        # Get purchased item IDs
        purchased_ids = []
        item_ids = await cache_service.smembers(
            f"marketplace:user_purchases:{current_user.id}",
        )

        # Get item details
        purchased_items = []
        for item_id in list(item_ids)[offset:offset + limit]:
            item = await marketplace_service._get_item(item_id)
            if item:
                purchased_items.append(
                    await marketplace_service._format_item_for_display(item),
                )

        return {
            "status": "success",
            "data": {
                "purchases": purchased_items,
                "total": len(item_ids),
                "offset": offset,
                "limit": limit,
            },
        }

    except Exception as e:
        logger.error(f"Failed to get purchases: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get purchases")


@router.post("/seller/register")
@rate_limit(tier="standard")
async def register_as_seller(
    business_name: str = Query(..., min_length=3, max_length=100),
    business_email: str = Query(..., pattern="^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"),
    tax_id: str | None = None,
    payout_details: dict[str, Any] | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Register as a marketplace seller.

    Required to list items on the marketplace
    """
    try:
        # Create seller profile
        seller_data = {
            "id": str(current_user.id),
            "business_name": business_name,
            "business_email": business_email,
            "tax_id": tax_id,
            "payout_details": payout_details,
            "approved": True,  # Auto-approve for now
            "created_at": datetime.now(UTC).isoformat(),
            "total_sales": 0,
            "rating": 0.0,
        }

        # Store seller data
        await cache_service.set(
            f"marketplace:seller:{current_user.id}",
            seller_data,
            ttl=None,
        )

        return {
            "status": "success",
            "message": "Successfully registered as a marketplace seller",
            "data": {
                "seller_id": current_user.id,
                "approved": True,
            },
        }

    except Exception as e:
        logger.error(f"Seller registration failed: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to register as seller")


@router.get("/stats")
@rate_limit(tier="standard")
async def get_marketplace_stats() -> dict[str, Any]:
    """Get marketplace statistics.

    Overall marketplace metrics and insights
    """
    try:
        # Calculate stats
        total_items = len(await cache_service.keys("marketplace:item:*"))
        total_sellers = len(await cache_service.keys("marketplace:seller:*"))
        total_purchases = len(await cache_service.keys("marketplace:purchase:*"))

        # Get category distribution
        category_counts = {}
        for category in ItemCategory:
            category_counts[category.value] = 0  # In production, query from database

        return {
            "status": "success",
            "data": {
                "total_items": total_items,
                "total_sellers": total_sellers,
                "total_purchases": total_purchases,
                "categories": category_counts,
                "last_updated": datetime.now(UTC).isoformat(),
            },
        }

    except Exception as e:
        logger.error(f"Failed to get marketplace stats: {e!s}")
        raise HTTPException(status_code=500, detail="Failed to get stats")
