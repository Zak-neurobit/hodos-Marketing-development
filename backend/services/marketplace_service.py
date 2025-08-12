"""
Marketplace Service
Digital marketplace for marketing templates, integrations, and components
"""

import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import uuid
import json
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, update, delete
from sqlalchemy.orm import selectinload
from loguru import logger
import stripe

from core.config import settings
from core.cache import cache_service
from models import User, Workspace
from services.crewai_service import CrewAIService
from services.storage_service import storage_service
from services.stripe_service import stripe_service


class ItemType(str, Enum):
    """Types of marketplace items"""
    TEMPLATE = "template"
    INTEGRATION = "integration"
    WORKFLOW = "workflow"
    DATASET = "dataset"
    AI_MODEL = "ai_model"
    COMPONENT = "component"
    PLUGIN = "plugin"


class ItemCategory(str, Enum):
    """Categories for marketplace items"""
    SOCIAL_MEDIA = "social_media"
    EMAIL_MARKETING = "email_marketing"
    SEO = "seo"
    ANALYTICS = "analytics"
    AUTOMATION = "automation"
    CONTENT_CREATION = "content_creation"
    LANDING_PAGES = "landing_pages"
    E_COMMERCE = "e_commerce"
    CRM = "crm"
    ADVERTISING = "advertising"
    DESIGN = "design"
    DATA = "data"


class LicenseType(str, Enum):
    """License types for marketplace items"""
    FREE = "free"
    SINGLE_USE = "single_use"
    TEAM = "team"
    ENTERPRISE = "enterprise"
    UNLIMITED = "unlimited"
    SUBSCRIPTION = "subscription"


class ItemStatus(str, Enum):
    """Status of marketplace items"""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    ARCHIVED = "archived"


class MarketplaceItem:
    """Represents a marketplace item"""
    def __init__(
        self,
        id: str,
        seller_id: str,
        type: ItemType,
        category: ItemCategory,
        name: str,
        description: str,
        price: Decimal,
        license_type: LicenseType,
        status: ItemStatus = ItemStatus.DRAFT,
        tags: List[str] = None,
        features: List[str] = None,
        requirements: Dict[str, Any] = None,
        files: List[Dict[str, Any]] = None,
        images: List[str] = None,
        metadata: Dict[str, Any] = None
    ):
        self.id = id
        self.seller_id = seller_id
        self.type = type
        self.category = category
        self.name = name
        self.description = description
        self.price = price
        self.license_type = license_type
        self.status = status
        self.tags = tags or []
        self.features = features or []
        self.requirements = requirements or {}
        self.files = files or []
        self.images = images or []
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        
        # Analytics
        self.views = 0
        self.downloads = 0
        self.revenue = Decimal("0.00")
        self.rating = 0.0
        self.review_count = 0


