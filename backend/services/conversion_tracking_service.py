"""
Conversion Tracking & Attribution Service
Revolutionary multi-touch attribution that exceeds all competitors
"""

import asyncio
import httpx
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import json
import hashlib
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, case
from openai import AsyncOpenAI
import uuid
import numpy as np
from collections import defaultdict

from models.conversion_tracking import (
    Visitor, Touchpoint, Conversion, ConversionTouchpoint,
    CustomerJourney, AttributionRule, ConversionGoal,
    CrossDeviceMapping, OfflineConversion,
    TouchpointType, ConversionType, AttributionModel
)
from models import Workspace, Campaign
from core.config import settings


class ConversionTrackingService:
    """Revolutionary conversion tracking with AI-powered attribution"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
    # Visitor Tracking
    
    async def track_visitor(
        self,
        workspace_id: str,
        visitor_data: Dict[str, Any],
        db: AsyncSession
    ) -> Visitor:
        """Track or update visitor with cross-device resolution"""
        
        # Try to identify existing visitor
        visitor = await self._identify_visitor(
            workspace_id,
            visitor_data,
            db
        )
        
        if not visitor:
            # Create new visitor
            visitor = Visitor(
                workspace_id=workspace_id,
                visitor_id=self._generate_visitor_id(visitor_data),
                anonymous_id=visitor_data.get('anonymous_id'),
                device_ids=[visitor_data.get('device_id')] if visitor_data.get('device_id') else [],
                ip_addresses=[visitor_data.get('ip')] if visitor_data.get('ip') else [],
                location=visitor_data.get('location', {}),
                first_seen_at=datetime.utcnow()
            )
            db.add(visitor)
        else:
            # Update existing visitor
            visitor.last_seen_at = datetime.utcnow()
            visitor.total_sessions += 1
            
            # Add new device if different
            if visitor_data.get('device_id') and visitor_data['device_id'] not in visitor.device_ids:
                visitor.device_ids = visitor.device_ids + [visitor_data['device_id']]
            
            # Update contact info if provided
            if visitor_data.get('email'):
                visitor.email = visitor_data['email']
            if visitor_data.get('phone'):
                visitor.phone = visitor_data['phone']
        
        # Calculate engagement score
        visitor.engagement_score = await self._calculate_engagement_score(visitor)
        
        # Predict propensity
        visitor.propensity_to_buy = await self._predict_propensity(visitor, db)
        
        await db.commit()
        return visitor
    
    async def _identify_visitor(
        self,
        workspace_id: str,
        visitor_data: Dict[str, Any],
        db: AsyncSession
    ) -> Optional[Visitor]:
        """Identify visitor across devices using deterministic and probabilistic matching"""
        
        # 1. Deterministic matching (email, phone, user_id)
        if visitor_data.get('email'):
            result = await db.execute(
                select(Visitor).where(
                    and_(
                        Visitor.workspace_id == workspace_id,
                        Visitor.email == visitor_data['email']
                    )
                )
            )
            visitor = result.scalar_one_or_none()
            if visitor:
                return visitor
        
        if visitor_data.get('user_id'):
            result = await db.execute(
                select(Visitor).where(
                    and_(
                        Visitor.workspace_id == workspace_id,
                        Visitor.user_id == visitor_data['user_id']
                    )
                )
            )
            visitor = result.scalar_one_or_none()
            if visitor:
                return visitor
        
        # 2. Device ID matching
        if visitor_data.get('device_id'):
            result = await db.execute(
                select(Visitor).where(
                    and_(
                        Visitor.workspace_id == workspace_id,
                        Visitor.device_ids.contains([visitor_data['device_id']])
                    )
                )
            )
            visitor = result.scalar_one_or_none()
            if visitor:
                return visitor
        
        # 3. Probabilistic matching (IP + location + behavior)
        if visitor_data.get('ip') and visitor_data.get('location'):
            confidence_threshold = 0.8
            
            # Find candidates with same IP
            result = await db.execute(
                select(Visitor).where(
                    and_(
                        Visitor.workspace_id == workspace_id,
                        Visitor.ip_addresses.contains([visitor_data['ip']])
                    )
                )
            )
            candidates = result.scalars().all()
            
            for candidate in candidates:
                confidence = await self._calculate_match_confidence(
                    candidate,
                    visitor_data
                )
                
                if confidence >= confidence_threshold:
                    # Record cross-device mapping
                    mapping = CrossDeviceMapping(
                        visitor_id=candidate.id,
                        device_fingerprint=visitor_data.get('device_id', ''),
                        device_type=visitor_data.get('device_type'),
                        confidence_score=confidence * 100,
                        matching_method='probabilistic',
                        matching_factors={
                            'ip_match': True,
                            'location_match': visitor_data.get('location') == candidate.location,
                            'behavior_similarity': confidence
                        }
                    )
                    db.add(mapping)
                    
                    return candidate
        
        return None
    
    # Touchpoint Tracking
    
    async def track_touchpoint(
        self,
        visitor_id: str,
        touchpoint_data: Dict[str, Any],
        db: AsyncSession
    ) -> Touchpoint:
        """Track marketing touchpoint with attribution data"""
        
        # Determine touchpoint type
        touchpoint_type = self._determine_touchpoint_type(touchpoint_data)
        
        # Create touchpoint
        touchpoint = Touchpoint(
            visitor_id=visitor_id,
            session_id=touchpoint_data.get('session_id', str(uuid.uuid4())),
            touchpoint_type=touchpoint_type.value,
            channel=touchpoint_data.get('channel'),
            campaign_id=touchpoint_data.get('campaign_id'),
            source=touchpoint_data.get('source'),
            medium=touchpoint_data.get('medium'),
            campaign_name=touchpoint_data.get('campaign'),
            content=touchpoint_data.get('content'),
            term=touchpoint_data.get('term'),
            page_url=touchpoint_data.get('url'),
            page_title=touchpoint_data.get('title'),
            device_type=touchpoint_data.get('device_type'),
            browser=touchpoint_data.get('browser'),
            os=touchpoint_data.get('os'),
            country=touchpoint_data.get('country'),
            region=touchpoint_data.get('region'),
            city=touchpoint_data.get('city'),
            occurred_at=touchpoint_data.get('timestamp', datetime.utcnow())
        )
        
        # Calculate intent score
        touchpoint.intent_score = await self._calculate_intent_score(
            touchpoint_data,
            visitor_id,
            db
        )
        
        db.add(touchpoint)
        
        # Update visitor
        result = await db.execute(
            select(Visitor).where(Visitor.id == visitor_id)
        )
        visitor = result.scalar_one_or_none()
        if visitor:
            visitor.total_pageviews += 1
            visitor.last_seen_at = datetime.utcnow()
        
        await db.commit()
        return touchpoint
    
    def _determine_touchpoint_type(self, data: Dict[str, Any]) -> TouchpointType:
        """Determine touchpoint type from data"""
        
        medium = data.get('medium', '').lower()
        source = data.get('source', '').lower()
        
        if medium == 'organic':
            return TouchpointType.ORGANIC_SEARCH
        elif medium in ['cpc', 'ppc']:
            return TouchpointType.PAID_SEARCH
        elif medium == 'email':
            return TouchpointType.EMAIL
        elif medium == 'sms':
            return TouchpointType.SMS
        elif source in ['facebook', 'instagram', 'twitter', 'linkedin']:
            if medium == 'paid':
                return TouchpointType.SOCIAL_PAID
            return TouchpointType.SOCIAL_ORGANIC
        elif medium == 'referral':
            return TouchpointType.REFERRAL
        elif medium == 'display':
            return TouchpointType.DISPLAY
        elif not source or source == 'direct':
            return TouchpointType.DIRECT
        
        return TouchpointType.REFERRAL
    
    # Conversion Tracking
    
    async def track_conversion(
        self,
        workspace_id: str,
        visitor_id: str,
        conversion_data: Dict[str, Any],
        db: AsyncSession
    ) -> Conversion:
        """Track conversion with multi-touch attribution"""
        
        # Create conversion
        conversion = Conversion(
            workspace_id=workspace_id,
            visitor_id=visitor_id,
            conversion_type=conversion_data.get('type', ConversionType.CUSTOM),
            conversion_name=conversion_data.get('name'),
            revenue=conversion_data.get('revenue', 0.0),
            currency=conversion_data.get('currency', 'USD'),
            product_id=conversion_data.get('product_id'),
            product_name=conversion_data.get('product_name'),
            form_id=conversion_data.get('form_id'),
            converted_at=conversion_data.get('timestamp', datetime.utcnow())
        )
        
        # Get visitor journey
        touchpoints = await self._get_visitor_touchpoints(
            visitor_id,
            conversion.lookback_window,
            db
        )
        
        conversion.touchpoints_count = len(touchpoints)
        
        if touchpoints:
            # Calculate time to convert
            first_touch = min(touchpoints, key=lambda t: t.occurred_at)
            conversion.time_to_convert = int(
                (conversion.converted_at - first_touch.occurred_at).total_seconds()
            )
            
            # Direct attribution (last touch)
            last_touch = max(touchpoints, key=lambda t: t.occurred_at)
            conversion.direct_touchpoint_id = last_touch.id
            conversion.direct_channel = last_touch.channel
            conversion.direct_source = last_touch.source
        
        # Get attribution rule
        attribution_rule = await self._get_attribution_rule(workspace_id, db)
        
        # Calculate multi-touch attribution
        attribution_results = await self._calculate_attribution(
            conversion,
            touchpoints,
            attribution_rule
        )
        
        conversion.attribution_model_used = attribution_rule.model_type
        conversion.attribution_results = attribution_results
        
        # Create touchpoint attributions
        for touchpoint_id, attribution in attribution_results.items():
            conv_touch = ConversionTouchpoint(
                conversion_id=conversion.id,
                touchpoint_id=touchpoint_id,
                attribution_weight=attribution['weight'],
                attributed_revenue=conversion.revenue * attribution['weight'],
                position_in_journey=attribution['position'],
                days_before_conversion=attribution['days_before'],
                influence_score=attribution['influence_score']
            )
            db.add(conv_touch)
        
        # AI predictions
        conversion.predicted_ltv = await self._predict_ltv(visitor_id, conversion, db)
        conversion.cross_sell_opportunity = await self._identify_cross_sell(
            visitor_id,
            conversion_data,
            db
        )
        
        db.add(conversion)
        
        # Update visitor
        result = await db.execute(
            select(Visitor).where(Visitor.id == visitor_id)
        )
        visitor = result.scalar_one_or_none()
        if visitor:
            visitor.lifetime_value += conversion.revenue
            visitor.total_events += 1
        
        # Update customer journey
        await self._update_customer_journey(visitor_id, conversion, touchpoints, db)
        
        await db.commit()
        return conversion
    
    async def _calculate_attribution(
        self,
        conversion: Conversion,
        touchpoints: List[Touchpoint],
        rule: AttributionRule
    ) -> Dict[str, Any]:
        """Calculate multi-touch attribution based on model"""
        
        if not touchpoints:
            return {}
        
        attribution = {}
        
        if rule.model_type == AttributionModel.FIRST_TOUCH:
            # 100% credit to first touchpoint
            first = min(touchpoints, key=lambda t: t.occurred_at)
            attribution[str(first.id)] = {
                'weight': 1.0,
                'position': 1,
                'days_before': (conversion.converted_at - first.occurred_at).days,
                'influence_score': 100.0
            }
            
        elif rule.model_type == AttributionModel.LAST_TOUCH:
            # 100% credit to last touchpoint
            last = max(touchpoints, key=lambda t: t.occurred_at)
            attribution[str(last.id)] = {
                'weight': 1.0,
                'position': len(touchpoints),
                'days_before': (conversion.converted_at - last.occurred_at).days,
                'influence_score': 100.0
            }
            
        elif rule.model_type == AttributionModel.LINEAR:
            # Equal credit to all touchpoints
            weight = 1.0 / len(touchpoints)
            for i, tp in enumerate(sorted(touchpoints, key=lambda t: t.occurred_at)):
                attribution[str(tp.id)] = {
                    'weight': weight,
                    'position': i + 1,
                    'days_before': (conversion.converted_at - tp.occurred_at).days,
                    'influence_score': 100.0 / len(touchpoints)
                }
                
        elif rule.model_type == AttributionModel.TIME_DECAY:
            # More credit to recent touchpoints
            half_life = rule.half_life_days or 7
            weights = []
            
            for tp in sorted(touchpoints, key=lambda t: t.occurred_at):
                days_ago = (conversion.converted_at - tp.occurred_at).days
                decay_factor = 0.5 ** (days_ago / half_life)
                weights.append(decay_factor)
            
            # Normalize weights
            total_weight = sum(weights)
            for i, tp in enumerate(sorted(touchpoints, key=lambda t: t.occurred_at)):
                normalized_weight = weights[i] / total_weight
                attribution[str(tp.id)] = {
                    'weight': normalized_weight,
                    'position': i + 1,
                    'days_before': (conversion.converted_at - tp.occurred_at).days,
                    'influence_score': normalized_weight * 100
                }
                
        elif rule.model_type == AttributionModel.POSITION_BASED:
            # U-shaped: 40% first, 40% last, 20% middle
            sorted_tps = sorted(touchpoints, key=lambda t: t.occurred_at)
            
            if len(touchpoints) == 1:
                attribution[str(sorted_tps[0].id)] = {
                    'weight': 1.0,
                    'position': 1,
                    'days_before': (conversion.converted_at - sorted_tps[0].occurred_at).days,
                    'influence_score': 100.0
                }
            elif len(touchpoints) == 2:
                # Split 50/50
                for i, tp in enumerate(sorted_tps):
                    attribution[str(tp.id)] = {
                        'weight': 0.5,
                        'position': i + 1,
                        'days_before': (conversion.converted_at - tp.occurred_at).days,
                        'influence_score': 50.0
                    }
            else:
                # First touch: 40%
                attribution[str(sorted_tps[0].id)] = {
                    'weight': rule.first_touch_weight,
                    'position': 1,
                    'days_before': (conversion.converted_at - sorted_tps[0].occurred_at).days,
                    'influence_score': rule.first_touch_weight * 100
                }
                
                # Last touch: 40%
                attribution[str(sorted_tps[-1].id)] = {
                    'weight': rule.last_touch_weight,
                    'position': len(sorted_tps),
                    'days_before': (conversion.converted_at - sorted_tps[-1].occurred_at).days,
                    'influence_score': rule.last_touch_weight * 100
                }
                
                # Middle touches: 20% split
                middle_weight = rule.middle_touch_weight / (len(sorted_tps) - 2)
                for i in range(1, len(sorted_tps) - 1):
                    attribution[str(sorted_tps[i].id)] = {
                        'weight': middle_weight,
                        'position': i + 1,
                        'days_before': (conversion.converted_at - sorted_tps[i].occurred_at).days,
                        'influence_score': middle_weight * 100
                    }
                    
        elif rule.model_type == AttributionModel.DATA_DRIVEN:
            # AI-powered attribution based on actual impact
            attribution = await self._calculate_data_driven_attribution(
                conversion,
                touchpoints,
                rule
            )
        
        return attribution
    
    async def _calculate_data_driven_attribution(
        self,
        conversion: Conversion,
        touchpoints: List[Touchpoint],
        rule: AttributionRule
    ) -> Dict[str, Any]:
        """AI-powered attribution based on actual conversion impact"""
        
        # Analyze touchpoint patterns
        touchpoint_features = []
        for tp in touchpoints:
            features = {
                'channel': tp.channel,
                'source': tp.source,
                'intent_score': tp.intent_score,
                'duration': tp.duration or 0,
                'position': 0,  # Will be set later
                'days_to_conversion': (conversion.converted_at - tp.occurred_at).days,
                'is_paid': tp.medium in ['cpc', 'paid'],
                'device': tp.device_type
            }
            touchpoint_features.append(features)
        
        # Sort by time and set positions
        sorted_indices = sorted(range(len(touchpoints)), 
                              key=lambda i: touchpoints[i].occurred_at)
        for pos, idx in enumerate(sorted_indices):
            touchpoint_features[idx]['position'] = pos + 1
        
        # Use AI to determine attribution weights
        prompt = f"""
        Analyze this conversion path and assign attribution weights to each touchpoint.
        
        Conversion: {conversion.conversion_type} worth ${conversion.revenue}
        Touchpoints: {json.dumps(touchpoint_features)}
        
        Consider:
        1. Channel effectiveness for this conversion type
        2. Intent signals (higher intent score = more influence)
        3. Timing (recent touches often more influential)
        4. Interaction patterns
        
        Return attribution weights (must sum to 1.0) for each touchpoint position.
        Format as JSON: {{"1": 0.3, "2": 0.2, ...}}
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are an expert in marketing attribution analysis."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=300
        )
        
        try:
            weights_by_position = json.loads(response.choices[0].message.content)
        except:
            # Fallback to time decay if AI fails
            return await self._calculate_attribution(
                conversion, 
                touchpoints, 
                AttributionRule(model_type=AttributionModel.TIME_DECAY)
            )
        
        # Build attribution results
        attribution = {}
        sorted_tps = sorted(enumerate(touchpoints), key=lambda x: x[1].occurred_at)
        
        for pos, (original_idx, tp) in enumerate(sorted_tps):
            position_key = str(pos + 1)
            weight = weights_by_position.get(position_key, 0.0)
            
            attribution[str(tp.id)] = {
                'weight': weight,
                'position': pos + 1,
                'days_before': (conversion.converted_at - tp.occurred_at).days,
                'influence_score': weight * 100,
                'ai_reasoning': f"Channel: {tp.channel}, Intent: {tp.intent_score}"
            }
        
        return attribution
    
    # Journey Analysis
    
    async def analyze_customer_journey(
        self,
        visitor_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Analyze complete customer journey with AI insights"""
        
        # Get visitor
        result = await db.execute(
            select(Visitor).where(Visitor.id == visitor_id)
        )
        visitor = result.scalar_one_or_none()
        
        if not visitor:
            raise ValueError("Visitor not found")
        
        # Get all touchpoints
        tp_result = await db.execute(
            select(Touchpoint)
            .where(Touchpoint.visitor_id == visitor_id)
            .order_by(Touchpoint.occurred_at)
        )
        touchpoints = tp_result.scalars().all()
        
        # Get conversions
        conv_result = await db.execute(
            select(Conversion)
            .where(Conversion.visitor_id == visitor_id)
            .order_by(Conversion.converted_at)
        )
        conversions = conv_result.scalars().all()
        
        # Build journey timeline
        timeline = []
        for tp in touchpoints:
            timeline.append({
                'type': 'touchpoint',
                'timestamp': tp.occurred_at,
                'channel': tp.channel,
                'source': tp.source,
                'page': tp.page_title,
                'intent_score': tp.intent_score
            })
        
        for conv in conversions:
            timeline.append({
                'type': 'conversion',
                'timestamp': conv.converted_at,
                'conversion_type': conv.conversion_type,
                'revenue': conv.revenue,
                'attribution': conv.attribution_results
            })
        
        timeline.sort(key=lambda x: x['timestamp'])
        
        # Analyze journey patterns
        analysis = {
            'visitor_id': str(visitor_id),
            'journey_length': len(touchpoints),
            'conversions': len(conversions),
            'total_value': sum(c.revenue for c in conversions),
            'timeline': timeline,
            'insights': await self._generate_journey_insights(visitor, touchpoints, conversions),
            'optimization_opportunities': await self._identify_journey_optimizations(
                touchpoints, 
                conversions
            ),
            'predicted_next_action': await self._predict_next_action(visitor, touchpoints)
        }
        
        # Channel analysis
        channel_performance = defaultdict(lambda: {
            'touchpoints': 0,
            'conversions': 0,
            'revenue': 0,
            'avg_position': []
        })
        
        for tp in touchpoints:
            channel_performance[tp.channel]['touchpoints'] += 1
            
            # Find position in journeys that led to conversion
            for conv in conversions:
                if tp.occurred_at < conv.converted_at:
                    attr = conv.attribution_results.get(str(tp.id))
                    if attr:
                        channel_performance[tp.channel]['conversions'] += 1
                        channel_performance[tp.channel]['revenue'] += conv.revenue * attr['weight']
                        channel_performance[tp.channel]['avg_position'].append(attr['position'])
        
        # Calculate averages
        for channel, data in channel_performance.items():
            if data['avg_position']:
                data['avg_position'] = sum(data['avg_position']) / len(data['avg_position'])
            else:
                data['avg_position'] = None
        
        analysis['channel_performance'] = dict(channel_performance)
        
        return analysis
    
    async def _generate_journey_insights(
        self,
        visitor: Visitor,
        touchpoints: List[Touchpoint],
        conversions: List[Conversion]
    ) -> List[str]:
        """Generate AI insights about the customer journey"""
        
        insights = []
        
        # Journey length insight
        avg_touchpoints = 7  # Industry average
        if len(touchpoints) > avg_touchpoints * 1.5:
            insights.append(
                f"Long journey with {len(touchpoints)} touchpoints "
                f"(avg: {avg_touchpoints}). Consider journey optimization."
            )
        elif len(touchpoints) < avg_touchpoints * 0.5:
            insights.append(
                f"Quick converter with only {len(touchpoints)} touchpoints. "
                "High intent visitor or strong brand recognition."
            )
        
        # Channel diversity
        unique_channels = set(tp.channel for tp in touchpoints if tp.channel)
        if len(unique_channels) >= 4:
            insights.append(
                f"Multi-channel journey across {len(unique_channels)} channels. "
                "Complex buyer behavior indicates research phase."
            )
        elif len(unique_channels) == 1:
            insights.append(
                f"Single-channel journey. Consider cross-channel campaigns "
                "to increase touchpoints."
            )
        
        # Conversion velocity
        if touchpoints and conversions:
            first_touch = min(touchpoints, key=lambda t: t.occurred_at)
            first_conversion = min(conversions, key=lambda c: c.converted_at)
            days_to_convert = (first_conversion.converted_at - first_touch.occurred_at).days
            
            if days_to_convert < 1:
                insights.append(
                    "Same-day conversion indicates high intent or "
                    "effective landing page."
                )
            elif days_to_convert > 30:
                insights.append(
                    f"{days_to_convert}-day conversion cycle. "
                    "Long consideration period - nurture campaigns recommended."
                )
        
        # Revenue insights
        if conversions:
            avg_order_value = sum(c.revenue for c in conversions) / len(conversions)
            if visitor.predicted_ltv > avg_order_value * 3:
                insights.append(
                    f"High-value customer potential. Predicted LTV "
                    f"${visitor.predicted_ltv:.0f} suggests VIP treatment."
                )
        
        return insights
    
    # Offline Conversion Tracking
    
    async def upload_offline_conversions(
        self,
        workspace_id: str,
        conversions: List[Dict[str, Any]],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Upload and match offline conversions"""
        
        matched = 0
        unmatched = 0
        total_revenue = 0
        
        for conv_data in conversions:
            # Try to match to online visitor
            visitor = None
            match_confidence = 0.0
            
            # Try email match first
            if conv_data.get('email'):
                result = await db.execute(
                    select(Visitor).where(
                        and_(
                            Visitor.workspace_id == workspace_id,
                            Visitor.email == conv_data['email']
                        )
                    )
                )
                visitor = result.scalar_one_or_none()
                if visitor:
                    match_confidence = 0.95
            
            # Try phone match
            if not visitor and conv_data.get('phone'):
                normalized_phone = self._normalize_phone(conv_data['phone'])
                result = await db.execute(
                    select(Visitor).where(
                        and_(
                            Visitor.workspace_id == workspace_id,
                            Visitor.phone == normalized_phone
                        )
                    )
                )
                visitor = result.scalar_one_or_none()
                if visitor:
                    match_confidence = 0.90
            
            # Create offline conversion record
            offline_conv = OfflineConversion(
                workspace_id=workspace_id,
                transaction_id=conv_data.get('transaction_id'),
                store_id=conv_data.get('store_id'),
                email=conv_data.get('email'),
                phone=conv_data.get('phone'),
                matched_visitor_id=visitor.id if visitor else None,
                match_confidence=match_confidence * 100,
                revenue=conv_data.get('revenue', 0),
                products=conv_data.get('products', []),
                occurred_at=conv_data.get('timestamp', datetime.utcnow())
            )
            
            # If matched, create conversion and run attribution
            if visitor:
                matched += 1
                
                # Create online conversion
                conversion = await self.track_conversion(
                    workspace_id=workspace_id,
                    visitor_id=visitor.id,
                    conversion_data={
                        'type': ConversionType.PURCHASE,
                        'name': 'Offline Purchase',
                        'revenue': conv_data.get('revenue', 0),
                        'product_id': conv_data.get('products', [{}])[0].get('id') if conv_data.get('products') else None,
                        'timestamp': conv_data.get('timestamp')
                    },
                    db=db
                )
                
                # Store attributed campaigns
                offline_conv.attributed_campaigns = conversion.attribution_results
            else:
                unmatched += 1
            
            total_revenue += conv_data.get('revenue', 0)
            db.add(offline_conv)
        
        await db.commit()
        
        return {
            'uploaded': len(conversions),
            'matched': matched,
            'unmatched': unmatched,
            'match_rate': (matched / len(conversions) * 100) if conversions else 0,
            'total_revenue': total_revenue,
            'recommendations': [
                "Collect email at point of sale for better matching" if matched < len(conversions) * 0.8 else None,
                "Enable loyalty program for deterministic matching",
                "Use QR codes or unique promo codes for tracking"
            ]
        }
    
    # Analytics & Reporting
    
    async def get_attribution_report(
        self,
        workspace_id: str,
        date_range: Tuple[datetime, datetime],
        attribution_model: Optional[AttributionModel] = None,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate comprehensive attribution report"""
        
        # Get conversions in date range
        result = await db.execute(
            select(Conversion).where(
                and_(
                    Conversion.workspace_id == workspace_id,
                    Conversion.converted_at >= date_range[0],
                    Conversion.converted_at <= date_range[1]
                )
            )
        )
        conversions = result.scalars().all()
        
        # Aggregate by channel
        channel_metrics = defaultdict(lambda: {
            'conversions': 0,
            'revenue': 0,
            'first_touch_conversions': 0,
            'last_touch_conversions': 0,
            'assisted_conversions': 0,
            'avg_touchpoints': [],
            'avg_days_to_convert': []
        })
        
        for conv in conversions:
            # Process attribution results
            for touchpoint_id, attribution in conv.attribution_results.items():
                # Get touchpoint details
                tp_result = await db.execute(
                    select(Touchpoint).where(Touchpoint.id == touchpoint_id)
                )
                touchpoint = tp_result.scalar_one_or_none()
                
                if touchpoint and touchpoint.channel:
                    metrics = channel_metrics[touchpoint.channel]
                    
                    # Attributed revenue
                    metrics['revenue'] += conv.revenue * attribution['weight']
                    
                    # Conversion counting
                    if attribution['weight'] > 0:
                        metrics['conversions'] += attribution['weight']
                    
                    # Position-based counting
                    if attribution['position'] == 1:
                        metrics['first_touch_conversions'] += 1
                    elif attribution['position'] == conv.touchpoints_count:
                        metrics['last_touch_conversions'] += 1
                    else:
                        metrics['assisted_conversions'] += 1
                    
                    metrics['avg_touchpoints'].append(conv.touchpoints_count)
                    metrics['avg_days_to_convert'].append(
                        conv.time_to_convert / 86400 if conv.time_to_convert else 0
                    )
        
        # Calculate averages and format results
        report = {
            'date_range': {
                'start': date_range[0].isoformat(),
                'end': date_range[1].isoformat()
            },
            'summary': {
                'total_conversions': len(conversions),
                'total_revenue': sum(c.revenue for c in conversions),
                'avg_touchpoints': sum(c.touchpoints_count for c in conversions) / len(conversions) if conversions else 0,
                'channels_involved': len(channel_metrics)
            },
            'channel_performance': {}
        }
        
        for channel, metrics in channel_metrics.items():
            report['channel_performance'][channel] = {
                'conversions': round(metrics['conversions'], 2),
                'revenue': round(metrics['revenue'], 2),
                'roi': self._calculate_channel_roi(channel, metrics['revenue']),
                'first_touch_conversions': metrics['first_touch_conversions'],
                'last_touch_conversions': metrics['last_touch_conversions'],
                'assisted_conversions': metrics['assisted_conversions'],
                'avg_touchpoints': sum(metrics['avg_touchpoints']) / len(metrics['avg_touchpoints']) if metrics['avg_touchpoints'] else 0,
                'avg_days_to_convert': sum(metrics['avg_days_to_convert']) / len(metrics['avg_days_to_convert']) if metrics['avg_days_to_convert'] else 0
            }
        
        # Add AI insights
        report['insights'] = await self._generate_attribution_insights(
            channel_metrics,
            conversions
        )
        
        return report
    
    # Helper methods
    
    def _generate_visitor_id(self, data: Dict[str, Any]) -> str:
        """Generate unique visitor ID"""
        
        # Use email if available
        if data.get('email'):
            return hashlib.sha256(data['email'].encode()).hexdigest()[:16]
        
        # Use device ID
        if data.get('device_id'):
            return hashlib.sha256(data['device_id'].encode()).hexdigest()[:16]
        
        # Generate random
        return str(uuid.uuid4())
    
    async def _calculate_engagement_score(self, visitor: Visitor) -> float:
        """Calculate visitor engagement score"""
        
        score = 0.0
        
        # Recency (max 30 points)
        if visitor.last_seen_at:
            days_since_visit = (datetime.utcnow() - visitor.last_seen_at).days
            recency_score = max(0, 30 - days_since_visit)
            score += recency_score
        
        # Frequency (max 30 points)
        frequency_score = min(30, visitor.total_sessions * 2)
        score += frequency_score
        
        # Depth (max 40 points)
        depth_score = min(40, visitor.total_pageviews * 0.5 + visitor.total_events * 2)
        score += depth_score
        
        return min(100, score)
    
    async def _predict_propensity(self, visitor: Visitor, db: AsyncSession) -> float:
        """Predict visitor's propensity to convert"""
        
        # Get visitor's touchpoints
        result = await db.execute(
            select(Touchpoint)
            .where(Touchpoint.visitor_id == visitor.id)
            .order_by(Touchpoint.occurred_at.desc())
            .limit(10)
        )
        recent_touchpoints = result.scalars().all()
        
        # Base propensity
        propensity = 20.0
        
        # Engagement signals
        if visitor.engagement_score > 70:
            propensity += 30
        elif visitor.engagement_score > 40:
            propensity += 15
        
        # High-intent touchpoints
        high_intent_pages = ['pricing', 'demo', 'contact', 'trial']
        for tp in recent_touchpoints:
            if tp.page_url and any(page in tp.page_url.lower() for page in high_intent_pages):
                propensity += 10
                break
        
        # Email provided
        if visitor.email:
            propensity += 20
        
        # Multiple sessions
        if visitor.total_sessions > 3:
            propensity += 15
        
        return min(100, propensity)
    
    async def _get_visitor_touchpoints(
        self,
        visitor_id: str,
        lookback_days: int,
        db: AsyncSession
    ) -> List[Touchpoint]:
        """Get visitor touchpoints within lookback window"""
        
        cutoff_date = datetime.utcnow() - timedelta(days=lookback_days)
        
        result = await db.execute(
            select(Touchpoint)
            .where(
                and_(
                    Touchpoint.visitor_id == visitor_id,
                    Touchpoint.occurred_at >= cutoff_date
                )
            )
            .order_by(Touchpoint.occurred_at)
        )
        
        return result.scalars().all()
    
    async def _get_attribution_rule(
        self,
        workspace_id: str,
        db: AsyncSession
    ) -> AttributionRule:
        """Get active attribution rule for workspace"""
        
        result = await db.execute(
            select(AttributionRule).where(
                and_(
                    AttributionRule.workspace_id == workspace_id,
                    AttributionRule.is_active == True,
                    AttributionRule.is_default == True
                )
            )
        )
        rule = result.scalar_one_or_none()
        
        if not rule:
            # Create default data-driven rule
            rule = AttributionRule(
                workspace_id=workspace_id,
                name="Default Data-Driven Attribution",
                model_type=AttributionModel.DATA_DRIVEN,
                is_active=True,
                is_default=True
            )
            db.add(rule)
            await db.commit()
        
        return rule
    
    def _calculate_channel_roi(self, channel: str, revenue: float) -> float:
        """Calculate ROI for a channel (simplified)"""
        
        # In production, would look up actual channel costs
        estimated_costs = {
            'paid_search': revenue * 0.2,
            'social_paid': revenue * 0.15,
            'display': revenue * 0.1,
            'email': revenue * 0.02,
            'organic': 0
        }
        
        cost = estimated_costs.get(channel, revenue * 0.1)
        if cost > 0:
            return ((revenue - cost) / cost) * 100
        return float('inf') if revenue > 0 else 0
    
    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number for matching"""
        
        # Remove all non-digits
        return ''.join(filter(str.isdigit, phone))
    
    async def _calculate_intent_score(
        self,
        touchpoint_data: Dict[str, Any],
        visitor_id: str,
        db: AsyncSession
    ) -> float:
        """Calculate intent score for touchpoint"""
        
        score = 0.0
        
        # Page-based scoring
        high_intent_pages = {
            'pricing': 30,
            'demo': 40,
            'contact': 35,
            'trial': 45,
            'features': 20,
            'case-study': 25
        }
        
        page_url = touchpoint_data.get('url', '').lower()
        for keyword, points in high_intent_pages.items():
            if keyword in page_url:
                score += points
                break
        
        # Duration-based scoring
        duration = touchpoint_data.get('duration', 0)
        if duration > 180:  # 3+ minutes
            score += 20
        elif duration > 60:  # 1+ minute
            score += 10
        
        # Return visitor bonus
        result = await db.execute(
            select(func.count()).select_from(Touchpoint)
            .where(Touchpoint.visitor_id == visitor_id)
        )
        visit_count = result.scalar()
        
        if visit_count > 1:
            score += 15
        
        return min(100, score)
    
    async def _predict_ltv(
        self,
        visitor_id: str,
        conversion: Conversion,
        db: AsyncSession
    ) -> float:
        """Predict customer lifetime value"""
        
        # Get visitor
        result = await db.execute(
            select(Visitor).where(Visitor.id == visitor_id)
        )
        visitor = result.scalar_one_or_none()
        
        if not visitor:
            return conversion.revenue
        
        # Base LTV on current value
        base_ltv = visitor.lifetime_value
        
        # Industry multipliers
        if conversion.conversion_type == ConversionType.SUBSCRIPTION:
            # Subscription has recurring revenue
            return base_ltv * 12  # Assume 12 month average retention
        elif conversion.conversion_type == ConversionType.PURCHASE:
            # One-time purchase - predict repeat rate
            if visitor.total_sessions > 5:
                return base_ltv * 2.5  # Engaged visitor likely to return
            return base_ltv * 1.5
        
        return base_ltv * 1.3  # Default multiplier
    
    async def _identify_cross_sell(
        self,
        visitor_id: str,
        conversion_data: Dict[str, Any],
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Identify cross-sell opportunities"""
        
        opportunities = []
        
        # Product-based recommendations
        product = conversion_data.get('product_name', '')
        
        # Simple rule-based cross-sell (in production, use ML)
        cross_sell_map = {
            'starter': ['professional', 'training'],
            'professional': ['enterprise', 'support'],
            'training': ['certification', 'advanced']
        }
        
        for key, values in cross_sell_map.items():
            if key in product.lower():
                for value in values:
                    opportunities.append({
                        'product': value,
                        'confidence': 0.7,
                        'reason': f"Common upgrade path from {key}"
                    })
        
        return opportunities[:3]  # Top 3 opportunities
    
    async def _update_customer_journey(
        self,
        visitor_id: str,
        conversion: Conversion,
        touchpoints: List[Touchpoint],
        db: AsyncSession
    ) -> None:
        """Update or create customer journey record"""
        
        # Get existing journey
        result = await db.execute(
            select(CustomerJourney).where(
                and_(
                    CustomerJourney.visitor_id == visitor_id,
                    CustomerJourney.is_active == True
                )
            )
        )
        journey = result.scalar_one_or_none()
        
        if not journey:
            journey = CustomerJourney(
                visitor_id=visitor_id,
                workspace_id=conversion.workspace_id,
                journey_stage='decision',  # They converted
                total_touchpoints=len(touchpoints),
                total_conversions=1,
                total_revenue=conversion.revenue,
                is_active=True
            )
            db.add(journey)
        else:
            journey.total_conversions += 1
            journey.total_revenue += conversion.revenue
            journey.journey_stage = 'retention'  # Move to retention after conversion
        
        # Update journey metrics
        if touchpoints:
            journey.channels_touched = list(set(tp.channel for tp in touchpoints if tp.channel))
            
            # Calculate journey duration
            first_touch = min(touchpoints, key=lambda t: t.occurred_at)
            last_touch = max(touchpoints, key=lambda t: t.occurred_at)
            journey.journey_duration = (last_touch.occurred_at - first_touch.occurred_at).days
        
        journey.last_activity_at = datetime.utcnow()
        
        # AI insights
        journey.predicted_next_action = {
            'action': 'upsell' if journey.total_conversions > 1 else 'nurture',
            'timeframe': '30 days',
            'confidence': 0.75
        }
    
    async def _calculate_match_confidence(
        self,
        candidate: Visitor,
        visitor_data: Dict[str, Any]
    ) -> float:
        """Calculate confidence score for visitor matching"""
        
        confidence = 0.0
        
        # IP match
        if visitor_data.get('ip') in candidate.ip_addresses:
            confidence += 0.3
        
        # Location match
        if visitor_data.get('location') == candidate.location:
            confidence += 0.2
        
        # Device type match
        if visitor_data.get('device_type'):
            # Would need to check device types from touchpoints
            confidence += 0.1
        
        # Behavioral similarity
        # In production, would use more sophisticated matching
        confidence += 0.2
        
        return confidence
    
    async def _generate_attribution_insights(
        self,
        channel_metrics: Dict[str, Any],
        conversions: List[Conversion]
    ) -> List[str]:
        """Generate insights from attribution data"""
        
        insights = []
        
        # Find most valuable channels
        channels_by_revenue = sorted(
            channel_metrics.items(),
            key=lambda x: x[1]['revenue'],
            reverse=True
        )
        
        if channels_by_revenue:
            top_channel = channels_by_revenue[0][0]
            insights.append(
                f"{top_channel} drives the most revenue with "
                f"${channels_by_revenue[0][1]['revenue']:.0f}"
            )
        
        # Find best first-touch channels
        first_touch_channels = sorted(
            channel_metrics.items(),
            key=lambda x: x[1]['first_touch_conversions'],
            reverse=True
        )
        
        if first_touch_channels and first_touch_channels[0][1]['first_touch_conversions'] > 0:
            insights.append(
                f"{first_touch_channels[0][0]} is the best awareness channel with "
                f"{first_touch_channels[0][1]['first_touch_conversions']} first touches"
            )
        
        # Multi-touch insights
        avg_touchpoints = sum(c.touchpoints_count for c in conversions) / len(conversions) if conversions else 0
        if avg_touchpoints > 5:
            insights.append(
                f"Complex buyer journey with {avg_touchpoints:.1f} average touchpoints. "
                "Consider nurture campaigns to guide prospects."
            )
        
        return insights
    
    async def _predict_next_action(
        self,
        visitor: Visitor,
        touchpoints: List[Touchpoint]
    ) -> Dict[str, Any]:
        """Predict visitor's next likely action"""
        
        # Recent behavior analysis
        recent_pages = []
        if touchpoints:
            recent_tps = sorted(touchpoints, key=lambda t: t.occurred_at, reverse=True)[:5]
            recent_pages = [tp.page_url for tp in recent_tps if tp.page_url]
        
        # Simple prediction logic (in production, use ML)
        if any('pricing' in page for page in recent_pages):
            return {
                'action': 'request_demo',
                'confidence': 0.75,
                'timeframe': '7 days',
                'recommendation': 'Send demo invitation email'
            }
        elif any('blog' in page for page in recent_pages):
            return {
                'action': 'content_download',
                'confidence': 0.65,
                'timeframe': '14 days',
                'recommendation': 'Offer relevant whitepaper'
            }
        else:
            return {
                'action': 'return_visit',
                'confidence': 0.5,
                'timeframe': '30 days',
                'recommendation': 'Retargeting campaign'
            }
    
    async def _identify_journey_optimizations(
        self,
        touchpoints: List[Touchpoint],
        conversions: List[Conversion]
    ) -> List[Dict[str, str]]:
        """Identify opportunities to optimize the customer journey"""
        
        optimizations = []
        
        # Check for drop-off patterns
        if len(touchpoints) > 10 and len(conversions) == 0:
            optimizations.append({
                'issue': 'High engagement without conversion',
                'recommendation': 'Simplify conversion process or offer incentive',
                'priority': 'high'
            })
        
        # Check for channel gaps
        channels_used = set(tp.channel for tp in touchpoints if tp.channel)
        recommended_channels = {'email', 'paid_search', 'organic', 'social'}
        missing_channels = recommended_channels - channels_used
        
        if missing_channels:
            optimizations.append({
                'issue': f"Not using channels: {', '.join(missing_channels)}",
                'recommendation': f"Test {list(missing_channels)[0]} to expand reach",
                'priority': 'medium'
            })
        
        # Check for mobile optimization
        mobile_touchpoints = [tp for tp in touchpoints if tp.device_type == 'mobile']
        if len(mobile_touchpoints) > len(touchpoints) * 0.5:
            optimizations.append({
                'issue': 'High mobile traffic',
                'recommendation': 'Ensure mobile-optimized conversion flow',
                'priority': 'high'
            })
        
        return optimizations