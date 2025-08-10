"""
Customer Data Platform Service
Revolutionary unified customer intelligence that exceeds all CDP solutions
"""

import asyncio
import hashlib
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime, timedelta
import json
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, update
from openai import AsyncOpenAI
import uuid
import pandas as pd
from collections import defaultdict

from models.customer_data_platform import (
    UnifiedCustomerProfile, CustomerIdentity, CustomerEvent,
    CustomerAttribute, CustomerJourney, CustomerSegment,
    SegmentMembership, DataSource, IdentityResolution,
    CustomerInsight, DataPrivacyRequest,
    IdentityType, EventType, SegmentType, DataQuality
)
from models import Workspace
from core.config import settings


class CustomerDataPlatformService:
    """Revolutionary CDP with AI-powered unification and insights"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
    # Profile Management
    
    async def create_or_update_profile(
        self,
        workspace_id: str,
        identity_data: Dict[str, Any],
        attributes: Dict[str, Any],
        db: AsyncSession
    ) -> UnifiedCustomerProfile:
        """Create or update unified customer profile"""
        
        # Find existing profile
        profile = await self._find_profile_by_identity(
            workspace_id,
            identity_data,
            db
        )
        
        if not profile:
            # Create new profile
            profile = UnifiedCustomerProfile(
                workspace_id=workspace_id,
                customer_id=self._generate_customer_id(),
                first_seen_at=datetime.utcnow(),
                last_seen_at=datetime.utcnow()
            )
            db.add(profile)
            await db.flush()
        else:
            profile.last_seen_at = datetime.utcnow()
        
        # Update core attributes
        for key, value in attributes.items():
            if hasattr(profile, key) and value is not None:
                setattr(profile, key, value)
        
        # Add/update identities
        await self._update_identities(profile, identity_data, db)
        
        # Calculate scores
        await self._calculate_profile_scores(profile, db)
        
        # Check for segment membership
        await self._update_segment_memberships(profile, db)
        
        # Generate insights
        await self._generate_profile_insights(profile, db)
        
        await db.commit()
        return profile
    
    async def _find_profile_by_identity(
        self,
        workspace_id: str,
        identity_data: Dict[str, Any],
        db: AsyncSession
    ) -> Optional[UnifiedCustomerProfile]:
        """Find profile by any identity"""
        
        # Build query for any matching identity
        conditions = []
        
        if identity_data.get('email'):
            conditions.append(
                and_(
                    CustomerIdentity.identity_type == IdentityType.EMAIL,
                    CustomerIdentity.identity_value == identity_data['email']
                )
            )
        
        if identity_data.get('phone'):
            conditions.append(
                and_(
                    CustomerIdentity.identity_type == IdentityType.PHONE,
                    CustomerIdentity.identity_value == identity_data['phone']
                )
            )
        
        if identity_data.get('user_id'):
            conditions.append(
                and_(
                    CustomerIdentity.identity_type == IdentityType.USER_ID,
                    CustomerIdentity.identity_value == identity_data['user_id']
                )
            )
        
        if not conditions:
            return None
        
        # Query for matching profiles
        result = await db.execute(
            select(UnifiedCustomerProfile)
            .join(CustomerIdentity)
            .where(
                and_(
                    UnifiedCustomerProfile.workspace_id == workspace_id,
                    or_(*conditions)
                )
            )
            .limit(1)
        )
        
        return result.scalar_one_or_none()
    
    def _generate_customer_id(self) -> str:
        """Generate unique customer ID"""
        return f"cust_{uuid.uuid4().hex[:16]}"
    
    async def _update_identities(
        self,
        profile: UnifiedCustomerProfile,
        identity_data: Dict[str, Any],
        db: AsyncSession
    ) -> None:
        """Update customer identities"""
        
        identity_mappings = {
            'email': IdentityType.EMAIL,
            'phone': IdentityType.PHONE,
            'user_id': IdentityType.USER_ID,
            'device_id': IdentityType.DEVICE_ID,
            'anonymous_id': IdentityType.ANONYMOUS_ID
        }
        
        for key, identity_type in identity_mappings.items():
            if key in identity_data and identity_data[key]:
                # Check if identity exists
                result = await db.execute(
                    select(CustomerIdentity).where(
                        and_(
                            CustomerIdentity.profile_id == profile.id,
                            CustomerIdentity.identity_type == identity_type,
                            CustomerIdentity.identity_value == identity_data[key]
                        )
                    )
                )
                existing = result.scalar_one_or_none()
                
                if not existing:
                    # Add new identity
                    identity = CustomerIdentity(
                        profile_id=profile.id,
                        identity_type=identity_type,
                        identity_value=identity_data[key],
                        source=identity_data.get('source', 'direct'),
                        is_verified=identity_data.get(f'{key}_verified', False),
                        is_primary=identity_data.get(f'{key}_primary', True)
                    )
                    db.add(identity)
                else:
                    # Update last used
                    existing.last_used_at = datetime.utcnow()
    
    async def _calculate_profile_scores(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> None:
        """Calculate various profile scores"""
        
        # Get recent events
        result = await db.execute(
            select(CustomerEvent)
            .where(CustomerEvent.profile_id == profile.id)
            .order_by(CustomerEvent.occurred_at.desc())
            .limit(100)
        )
        recent_events = result.scalars().all()
        
        # Engagement score
        engagement_score = 0
        if recent_events:
            # Recency factor
            days_since_last = (datetime.utcnow() - recent_events[0].occurred_at).days
            if days_since_last < 7:
                engagement_score += 40
            elif days_since_last < 30:
                engagement_score += 20
            
            # Frequency factor
            event_count = len(recent_events)
            if event_count > 20:
                engagement_score += 30
            elif event_count > 10:
                engagement_score += 20
            elif event_count > 5:
                engagement_score += 10
            
            # Variety factor
            event_types = set(e.event_type for e in recent_events)
            if len(event_types) > 5:
                engagement_score += 30
            elif len(event_types) > 3:
                engagement_score += 20
            elif len(event_types) > 1:
                engagement_score += 10
        
        profile.engagement_score = min(100, engagement_score)
        
        # Activity score (based on recent activity intensity)
        if recent_events:
            recent_7_days = [e for e in recent_events 
                           if (datetime.utcnow() - e.occurred_at).days < 7]
            profile.activity_score = min(100, len(recent_7_days) * 10)
        
        # Loyalty score (based on tenure and consistency)
        if profile.first_seen_at:
            tenure_days = (datetime.utcnow() - profile.first_seen_at).days
            loyalty_base = min(50, tenure_days / 7)  # Max 50 points for tenure
            
            # Add consistency bonus
            if profile.order_count > 0:
                avg_days_between = tenure_days / (profile.order_count + 1)
                if avg_days_between < 30:  # Regular customer
                    loyalty_base += 30
                elif avg_days_between < 60:
                    loyalty_base += 20
            
            profile.loyalty_score = min(100, loyalty_base)
        
        # Data completeness
        total_fields = 10  # Core fields we care about
        filled_fields = sum([
            1 for field in ['first_name', 'last_name', 'email', 'phone', 
                          'company', 'city', 'country', 'timezone',
                          'job_title', 'primary_segment']
            if getattr(profile, field, None)
        ])
        profile.data_completeness = (filled_fields / total_fields) * 100
        
        # Data quality score
        if profile.data_completeness > 80:
            profile.data_quality_score = DataQuality.HIGH
        elif profile.data_completeness > 50:
            profile.data_quality_score = DataQuality.MEDIUM
        else:
            profile.data_quality_score = DataQuality.LOW
    
    # Event Tracking
    
    async def track_event(
        self,
        workspace_id: str,
        event_data: Dict[str, Any],
        db: AsyncSession
    ) -> CustomerEvent:
        """Track customer event"""
        
        # Find or create profile
        profile = await self._find_profile_by_identity(
            workspace_id,
            event_data.get('identities', {}),
            db
        )
        
        if not profile:
            # Create minimal profile
            profile = await self.create_or_update_profile(
                workspace_id,
                event_data.get('identities', {}),
                {},
                db
            )
        
        # Create event
        event = CustomerEvent(
            profile_id=profile.id,
            event_type=event_data.get('event_type', EventType.CUSTOM),
            event_name=event_data.get('event_name'),
            properties=event_data.get('properties', {}),
            channel=event_data.get('channel'),
            source=event_data.get('source'),
            campaign_id=event_data.get('campaign_id'),
            session_id=event_data.get('session_id'),
            device_type=event_data.get('device_type'),
            browser=event_data.get('browser'),
            os=event_data.get('os'),
            ip_address=event_data.get('ip_address'),
            location=event_data.get('location', {}),
            revenue_impact=event_data.get('revenue', 0.0),
            occurred_at=event_data.get('timestamp', datetime.utcnow())
        )
        
        # AI enrichment
        event.intent_score = await self._calculate_intent_score(event, profile)
        event.anomaly_score = await self._detect_anomaly(event, profile, db)
        
        db.add(event)
        
        # Update profile metrics
        await self._update_profile_from_event(profile, event, db)
        
        # Check for journey updates
        await self._update_customer_journey(profile, event, db)
        
        # Generate real-time insights
        if event.anomaly_score > 80 or event.intent_score > 80:
            await self._generate_event_insight(profile, event, db)
        
        await db.commit()
        return event
    
    async def _calculate_intent_score(
        self,
        event: CustomerEvent,
        profile: UnifiedCustomerProfile
    ) -> float:
        """Calculate intent score for event"""
        
        intent_score = 0.0
        
        # High-intent event types
        high_intent_events = {
            EventType.PURCHASE: 100,
            EventType.FORM_SUBMIT: 80,
            EventType.SIGNUP: 70,
            'demo_request': 90,
            'pricing_view': 60,
            'contact_sales': 85
        }
        
        if event.event_type in high_intent_events:
            intent_score = high_intent_events[event.event_type]
        elif event.event_name and event.event_name in high_intent_events:
            intent_score = high_intent_events[event.event_name]
        
        # Adjust based on context
        if profile.engagement_score > 70:
            intent_score = min(100, intent_score * 1.2)
        
        return intent_score
    
    async def _detect_anomaly(
        self,
        event: CustomerEvent,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> float:
        """Detect anomalous behavior"""
        
        anomaly_score = 0.0
        
        # Get historical patterns
        result = await db.execute(
            select(CustomerEvent)
            .where(
                and_(
                    CustomerEvent.profile_id == profile.id,
                    CustomerEvent.occurred_at > datetime.utcnow() - timedelta(days=30)
                )
            )
        )
        historical_events = result.scalars().all()
        
        if historical_events:
            # Check for unusual time
            typical_hours = [e.occurred_at.hour for e in historical_events]
            if typical_hours:
                avg_hour = sum(typical_hours) / len(typical_hours)
                hour_deviation = abs(event.occurred_at.hour - avg_hour)
                if hour_deviation > 6:
                    anomaly_score += 30
            
            # Check for unusual location
            if event.location:
                historical_locations = [e.location.get('country') 
                                      for e in historical_events 
                                      if e.location]
                if (historical_locations and 
                    event.location.get('country') not in historical_locations):
                    anomaly_score += 40
            
            # Check for unusual revenue
            if event.revenue_impact > 0:
                historical_revenues = [e.revenue_impact 
                                     for e in historical_events 
                                     if e.revenue_impact > 0]
                if historical_revenues:
                    avg_revenue = sum(historical_revenues) / len(historical_revenues)
                    if event.revenue_impact > avg_revenue * 3:
                        anomaly_score += 30
        
        return min(100, anomaly_score)
    
    async def _update_profile_from_event(
        self,
        profile: UnifiedCustomerProfile,
        event: CustomerEvent,
        db: AsyncSession
    ) -> None:
        """Update profile metrics from event"""
        
        # Update last seen
        profile.last_seen_at = event.occurred_at
        
        # Update revenue metrics
        if event.revenue_impact > 0:
            profile.total_spent += event.revenue_impact
            if event.event_type == EventType.PURCHASE:
                profile.order_count += 1
                profile.avg_order_value = profile.total_spent / profile.order_count
        
        # Update lifetime value
        profile.lifetime_value = profile.total_spent
        
        # Update engagement
        await self._calculate_profile_scores(profile, db)
    
    # Journey Mapping
    
    async def _update_customer_journey(
        self,
        profile: UnifiedCustomerProfile,
        event: CustomerEvent,
        db: AsyncSession
    ) -> None:
        """Update or create customer journey"""
        
        # Find active journey
        result = await db.execute(
            select(CustomerJourney)
            .where(
                and_(
                    CustomerJourney.profile_id == profile.id,
                    CustomerJourney.journey_status == 'active'
                )
            )
            .order_by(CustomerJourney.started_at.desc())
            .limit(1)
        )
        journey = result.scalar_one_or_none()
        
        # Determine if this starts a new journey
        if not journey or self._is_new_journey(journey, event):
            journey = CustomerJourney(
                profile_id=profile.id,
                journey_type=self._determine_journey_type(event),
                started_at=event.occurred_at,
                journey_status='active',
                touchpoints=[],
                channels_used=[],
                devices_used=[]
            )
            db.add(journey)
        
        # Add touchpoint
        touchpoint = {
            'timestamp': event.occurred_at.isoformat(),
            'event_type': event.event_type,
            'event_name': event.event_name,
            'channel': event.channel,
            'device': event.device_type,
            'revenue': event.revenue_impact
        }
        
        journey.touchpoints = journey.touchpoints + [touchpoint]
        journey.total_steps += 1
        
        # Update channels and devices
        if event.channel and event.channel not in journey.channels_used:
            journey.channels_used = journey.channels_used + [event.channel]
        if event.device_type and event.device_type not in journey.devices_used:
            journey.devices_used = journey.devices_used + [event.device_type]
        
        # Check for journey completion
        if self._is_journey_complete(journey, event):
            journey.completed_at = event.occurred_at
            journey.journey_status = 'completed'
            journey.outcome = 'success' if event.revenue_impact > 0 else 'completed'
            journey.duration_minutes = int(
                (journey.completed_at - journey.started_at).total_seconds() / 60
            )
            
            # Calculate attribution
            journey.attribution_data = await self._calculate_journey_attribution(
                journey.touchpoints
            )
        
        # Add revenue
        if event.revenue_impact > 0:
            journey.revenue_generated += event.revenue_impact
    
    def _is_new_journey(
        self,
        current_journey: CustomerJourney,
        event: CustomerEvent
    ) -> bool:
        """Determine if event starts new journey"""
        
        # New journey if more than 30 days since last activity
        time_since_last = event.occurred_at - current_journey.started_at
        if time_since_last.days > 30:
            return True
        
        # New journey if it's a new high-intent event after completion
        if (current_journey.journey_status == 'completed' and
            event.event_type in [EventType.SIGNUP, EventType.PURCHASE]):
            return True
        
        return False
    
    def _determine_journey_type(self, event: CustomerEvent) -> str:
        """Determine journey type from initial event"""
        
        if event.event_type == EventType.SIGNUP:
            return 'onboarding'
        elif event.event_type == EventType.PURCHASE:
            return 'purchase'
        elif event.event_type in [EventType.PAGE_VIEW, EventType.AD_CLICK]:
            return 'discovery'
        else:
            return 'engagement'
    
    def _is_journey_complete(
        self,
        journey: CustomerJourney,
        event: CustomerEvent
    ) -> bool:
        """Check if journey is complete"""
        
        # Purchase completes purchase journey
        if journey.journey_type == 'purchase' and event.event_type == EventType.PURCHASE:
            return True
        
        # Successful signup completes onboarding
        if journey.journey_type == 'onboarding' and event.event_name == 'onboarding_complete':
            return True
        
        # Default: journey completes after 30 days of inactivity
        return False
    
    async def _calculate_journey_attribution(
        self,
        touchpoints: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate multi-touch attribution for journey"""
        
        attribution = defaultdict(float)
        total_touchpoints = len(touchpoints)
        
        if total_touchpoints == 0:
            return {}
        
        # Linear attribution (simplified)
        credit_per_touchpoint = 100.0 / total_touchpoints
        
        for touchpoint in touchpoints:
            channel = touchpoint.get('channel', 'unknown')
            attribution[channel] += credit_per_touchpoint
        
        return dict(attribution)
    
    # Segmentation
    
    async def create_segment(
        self,
        workspace_id: str,
        segment_data: Dict[str, Any],
        db: AsyncSession
    ) -> CustomerSegment:
        """Create customer segment with AI discovery"""
        
        segment = CustomerSegment(
            workspace_id=workspace_id,
            name=segment_data['name'],
            description=segment_data.get('description'),
            segment_type=segment_data.get('type', SegmentType.BEHAVIORAL),
            criteria=segment_data.get('criteria', {}),
            is_dynamic=segment_data.get('is_dynamic', True),
            ai_discovered=segment_data.get('ai_discovered', False)
        )
        
        db.add(segment)
        await db.flush()
        
        # Calculate initial membership
        await self._calculate_segment_membership(segment, db)
        
        # Generate AI insights
        if segment.member_count > 0:
            segment.ai_insights = await self._generate_segment_insights(segment, db)
            segment.recommended_actions = await self._generate_segment_recommendations(
                segment,
                db
            )
        
        await db.commit()
        return segment
    
    async def _calculate_segment_membership(
        self,
        segment: CustomerSegment,
        db: AsyncSession
    ) -> None:
        """Calculate segment membership based on criteria"""
        
        # Get all profiles in workspace
        result = await db.execute(
            select(UnifiedCustomerProfile)
            .where(UnifiedCustomerProfile.workspace_id == segment.workspace_id)
        )
        profiles = result.scalars().all()
        
        member_count = 0
        total_revenue = 0.0
        
        for profile in profiles:
            if await self._profile_matches_segment(profile, segment.criteria, db):
                # Check if already member
                existing = await db.execute(
                    select(SegmentMembership).where(
                        and_(
                            SegmentMembership.segment_id == segment.id,
                            SegmentMembership.profile_id == profile.id,
                            SegmentMembership.is_active == True
                        )
                    )
                )
                
                if not existing.scalar_one_or_none():
                    # Add to segment
                    membership = SegmentMembership(
                        segment_id=segment.id,
                        profile_id=profile.id,
                        relevance_score=await self._calculate_segment_relevance(
                            profile,
                            segment,
                            db
                        )
                    )
                    db.add(membership)
                
                member_count += 1
                total_revenue += profile.lifetime_value
        
        segment.member_count = member_count
        segment.total_revenue = total_revenue
        segment.avg_ltv = total_revenue / member_count if member_count > 0 else 0
    
    async def _profile_matches_segment(
        self,
        profile: UnifiedCustomerProfile,
        criteria: Dict[str, Any],
        db: AsyncSession
    ) -> bool:
        """Check if profile matches segment criteria"""
        
        # Simple criteria matching (in production, would be more sophisticated)
        for field, condition in criteria.items():
            if isinstance(condition, dict):
                operator = condition.get('operator', '=')
                value = condition.get('value')
                
                profile_value = getattr(profile, field, None)
                if profile_value is None:
                    return False
                
                if operator == '>' and not (profile_value > value):
                    return False
                elif operator == '>=' and not (profile_value >= value):
                    return False
                elif operator == '<' and not (profile_value < value):
                    return False
                elif operator == '<=' and not (profile_value <= value):
                    return False
                elif operator == '=' and not (profile_value == value):
                    return False
                elif operator == 'in' and profile_value not in value:
                    return False
            else:
                # Simple equality
                if getattr(profile, field, None) != condition:
                    return False
        
        return True
    
    async def _calculate_segment_relevance(
        self,
        profile: UnifiedCustomerProfile,
        segment: CustomerSegment,
        db: AsyncSession
    ) -> float:
        """Calculate how well profile fits segment"""
        
        relevance = 1.0
        
        # Adjust based on engagement
        if profile.engagement_score > 80:
            relevance *= 1.2
        elif profile.engagement_score < 30:
            relevance *= 0.8
        
        # Adjust based on data quality
        if profile.data_quality_score == DataQuality.HIGH:
            relevance *= 1.1
        elif profile.data_quality_score == DataQuality.LOW:
            relevance *= 0.9
        
        return min(1.0, relevance)
    
    async def _update_segment_memberships(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> None:
        """Update profile's segment memberships"""
        
        # Get all dynamic segments
        result = await db.execute(
            select(CustomerSegment).where(
                and_(
                    CustomerSegment.workspace_id == profile.workspace_id,
                    CustomerSegment.is_dynamic == True,
                    CustomerSegment.is_active == True
                )
            )
        )
        segments = result.scalars().all()
        
        for segment in segments:
            matches = await self._profile_matches_segment(profile, segment.criteria, db)
            
            # Check current membership
            membership_result = await db.execute(
                select(SegmentMembership).where(
                    and_(
                        SegmentMembership.segment_id == segment.id,
                        SegmentMembership.profile_id == profile.id
                    )
                )
            )
            membership = membership_result.scalar_one_or_none()
            
            if matches and not membership:
                # Add to segment
                membership = SegmentMembership(
                    segment_id=segment.id,
                    profile_id=profile.id,
                    relevance_score=await self._calculate_segment_relevance(
                        profile,
                        segment,
                        db
                    )
                )
                db.add(membership)
                segment.member_count += 1
                
            elif not matches and membership and membership.is_active:
                # Remove from segment
                membership.is_active = False
                membership.left_at = datetime.utcnow()
                segment.member_count -= 1
    
    # AI Insights
    
    async def _generate_profile_insights(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> None:
        """Generate AI insights for profile"""
        
        # Get recent events and attributes
        events_result = await db.execute(
            select(CustomerEvent)
            .where(CustomerEvent.profile_id == profile.id)
            .order_by(CustomerEvent.occurred_at.desc())
            .limit(50)
        )
        recent_events = events_result.scalars().all()
        
        if not recent_events:
            return
        
        # Prepare context for AI
        context = {
            'profile': {
                'engagement_score': profile.engagement_score,
                'lifetime_value': profile.lifetime_value,
                'order_count': profile.order_count,
                'days_since_first_seen': (datetime.utcnow() - profile.first_seen_at).days 
                    if profile.first_seen_at else 0
            },
            'recent_events': [
                {
                    'type': e.event_type,
                    'name': e.event_name,
                    'timestamp': e.occurred_at.isoformat(),
                    'revenue': e.revenue_impact
                }
                for e in recent_events[:10]
            ]
        }
        
        prompt = f"""
        Analyze this customer profile and generate insights:
        
        Profile: {json.dumps(context['profile'], indent=2)}
        Recent Events: {json.dumps(context['recent_events'], indent=2)}
        
        Generate 2-3 actionable insights about:
        1. Behavior patterns
        2. Engagement opportunities
        3. Risk factors
        4. Growth potential
        
        Return as JSON array with title, description, impact (low/medium/high), and recommended_action.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a customer analytics expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=600
        )
        
        try:
            insights_data = json.loads(response.choices[0].message.content)
            
            # Save insights
            for insight_data in insights_data:
                insight = CustomerInsight(
                    profile_id=profile.id,
                    insight_type='ai_generated',
                    insight_category=insight_data.get('category', 'behavior'),
                    title=insight_data['title'],
                    description=insight_data['description'],
                    business_impact=insight_data.get('impact', 'medium'),
                    recommended_actions=[insight_data.get('recommended_action')],
                    confidence=85.0,
                    expires_at=datetime.utcnow() + timedelta(days=30)
                )
                db.add(insight)
                
        except Exception as e:
            logger.error(f"Error generating insights: {str(e)}")
    
    async def _generate_event_insight(
        self,
        profile: UnifiedCustomerProfile,
        event: CustomerEvent,
        db: AsyncSession
    ) -> None:
        """Generate insight from specific event"""
        
        insight = None
        
        if event.anomaly_score > 80:
            insight = CustomerInsight(
                profile_id=profile.id,
                insight_type='anomaly_detection',
                insight_category='risk',
                title=f"Unusual {event.event_type} activity detected",
                description=f"This event shows {event.anomaly_score:.0f}% anomaly score compared to typical behavior",
                business_impact='high' if event.revenue_impact > 0 else 'medium',
                recommended_actions=[
                    "Review for potential fraud",
                    "Verify customer identity",
                    "Monitor future activity closely"
                ],
                confidence=event.anomaly_score,
                data={'event_id': str(event.id), 'anomaly_factors': []},
                expires_at=datetime.utcnow() + timedelta(days=7)
            )
        
        elif event.intent_score > 80:
            insight = CustomerInsight(
                profile_id=profile.id,
                insight_type='high_intent',
                insight_category='opportunity',
                title=f"High purchase intent detected",
                description=f"Customer showing {event.intent_score:.0f}% intent score based on {event.event_type}",
                business_impact='high',
                recommended_actions=[
                    "Trigger personalized offer",
                    "Assign to sales team",
                    "Send targeted follow-up"
                ],
                confidence=event.intent_score,
                revenue_impact=profile.predicted_ltv * 0.3,  # 30% close probability
                expires_at=datetime.utcnow() + timedelta(days=3)
            )
        
        if insight:
            db.add(insight)
    
    async def _generate_segment_insights(
        self,
        segment: CustomerSegment,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate insights about segment"""
        
        # Get sample of segment members
        result = await db.execute(
            select(UnifiedCustomerProfile)
            .join(SegmentMembership)
            .where(
                and_(
                    SegmentMembership.segment_id == segment.id,
                    SegmentMembership.is_active == True
                )
            )
            .limit(100)
        )
        members = result.scalars().all()
        
        if not members:
            return []
        
        # Analyze segment characteristics
        insights = []
        
        # Average metrics
        avg_ltv = sum(m.lifetime_value for m in members) / len(members)
        avg_engagement = sum(m.engagement_score for m in members) / len(members)
        
        insights.append({
            'type': 'metrics',
            'title': 'Segment Performance',
            'data': {
                'avg_ltv': avg_ltv,
                'avg_engagement': avg_engagement,
                'total_members': segment.member_count
            }
        })
        
        # Common attributes
        common_attrs = defaultdict(int)
        for member in members:
            if member.primary_segment:
                common_attrs[member.primary_segment] += 1
        
        if common_attrs:
            top_attr = max(common_attrs.items(), key=lambda x: x[1])
            insights.append({
                'type': 'pattern',
                'title': f"Most common characteristic: {top_attr[0]}",
                'data': {'percentage': (top_attr[1] / len(members)) * 100}
            })
        
        return insights
    
    async def _generate_segment_recommendations(
        self,
        segment: CustomerSegment,
        db: AsyncSession
    ) -> List[str]:
        """Generate recommendations for segment"""
        
        recommendations = []
        
        if segment.avg_ltv > 1000:
            recommendations.append("Create VIP program for high-value segment")
        
        if segment.segment_type == SegmentType.BEHAVIORAL:
            recommendations.append("Design behavior-triggered campaigns")
        
        if segment.member_count > 1000:
            recommendations.append("Consider sub-segmentation for personalization")
        
        return recommendations
    
    # Identity Resolution
    
    async def resolve_identities(
        self,
        workspace_id: str,
        identity_pairs: List[Tuple[str, str]],
        db: AsyncSession
    ) -> List[IdentityResolution]:
        """Resolve identity matches"""
        
        resolutions = []
        
        for id1, id2 in identity_pairs:
            # Find profiles
            profile1 = await self._find_profile_by_id(id1, db)
            profile2 = await self._find_profile_by_id(id2, db)
            
            if not profile1 or not profile2 or profile1.id == profile2.id:
                continue
            
            # Calculate match confidence
            match_confidence = await self._calculate_match_confidence(
                profile1,
                profile2,
                db
            )
            
            if match_confidence > 70:  # Threshold for auto-merge
                # Create resolution record
                resolution = IdentityResolution(
                    workspace_id=workspace_id,
                    primary_profile_id=profile1.id,  # Keep older profile
                    merged_profile_id=profile2.id,
                    match_type='probabilistic',
                    match_confidence=match_confidence,
                    match_rules=['email_match', 'behavior_similarity'],
                    resolution_method='automatic',
                    resolved_by='system'
                )
                db.add(resolution)
                
                # Merge profiles
                await self._merge_profiles(profile1, profile2, db)
                
                resolutions.append(resolution)
        
        await db.commit()
        return resolutions
    
    async def _calculate_match_confidence(
        self,
        profile1: UnifiedCustomerProfile,
        profile2: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> float:
        """Calculate confidence that two profiles are the same person"""
        
        confidence = 0.0
        
        # Name similarity
        if profile1.first_name and profile2.first_name:
            if profile1.first_name.lower() == profile2.first_name.lower():
                confidence += 30
            elif profile1.first_name[0].lower() == profile2.first_name[0].lower():
                confidence += 10
        
        if profile1.last_name and profile2.last_name:
            if profile1.last_name.lower() == profile2.last_name.lower():
                confidence += 40
        
        # Location similarity
        if profile1.city == profile2.city:
            confidence += 15
        if profile1.country == profile2.country:
            confidence += 10
        
        # Behavioral similarity would be added here
        
        return min(100, confidence)
    
    async def _merge_profiles(
        self,
        primary: UnifiedCustomerProfile,
        secondary: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> None:
        """Merge secondary profile into primary"""
        
        # Merge attributes (prefer non-null values)
        for field in ['first_name', 'last_name', 'company', 'job_title', 
                     'city', 'state', 'country', 'timezone']:
            if not getattr(primary, field) and getattr(secondary, field):
                setattr(primary, field, getattr(secondary, field))
        
        # Merge metrics
        primary.lifetime_value += secondary.lifetime_value
        primary.total_spent += secondary.total_spent
        primary.order_count += secondary.order_count
        
        # Update first seen if secondary is older
        if secondary.first_seen_at and secondary.first_seen_at < primary.first_seen_at:
            primary.first_seen_at = secondary.first_seen_at
        
        # Move identities
        await db.execute(
            update(CustomerIdentity)
            .where(CustomerIdentity.profile_id == secondary.id)
            .values(profile_id=primary.id)
        )
        
        # Move events
        await db.execute(
            update(CustomerEvent)
            .where(CustomerEvent.profile_id == secondary.id)
            .values(profile_id=primary.id)
        )
        
        # Deactivate secondary profile
        secondary.data_deletion_requested = True
    
    async def _find_profile_by_id(
        self,
        profile_id: str,
        db: AsyncSession
    ) -> Optional[UnifiedCustomerProfile]:
        """Find profile by ID"""
        
        result = await db.execute(
            select(UnifiedCustomerProfile).where(
                UnifiedCustomerProfile.id == profile_id
            )
        )
        return result.scalar_one_or_none()
    
    # Privacy Management
    
    async def handle_privacy_request(
        self,
        request_data: Dict[str, Any],
        db: AsyncSession
    ) -> DataPrivacyRequest:
        """Handle GDPR/CCPA privacy request"""
        
        # Find profile
        profile = await self._find_profile_by_identity(
            request_data['workspace_id'],
            {'email': request_data['email']},
            db
        )
        
        if not profile:
            raise ValueError("Profile not found")
        
        # Create request
        privacy_request = DataPrivacyRequest(
            profile_id=profile.id,
            request_type=request_data['type'],
            request_source=request_data.get('source', 'web'),
            requestor_email=request_data['email'],
            status='pending',
            request_data=request_data
        )
        
        db.add(privacy_request)
        
        # Process based on type
        if request_data['type'] == 'access':
            # Generate data export
            privacy_request.response_data = await self._export_profile_data(
                profile,
                db
            )
            privacy_request.status = 'completed'
            
        elif request_data['type'] == 'deletion':
            # Mark for deletion (would implement deletion workflow)
            profile.data_deletion_requested = True
            privacy_request.status = 'processing'
            
        elif request_data['type'] == 'correction':
            # Update specified fields
            corrections = request_data.get('corrections', {})
            for field, value in corrections.items():
                if hasattr(profile, field):
                    setattr(profile, field, value)
            privacy_request.status = 'completed'
        
        privacy_request.processed_at = datetime.utcnow()
        
        await db.commit()
        return privacy_request
    
    async def _export_profile_data(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Export all data for a profile"""
        
        # Get all related data
        identities = await db.execute(
            select(CustomerIdentity).where(CustomerIdentity.profile_id == profile.id)
        )
        
        events = await db.execute(
            select(CustomerEvent)
            .where(CustomerEvent.profile_id == profile.id)
            .order_by(CustomerEvent.occurred_at.desc())
        )
        
        attributes = await db.execute(
            select(CustomerAttribute).where(CustomerAttribute.profile_id == profile.id)
        )
        
        return {
            'profile': {
                'customer_id': profile.customer_id,
                'first_name': profile.first_name,
                'last_name': profile.last_name,
                'email': profile.email,
                'phone': profile.phone,
                'company': profile.company,
                'created_at': profile.created_at.isoformat()
            },
            'identities': [
                {
                    'type': i.identity_type,
                    'value': i.identity_value,
                    'verified': i.is_verified
                }
                for i in identities.scalars().all()
            ],
            'events': [
                {
                    'type': e.event_type,
                    'name': e.event_name,
                    'timestamp': e.occurred_at.isoformat(),
                    'properties': e.properties
                }
                for e in events.scalars().all()
            ],
            'attributes': [
                {
                    'name': a.attribute_name,
                    'value': a.attribute_value,
                    'source': a.source
                }
                for a in attributes.scalars().all()
            ]
        }
    
    # Predictive Analytics
    
    async def calculate_predictions(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> None:
        """Calculate predictive metrics for profile"""
        
        # Churn probability
        profile.churn_probability = await self._predict_churn(profile, db)
        
        # Upsell probability
        profile.upsell_probability = await self._predict_upsell(profile, db)
        
        # Predicted LTV
        profile.predicted_ltv = await self._predict_ltv(profile, db)
        
        # Next best action
        profile.next_best_action = await self._determine_next_best_action(profile, db)
        
        # Next purchase date
        profile.next_purchase_date = await self._predict_next_purchase(profile, db)
    
    async def _predict_churn(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> float:
        """Predict churn probability"""
        
        churn_score = 0.0
        
        # Engagement decay
        if profile.engagement_score < 30:
            churn_score += 40
        elif profile.engagement_score < 50:
            churn_score += 20
        
        # Recency
        if profile.last_seen_at:
            days_since = (datetime.utcnow() - profile.last_seen_at).days
            if days_since > 60:
                churn_score += 30
            elif days_since > 30:
                churn_score += 15
        
        # Purchase patterns
        if profile.order_count > 0:
            # Look for declining order frequency
            # Simplified - would use actual order history
            churn_score += 10
        
        return min(100, churn_score)
    
    async def _predict_upsell(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> float:
        """Predict upsell probability"""
        
        upsell_score = 0.0
        
        # High engagement
        if profile.engagement_score > 70:
            upsell_score += 30
        
        # Growing order values
        if profile.avg_order_value > 0 and profile.order_count > 2:
            upsell_score += 25
        
        # Loyalty
        if profile.loyalty_score > 70:
            upsell_score += 25
        
        # Recent activity
        if profile.activity_score > 60:
            upsell_score += 20
        
        return min(100, upsell_score)
    
    async def _predict_ltv(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> float:
        """Predict customer lifetime value"""
        
        # Base on current value
        current_ltv = profile.lifetime_value
        
        # Project based on patterns
        if profile.order_count > 0:
            # Average order value * predicted future orders
            months_active = 1
            if profile.first_seen_at:
                months_active = max(1, (datetime.utcnow() - profile.first_seen_at).days / 30)
            
            orders_per_month = profile.order_count / months_active
            
            # Predict 24 months out
            predicted_future_orders = orders_per_month * 24
            predicted_ltv = current_ltv + (profile.avg_order_value * predicted_future_orders)
            
            # Adjust based on engagement
            if profile.engagement_score > 70:
                predicted_ltv *= 1.2
            elif profile.engagement_score < 30:
                predicted_ltv *= 0.6
            
            return predicted_ltv
        
        # For non-purchasers, use engagement signals
        return 100 * profile.engagement_score  # Simplified
    
    async def _determine_next_best_action(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> str:
        """Determine next best action for profile"""
        
        # High churn risk
        if profile.churn_probability > 70:
            return "Send win-back campaign"
        
        # High upsell probability
        if profile.upsell_probability > 70:
            return "Present premium offer"
        
        # Low engagement
        if profile.engagement_score < 30:
            return "Re-engagement email series"
        
        # New customer
        if profile.order_count == 1:
            return "Post-purchase follow-up"
        
        # High value customer
        if profile.lifetime_value > 1000:
            return "VIP program invitation"
        
        return "Continue nurture sequence"
    
    async def _predict_next_purchase(
        self,
        profile: UnifiedCustomerProfile,
        db: AsyncSession
    ) -> Optional[datetime]:
        """Predict next purchase date"""
        
        if profile.order_count < 2:
            return None
        
        # Calculate average time between purchases
        # Simplified - would use actual purchase history
        if profile.first_seen_at and profile.last_seen_at:
            total_days = (profile.last_seen_at - profile.first_seen_at).days
            if total_days > 0 and profile.order_count > 1:
                avg_days_between = total_days / (profile.order_count - 1)
                
                # Next purchase = last purchase + average gap
                return profile.last_seen_at + timedelta(days=int(avg_days_between))
        
        return None