class MarketplaceService:
    """Service for managing the marketplace"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.commission_rate = 0.20  # 20% commission
        self.review_threshold = 3  # Min reviews for rating display
        self._initialize_stripe()
    
    def _initialize_stripe(self):
        """Initialize Stripe for marketplace payments"""
        if hasattr(settings, 'STRIPE_API_KEY'):
            stripe.api_key = settings.STRIPE_API_KEY
    
    async def create_item(
        self,
        seller_id: str,
        type: ItemType,
        category: ItemCategory,
        name: str,
        description: str,
        price: Decimal,
        license_type: LicenseType,
        tags: List[str] = None,
        features: List[str] = None,
        requirements: Dict[str, Any] = None,
        files: List[Dict[str, Any]] = None,
        images: List[str] = None,
        metadata: Dict[str, Any] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Create a new marketplace item
        
        Args:
            seller_id: ID of the seller
            type: Type of item
            category: Item category
            name: Item name
            description: Detailed description
            price: Item price
            license_type: License type
            tags: Search tags
            features: List of features
            requirements: Technical requirements
            files: Associated files
            images: Preview images
            metadata: Additional metadata
            db: Database session
        
        Returns:
            Created item data
        """
        
        # Validate seller
        if not await self._validate_seller(seller_id, db):
            raise ValueError("Invalid seller or seller not approved")
        
        # Create item
        item_id = str(uuid.uuid4())
        item = MarketplaceItem(
            id=item_id,
            seller_id=seller_id,
            type=type,
            category=category,
            name=name,
            description=description,
            price=price,
            license_type=license_type,
            tags=tags,
            features=features,
            requirements=requirements,
            files=files,
            images=images,
            metadata=metadata
        )
        
        # Validate item content
        validation_result = await self._validate_item_content(item)
        if not validation_result["valid"]:
            raise ValueError(f"Item validation failed: {validation_result['reason']}")
        
        # Store item
        await self._store_item(item)
        
        # Auto-submit for review if complete
        if await self._is_item_complete(item):
            await self.submit_for_review(item_id, seller_id)
        
        # Log creation
        logger.info(f"Created marketplace item: {item_id}")
        
        return {
            "id": item.id,
            "status": item.status.value,
            "name": item.name,
            "type": item.type.value,
            "category": item.category.value,
            "created_at": item.created_at.isoformat()
        }
    
    async def update_item(
        self,
        item_id: str,
        seller_id: str,
        updates: Dict[str, Any],
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Update a marketplace item"""
        
        # Get item
        item = await self._get_item(item_id)
        if not item:
            raise ValueError("Item not found")
        
        # Verify ownership
        if item.seller_id != seller_id:
            raise ValueError("Unauthorized to update this item")
        
        # Only allow updates in certain states
        if item.status not in [ItemStatus.DRAFT, ItemStatus.REJECTED]:
            raise ValueError(f"Cannot update item in {item.status.value} status")
        
        # Apply updates
        for key, value in updates.items():
            if hasattr(item, key) and key not in ["id", "seller_id", "created_at"]:
                setattr(item, key, value)
        
        item.updated_at = datetime.utcnow()
        
        # Re-validate if content changed
        if any(key in updates for key in ["name", "description", "files", "images"]):
            validation_result = await self._validate_item_content(item)
            if not validation_result["valid"]:
                raise ValueError(f"Item validation failed: {validation_result['reason']}")
        
        # Store updated item
        await self._store_item(item)
        
        return {
            "id": item.id,
            "status": item.status.value,
            "updated_at": item.updated_at.isoformat()
        }
    
    async def submit_for_review(
        self,
        item_id: str,
        seller_id: str,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Submit item for marketplace review"""
        
        # Get item
        item = await self._get_item(item_id)
        if not item:
            raise ValueError("Item not found")
        
        # Verify ownership
        if item.seller_id != seller_id:
            raise ValueError("Unauthorized to submit this item")
        
        # Check if complete
        if not await self._is_item_complete(item):
            raise ValueError("Item is incomplete. Add all required information.")
        
        # Update status
        item.status = ItemStatus.PENDING_REVIEW
        item.metadata["submitted_at"] = datetime.utcnow().isoformat()
        
        await self._store_item(item)
        
        # Trigger automated review
        asyncio.create_task(self._automated_review(item_id))
        
        return {
            "id": item.id,
            "status": item.status.value,
            "message": "Item submitted for review. You'll be notified once reviewed."
        }
    
    async def _automated_review(self, item_id: str):
        """Automated review process using AI"""
        
        try:
            item = await self._get_item(item_id)
            if not item:
                return
            
            # AI review
            review_result = await self.crewai.process_request(
                agent_type="content_moderator",
                request={
                    "action": "review_marketplace_item",
                    "item": {
                        "name": item.name,
                        "description": item.description,
                        "type": item.type.value,
                        "category": item.category.value,
                        "tags": item.tags,
                        "features": item.features
                    }
                }
            )
            
            if review_result.get("approved"):
                item.status = ItemStatus.APPROVED
                item.metadata["approved_at"] = datetime.utcnow().isoformat()
                item.metadata["review_notes"] = review_result.get("notes", "")
                
                # Index for search
                await self._index_item_for_search(item)
                
                # Notify seller
                await self._notify_seller(
                    item.seller_id,
                    "item_approved",
                    {
                        "item_id": item.id,
                        "item_name": item.name
                    }
                )
            else:
                item.status = ItemStatus.REJECTED
                item.metadata["rejected_at"] = datetime.utcnow().isoformat()
                item.metadata["rejection_reason"] = review_result.get("reason", "")
                
                # Notify seller
                await self._notify_seller(
                    item.seller_id,
                    "item_rejected",
                    {
                        "item_id": item.id,
                        "item_name": item.name,
                        "reason": review_result.get("reason", "")
                    }
                )
            
            await self._store_item(item)
            
        except Exception as e:
            logger.error(f"Automated review failed for item {item_id}: {str(e)}")
            # Manual review fallback
            await self._flag_for_manual_review(item_id)
    
    async def search_items(
        self,
        query: Optional[str] = None,
        type: Optional[ItemType] = None,
        category: Optional[ItemCategory] = None,
        tags: Optional[List[str]] = None,
        price_min: Optional[Decimal] = None,
        price_max: Optional[Decimal] = None,
        license_type: Optional[LicenseType] = None,
        sort_by: str = "relevance",
        offset: int = 0,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Search marketplace items
        
        Args:
            query: Search query
            type: Filter by type
            category: Filter by category
            tags: Filter by tags
            price_min: Minimum price
            price_max: Maximum price
            license_type: Filter by license
            sort_by: Sort order (relevance, price, rating, downloads)
            offset: Pagination offset
            limit: Results per page
        
        Returns:
            Search results
        """
        
        # Build search filters
        filters = {
            "status": ItemStatus.APPROVED.value
        }
        
        if type:
            filters["type"] = type.value
        if category:
            filters["category"] = category.value
        if license_type:
            filters["license_type"] = license_type.value
        
        # Search in cache/index
        results = await self._search_items_index(
            query=query,
            filters=filters,
            tags=tags,
            price_range=(price_min, price_max),
            sort_by=sort_by,
            offset=offset,
            limit=limit
        )
        
        # Enhance results
        enhanced_results = []
        for item_data in results["items"]:
            item = await self._get_item(item_data["id"])
            if item:
                enhanced_results.append(await self._format_item_for_display(item))
        
        return {
            "items": enhanced_results,
            "total": results["total"],
            "offset": offset,
            "limit": limit,
            "has_more": results["total"] > offset + limit
        }
    
    async def get_item_details(
        self,
        item_id: str,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get detailed information about an item"""
        
        item = await self._get_item(item_id)
        if not item:
            raise ValueError("Item not found")
        
        # Only show approved items to non-owners
        if item.status != ItemStatus.APPROVED and item.seller_id != user_id:
            raise ValueError("Item not available")
        
        # Increment view count
        item.views += 1
        await self._store_item(item)
        
        # Get seller info
        seller_info = await self._get_seller_info(item.seller_id)
        
        # Get reviews
        reviews = await self._get_item_reviews(item_id, limit=5)
        
        # Check if user purchased
        purchased = False
        if user_id:
            purchased = await self._has_user_purchased(user_id, item_id)
        
        # Format for display
        item_data = await self._format_item_for_display(item, detailed=True)
        item_data.update({
            "seller": seller_info,
            "reviews": reviews,
            "purchased": purchased,
            "can_review": purchased and user_id != item.seller_id
        })
        
        return item_data
    
    async def purchase_item(
        self,
        item_id: str,
        buyer_id: str,
        workspace_id: str,
        payment_method_id: Optional[str] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Purchase a marketplace item
        
        Args:
            item_id: Item to purchase
            buyer_id: Buyer user ID
            workspace_id: Workspace to install to
            payment_method_id: Stripe payment method
            db: Database session
        
        Returns:
            Purchase confirmation
        """
        
        # Get item
        item = await self._get_item(item_id)
        if not item:
            raise ValueError("Item not found")
        
        if item.status != ItemStatus.APPROVED:
            raise ValueError("Item not available for purchase")
        
        # Check if already purchased
        if await self._has_user_purchased(buyer_id, item_id):
            raise ValueError("Item already purchased")
        
        # Process payment
        purchase_id = str(uuid.uuid4())
        
        if item.price > 0:
            # Create Stripe payment
            payment_result = await stripe_service.process_marketplace_payment(
                amount=float(item.price),
                item_name=item.name,
                item_id=item_id,
                seller_id=item.seller_id,
                buyer_id=buyer_id,
                payment_method_id=payment_method_id,
                commission_rate=self.commission_rate
            )
            
            if not payment_result["success"]:
                raise ValueError(f"Payment failed: {payment_result.get('error', 'Unknown error')}")
        
        # Record purchase
        purchase_data = {
            "id": purchase_id,
            "item_id": item_id,
            "buyer_id": buyer_id,
            "workspace_id": workspace_id,
            "seller_id": item.seller_id,
            "price": float(item.price),
            "commission": float(item.price) * self.commission_rate,
            "seller_revenue": float(item.price) * (1 - self.commission_rate),
            "license_type": item.license_type.value,
            "purchased_at": datetime.utcnow().isoformat(),
            "status": "completed"
        }
        
        await cache_service.set(
            f"marketplace:purchase:{purchase_id}",
            purchase_data,
            ttl=None  # Permanent
        )
        
        # Add to user's purchases
        await cache_service.sadd(
            f"marketplace:user_purchases:{buyer_id}",
            item_id
        )
        
        # Update item stats
        item.downloads += 1
        item.revenue += item.price
        await self._store_item(item)
        
        # Install/deliver item
        installation_result = await self._install_item(
            item,
            workspace_id,
            buyer_id
        )
        
        # Notify seller
        await self._notify_seller(
            item.seller_id,
            "item_purchased",
            {
                "item_id": item_id,
                "item_name": item.name,
                "revenue": float(item.price) * (1 - self.commission_rate)
            }
        )
        
        return {
            "purchase_id": purchase_id,
            "item_id": item_id,
            "status": "completed",
            "installation": installation_result,
            "message": "Purchase completed successfully"
        }
    
    async def _install_item(
        self,
        item: MarketplaceItem,
        workspace_id: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Install purchased item to workspace"""
        
        installation_data = {
            "status": "installed",
            "installed_at": datetime.utcnow().isoformat()
        }
        
        try:
            if item.type == ItemType.TEMPLATE:
                # Copy template to workspace
                template_data = item.metadata.get("template_data", {})
                await self._install_template(workspace_id, template_data)
                
            elif item.type == ItemType.INTEGRATION:
                # Enable integration
                integration_config = item.metadata.get("integration_config", {})
                await self._install_integration(workspace_id, integration_config)
                
            elif item.type == ItemType.WORKFLOW:
                # Import workflow
                workflow_data = item.metadata.get("workflow_data", {})
                await self._install_workflow(workspace_id, workflow_data)
                
            elif item.type == ItemType.COMPONENT:
                # Install component
                component_data = item.metadata.get("component_data", {})
                await self._install_component(workspace_id, component_data)
                
            else:
                # Generic installation - provide download links
                installation_data["download_links"] = await self._generate_download_links(
                    item,
                    user_id
                )
            
            installation_data["type_specific"] = {
                "type": item.type.value,
                "auto_installed": item.type.value in ["template", "integration", "workflow", "component"]
            }
            
        except Exception as e:
            logger.error(f"Installation failed for item {item.id}: {str(e)}")
            installation_data["status"] = "manual_required"
            installation_data["error"] = str(e)
            installation_data["support_url"] = f"/support/marketplace/{item.id}"
        
        return installation_data
    
    async def submit_review(
        self,
        item_id: str,
        user_id: str,
        rating: int,
        title: str,
        comment: str,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Submit a review for a purchased item"""
        
        # Validate rating
        if not 1 <= rating <= 5:
            raise ValueError("Rating must be between 1 and 5")
        
        # Check if purchased
        if not await self._has_user_purchased(user_id, item_id):
            raise ValueError("You must purchase an item before reviewing it")
        
        # Check for existing review
        existing_review = await cache_service.get(
            f"marketplace:review:{item_id}:{user_id}"
        )
        if existing_review:
            raise ValueError("You have already reviewed this item")
        
        # Create review
        review_id = str(uuid.uuid4())
        review_data = {
            "id": review_id,
            "item_id": item_id,
            "user_id": user_id,
            "rating": rating,
            "title": title,
            "comment": comment,
            "created_at": datetime.utcnow().isoformat(),
            "helpful_count": 0,
            "verified_purchase": True
        }
        
        # Store review
        await cache_service.set(
            f"marketplace:review:{item_id}:{user_id}",
            review_data,
            ttl=None
        )
        
        # Add to item's reviews
        await cache_service.zadd(
            f"marketplace:item_reviews:{item_id}",
            {review_id: datetime.utcnow().timestamp()}
        )
        
        # Update item rating
        await self._update_item_rating(item_id)
        
        return {
            "review_id": review_id,
            "status": "published",
            "message": "Thank you for your review!"
        }
    
    async def get_seller_dashboard(
        self,
        seller_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get seller dashboard with analytics"""
        
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        # Get seller's items
        seller_items = await self._get_seller_items(seller_id)
        
        # Calculate analytics
        total_revenue = Decimal("0.00")
        total_downloads = 0
        total_views = 0
        items_by_status = {}
        revenue_by_item = []
        
        for item in seller_items:
            total_revenue += item.revenue * Decimal(str(1 - self.commission_rate))
            total_downloads += item.downloads
            total_views += item.views
            
            status = item.status.value
            items_by_status[status] = items_by_status.get(status, 0) + 1
            
            if item.revenue > 0:
                revenue_by_item.append({
                    "item_id": item.id,
                    "name": item.name,
                    "revenue": float(item.revenue * Decimal(str(1 - self.commission_rate))),
                    "downloads": item.downloads
                })
        
        # Get recent sales
        recent_sales = await self._get_recent_sales(seller_id, limit=10)
        
        # Get pending payouts
        pending_payouts = await self._get_pending_payouts(seller_id)
        
        return {
            "overview": {
                "total_revenue": float(total_revenue),
                "total_downloads": total_downloads,
                "total_views": total_views,
                "active_items": items_by_status.get("approved", 0),
                "conversion_rate": (total_downloads / total_views * 100) if total_views > 0 else 0
            },
            "items_by_status": items_by_status,
            "top_items": sorted(revenue_by_item, key=lambda x: x["revenue"], reverse=True)[:5],
            "recent_sales": recent_sales,
            "pending_payouts": pending_payouts,
            "commission_rate": self.commission_rate,
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            }
        }
    
    async def request_payout(
        self,
        seller_id: str,
        amount: Decimal,
        payout_method: str = "bank_transfer",
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Request a payout of earnings"""
        
        # Get available balance
        balance = await self._get_seller_balance(seller_id)
        
        if amount > balance:
            raise ValueError(f"Insufficient balance. Available: ${balance}")
        
        # Minimum payout threshold
        min_payout = Decimal("50.00")
        if amount < min_payout:
            raise ValueError(f"Minimum payout amount is ${min_payout}")
        
        # Create payout request
        payout_id = str(uuid.uuid4())
        payout_data = {
            "id": payout_id,
            "seller_id": seller_id,
            "amount": float(amount),
            "method": payout_method,
            "status": "pending",
            "requested_at": datetime.utcnow().isoformat()
        }
        
        # Store payout request
        await cache_service.set(
            f"marketplace:payout:{payout_id}",
            payout_data,
            ttl=86400 * 30  # 30 days
        )
        
        # Add to processing queue
        await cache_service.lpush(
            "marketplace:payout_queue",
            payout_data
        )
        
        # Update seller balance
        await self._update_seller_balance(seller_id, -amount)
        
        return {
            "payout_id": payout_id,
            "amount": float(amount),
            "status": "pending",
            "estimated_arrival": "3-5 business days",
            "remaining_balance": float(balance - amount)
        }
    
    # Helper methods
    
    async def setup_seller(
        self,
        seller_id: str,
        business_name: str,
        email: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Setup a new seller account"""
        
        seller_data = {
            "id": seller_id,
            "business_name": business_name,
            "business_email": email,
            "approved": True,  # Auto-approve for now
            "created_at": datetime.utcnow().isoformat(),
            "total_sales": 0,
            "rating": 0.0,
            "verified": False
        }
        
        await cache_service.set(
            f"marketplace:seller:{seller_id}",
            seller_data,
            ttl=None
        )
        
        return seller_data
    
    async def _validate_seller(self, seller_id: str, db: AsyncSession) -> bool:
        """Validate if user can sell on marketplace"""
        # Check seller status, verification, etc.
        seller_data = await cache_service.get(f"marketplace:seller:{seller_id}")
        return seller_data and seller_data.get("approved", False)
    
    async def _validate_item_content(self, item: MarketplaceItem) -> Dict[str, Any]:
        """Validate item content for quality and compliance"""
        # Basic validation
        if len(item.name) < 5:
            return {"valid": False, "reason": "Name too short"}
        
        if len(item.description) < 50:
            return {"valid": False, "reason": "Description too short"}
        
        if not item.images:
            return {"valid": False, "reason": "At least one preview image required"}
        
        return {"valid": True}
    
    async def _is_item_complete(self, item: MarketplaceItem) -> bool:
        """Check if item has all required information"""
        required_fields = ["name", "description", "price", "images"]
        
        for field in required_fields:
            if not getattr(item, field):
                return False
        
        # Type-specific requirements
        if item.type == ItemType.TEMPLATE and not item.files:
            return False
        
        return True
    
    async def _store_item(self, item: MarketplaceItem):
        """Store item in cache/database"""
        item_data = {
            "id": item.id,
            "seller_id": item.seller_id,
            "type": item.type.value,
            "category": item.category.value,
            "name": item.name,
            "description": item.description,
            "price": float(item.price),
            "license_type": item.license_type.value,
            "status": item.status.value,
            "tags": item.tags,
            "features": item.features,
            "requirements": item.requirements,
            "files": item.files,
            "images": item.images,
            "metadata": item.metadata,
            "created_at": item.created_at.isoformat(),
            "updated_at": item.updated_at.isoformat(),
            "views": item.views,
            "downloads": item.downloads,
            "revenue": float(item.revenue),
            "rating": item.rating,
            "review_count": item.review_count
        }
        
        await cache_service.set(
            f"marketplace:item:{item.id}",
            item_data,
            ttl=None
        )
    
    async def _get_item(self, item_id: str) -> Optional[MarketplaceItem]:
        """Retrieve item from cache/database"""
        item_data = await cache_service.get(f"marketplace:item:{item_id}")
        
        if not item_data:
            return None
        
        return MarketplaceItem(
            id=item_data["id"],
            seller_id=item_data["seller_id"],
            type=ItemType(item_data["type"]),
            category=ItemCategory(item_data["category"]),
            name=item_data["name"],
            description=item_data["description"],
            price=Decimal(str(item_data["price"])),
            license_type=LicenseType(item_data["license_type"]),
            status=ItemStatus(item_data["status"]),
            tags=item_data.get("tags", []),
            features=item_data.get("features", []),
            requirements=item_data.get("requirements", {}),
            files=item_data.get("files", []),
            images=item_data.get("images", []),
            metadata=item_data.get("metadata", {})
        )
    
    async def _index_item_for_search(self, item: MarketplaceItem):
        """Index item for search functionality"""
        # Add to search index
        search_data = {
            "id": item.id,
            "type": item.type.value,
            "category": item.category.value,
            "name": item.name,
            "description": item.description[:200],
            "tags": item.tags,
            "price": float(item.price),
            "rating": item.rating,
            "downloads": item.downloads
        }
        
        # Add to sorted sets for different orderings
        score_by_date = datetime.utcnow().timestamp()
        score_by_downloads = item.downloads
        score_by_rating = item.rating * 1000 + item.review_count
        
        await cache_service.zadd(
            f"marketplace:search:by_date:{item.type.value}:{item.category.value}",
            {item.id: score_by_date}
        )
        
        await cache_service.zadd(
            f"marketplace:search:by_downloads:{item.type.value}:{item.category.value}",
            {item.id: score_by_downloads}
        )
        
        await cache_service.zadd(
            f"marketplace:search:by_rating:{item.type.value}:{item.category.value}",
            {item.id: score_by_rating}
        )
    
    async def _search_items_index(
        self,
        query: Optional[str],
        filters: Dict[str, Any],
        tags: Optional[List[str]],
        price_range: Tuple[Optional[Decimal], Optional[Decimal]],
        sort_by: str,
        offset: int,
        limit: int
    ) -> Dict[str, Any]:
        """Search items in index"""
        # Simplified search - in production use Elasticsearch
        item_ids = []
        
        # Get base set based on filters
        search_key = f"marketplace:search:by_{sort_by}"
        if filters.get("type"):
            search_key += f":{filters['type']}"
        if filters.get("category"):
            search_key += f":{filters['category']}"
        
        # Get sorted items
        if sort_by == "relevance" and query:
            # Simple text matching
            all_items = await cache_service.keys("marketplace:item:*")
            for key in all_items:
                item_data = await cache_service.get(key)
                if item_data and item_data.get("status") == "approved":
                    if query.lower() in item_data["name"].lower() or query.lower() in item_data["description"].lower():
                        item_ids.append(item_data["id"])
        else:
            # Get from sorted set
            item_ids = await cache_service.zrevrange(
                search_key,
                offset,
                offset + limit - 1
            )
        
        # Filter results
        filtered_items = []
        for item_id in item_ids:
            item_data = await cache_service.get(f"marketplace:item:{item_id}")
            if item_data:
                # Apply filters
                if price_range[0] and Decimal(str(item_data["price"])) < price_range[0]:
                    continue
                if price_range[1] and Decimal(str(item_data["price"])) > price_range[1]:
                    continue
                if tags and not any(tag in item_data.get("tags", []) for tag in tags):
                    continue
                
                filtered_items.append(item_data)
        
        return {
            "items": filtered_items[offset:offset + limit],
            "total": len(filtered_items)
        }
    
    async def _format_item_for_display(
        self,
        item: MarketplaceItem,
        detailed: bool = False
    ) -> Dict[str, Any]:
        """Format item for API response"""
        data = {
            "id": item.id,
            "type": item.type.value,
            "category": item.category.value,
            "name": item.name,
            "description": item.description[:200] + "..." if len(item.description) > 200 else item.description,
            "price": float(item.price),
            "license_type": item.license_type.value,
            "tags": item.tags,
            "images": item.images[:1],  # First image only for list view
            "rating": item.rating if item.review_count >= self.review_threshold else None,
            "review_count": item.review_count,
            "downloads": item.downloads
        }
        
        if detailed:
            data.update({
                "description": item.description,  # Full description
                "features": item.features,
                "requirements": item.requirements,
                "images": item.images,  # All images
                "created_at": item.created_at.isoformat(),
                "updated_at": item.updated_at.isoformat()
            })
        
        return data
    
    async def _get_seller_info(self, seller_id: str) -> Dict[str, Any]:
        """Get seller information"""
        # Get from cache or database
        seller_data = await cache_service.get(f"marketplace:seller:{seller_id}")
        
        if not seller_data:
            # Basic info
            return {
                "id": seller_id,
                "name": "Seller",
                "verified": False,
                "rating": 0,
                "total_sales": 0
            }
        
        return seller_data
    
    async def _get_item_reviews(
        self,
        item_id: str,
        offset: int = 0,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get reviews for an item"""
        review_ids = await cache_service.zrevrange(
            f"marketplace:item_reviews:{item_id}",
            offset,
            offset + limit - 1
        )
        
        reviews = []
        for review_id in review_ids:
            # Get review data
            review_keys = await cache_service.keys(f"marketplace:review:{item_id}:*")
            for key in review_keys:
                review_data = await cache_service.get(key)
                if review_data and review_data["id"] == review_id:
                    reviews.append(review_data)
                    break
        
        return reviews
    
    async def _has_user_purchased(self, user_id: str, item_id: str) -> bool:
        """Check if user has purchased an item"""
        return await cache_service.sismember(
            f"marketplace:user_purchases:{user_id}",
            item_id
        )
    
    async def _notify_seller(
        self,
        seller_id: str,
        notification_type: str,
        data: Dict[str, Any]
    ):
        """Send notification to seller"""
        notification_data = {
            "type": notification_type,
            "seller_id": seller_id,
            "data": data,
            "created_at": datetime.utcnow().isoformat()
        }
        
        await cache_service.lpush(
            f"notifications:{seller_id}",
            notification_data
        )
    
    async def _flag_for_manual_review(self, item_id: str):
        """Flag item for manual review"""
        await cache_service.sadd(
            "marketplace:manual_review_queue",
            item_id
        )
    
    async def _generate_download_links(
        self,
        item: MarketplaceItem,
        user_id: str
    ) -> List[Dict[str, Any]]:
        """Generate secure download links for item files"""
        links = []
        
        for file in item.files:
            # Generate time-limited signed URL
            signed_url = await storage_service.generate_signed_url(
                file["path"],
                expires_in=3600,  # 1 hour
                user_id=user_id
            )
            
            links.append({
                "name": file["name"],
                "size": file.get("size", 0),
                "url": signed_url,
                "expires_at": (datetime.utcnow() + timedelta(hours=1)).isoformat()
            })
        
        return links
    
    async def _install_template(self, workspace_id: str, template_data: Dict[str, Any]):
        """Install a template to workspace"""
        # Implementation depends on template type
        logger.info(f"Installing template to workspace {workspace_id}")
    
    async def _install_integration(self, workspace_id: str, integration_config: Dict[str, Any]):
        """Install an integration to workspace"""
        # Enable integration with config
        logger.info(f"Installing integration to workspace {workspace_id}")
    
    async def _install_workflow(self, workspace_id: str, workflow_data: Dict[str, Any]):
        """Install a workflow to workspace"""
        # Import workflow definition
        logger.info(f"Installing workflow to workspace {workspace_id}")
    
    async def _install_component(self, workspace_id: str, component_data: Dict[str, Any]):
        """Install a component to workspace"""
        # Add component to workspace
        logger.info(f"Installing component to workspace {workspace_id}")
    
    async def _update_item_rating(self, item_id: str):
        """Update item's average rating"""
        item = await self._get_item(item_id)
        if not item:
            return
        
        # Get all reviews
        reviews = await self._get_item_reviews(item_id, limit=1000)
        
        if reviews:
            total_rating = sum(r["rating"] for r in reviews)
            item.rating = total_rating / len(reviews)
            item.review_count = len(reviews)
            await self._store_item(item)
    
    async def _get_seller_items(self, seller_id: str) -> List[MarketplaceItem]:
        """Get all items for a seller"""
        items = []
        
        # Get all marketplace items
        item_keys = await cache_service.keys("marketplace:item:*")
        
        for key in item_keys:
            item_data = await cache_service.get(key)
            if item_data and item_data["seller_id"] == seller_id:
                item = await self._get_item(item_data["id"])
                if item:
                    items.append(item)
        
        return items
    
    async def _get_recent_sales(
        self,
        seller_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get recent sales for a seller"""
        sales = []
        
        # Get all purchases
        purchase_keys = await cache_service.keys("marketplace:purchase:*")
        
        seller_purchases = []
        for key in purchase_keys:
            purchase_data = await cache_service.get(key)
            if purchase_data and purchase_data["seller_id"] == seller_id:
                seller_purchases.append(purchase_data)
        
        # Sort by date and limit
        seller_purchases.sort(
            key=lambda x: x["purchased_at"],
            reverse=True
        )
        
        return seller_purchases[:limit]
    
    async def _get_pending_payouts(self, seller_id: str) -> List[Dict[str, Any]]:
        """Get pending payouts for a seller"""
        payouts = []
        
        # Get all payouts
        payout_keys = await cache_service.keys("marketplace:payout:*")
        
        for key in payout_keys:
            payout_data = await cache_service.get(key)
            if payout_data and payout_data["seller_id"] == seller_id and payout_data["status"] == "pending":
                payouts.append(payout_data)
        
        return payouts
    
    async def _get_seller_balance(self, seller_id: str) -> Decimal:
        """Get available balance for seller"""
        # Calculate from sales minus payouts
        total_revenue = Decimal("0.00")
        
        # Get all completed sales
        sales = await self._get_recent_sales(seller_id, limit=10000)
        for sale in sales:
            if sale["status"] == "completed":
                total_revenue += Decimal(str(sale["seller_revenue"]))
        
        # Subtract completed payouts
        payout_keys = await cache_service.keys("marketplace:payout:*")
        for key in payout_keys:
            payout_data = await cache_service.get(key)
            if payout_data and payout_data["seller_id"] == seller_id and payout_data["status"] == "completed":
                total_revenue -= Decimal(str(payout_data["amount"]))
        
        return total_revenue
    
    async def _update_seller_balance(self, seller_id: str, amount: Decimal):
        """Update seller balance (for internal use)"""
        # In production, this would update a database record
        current_balance = await self._get_seller_balance(seller_id)
        new_balance = current_balance + amount
        
        await cache_service.set(
            f"marketplace:seller_balance:{seller_id}",
            float(new_balance),
            ttl=None
        )


# Global instance
marketplace_service = MarketplaceService()