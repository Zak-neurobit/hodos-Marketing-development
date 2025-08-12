"""
Attribution Integration Service
Connects attribution system with existing analytics and tracking
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from loguru import logger

from models import (
    Campaign, Conversion, TouchPoint, CustomerJourney, 
    ChannelPerformance, Customer, Analytics
)
from models.attribution import TouchPointType, ConversionType
from services.attribution_service import AttributionService
from services.analytics_service import AnalyticsService
from services.realtime_service import RealtimeService
from agents.analytics_agent import AnalyticsAgent
from core.config import settings


class AttributionIntegrationService:
    """Integrates attribution with existing analytics infrastructure."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.attribution_service = AttributionService()
        self.analytics_service = AnalyticsService(db)
        self.realtime_service = RealtimeService()
        self.analytics_agent = AnalyticsAgent(db)
        
        # Channel mapping
        self.channel_mapping = {
            "google_ads": TouchPointType.PAID_SEARCH,
            "google_search": TouchPointType.PAID_SEARCH,
            "facebook": TouchPointType.SOCIAL_PAID,
            "instagram": TouchPointType.SOCIAL_PAID,
            "twitter": TouchPointType.SOCIAL_PAID,
            "linkedin": TouchPointType.SOCIAL_PAID,
            "tiktok": TouchPointType.SOCIAL_PAID,
            "youtube": TouchPointType.VIDEO,
            "email": TouchPointType.EMAIL,
            "sms": TouchPointType.SMS,
            "organic": TouchPointType.ORGANIC_SEARCH,
            "direct": TouchPointType.DIRECT,
            "referral": TouchPointType.REFERRAL,
            "display": TouchPointType.DISPLAY,
            "affiliate": TouchPointType.AFFILIATE
        }
    
    async def sync_touchpoints_from_analytics(
        self,
        workspace_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Sync touchpoint data from analytics events."""
        
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        try:
            # Get analytics events
            query = select(Analytics).where(
                and_(
                    Analytics.workspace_id == workspace_id,
                    Analytics.timestamp >= start_date,
                    Analytics.timestamp <= end_date,
                    Analytics.event_type.in_(['click', 'view', 'engagement', 'conversion'])
                )
            ).order_by(Analytics.timestamp)
            
            result = await self.db.execute(query)
            events = result.scalars().all()
            
            # Group by customer
            customer_events = {}
            for event in events:
                customer_id = event.properties.get('customer_id') or event.user_id
                if not customer_id:
                    continue
                    
                if customer_id not in customer_events:
                    customer_events[customer_id] = []
                customer_events[customer_id].append(event)
            
            # Process each customer's journey
            touchpoints_created = 0
            journeys_created = 0
            conversions_created = 0
            
            for customer_id, events in customer_events.items():
                # Ensure customer exists
                customer = await self._ensure_customer_exists(customer_id, workspace_id)
                
                # Create journey
                journey = CustomerJourney(
                    workspace_id=workspace_id,
                    customer_id=customer.id,
                    journey_start=events[0].timestamp,
                    touchpoint_sequence=[]
                )
                
                touchpoint_ids = []
                total_cost = 0
                
                for event in events:
                    # Skip if not a valid touchpoint
                    if event.event_type == 'conversion':
                        continue
                    
                    # Create touchpoint
                    touchpoint = await self._create_touchpoint_from_event(
                        event, customer.id, journey.id
                    )
                    
                    if touchpoint:
                        self.db.add(touchpoint)
                        touchpoint_ids.append(str(touchpoint.id))
                        total_cost += touchpoint.cost or 0
                        touchpoints_created += 1
                
                # Update journey
                journey.total_touchpoints = len(touchpoint_ids)
                journey.touchpoint_sequence = touchpoint_ids
                journey.total_cost = total_cost
                journey.channel_path = await self._generate_channel_path(touchpoint_ids)
                
                # Check for conversions
                conversion_events = [e for e in events if e.event_type == 'conversion']
                if conversion_events:
                    journey.is_converted = True
                    journey.journey_end = conversion_events[-1].timestamp
                    journey.days_to_conversion = (
                        journey.journey_end - journey.journey_start
                    ).days
                    
                    # Create conversion records
                    for conv_event in conversion_events:
                        conversion = await self._create_conversion_from_event(
                            conv_event, customer.id, journey.id
                        )
                        if conversion:
                            self.db.add(conversion)
                            conversions_created += 1
                
                self.db.add(journey)
                journeys_created += 1
            
            await self.db.commit()
            
            # Run attribution analysis
            attribution_results = await self.attribution_service.analyze_attribution(
                workspace_id=workspace_id,
                date_range={"start": start_date, "end": end_date},
                db=self.db
            )
            
            return {
                "success": True,
                "touchpoints_created": touchpoints_created,
                "journeys_created": journeys_created,
                "conversions_created": conversions_created,
                "customers_processed": len(customer_events),
                "attribution_results": attribution_results
            }
            
        except Exception as e:
            logger.error(f"Failed to sync touchpoints: {str(e)}")
            await self.db.rollback()
            raise
    
    async def track_realtime_touchpoint(
        self,
        event_data: Dict[str, Any]
    ) -> Optional[TouchPoint]:
        """Track touchpoint in real-time from event stream."""
        
        try:
            # Extract required data
            workspace_id = event_data.get('workspace_id')
            customer_id = event_data.get('customer_id')
            channel = event_data.get('channel', '').lower()
            
            if not all([workspace_id, customer_id, channel]):
                return None
            
            # Ensure customer exists
            customer = await self._ensure_customer_exists(customer_id, workspace_id)
            
            # Get or create active journey
            journey = await self._get_or_create_active_journey(
                customer.id, workspace_id
            )
            
            # Create touchpoint
            touchpoint = TouchPoint(
                workspace_id=workspace_id,
                customer_id=customer.id,
                journey_id=journey.id,
                touchpoint_type=self._map_channel_type(channel),
                channel=channel,
                campaign_id=event_data.get('campaign_id'),
                ad_id=event_data.get('ad_id'),
                timestamp=datetime.utcnow(),
                interaction_type=event_data.get('interaction_type', 'click'),
                device_type=event_data.get('device_type'),
                location=event_data.get('location'),
                referrer_url=event_data.get('referrer'),
                landing_page=event_data.get('landing_page'),
                cost=event_data.get('cost', 0),
                properties=event_data.get('properties', {})
            )
            
            self.db.add(touchpoint)
            
            # Update journey
            journey.total_touchpoints += 1
            if journey.touchpoint_sequence:
                journey.touchpoint_sequence.append(str(touchpoint.id))
            else:
                journey.touchpoint_sequence = [str(touchpoint.id)]
            
            await self.db.commit()
            
            # Send real-time update
            await self.realtime_service.send_attribution_update(
                workspace_id,
                {
                    "type": "new_touchpoint",
                    "touchpoint_id": str(touchpoint.id),
                    "customer_id": customer_id,
                    "channel": channel,
                    "timestamp": touchpoint.timestamp.isoformat()
                }
            )
            
            return touchpoint
            
        except Exception as e:
            logger.error(f"Failed to track realtime touchpoint: {str(e)}")
            await self.db.rollback()
            return None
    
    async def track_conversion(
        self,
        conversion_data: Dict[str, Any]
    ) -> Optional[Conversion]:
        """Track conversion and update attribution."""
        
        try:
            workspace_id = conversion_data.get('workspace_id')
            customer_id = conversion_data.get('customer_id')
            
            if not all([workspace_id, customer_id]):
                return None
            
            # Ensure customer exists
            customer = await self._ensure_customer_exists(customer_id, workspace_id)
            
            # Get active journey
            journey = await self._get_active_journey(customer.id)
            
            # Create conversion
            conversion = Conversion(
                workspace_id=workspace_id,
                customer_id=customer.id,
                journey_id=journey.id if journey else None,
                conversion_type=self._map_conversion_type(
                    conversion_data.get('type', 'purchase')
                ),
                timestamp=datetime.utcnow(),
                revenue=conversion_data.get('revenue', 0),
                currency=conversion_data.get('currency', 'USD'),
                quantity=conversion_data.get('quantity', 1),
                product_id=conversion_data.get('product_id'),
                order_id=conversion_data.get('order_id'),
                properties=conversion_data.get('properties', {})
            )
            
            # Link to last touchpoint if exists
            if journey and journey.touchpoint_sequence:
                last_touchpoint_id = journey.touchpoint_sequence[-1]
                conversion.last_touchpoint_id = last_touchpoint_id
            
            self.db.add(conversion)
            
            # Update journey
            if journey:
                journey.is_converted = True
                journey.journey_end = conversion.timestamp
                journey.days_to_conversion = (
                    journey.journey_end - journey.journey_start
                ).days
                
                # Run attribution for this journey
                attribution_result = await self.attribution_service._attribute_single_journey(
                    journey, conversion, self.db
                )
                
                journey.attribution_results = attribution_result
            
            await self.db.commit()
            
            # Send real-time update
            await self.realtime_service.send_attribution_update(
                workspace_id,
                {
                    "type": "conversion",
                    "conversion_id": str(conversion.id),
                    "customer_id": customer_id,
                    "revenue": conversion.revenue,
                    "timestamp": conversion.timestamp.isoformat()
                }
            )
            
            # Trigger AI analysis
            await self._trigger_ai_attribution_analysis(workspace_id, conversion)
            
            return conversion
            
        except Exception as e:
            logger.error(f"Failed to track conversion: {str(e)}")
            await self.db.rollback()
            return None
    
    async def update_channel_performance(
        self,
        workspace_id: str,
        date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Update aggregated channel performance metrics."""
        
        if not date:
            date = datetime.utcnow().date()
        
        try:
            # Get all attribution models
            models = list(self.attribution_service.models.keys())
            
            # Get channel data
            channels = await self._get_channels_for_date(workspace_id, date)
            
            results = []
            
            for channel in channels:
                # Get touchpoint stats
                touchpoint_stats = await self._get_touchpoint_stats(
                    workspace_id, channel, date
                )
                
                # Get attribution results for each model
                attributed_conversions = {}
                attributed_revenue = {}
                roi_metrics = {}
                
                for model_type in models:
                    attribution = await self.attribution_service.analyze_attribution(
                        workspace_id=workspace_id,
                        date_range={
                            "start": datetime.combine(date, datetime.min.time()),
                            "end": datetime.combine(date, datetime.max.time())
                        },
                        model_type=model_type,
                        db=self.db
                    )
                    
                    channel_data = attribution.get("channel_performance", {}).get(channel, {})
                    attributed_conversions[model_type] = channel_data.get("conversions", 0)
                    attributed_revenue[model_type] = channel_data.get("revenue", 0)
                    
                    roi_data = attribution.get("roi_metrics", {}).get(channel, {})
                    roi_metrics[model_type] = roi_data.get("roi", 0)
                
                # Create or update performance record
                perf = ChannelPerformance(
                    workspace_id=workspace_id,
                    date=date,
                    period_type="daily",
                    channel=channel,
                    touchpoints=touchpoint_stats["total_touchpoints"],
                    unique_customers=touchpoint_stats["unique_customers"],
                    attributed_conversions=attributed_conversions,
                    attributed_revenue=attributed_revenue,
                    spend=touchpoint_stats["total_spend"],
                    roi=roi_metrics,
                    avg_position_in_journey=touchpoint_stats["avg_position"],
                    first_touch_count=touchpoint_stats["first_touch_count"],
                    last_touch_count=touchpoint_stats["last_touch_count"],
                    assist_count=touchpoint_stats["assist_count"]
                )
                
                self.db.add(perf)
                results.append({
                    "channel": channel,
                    "metrics": touchpoint_stats,
                    "attribution": attributed_conversions
                })
            
            await self.db.commit()
            
            return {
                "success": True,
                "date": date.isoformat(),
                "channels_updated": len(results),
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Failed to update channel performance: {str(e)}")
            await self.db.rollback()
            raise
    
    async def _ensure_customer_exists(
        self,
        customer_id: str,
        workspace_id: str
    ) -> Customer:
        """Ensure customer exists in database."""
        
        # Try to find existing customer
        query = select(Customer).where(
            and_(
                Customer.id == customer_id,
                Customer.workspace_id == workspace_id
            )
        )
        result = await self.db.execute(query)
        customer = result.scalar_one_or_none()
        
        if not customer:
            # Create new customer
            customer = Customer(
                id=customer_id,
                workspace_id=workspace_id,
                created_at=datetime.utcnow()
            )
            self.db.add(customer)
            await self.db.flush()
        
        return customer
    
    async def _get_or_create_active_journey(
        self,
        customer_id: str,
        workspace_id: str
    ) -> CustomerJourney:
        """Get or create active journey for customer."""
        
        # Look for active journey (not converted, recent)
        cutoff_date = datetime.utcnow() - timedelta(days=30)
        
        query = select(CustomerJourney).where(
            and_(
                CustomerJourney.customer_id == customer_id,
                CustomerJourney.workspace_id == workspace_id,
                CustomerJourney.is_converted == False,
                CustomerJourney.journey_start >= cutoff_date
            )
        ).order_by(CustomerJourney.journey_start.desc())
        
        result = await self.db.execute(query)
        journey = result.scalar_one_or_none()
        
        if not journey:
            # Create new journey
            journey = CustomerJourney(
                workspace_id=workspace_id,
                customer_id=customer_id,
                journey_start=datetime.utcnow(),
                touchpoint_sequence=[]
            )
            self.db.add(journey)
            await self.db.flush()
        
        return journey
    
    async def _create_touchpoint_from_event(
        self,
        event: Analytics,
        customer_id: str,
        journey_id: str
    ) -> Optional[TouchPoint]:
        """Create touchpoint from analytics event."""
        
        channel = event.properties.get('channel', '').lower()
        if not channel:
            return None
        
        return TouchPoint(
            workspace_id=event.workspace_id,
            customer_id=customer_id,
            journey_id=journey_id,
            touchpoint_type=self._map_channel_type(channel),
            channel=channel,
            campaign_id=event.properties.get('campaign_id'),
            ad_id=event.properties.get('ad_id'),
            timestamp=event.timestamp,
            interaction_type=event.event_type,
            duration_seconds=event.properties.get('duration'),
            device_type=event.properties.get('device_type'),
            location=event.properties.get('location'),
            referrer_url=event.properties.get('referrer'),
            landing_page=event.properties.get('landing_page'),
            cost=event.properties.get('cost', 0),
            properties=event.properties
        )
    
    async def _create_conversion_from_event(
        self,
        event: Analytics,
        customer_id: str,
        journey_id: str
    ) -> Optional[Conversion]:
        """Create conversion from analytics event."""
        
        return Conversion(
            workspace_id=event.workspace_id,
            customer_id=customer_id,
            journey_id=journey_id,
            conversion_type=self._map_conversion_type(
                event.properties.get('conversion_type', 'purchase')
            ),
            timestamp=event.timestamp,
            revenue=event.properties.get('revenue', 0),
            currency=event.properties.get('currency', 'USD'),
            quantity=event.properties.get('quantity', 1),
            product_id=event.properties.get('product_id'),
            order_id=event.properties.get('order_id'),
            properties=event.properties
        )
    
    def _map_channel_type(self, channel: str) -> TouchPointType:
        """Map channel string to TouchPointType."""
        return self.channel_mapping.get(channel, TouchPointType.OTHER)
    
    def _map_conversion_type(self, type_str: str) -> ConversionType:
        """Map conversion type string to ConversionType."""
        type_map = {
            "purchase": ConversionType.PURCHASE,
            "signup": ConversionType.SIGNUP,
            "lead": ConversionType.LEAD,
            "trial": ConversionType.TRIAL,
            "subscription": ConversionType.SUBSCRIPTION,
            "app_install": ConversionType.APP_INSTALL,
            "form_submit": ConversionType.FORM_SUBMIT
        }
        return type_map.get(type_str.lower(), ConversionType.CUSTOM)
    
    async def _generate_channel_path(self, touchpoint_ids: List[str]) -> str:
        """Generate channel path string from touchpoint IDs."""
        
        if not touchpoint_ids:
            return ""
        
        # Get touchpoints
        query = select(TouchPoint).where(
            TouchPoint.id.in_(touchpoint_ids)
        )
        result = await self.db.execute(query)
        touchpoints = result.scalars().all()
        
        # Sort by ID order
        touchpoint_map = {str(tp.id): tp for tp in touchpoints}
        channels = []
        
        for tp_id in touchpoint_ids:
            if tp_id in touchpoint_map:
                channels.append(touchpoint_map[tp_id].channel)
        
        return " -> ".join(channels)
    
    async def _get_active_journey(self, customer_id: str) -> Optional[CustomerJourney]:
        """Get active journey for customer."""
        
        query = select(CustomerJourney).where(
            and_(
                CustomerJourney.customer_id == customer_id,
                CustomerJourney.is_converted == False
            )
        ).order_by(CustomerJourney.journey_start.desc())
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def _trigger_ai_attribution_analysis(
        self,
        workspace_id: str,
        conversion: Conversion
    ):
        """Trigger AI analysis for new conversion."""
        
        try:
            # Use analytics agent to analyze attribution
            task = {
                "action": "analyze_attribution",
                "workspace_id": workspace_id,
                "conversion_id": str(conversion.id),
                "analysis_type": "conversion_impact"
            }
            
            result = await self.analytics_agent.execute_task(task)
            
            # Store insights if generated
            if result.get("insights"):
                await self.analytics_service.store_ai_insights(
                    workspace_id,
                    "attribution",
                    result["insights"]
                )
                
        except Exception as e:
            logger.error(f"Failed to trigger AI attribution analysis: {str(e)}")
    
    async def _get_channels_for_date(
        self,
        workspace_id: str,
        date: datetime
    ) -> List[str]:
        """Get all channels with activity on given date."""
        
        query = select(TouchPoint.channel).where(
            and_(
                TouchPoint.workspace_id == workspace_id,
                func.date(TouchPoint.timestamp) == date
            )
        ).distinct()
        
        result = await self.db.execute(query)
        return [row[0] for row in result.all()]
    
    async def _get_touchpoint_stats(
        self,
        workspace_id: str,
        channel: str,
        date: datetime
    ) -> Dict[str, Any]:
        """Get touchpoint statistics for channel on date."""
        
        # Base query
        base_query = select(TouchPoint).where(
            and_(
                TouchPoint.workspace_id == workspace_id,
                TouchPoint.channel == channel,
                func.date(TouchPoint.timestamp) == date
            )
        )
        
        # Get total touchpoints
        result = await self.db.execute(
            select(func.count(TouchPoint.id)).where(
                and_(
                    TouchPoint.workspace_id == workspace_id,
                    TouchPoint.channel == channel,
                    func.date(TouchPoint.timestamp) == date
                )
            )
        )
        total_touchpoints = result.scalar() or 0
        
        # Get unique customers
        result = await self.db.execute(
            select(func.count(func.distinct(TouchPoint.customer_id))).where(
                and_(
                    TouchPoint.workspace_id == workspace_id,
                    TouchPoint.channel == channel,
                    func.date(TouchPoint.timestamp) == date
                )
            )
        )
        unique_customers = result.scalar() or 0
        
        # Get total spend
        result = await self.db.execute(
            select(func.sum(TouchPoint.cost)).where(
                and_(
                    TouchPoint.workspace_id == workspace_id,
                    TouchPoint.channel == channel,
                    func.date(TouchPoint.timestamp) == date
                )
            )
        )
        total_spend = result.scalar() or 0
        
        # Get position stats
        # This would require more complex queries to determine first/last/assist
        # Simplified for now
        first_touch_count = 0
        last_touch_count = 0
        assist_count = 0
        avg_position = 0
        
        return {
            "total_touchpoints": total_touchpoints,
            "unique_customers": unique_customers,
            "total_spend": total_spend,
            "avg_position": avg_position,
            "first_touch_count": first_touch_count,
            "last_touch_count": last_touch_count,
            "assist_count": assist_count
        }