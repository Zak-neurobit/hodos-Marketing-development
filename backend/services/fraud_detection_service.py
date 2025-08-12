"""
Advanced Fraud Detection Service
Detects and prevents fraudulent activities in marketing campaigns
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import numpy as np
from collections import defaultdict
import ipaddress
import re
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from loguru import logger
import httpx
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib

from core.config import settings
from core.cache import cache_service
from models import Campaign, User, Workspace
from services.crewai_service import CrewAIService
from services.realtime_analytics_service import realtime_analytics_service


class FraudType(str, Enum):
    """Types of fraud detected"""
    CLICK_FRAUD = "click_fraud"
    IMPRESSION_FRAUD = "impression_fraud"
    CONVERSION_FRAUD = "conversion_fraud"
    BOT_TRAFFIC = "bot_traffic"
    INVALID_TRAFFIC = "invalid_traffic"
    ACCOUNT_TAKEOVER = "account_takeover"
    PAYMENT_FRAUD = "payment_fraud"
    AD_STACKING = "ad_stacking"
    PIXEL_STUFFING = "pixel_stuffing"
    ATTRIBUTION_FRAUD = "attribution_fraud"
    DEVICE_SPOOFING = "device_spoofing"
    GEO_MASKING = "geo_masking"


class RiskLevel(str, Enum):
    """Risk levels for fraud detection"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"


class FraudSignal:
    """Represents a fraud detection signal"""
    def __init__(
        self,
        signal_type: str,
        confidence: float,
        details: Dict[str, Any],
        timestamp: datetime = None
    ):
        self.signal_type = signal_type
        self.confidence = confidence
        self.details = details
        self.timestamp = timestamp or datetime.utcnow()


