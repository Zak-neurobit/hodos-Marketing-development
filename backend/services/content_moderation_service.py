"""
AI-Powered Content Moderation Service
Automatically reviews and filters inappropriate content
"""

import re
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import hashlib
import numpy as np
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_
from loguru import logger
import aiohttp
from transformers import pipeline
import torch

from core.config import settings
from core.cache import cache_service
from models import Campaign, Ad, AIContent, User
from services.crewai_service import CrewAIService


class ContentCategory(str, Enum):
    """Content categories for moderation"""
    SAFE = "safe"
    VIOLENCE = "violence"
    HATE_SPEECH = "hate_speech"
    ADULT = "adult"
    SPAM = "spam"
    MISLEADING = "misleading"
    COPYRIGHT = "copyright"
    TRADEMARK = "trademark"
    PROHIBITED = "prohibited"
    REVIEW_REQUIRED = "review_required"


class ModerationAction(str, Enum):
    """Actions to take on moderated content"""
    APPROVE = "approve"
    REJECT = "reject"
    FLAG_FOR_REVIEW = "flag_for_review"
    MODIFY = "modify"
    WARN = "warn"


class ContentModerationService:
    """Service for AI-powered content moderation"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.prohibited_words = set()
        self.trademark_terms = set()
        self.content_classifier = None
        self.toxicity_classifier = None
        self.image_classifier = None
        self._initialized = False
        
        # Moderation thresholds
        self.thresholds = {
            "toxicity": 0.7,
            "violence": 0.8,
            "adult": 0.9,
            "hate_speech": 0.85,
            "spam": 0.75
        }
        
        # Platform-specific rules
        self.platform_rules = {
            "facebook": {
                "max_text_length": 2200,
                "prohibited_categories": ["adult", "violence", "hate_speech"],
                "warning_categories": ["misleading", "spam"]
            },
            "google": {
                "max_headline_length": 30,
                "max_description_length": 90,
                "prohibited_categories": ["adult", "misleading", "trademark"],
                "warning_categories": ["spam"]
            },
            "tiktok": {
                "max_caption_length": 2200,
                "prohibited_categories": ["adult", "violence", "hate_speech", "misleading"],
                "warning_categories": ["spam", "copyright"]
            }
        }
        
    async def initialize(self):
        """Initialize moderation models and data"""
        if self._initialized:
            return
            
        try:
            # Load prohibited words list
            await self._load_prohibited_words()
            
            # Load trademark terms
            await self._load_trademark_terms()
            
            # Initialize ML models
            await self._initialize_models()
            
            self._initialized = True
            logger.info("Content moderation service initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize moderation service: {str(e)}")
            
    async def moderate_content(
        self,
        content: str,
        content_type: str,
        platform: str,
        context: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Moderate text content"""
        
        if not self._initialized:
            await self.initialize()
        
        moderation_id = hashlib.md5(f"{content}{datetime.utcnow()}".encode()).hexdigest()
        
        # Run all moderation checks in parallel
        results = await asyncio.gather(
            self._check_prohibited_words(content),
            self._check_toxicity(content),
            self._check_spam(content),
            self._check_trademark_violations(content),
            self._check_platform_compliance(content, platform),
            self._check_misleading_claims(content, context),
            return_exceptions=True
        )
        
        # Compile results
        issues = []
        categories = []
        confidence_scores = {}
        
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Moderation check failed: {str(result)}")
                continue
                
            if result and isinstance(result, dict):
                if result.get("issue"):
                    issues.append(result["issue"])
                if result.get("category"):
                    categories.append(result["category"])
                if result.get("confidence"):
                    confidence_scores[result.get("check_type", f"check_{idx}")] = result["confidence"]
        
        # Use CrewAI for context-aware moderation
        ai_moderation = await self._ai_contextual_moderation(
            content=content,
            initial_issues=issues,
            platform=platform,
            context=context
        )
        
        # Determine final action
        action = self._determine_action(categories, ai_moderation)
        
        # Generate modification suggestions if needed
        suggestions = []
        if action in [ModerationAction.MODIFY, ModerationAction.FLAG_FOR_REVIEW]:
            suggestions = await self._generate_suggestions(content, issues, platform)
        
        # Store moderation result
        result = {
            "moderation_id": moderation_id,
            "content_hash": hashlib.md5(content.encode()).hexdigest(),
            "timestamp": datetime.utcnow().isoformat(),
            "platform": platform,
            "action": action.value,
            "categories": list(set(categories)),
            "issues": issues,
            "confidence_scores": confidence_scores,
            "ai_analysis": ai_moderation,
            "suggestions": suggestions,
            "approved": action == ModerationAction.APPROVE
        }
        
        # Cache result
        await cache_service.set(
            f"moderation:{moderation_id}",
            result,
            ttl=86400 * 7  # 7 days
        )
        
        # Log moderation event
        await self._log_moderation_event(result, db)
        
        return result
    
    async def moderate_image(
        self,
        image_url: str,
        platform: str,
        context: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Moderate image content"""
        
        if not self._initialized:
            await self.initialize()
        
        moderation_id = hashlib.md5(f"{image_url}{datetime.utcnow()}".encode()).hexdigest()
        
        # Download image for analysis
        image_data = await self._download_image(image_url)
        if not image_data:
            return {
                "moderation_id": moderation_id,
                "action": ModerationAction.REJECT.value,
                "issues": ["Failed to download image"],
                "approved": False
            }
        
        # Run image moderation checks
        results = await asyncio.gather(
            self._check_image_nsfw(image_data),
            self._check_image_violence(image_data),
            self._check_image_copyright(image_data),
            self._check_image_quality(image_data),
            return_exceptions=True
        )
        
        # Compile results
        issues = []
        categories = []
        confidence_scores = {}
        
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Image moderation check failed: {str(result)}")
                continue
                
            if result and isinstance(result, dict):
                if result.get("issue"):
                    issues.append(result["issue"])
                if result.get("category"):
                    categories.append(result["category"])
                if result.get("confidence"):
                    confidence_scores[result.get("check_type", "image_check")] = result["confidence"]
        
        # Determine action
        action = self._determine_action(categories, {})
        
        result = {
            "moderation_id": moderation_id,
            "image_url": image_url,
            "timestamp": datetime.utcnow().isoformat(),
            "platform": platform,
            "action": action.value,
            "categories": list(set(categories)),
            "issues": issues,
            "confidence_scores": confidence_scores,
            "approved": action == ModerationAction.APPROVE
        }
        
        # Cache result
        await cache_service.set(
            f"moderation:image:{moderation_id}",
            result,
            ttl=86400 * 7
        )
        
        return result
    
    async def bulk_moderate(
        self,
        items: List[Dict[str, Any]],
        platform: str,
        db: Optional[AsyncSession] = None
    ) -> List[Dict[str, Any]]:
        """Moderate multiple content items"""
        
        tasks = []
        for item in items:
            if item.get("type") == "text":
                task = self.moderate_content(
                    content=item["content"],
                    content_type=item.get("content_type", "ad"),
                    platform=platform,
                    context=item.get("context"),
                    db=db
                )
            elif item.get("type") == "image":
                task = self.moderate_image(
                    image_url=item["url"],
                    platform=platform,
                    context=item.get("context"),
                    db=db
                )
            else:
                continue
                
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "item_id": items[idx].get("id", idx),
                    "error": str(result),
                    "action": ModerationAction.FLAG_FOR_REVIEW.value,
                    "approved": False
                })
            else:
                result["item_id"] = items[idx].get("id", idx)
                processed_results.append(result)
        
        return processed_results
    
    async def _load_prohibited_words(self):
        """Load list of prohibited words"""
        # In production, load from database or external service
        self.prohibited_words = {
            # Hate speech
            "hate", "racist", "sexist", "discriminate",
            # Violence
            "kill", "murder", "assault", "weapon",
            # Adult content
            "porn", "xxx", "nude", "explicit",
            # Spam indicators
            "click here", "buy now", "limited time", "act now",
            # Misleading
            "guaranteed", "miracle", "instant results", "risk-free"
        }
        
        # Load custom prohibited words from settings
        if hasattr(settings, 'CUSTOM_PROHIBITED_WORDS'):
            self.prohibited_words.update(settings.CUSTOM_PROHIBITED_WORDS)
    
    async def _load_trademark_terms(self):
        """Load trademark terms to check"""
        # In production, load from trademark database
        self.trademark_terms = {
            "iPhone", "iPad", "Google", "Facebook", "Instagram",
            "TikTok", "YouTube", "Microsoft", "Apple", "Amazon",
            "Nike", "Adidas", "Coca-Cola", "McDonald's"
        }
    
    async def _initialize_models(self):
        """Initialize ML models for content moderation"""
        try:
            # Initialize toxicity classifier
            self.toxicity_classifier = pipeline(
                "text-classification",
                model="unitary/toxic-bert",
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Initialize spam classifier
            self.spam_classifier = pipeline(
                "text-classification",
                model="mrm8488/bert-tiny-finetuned-spam-detection",
                device=0 if torch.cuda.is_available() else -1
            )
            
            # For image moderation, we'd use:
            # self.image_classifier = pipeline(
            #     "image-classification",
            #     model="Falconsai/nsfw_image_detection"
            # )
            
        except Exception as e:
            logger.error(f"Failed to initialize ML models: {str(e)}")
            # Fallback to rule-based moderation
    
    async def _check_prohibited_words(self, content: str) -> Dict[str, Any]:
        """Check for prohibited words"""
        content_lower = content.lower()
        found_words = []
        
        for word in self.prohibited_words:
            if word.lower() in content_lower:
                found_words.append(word)
        
        if found_words:
            return {
                "check_type": "prohibited_words",
                "issue": f"Contains prohibited words: {', '.join(found_words[:3])}",
                "category": ContentCategory.PROHIBITED,
                "confidence": 1.0
            }
        
        return {}
    
    async def _check_toxicity(self, content: str) -> Dict[str, Any]:
        """Check content toxicity using ML model"""
        if not self.toxicity_classifier:
            return {}
        
        try:
            results = self.toxicity_classifier(content[:512])  # Limit length
            
            for result in results:
                if result['label'] == 'TOXIC' and result['score'] > self.thresholds['toxicity']:
                    return {
                        "check_type": "toxicity",
                        "issue": "Content appears to be toxic or offensive",
                        "category": ContentCategory.HATE_SPEECH,
                        "confidence": result['score']
                    }
        except Exception as e:
            logger.error(f"Toxicity check failed: {str(e)}")
        
        return {}
    
    async def _check_spam(self, content: str) -> Dict[str, Any]:
        """Check if content is spam"""
        if self.spam_classifier:
            try:
                results = self.spam_classifier(content[:512])
                
                for result in results:
                    if result['label'] == 'LABEL_1' and result['score'] > self.thresholds['spam']:
                        return {
                            "check_type": "spam",
                            "issue": "Content appears to be spam",
                            "category": ContentCategory.SPAM,
                            "confidence": result['score']
                        }
            except Exception as e:
                logger.error(f"Spam check failed: {str(e)}")
        
        # Fallback to rule-based spam detection
        spam_indicators = [
            r'(click\s+here|buy\s+now|limited\s+time)',
            r'(\$\$\$|!!!|100%\s+free)',
            r'(earn\s+money|work\s+from\s+home)',
            r'(viagra|pills|weight\s+loss)'
        ]
        
        spam_score = 0
        for pattern in spam_indicators:
            if re.search(pattern, content, re.IGNORECASE):
                spam_score += 0.25
        
        if spam_score >= self.thresholds['spam']:
            return {
                "check_type": "spam",
                "issue": "Content contains spam indicators",
                "category": ContentCategory.SPAM,
                "confidence": min(spam_score, 1.0)
            }
        
        return {}
    
    async def _check_trademark_violations(self, content: str) -> Dict[str, Any]:
        """Check for trademark violations"""
        found_trademarks = []
        
        for trademark in self.trademark_terms:
            # Check for exact match (case-insensitive)
            pattern = r'\b' + re.escape(trademark) + r'\b'
            if re.search(pattern, content, re.IGNORECASE):
                found_trademarks.append(trademark)
        
        if found_trademarks:
            return {
                "check_type": "trademark",
                "issue": f"Contains potential trademark terms: {', '.join(found_trademarks[:3])}",
                "category": ContentCategory.TRADEMARK,
                "confidence": 0.8
            }
        
        return {}
    
    async def _check_platform_compliance(self, content: str, platform: str) -> Dict[str, Any]:
        """Check platform-specific compliance"""
        if platform not in self.platform_rules:
            return {}
        
        rules = self.platform_rules[platform]
        issues = []
        
        # Check text length
        if 'max_text_length' in rules and len(content) > rules['max_text_length']:
            issues.append(f"Content exceeds {platform} character limit ({len(content)} > {rules['max_text_length']})")
        
        if issues:
            return {
                "check_type": "platform_compliance",
                "issue": "; ".join(issues),
                "category": ContentCategory.REVIEW_REQUIRED,
                "confidence": 1.0
            }
        
        return {}
    
    async def _check_misleading_claims(self, content: str, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Check for misleading claims"""
        misleading_patterns = [
            (r'guaranteed\s+(results?|success)', "guaranteed results"),
            (r'(instant|immediate)\s+results?', "instant results"),
            (r'100%\s+(safe|effective|guaranteed)', "absolute claims"),
            (r'(cure|cures)\s+\w+', "medical cure claims"),
            (r'(lose|lost)\s+\d+\s+(pounds?|kgs?)\s+in\s+\d+\s+days?', "weight loss claims")
        ]
        
        found_claims = []
        for pattern, claim_type in misleading_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                found_claims.append(claim_type)
        
        if found_claims:
            return {
                "check_type": "misleading_claims",
                "issue": f"Contains potentially misleading claims: {', '.join(found_claims)}",
                "category": ContentCategory.MISLEADING,
                "confidence": 0.85
            }
        
        return {}
    
    async def _ai_contextual_moderation(
        self,
        content: str,
        initial_issues: List[str],
        platform: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Use CrewAI for context-aware moderation"""
        
        response = await self.crewai.process_request(
            agent_type="content_moderator",
            request={
                "action": "moderate_content",
                "content": content,
                "platform": platform,
                "initial_issues": initial_issues,
                "context": context or {},
                "guidelines": self.platform_rules.get(platform, {})
            }
        )
        
        return {
            "severity": response.get("severity", "low"),
            "context_appropriate": response.get("context_appropriate", True),
            "cultural_sensitivity": response.get("cultural_sensitivity", "appropriate"),
            "recommendations": response.get("recommendations", []),
            "risk_score": response.get("risk_score", 0.0)
        }
    
    def _determine_action(self, categories: List[str], ai_analysis: Dict[str, Any]) -> ModerationAction:
        """Determine final moderation action"""
        
        # Check for immediate rejection categories
        reject_categories = {ContentCategory.VIOLENCE, ContentCategory.HATE_SPEECH, ContentCategory.ADULT}
        if any(cat in reject_categories for cat in categories):
            return ModerationAction.REJECT
        
        # Check AI risk score
        if ai_analysis.get("risk_score", 0) > 0.8:
            return ModerationAction.REJECT
        elif ai_analysis.get("risk_score", 0) > 0.6:
            return ModerationAction.FLAG_FOR_REVIEW
        
        # Check for warning categories
        warning_categories = {ContentCategory.SPAM, ContentCategory.MISLEADING, ContentCategory.TRADEMARK}
        if any(cat in warning_categories for cat in categories):
            return ModerationAction.FLAG_FOR_REVIEW
        
        # Check for modification needed
        if ContentCategory.REVIEW_REQUIRED in categories:
            return ModerationAction.MODIFY
        
        return ModerationAction.APPROVE
    
    async def _generate_suggestions(
        self,
        content: str,
        issues: List[str],
        platform: str
    ) -> List[Dict[str, str]]:
        """Generate content modification suggestions"""
        
        suggestions = []
        
        # Use CrewAI to generate suggestions
        response = await self.crewai.process_request(
            agent_type="content_moderator",
            request={
                "action": "suggest_modifications",
                "content": content,
                "issues": issues,
                "platform": platform
            }
        )
        
        for suggestion in response.get("suggestions", []):
            suggestions.append({
                "issue": suggestion.get("issue"),
                "suggestion": suggestion.get("suggestion"),
                "modified_content": suggestion.get("modified_content")
            })
        
        return suggestions
    
    async def _download_image(self, image_url: str) -> Optional[bytes]:
        """Download image for analysis"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(image_url, timeout=30) as response:
                    if response.status == 200:
                        return await response.read()
        except Exception as e:
            logger.error(f"Failed to download image: {str(e)}")
        
        return None
    
    async def _check_image_nsfw(self, image_data: bytes) -> Dict[str, Any]:
        """Check if image contains NSFW content"""
        # In production, use image classification model
        # For now, return placeholder
        return {}
    
    async def _check_image_violence(self, image_data: bytes) -> Dict[str, Any]:
        """Check if image contains violence"""
        # In production, use image classification model
        return {}
    
    async def _check_image_copyright(self, image_data: bytes) -> Dict[str, Any]:
        """Check for potential copyright violations"""
        # In production, use reverse image search or watermark detection
        return {}
    
    async def _check_image_quality(self, image_data: bytes) -> Dict[str, Any]:
        """Check image quality and specifications"""
        # Check image dimensions, file size, etc.
        return {}
    
    async def _log_moderation_event(self, result: Dict[str, Any], db: Optional[AsyncSession]):
        """Log moderation event for audit"""
        # Log to audit system
        from core.audit_logger import audit_logger, AuditEventType, AuditSeverity
        
        severity = AuditSeverity.INFO
        if result["action"] == ModerationAction.REJECT.value:
            severity = AuditSeverity.WARNING
        
        await audit_logger.log_event(
            event_type=AuditEventType.DATA_UPDATED,
            action="content_moderation",
            severity=severity,
            metadata=result
        )
    
    async def get_moderation_stats(
        self,
        workspace_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get moderation statistics"""
        
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        # In production, query from database
        # For now, return sample stats
        return {
            "total_moderated": 1234,
            "approved": 1100,
            "rejected": 45,
            "flagged_for_review": 89,
            "by_category": {
                ContentCategory.SAFE.value: 1100,
                ContentCategory.SPAM.value: 56,
                ContentCategory.MISLEADING.value: 33,
                ContentCategory.TRADEMARK.value: 12,
                ContentCategory.HATE_SPEECH.value: 23,
                ContentCategory.ADULT.value: 10
            },
            "by_platform": {
                "facebook": 456,
                "google": 389,
                "tiktok": 389
            },
            "average_confidence": 0.87,
            "false_positive_rate": 0.02
        }


# Global instance
content_moderation_service = ContentModerationService()