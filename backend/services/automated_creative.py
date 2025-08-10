"""
Automated Creative Generation Service
AI-powered creative content generation and optimization
"""

import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import json
import base64
from PIL import Image, ImageDraw, ImageFont
import io
import numpy as np
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from models import Campaign, Workspace
from models.ai_analytics import (
    AutomatedCreative, CreativeTemplate, AIInsight
)
from services.openai_service import OpenAIService
from core.config import settings


class AutomatedCreativeService:
    """Service for automated creative generation and optimization"""
    
    def __init__(self):
        self.openai_service = OpenAIService()
        self.template_cache = {}
    
    async def generate_creative_batch(
        self,
        campaign_id: str,
        num_variations: int,
        target_platforms: List[str],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate batch of creative variations"""
        
        # Get campaign details
        campaign = await self._get_campaign_details(campaign_id, db)
        
        # Select appropriate templates
        templates = await self._select_templates(
            campaign=campaign,
            platforms=target_platforms,
            db=db
        )
        
        # Generate variations for each platform
        all_creatives = []
        for platform in target_platforms:
            platform_templates = [t for t in templates if t.platform == platform]
            
            for template in platform_templates:
                variations = await self._generate_variations(
                    campaign=campaign,
                    template=template,
                    num_variations=num_variations // len(platform_templates)
                )
                all_creatives.extend(variations)
        
        # Score and rank variations
        scored_creatives = await self._score_creatives(all_creatives, campaign)
        
        # Generate preview images
        for creative in scored_creatives:
            creative['preview_url'] = await self._generate_preview(creative)
        
        # Store creatives
        stored_creatives = await self._store_creatives(
            workspace_id=campaign['workspace_id'],
            campaign_id=campaign_id,
            creatives=scored_creatives,
            db=db
        )
        
        return {
            "generated_count": len(stored_creatives),
            "creatives": stored_creatives,
            "top_performers": scored_creatives[:5],
            "platform_breakdown": self._group_by_platform(stored_creatives),
            "generation_insights": await self._generate_batch_insights(
                scored_creatives,
                campaign
            )
        }
    
    async def generate_real_time_creative(
        self,
        campaign_id: str,
        context: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate creative in real-time based on context"""
        
        # Get campaign and performance data
        campaign = await self._get_campaign_with_performance(campaign_id, db)
        
        # Analyze context
        context_analysis = self._analyze_context(context)
        
        # Select best template for context
        template = await self._select_contextual_template(
            campaign=campaign,
            context=context_analysis,
            db=db
        )
        
        # Generate personalized creative
        creative = await self._generate_personalized_creative(
            campaign=campaign,
            template=template,
            context=context_analysis
        )
        
        # Optimize for current conditions
        optimized_creative = await self._optimize_for_conditions(
            creative=creative,
            context=context_analysis
        )
        
        # Generate preview and store
        optimized_creative['preview_url'] = await self._generate_preview(
            optimized_creative
        )
        
        stored_creative = await self._store_single_creative(
            workspace_id=campaign['workspace_id'],
            campaign_id=campaign_id,
            creative=optimized_creative,
            generation_type='real_time',
            db=db
        )
        
        return {
            "creative": stored_creative,
            "context_match_score": optimized_creative['context_score'],
            "personalization_level": optimized_creative['personalization_level'],
            "optimization_applied": optimized_creative['optimizations']
        }
    
    async def optimize_existing_creative(
        self,
        creative_id: str,
        optimization_goals: List[str],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Optimize existing creative content"""
        
        # Get creative and performance data
        creative = await self._get_creative_with_performance(creative_id, db)
        
        # Analyze current performance
        performance_analysis = self._analyze_creative_performance(creative)
        
        # Generate optimization suggestions
        suggestions = await self._generate_optimization_suggestions(
            creative=creative,
            performance=performance_analysis,
            goals=optimization_goals
        )
        
        # Apply optimizations
        optimized_variations = []
        for suggestion in suggestions['actionable']:
            variation = await self._apply_optimization(
                creative=creative,
                optimization=suggestion
            )
            optimized_variations.append(variation)
        
        # Score optimized variations
        scored_variations = await self._score_creatives(
            optimized_variations,
            creative['campaign']
        )
        
        # Store as new variations
        stored_variations = await self._store_creative_variations(
            original_id=creative_id,
            variations=scored_variations,
            db=db
        )
        
        return {
            "original_performance": performance_analysis,
            "optimization_suggestions": suggestions,
            "optimized_variations": stored_variations,
            "expected_improvement": self._calculate_expected_improvement(
                performance_analysis,
                scored_variations
            )
        }
    
    async def create_dynamic_template(
        self,
        workspace_id: str,
        template_data: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Create AI-powered dynamic template"""
        
        # Validate template structure
        validation_result = self._validate_template_structure(template_data)
        if not validation_result['valid']:
            return {
                "error": "Invalid template structure",
                "issues": validation_result['issues']
            }
        
        # Analyze template requirements
        requirements = self._analyze_template_requirements(template_data)
        
        # Generate AI prompts for template
        ai_prompts = await self._generate_template_prompts(
            template_data=template_data,
            requirements=requirements
        )
        
        # Create optimization rules
        optimization_rules = self._create_optimization_rules(
            template_data=template_data,
            requirements=requirements
        )
        
        # Store template
        template = CreativeTemplate(
            workspace_id=workspace_id,
            name=template_data['name'],
            description=template_data.get('description', ''),
            category=template_data['category'],
            platform=template_data['platform'],
            template_type='ai_powered',
            structure=template_data['structure'],
            variables=template_data['variables'],
            constraints=template_data['constraints'],
            ai_prompts=ai_prompts,
            generation_rules=template_data.get('generation_rules', {}),
            optimization_goals=template_data.get('optimization_goals', [])
        )
        
        db.add(template)
        await db.commit()
        await db.refresh(template)
        
        # Generate sample creatives
        samples = await self._generate_template_samples(template, 3)
        
        return {
            "template_id": str(template.id),
            "template": self._serialize_template(template),
            "ai_capabilities": {
                "dynamic_content": True,
                "personalization": True,
                "auto_optimization": True
            },
            "sample_creatives": samples
        }
    
    async def run_creative_ab_test(
        self,
        campaign_id: str,
        test_duration_hours: int,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Run automated A/B test for creatives"""
        
        # Get campaign creatives
        creatives = await self._get_campaign_creatives(campaign_id, db)
        
        if len(creatives) < 2:
            return {
                "error": "Need at least 2 creatives for A/B testing",
                "current_count": len(creatives)
            }
        
        # Select test candidates
        test_candidates = self._select_test_candidates(creatives)
        
        # Set up test parameters
        test_config = self._configure_ab_test(
            candidates=test_candidates,
            duration_hours=test_duration_hours
        )
        
        # Initialize test tracking
        test_id = await self._initialize_test_tracking(
            campaign_id=campaign_id,
            test_config=test_config,
            db=db
        )
        
        # Generate test insights
        test_insights = await self._generate_test_insights(
            candidates=test_candidates,
            test_config=test_config
        )
        
        return {
            "test_id": test_id,
            "status": "running",
            "variants": [
                {
                    "id": c['id'],
                    "name": c.get('name', f"Variant {i+1}"),
                    "allocation": test_config['traffic_split'][i]
                }
                for i, c in enumerate(test_candidates)
            ],
            "duration": {
                "hours": test_duration_hours,
                "end_time": (datetime.utcnow() + timedelta(hours=test_duration_hours)).isoformat()
            },
            "success_metrics": test_config['success_metrics'],
            "insights": test_insights
        }
    
    async def analyze_creative_patterns(
        self,
        workspace_id: str,
        time_period_days: int,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Analyze patterns in successful creatives"""
        
        # Get historical creative performance
        creative_data = await self._get_historical_creative_data(
            workspace_id=workspace_id,
            days=time_period_days,
            db=db
        )
        
        # Extract visual patterns
        visual_patterns = self._extract_visual_patterns(creative_data)
        
        # Extract copy patterns
        copy_patterns = await self._extract_copy_patterns(creative_data)
        
        # Analyze performance correlations
        correlations = self._analyze_performance_correlations(
            creative_data,
            visual_patterns,
            copy_patterns
        )
        
        # Generate pattern insights
        pattern_insights = await self._generate_pattern_insights(
            visual_patterns=visual_patterns,
            copy_patterns=copy_patterns,
            correlations=correlations
        )
        
        # Create recommendations
        recommendations = self._create_pattern_recommendations(
            patterns=pattern_insights,
            workspace_id=workspace_id
        )
        
        return {
            "analysis_period": f"{time_period_days} days",
            "creatives_analyzed": len(creative_data),
            "visual_patterns": visual_patterns,
            "copy_patterns": copy_patterns,
            "performance_correlations": correlations,
            "key_insights": pattern_insights,
            "recommendations": recommendations,
            "success_formula": self._derive_success_formula(
                visual_patterns,
                copy_patterns,
                correlations
            )
        }
    
    # Helper methods
    
    async def _generate_variations(
        self,
        campaign: Dict[str, Any],
        template: CreativeTemplate,
        num_variations: int
    ) -> List[Dict[str, Any]]:
        """Generate creative variations from template"""
        
        variations = []
        
        for i in range(num_variations):
            # Generate dynamic content
            content = await self.openai_service.generate_creative_content(
                product_name=campaign['product_name'],
                product_description=campaign['product_description'],
                target_audience=campaign['target_audience'],
                platform=template.platform,
                tone=campaign.get('tone', 'professional'),
                template_prompts=template.ai_prompts,
                variation_index=i
            )
            
            # Apply template structure
            creative = self._apply_template_structure(
                template=template,
                content=content,
                campaign=campaign
            )
            
            # Add variation metadata
            creative['variation_id'] = f"var_{i+1}"
            creative['template_id'] = str(template.id)
            creative['generated_at'] = datetime.utcnow().isoformat()
            
            variations.append(creative)
        
        return variations
    
    async def _score_creatives(
        self,
        creatives: List[Dict[str, Any]],
        campaign: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Score and rank creative variations"""
        
        scored_creatives = []
        
        for creative in creatives:
            # Calculate quality score
            quality_score = await self._calculate_quality_score(creative)
            
            # Calculate relevance score
            relevance_score = self._calculate_relevance_score(
                creative,
                campaign
            )
            
            # Predict engagement
            engagement_prediction = await self._predict_engagement(
                creative,
                campaign
            )
            
            # Combined score
            total_score = (
                quality_score * 0.3 +
                relevance_score * 0.3 +
                engagement_prediction * 0.4
            )
            
            creative['scores'] = {
                'quality': quality_score,
                'relevance': relevance_score,
                'predicted_engagement': engagement_prediction,
                'total': total_score
            }
            
            scored_creatives.append(creative)
        
        # Sort by total score
        scored_creatives.sort(key=lambda x: x['scores']['total'], reverse=True)
        
        return scored_creatives
    
    async def _generate_preview(
        self,
        creative: Dict[str, Any]
    ) -> str:
        """Generate preview image for creative"""
        
        # Create base image
        width = creative.get('dimensions', {}).get('width', 1200)
        height = creative.get('dimensions', {}).get('height', 630)
        
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Add background
        if creative.get('background_color'):
            img.paste(creative['background_color'], [0, 0, width, height])
        
        # Add text elements
        y_position = 50
        for text_element in creative.get('text_elements', []):
            # Simple text rendering (in production, use proper fonts and styling)
            draw.text(
                (50, y_position),
                text_element['content'],
                fill='black'
            )
            y_position += 60
        
        # Add placeholder for image
        if creative.get('has_image'):
            draw.rectangle(
                [50, y_position, width-50, height-50],
                outline='gray',
                width=2
            )
            draw.text(
                (width//2 - 50, height//2),
                "IMAGE PLACEHOLDER",
                fill='gray'
            )
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_base64}"
    
    async def _store_creatives(
        self,
        workspace_id: str,
        campaign_id: str,
        creatives: List[Dict[str, Any]],
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Store generated creatives in database"""
        
        stored = []
        
        for creative in creatives:
            db_creative = AutomatedCreative(
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                generation_type='batch',
                template_id=creative.get('template_id'),
                content_type=creative['type'],
                generated_content=creative,
                quality_score=creative['scores']['quality'],
                relevance_score=creative['scores']['relevance'],
                engagement_prediction=creative['scores']['predicted_engagement']
            )
            
            db.add(db_creative)
            await db.flush()
            
            stored.append({
                'id': str(db_creative.id),
                'creative': creative,
                'scores': creative['scores']
            })
        
        await db.commit()
        return stored
    
    def _analyze_context(
        self,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze real-time context for creative generation"""
        
        return {
            'time_of_day': context.get('time_of_day', 'day'),
            'day_of_week': context.get('day_of_week', 'weekday'),
            'weather': context.get('weather', 'clear'),
            'location': context.get('location', {}),
            'device': context.get('device', 'mobile'),
            'user_behavior': context.get('user_behavior', {}),
            'trending_topics': context.get('trending_topics', []),
            'competitor_activity': context.get('competitor_activity', {})
        }
    
    def _calculate_expected_improvement(
        self,
        current_performance: Dict[str, Any],
        optimized_variations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate expected performance improvement"""
        
        current_ctr = current_performance.get('ctr', 0)
        current_conversion = current_performance.get('conversion_rate', 0)
        
        # Average predicted performance of optimized variations
        avg_predicted_ctr = np.mean([
            v['scores']['predicted_engagement'] * 0.1  # Simplified CTR prediction
            for v in optimized_variations
        ])
        
        avg_predicted_conversion = avg_predicted_ctr * 0.15  # Simplified conversion prediction
        
        return {
            'ctr_improvement': ((avg_predicted_ctr - current_ctr) / current_ctr) * 100 if current_ctr > 0 else 0,
            'conversion_improvement': ((avg_predicted_conversion - current_conversion) / current_conversion) * 100 if current_conversion > 0 else 0,
            'confidence_level': 0.75  # Simplified confidence
        }