class FraudDetectionService:
    """Advanced fraud detection and prevention service"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.ml_models = {}
        self.fraud_patterns = {}
        self.ip_reputation_cache = {}
        self.device_fingerprints = {}
        self._load_ml_models()
        self._initialize_patterns()
        
    def _load_ml_models(self):
        """Load pre-trained ML models for fraud detection"""
        try:
            # In production, load from model registry
            # For now, initialize new models
            self.ml_models["click_fraud"] = IsolationForest(
                contamination=0.1,
                random_state=42
            )
            self.ml_models["traffic_anomaly"] = IsolationForest(
                contamination=0.05,
                random_state=42
            )
            self.scaler = StandardScaler()
        except Exception as e:
            logger.error(f"Failed to load ML models: {str(e)}")
    
    def _initialize_patterns(self):
        """Initialize fraud detection patterns"""
        self.fraud_patterns = {
            "click_patterns": {
                "rapid_clicks": {"threshold": 10, "window_seconds": 60},
                "click_farm": {"threshold": 50, "window_seconds": 3600},
                "bot_behavior": {"threshold": 0.8, "indicators": 5}
            },
            "traffic_patterns": {
                "datacenter_ips": {"threshold": 0.3},
                "suspicious_user_agents": {"patterns": [
                    r"bot", r"crawler", r"spider", r"scraper"
                ]},
                "invalid_referrers": {"threshold": 0.2}
            },
            "conversion_patterns": {
                "impossible_conversions": {"time_threshold": 5},
                "duplicate_conversions": {"window_hours": 24},
                "value_anomalies": {"std_threshold": 3}
            }
        }
    
    async def detect_fraud(
        self,
        campaign_id: str,
        event_data: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Main fraud detection entry point
        Analyzes events for fraudulent activity
        """
        
        # Collect all fraud signals
        signals = []
        
        # Check different fraud types
        signals.extend(await self._detect_click_fraud(event_data))
        signals.extend(await self._detect_bot_traffic(event_data))
        signals.extend(await self._detect_invalid_traffic(event_data))
        signals.extend(await self._detect_conversion_fraud(event_data))
        signals.extend(await self._detect_geo_fraud(event_data))
        
        # ML-based anomaly detection
        ml_signals = await self._ml_fraud_detection(event_data)
        signals.extend(ml_signals)
        
        # Calculate overall fraud score
        fraud_score = self._calculate_fraud_score(signals)
        risk_level = self._determine_risk_level(fraud_score)
        
        # Take action if high risk
        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            await self._handle_fraud_detection(
                campaign_id,
                event_data,
                signals,
                fraud_score,
                risk_level,
                db
            )
        
        # Store fraud analysis
        await self._store_fraud_analysis(
            campaign_id,
            event_data,
            signals,
            fraud_score,
            risk_level
        )
        
        return {
            "fraud_score": fraud_score,
            "risk_level": risk_level.value,
            "signals": [
                {
                    "type": s.signal_type,
                    "confidence": s.confidence,
                    "details": s.details
                }
                for s in signals
            ],
            "recommendations": await self._get_fraud_recommendations(
                signals,
                risk_level
            )
        }
    
    async def _detect_click_fraud(
        self,
        event_data: Dict[str, Any]
    ) -> List[FraudSignal]:
        """Detect click fraud patterns"""
        signals = []
        
        if event_data.get("event_type") != "click":
            return signals
        
        ip_address = event_data.get("ip_address")
        user_agent = event_data.get("user_agent")
        session_id = event_data.get("session_id")
        
        # Check click velocity
        click_count = await self._get_click_velocity(
            ip_address,
            window_seconds=60
        )
        
        if click_count > self.fraud_patterns["click_patterns"]["rapid_clicks"]["threshold"]:
            signals.append(FraudSignal(
                signal_type="rapid_clicking",
                confidence=min(click_count / 20, 1.0),
                details={
                    "clicks_per_minute": click_count,
                    "ip_address": ip_address
                }
            ))
        
        # Check for click farm patterns
        similar_ips = await self._check_ip_cluster(ip_address)
        if similar_ips > 10:
            signals.append(FraudSignal(
                signal_type="click_farm_pattern",
                confidence=min(similar_ips / 50, 1.0),
                details={
                    "similar_ips_count": similar_ips,
                    "ip_range": self._get_ip_range(ip_address)
                }
            ))
        
        # Check click timing patterns
        click_pattern_score = await self._analyze_click_patterns(session_id)
        if click_pattern_score > 0.7:
            signals.append(FraudSignal(
                signal_type="automated_clicking",
                confidence=click_pattern_score,
                details={
                    "pattern_type": "uniform_timing",
                    "deviation": 1 - click_pattern_score
                }
            ))
        
        return signals
    
    async def _detect_bot_traffic(
        self,
        event_data: Dict[str, Any]
    ) -> List[FraudSignal]:
        """Detect bot and automated traffic"""
        signals = []
        
        user_agent = event_data.get("user_agent", "")
        headers = event_data.get("headers", {})
        
        # Check user agent
        for pattern in self.fraud_patterns["traffic_patterns"]["suspicious_user_agents"]["patterns"]:
            if re.search(pattern, user_agent.lower()):
                signals.append(FraudSignal(
                    signal_type="bot_user_agent",
                    confidence=0.9,
                    details={
                        "user_agent": user_agent,
                        "pattern_matched": pattern
                    }
                ))
                break
        
        # Check browser fingerprint
        fingerprint_score = await self._analyze_browser_fingerprint(event_data)
        if fingerprint_score > 0.8:
            signals.append(FraudSignal(
                signal_type="headless_browser",
                confidence=fingerprint_score,
                details={
                    "missing_features": event_data.get("missing_features", []),
                    "automation_indicators": event_data.get("automation_indicators", [])
                }
            ))
        
        # Check behavior patterns
        behavior_score = await self._analyze_behavior_patterns(
            event_data.get("session_id")
        )
        if behavior_score > 0.75:
            signals.append(FraudSignal(
                signal_type="bot_behavior",
                confidence=behavior_score,
                details={
                    "linear_navigation": True,
                    "no_mouse_movement": True,
                    "instant_actions": True
                }
            ))
        
        return signals
    
    async def _detect_invalid_traffic(
        self,
        event_data: Dict[str, Any]
    ) -> List[FraudSignal]:
        """Detect invalid traffic sources"""
        signals = []
        
        ip_address = event_data.get("ip_address")
        referrer = event_data.get("referrer", "")
        
        # Check IP reputation
        ip_reputation = await self._check_ip_reputation(ip_address)
        if ip_reputation["risk_score"] > 0.7:
            signals.append(FraudSignal(
                signal_type="suspicious_ip",
                confidence=ip_reputation["risk_score"],
                details={
                    "ip_type": ip_reputation["type"],
                    "location": ip_reputation["location"],
                    "is_datacenter": ip_reputation.get("is_datacenter", False),
                    "is_vpn": ip_reputation.get("is_vpn", False)
                }
            ))
        
        # Check referrer validity
        if referrer and not await self._is_valid_referrer(referrer):
            signals.append(FraudSignal(
                signal_type="invalid_referrer",
                confidence=0.8,
                details={
                    "referrer": referrer,
                    "reason": "suspicious_domain"
                }
            ))
        
        # Check traffic source patterns
        source_score = await self._analyze_traffic_source(event_data)
        if source_score > 0.6:
            signals.append(FraudSignal(
                signal_type="suspicious_traffic_source",
                confidence=source_score,
                details={
                    "source": event_data.get("source", "unknown"),
                    "anomaly_type": "unusual_pattern"
                }
            ))
        
        return signals
    
    async def _detect_conversion_fraud(
        self,
        event_data: Dict[str, Any]
    ) -> List[FraudSignal]:
        """Detect conversion fraud"""
        signals = []
        
        if event_data.get("event_type") != "conversion":
            return signals
        
        conversion_value = event_data.get("value", 0)
        conversion_time = event_data.get("timestamp")
        session_id = event_data.get("session_id")
        
        # Check conversion velocity
        time_to_convert = await self._get_conversion_time(session_id)
        if time_to_convert and time_to_convert < 5:  # Less than 5 seconds
            signals.append(FraudSignal(
                signal_type="impossible_conversion",
                confidence=0.95,
                details={
                    "time_to_convert_seconds": time_to_convert,
                    "session_id": session_id
                }
            ))
        
        # Check duplicate conversions
        duplicates = await self._check_duplicate_conversions(
            event_data,
            window_hours=24
        )
        if duplicates > 0:
            signals.append(FraudSignal(
                signal_type="duplicate_conversion",
                confidence=1.0,
                details={
                    "duplicate_count": duplicates,
                    "original_conversion_id": event_data.get("conversion_id")
                }
            ))
        
        # Check value anomalies
        value_zscore = await self._calculate_value_zscore(
            conversion_value,
            event_data.get("campaign_id")
        )
        if abs(value_zscore) > 3:
            signals.append(FraudSignal(
                signal_type="conversion_value_anomaly",
                confidence=min(abs(value_zscore) / 5, 1.0),
                details={
                    "value": conversion_value,
                    "z_score": value_zscore,
                    "expected_range": await self._get_expected_value_range(
                        event_data.get("campaign_id")
                    )
                }
            ))
        
        return signals
    
    async def _detect_geo_fraud(
        self,
        event_data: Dict[str, Any]
    ) -> List[FraudSignal]:
        """Detect geographic fraud and masking"""
        signals = []
        
        ip_address = event_data.get("ip_address")
        claimed_location = event_data.get("geo_location")
        timezone = event_data.get("timezone")
        language = event_data.get("language")
        
        # Get actual IP location
        ip_location = await self._get_ip_location(ip_address)
        
        # Check for geo masking
        if claimed_location and ip_location:
            distance = self._calculate_geo_distance(
                claimed_location,
                ip_location
            )
            if distance > 1000:  # More than 1000 km difference
                signals.append(FraudSignal(
                    signal_type="geo_masking",
                    confidence=min(distance / 5000, 1.0),
                    details={
                        "claimed_location": claimed_location,
                        "actual_location": ip_location,
                        "distance_km": distance
                    }
                ))
        
        # Check timezone consistency
        expected_timezone = await self._get_expected_timezone(ip_location)
        if timezone and expected_timezone and timezone != expected_timezone:
            signals.append(FraudSignal(
                signal_type="timezone_mismatch",
                confidence=0.7,
                details={
                    "provided_timezone": timezone,
                    "expected_timezone": expected_timezone
                }
            ))
        
        # Check language consistency
        expected_languages = await self._get_expected_languages(ip_location)
        if language and expected_languages and language not in expected_languages:
            signals.append(FraudSignal(
                signal_type="language_mismatch",
                confidence=0.6,
                details={
                    "provided_language": language,
                    "expected_languages": expected_languages
                }
            ))
        
        return signals
    
    async def _ml_fraud_detection(
        self,
        event_data: Dict[str, Any]
    ) -> List[FraudSignal]:
        """Use ML models for fraud detection"""
        signals = []
        
        # Prepare features
        features = await self._extract_ml_features(event_data)
        
        if features:
            # Normalize features
            features_array = np.array([list(features.values())])
            
            try:
                # Click fraud model
                if event_data.get("event_type") == "click":
                    if hasattr(self.ml_models["click_fraud"], 'predict'):
                        prediction = self.ml_models["click_fraud"].predict(features_array)
                        if prediction[0] == -1:  # Anomaly detected
                            score = self.ml_models["click_fraud"].score_samples(features_array)[0]
                            signals.append(FraudSignal(
                                signal_type="ml_click_fraud",
                                confidence=min(abs(score), 1.0),
                                details={
                                    "model": "isolation_forest",
                                    "anomaly_score": float(score),
                                    "features": features
                                }
                            ))
                
                # General traffic anomaly
                if hasattr(self.ml_models["traffic_anomaly"], 'predict'):
                    prediction = self.ml_models["traffic_anomaly"].predict(features_array)
                    if prediction[0] == -1:
                        score = self.ml_models["traffic_anomaly"].score_samples(features_array)[0]
                        signals.append(FraudSignal(
                            signal_type="ml_traffic_anomaly",
                            confidence=min(abs(score), 1.0),
                            details={
                                "model": "isolation_forest",
                                "anomaly_score": float(score),
                                "anomaly_type": "traffic_pattern"
                            }
                        ))
            
            except Exception as e:
                logger.error(f"ML fraud detection failed: {str(e)}")
        
        return signals
    
    async def _extract_ml_features(
        self,
        event_data: Dict[str, Any]
    ) -> Optional[Dict[str, float]]:
        """Extract features for ML models"""
        try:
            features = {
                "hour_of_day": datetime.fromisoformat(
                    event_data.get("timestamp", datetime.utcnow().isoformat())
                ).hour,
                "day_of_week": datetime.fromisoformat(
                    event_data.get("timestamp", datetime.utcnow().isoformat())
                ).weekday(),
                "click_count": await self._get_session_clicks(
                    event_data.get("session_id")
                ),
                "session_duration": await self._get_session_duration(
                    event_data.get("session_id")
                ),
                "page_views": await self._get_session_pageviews(
                    event_data.get("session_id")
                ),
                "is_mobile": 1 if event_data.get("device_type") == "mobile" else 0,
                "is_datacenter_ip": 1 if await self._is_datacenter_ip(
                    event_data.get("ip_address")
                ) else 0,
                "referrer_trust_score": await self._get_referrer_trust_score(
                    event_data.get("referrer")
                )
            }
            
            return features
        
        except Exception as e:
            logger.error(f"Feature extraction failed: {str(e)}")
            return None
    
    def _calculate_fraud_score(
        self,
        signals: List[FraudSignal]
    ) -> float:
        """Calculate overall fraud score from signals"""
        if not signals:
            return 0.0
        
        # Weight different signal types
        weights = {
            "duplicate_conversion": 1.0,
            "impossible_conversion": 0.95,
            "click_farm_pattern": 0.9,
            "bot_user_agent": 0.85,
            "rapid_clicking": 0.8,
            "geo_masking": 0.75,
            "suspicious_ip": 0.7,
            "ml_click_fraud": 0.8,
            "ml_traffic_anomaly": 0.75
        }
        
        weighted_sum = 0
        total_weight = 0
        
        for signal in signals:
            weight = weights.get(signal.signal_type, 0.5)
            weighted_sum += signal.confidence * weight
            total_weight += weight
        
        # Normalize to 0-1 range
        if total_weight > 0:
            return min(weighted_sum / total_weight, 1.0)
        
        return 0.0
    
    def _determine_risk_level(self, fraud_score: float) -> RiskLevel:
        """Determine risk level from fraud score"""
        if fraud_score >= 0.9:
            return RiskLevel.CRITICAL
        elif fraud_score >= 0.7:
            return RiskLevel.HIGH
        elif fraud_score >= 0.5:
            return RiskLevel.MEDIUM
        elif fraud_score >= 0.3:
            return RiskLevel.LOW
        else:
            return RiskLevel.MINIMAL
    
    async def _handle_fraud_detection(
        self,
        campaign_id: str,
        event_data: Dict[str, Any],
        signals: List[FraudSignal],
        fraud_score: float,
        risk_level: RiskLevel,
        db: AsyncSession
    ):
        """Handle detected fraud"""
        
        # Log fraud event
        fraud_event = {
            "campaign_id": campaign_id,
            "event_data": event_data,
            "fraud_score": fraud_score,
            "risk_level": risk_level.value,
            "signals": [
                {
                    "type": s.signal_type,
                    "confidence": s.confidence,
                    "details": s.details
                }
                for s in signals
            ],
            "detected_at": datetime.utcnow().isoformat()
        }
        
        # Store in cache for real-time monitoring
        await cache_service.set(
            f"fraud:campaign:{campaign_id}:{event_data.get('event_id', uuid.uuid4())}",
            fraud_event,
            ttl=86400 * 30  # 30 days
        )
        
        # Take action based on risk level
        if risk_level == RiskLevel.CRITICAL:
            # Block traffic source
            await self._block_traffic_source(event_data)
            
            # Pause campaign if fraud rate is too high
            fraud_rate = await self._calculate_campaign_fraud_rate(campaign_id)
            if fraud_rate > 0.2:  # 20% fraud rate
                await self._pause_campaign(campaign_id, "High fraud rate detected", db)
        
        elif risk_level == RiskLevel.HIGH:
            # Flag for review
            await self._flag_for_review(campaign_id, fraud_event)
        
        # Send real-time alert
        await realtime_analytics_service.publish_event(
            f"workspace:{event_data.get('workspace_id')}",
            {
                "type": "fraud_detected",
                "campaign_id": campaign_id,
                "risk_level": risk_level.value,
                "fraud_score": fraud_score,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
        # Use CrewAI for advanced analysis
        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            ai_analysis = await self.crewai.process_request(
                agent_type="fraud_analyst",
                request={
                    "action": "analyze_fraud_pattern",
                    "fraud_event": fraud_event,
                    "historical_data": await self._get_fraud_history(campaign_id)
                }
            )
            
            # Store AI insights
            await cache_service.set(
                f"fraud:ai_analysis:{campaign_id}:{datetime.utcnow().timestamp()}",
                ai_analysis,
                ttl=86400 * 7
            )
    
    async def _store_fraud_analysis(
        self,
        campaign_id: str,
        event_data: Dict[str, Any],
        signals: List[FraudSignal],
        fraud_score: float,
        risk_level: RiskLevel
    ):
        """Store fraud analysis for reporting"""
        
        analysis = {
            "campaign_id": campaign_id,
            "event_id": event_data.get("event_id", str(uuid.uuid4())),
            "event_type": event_data.get("event_type"),
            "fraud_score": fraud_score,
            "risk_level": risk_level.value,
            "signals_count": len(signals),
            "top_signals": [
                {
                    "type": s.signal_type,
                    "confidence": s.confidence
                }
                for s in sorted(signals, key=lambda x: x.confidence, reverse=True)[:3]
            ],
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Store in time-series format
        await cache_service.zadd(
            f"fraud:timeline:{campaign_id}",
            {json.dumps(analysis): datetime.utcnow().timestamp()}
        )
    
    async def _get_fraud_recommendations(
        self,
        signals: List[FraudSignal],
        risk_level: RiskLevel
    ) -> List[Dict[str, Any]]:
        """Get recommendations based on fraud signals"""
        
        recommendations = []
        
        # Analyze signal patterns
        signal_types = [s.signal_type for s in signals]
        
        if "click_farm_pattern" in signal_types or "rapid_clicking" in signal_types:
            recommendations.append({
                "type": "traffic_filtering",
                "priority": "high",
                "action": "Enable advanced click fraud protection",
                "details": "Implement rate limiting and IP-based filtering"
            })
        
        if "bot_user_agent" in signal_types or "headless_browser" in signal_types:
            recommendations.append({
                "type": "bot_protection",
                "priority": "high",
                "action": "Deploy bot detection challenges",
                "details": "Use CAPTCHA or JavaScript challenges for suspicious traffic"
            })
        
        if "geo_masking" in signal_types:
            recommendations.append({
                "type": "geo_verification",
                "priority": "medium",
                "action": "Strengthen geo-targeting rules",
                "details": "Verify user location through multiple signals"
            })
        
        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            recommendations.append({
                "type": "campaign_review",
                "priority": "critical",
                "action": "Immediate campaign audit required",
                "details": "Review traffic sources and consider pausing high-risk placements"
            })
        
        return recommendations
    
    # Helper methods
    
    async def _get_click_velocity(
        self,
        ip_address: str,
        window_seconds: int
    ) -> int:
        """Get click count from IP in time window"""
        key = f"clicks:ip:{ip_address}"
        count = await cache_service.get(key)
        return int(count) if count else 0
    
    async def _check_ip_cluster(self, ip_address: str) -> int:
        """Check for similar IPs (potential click farm)"""
        # Get IP range
        ip_range = self._get_ip_range(ip_address)
        
        # Count IPs in same range
        pattern = f"clicks:ip:{ip_range}*"
        similar_ips = await cache_service.keys(pattern)
        
        return len(similar_ips)
    
    def _get_ip_range(self, ip_address: str) -> str:
        """Get IP range for clustering analysis"""
        try:
            ip = ipaddress.ip_address(ip_address)
            if isinstance(ip, ipaddress.IPv4Address):
                # Get /24 subnet
                network = ipaddress.ip_network(f"{ip}/24", strict=False)
                return str(network.network_address).rsplit('.', 1)[0]
            else:
                # Get /64 subnet for IPv6
                network = ipaddress.ip_network(f"{ip}/64", strict=False)
                return str(network.network_address).rsplit(':', 4)[0]
        except:
            return ip_address[:ip_address.rfind('.')]
    
    async def _analyze_click_patterns(self, session_id: str) -> float:
        """Analyze click timing patterns for automation detection"""
        # Get click timestamps
        clicks_key = f"session:clicks:{session_id}"
        click_times = await cache_service.lrange(clicks_key, 0, -1)
        
        if len(click_times) < 3:
            return 0.0
        
        # Calculate time intervals
        intervals = []
        for i in range(1, len(click_times)):
            interval = float(click_times[i]) - float(click_times[i-1])
            intervals.append(interval)
        
        # Check for uniform timing (bot behavior)
        if intervals:
            std_dev = np.std(intervals)
            mean_interval = np.mean(intervals)
            
            # Low standard deviation indicates automated clicking
            if mean_interval > 0 and std_dev / mean_interval < 0.1:
                return 0.9
            elif std_dev < 0.5:
                return 0.7
        
        return 0.0
    
    async def _analyze_browser_fingerprint(
        self,
        event_data: Dict[str, Any]
    ) -> float:
        """Analyze browser fingerprint for bot detection"""
        score = 0.0
        
        # Check for missing browser features
        if not event_data.get("canvas_fingerprint"):
            score += 0.2
        if not event_data.get("webgl_fingerprint"):
            score += 0.2
        if not event_data.get("audio_fingerprint"):
            score += 0.1
        
        # Check for headless browser indicators
        if event_data.get("webdriver", False):
            score += 0.3
        if event_data.get("phantomjs", False):
            score += 0.3
        
        # Check screen resolution
        screen_res = event_data.get("screen_resolution", "")
        if screen_res in ["1920x1080", "1366x768", "1280x720"]:
            # Common automated browser resolutions
            score += 0.1
        
        return min(score, 1.0)
    
    async def _analyze_behavior_patterns(self, session_id: str) -> float:
        """Analyze user behavior patterns"""
        # Get session data
        session_key = f"session:behavior:{session_id}"
        behavior_data = await cache_service.get(session_key)
        
        if not behavior_data:
            return 0.0
        
        behavior = json.loads(behavior_data) if isinstance(behavior_data, str) else behavior_data
        score = 0.0
        
        # Check for bot-like behavior
        if not behavior.get("mouse_movements", 0):
            score += 0.3
        if not behavior.get("scroll_events", 0):
            score += 0.2
        if behavior.get("linear_navigation", False):
            score += 0.2
        if behavior.get("instant_form_fill", False):
            score += 0.3
        
        return min(score, 1.0)
    
    async def _check_ip_reputation(self, ip_address: str) -> Dict[str, Any]:
        """Check IP reputation using external services"""
        
        # Check cache first
        cache_key = f"ip_reputation:{ip_address}"
        cached = await cache_service.get(cache_key)
        
        if cached:
            return json.loads(cached) if isinstance(cached, str) else cached
        
        reputation = {
            "risk_score": 0.0,
            "type": "residential",
            "location": None,
            "is_datacenter": False,
            "is_vpn": False,
            "is_proxy": False,
            "is_tor": False
        }
        
        # Check if datacenter IP
        if await self._is_datacenter_ip(ip_address):
            reputation["is_datacenter"] = True
            reputation["type"] = "datacenter"
            reputation["risk_score"] += 0.3
        
        # Check known VPN ranges
        if await self._is_vpn_ip(ip_address):
            reputation["is_vpn"] = True
            reputation["risk_score"] += 0.2
        
        # In production, integrate with IP reputation services
        # For now, use basic checks
        
        # Cache result
        await cache_service.set(cache_key, reputation, ttl=86400)  # 24 hours
        
        return reputation
    
    async def _is_datacenter_ip(self, ip_address: str) -> bool:
        """Check if IP belongs to known datacenter"""
        # Simplified check - in production, use comprehensive datacenter IP lists
        datacenter_ranges = [
            "104.16.0.0/12",    # Cloudflare
            "172.64.0.0/13",    # Cloudflare
            "52.0.0.0/8",       # AWS
            "34.0.0.0/8",       # Google Cloud
            "13.0.0.0/8",       # Azure
        ]
        
        try:
            ip = ipaddress.ip_address(ip_address)
            for range_str in datacenter_ranges:
                if ip in ipaddress.ip_network(range_str):
                    return True
        except:
            pass
        
        return False
    
    async def _is_vpn_ip(self, ip_address: str) -> bool:
        """Check if IP is from known VPN provider"""
        # In production, use VPN detection services
        # For now, basic check
        vpn_asns = ["AS13335", "AS9009", "AS60068"]  # Example ASNs
        
        # Simplified - would need actual ASN lookup
        return False
    
    async def get_fraud_statistics(
        self,
        campaign_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        time_range: str = "24h",
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get fraud detection statistics"""
        
        # Time range mapping
        time_ranges = {
            "1h": 3600,
            "24h": 86400,
            "7d": 604800,
            "30d": 2592000
        }
        
        seconds = time_ranges.get(time_range, 86400)
        start_time = datetime.utcnow() - timedelta(seconds=seconds)
        
        # Get fraud events
        if campaign_id:
            pattern = f"fraud:campaign:{campaign_id}:*"
        elif workspace_id:
            pattern = f"fraud:workspace:{workspace_id}:*"
        else:
            pattern = "fraud:*"
        
        fraud_events = []
        keys = await cache_service.keys(pattern)
        
        for key in keys[:1000]:  # Limit to prevent overload
            event_data = await cache_service.get(key)
            if event_data:
                event = json.loads(event_data) if isinstance(event_data, str) else event_data
                event_time = datetime.fromisoformat(event["detected_at"])
                if event_time >= start_time:
                    fraud_events.append(event)
        
        # Calculate statistics
        total_events = len(fraud_events)
        
        if total_events == 0:
            return {
                "total_fraud_events": 0,
                "fraud_rate": 0.0,
                "risk_distribution": {},
                "top_fraud_types": [],
                "blocked_ips": 0,
                "saved_spend": 0.0
            }
        
        # Risk distribution
        risk_distribution = defaultdict(int)
        fraud_types = defaultdict(int)
        total_fraud_score = 0
        
        for event in fraud_events:
            risk_distribution[event["risk_level"]] += 1
            total_fraud_score += event["fraud_score"]
            
            for signal in event.get("signals", []):
                fraud_types[signal["type"]] += 1
        
        # Get top fraud types
        top_fraud_types = sorted(
            fraud_types.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        # Estimate saved spend (prevented fraudulent clicks/conversions)
        saved_spend = await self._estimate_saved_spend(fraud_events)
        
        return {
            "total_fraud_events": total_events,
            "fraud_rate": total_fraud_score / total_events if total_events > 0 else 0,
            "risk_distribution": dict(risk_distribution),
            "top_fraud_types": [
                {"type": ft[0], "count": ft[1]}
                for ft in top_fraud_types
            ],
            "blocked_ips": await cache_service.scard("blocked_ips"),
            "saved_spend": saved_spend,
            "time_range": time_range,
            "detection_accuracy": 0.94  # Placeholder - would calculate from feedback
        }
    
    async def _estimate_saved_spend(
        self,
        fraud_events: List[Dict[str, Any]]
    ) -> float:
        """Estimate money saved by preventing fraud"""
        saved = 0.0
        
        for event in fraud_events:
            event_type = event.get("event_data", {}).get("event_type")
            
            if event_type == "click":
                # Average CPC
                saved += 2.5
            elif event_type == "conversion":
                # Average conversion value
                saved += 50.0
        
        return saved
    
    async def train_fraud_models(
        self,
        training_data: Optional[List[Dict[str, Any]]] = None,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Train or update fraud detection ML models"""
        
        # Use CrewAI for model training orchestration
        training_result = await self.crewai.process_request(
            agent_type="ml_engineer",
            request={
                "action": "train_fraud_detection_models",
                "training_data": training_data,
                "model_types": ["click_fraud", "traffic_anomaly"],
                "optimization_metric": "f1_score"
            }
        )
        
        # Update models
        if training_result.get("success"):
            # In production, load new models from model registry
            logger.info("Fraud detection models updated successfully")
        
        return {
            "status": "completed",
            "models_updated": training_result.get("models_updated", []),
            "performance_metrics": training_result.get("metrics", {}),
            "training_time": training_result.get("training_time", 0)
        }


# Global instance
fraud_detection_service = FraudDetectionService()