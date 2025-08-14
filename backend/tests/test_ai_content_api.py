"""Tests for AI content generation API endpoints."""
import pytest
from httpx import AsyncClient

from tests.base import APITestBase, TestDataFactory, MockResponseGenerator


class TestAIContentAPI(APITestBase):
    """Test AI content generation endpoints."""
    
    @pytest.fixture
    async def workspace(self, test_user):
        """Create a test workspace."""
        return await self.create_test_workspace(test_user)
    
    @pytest.fixture
    async def ai_content_request(self, workspace):
        """Get AI content generation request data."""
        return TestDataFactory.ai_content_data(
            workspace_id=str(workspace.id)
        )
    
    async def test_generate_social_post(self, auth_headers, ai_content_request):
        """Test generating social media post."""
        response = await self.client.post(
            "/api/ai/content/generate",
            json=ai_content_request,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "content" in data
        assert "metadata" in data
        assert len(data["content"]) > 0
        
        metadata = data["metadata"]
        assert "tone_score" in metadata
        assert "readability_score" in metadata
        assert "engagement_prediction" in metadata
        assert 0 <= metadata["engagement_prediction"] <= 1
    
    async def test_generate_multiple_variations(self, auth_headers, ai_content_request):
        """Test generating multiple content variations."""
        request_data = ai_content_request.copy()
        request_data["variations"] = 3
        
        response = await self.client.post(
            "/api/ai/content/generate",
            json=request_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "variations" in data
        assert len(data["variations"]) == 3
        
        for variation in data["variations"]:
            assert "content" in variation
            assert "metadata" in variation
            assert "variation_id" in variation
    
    async def test_content_types(self, auth_headers, workspace):
        """Test different content types."""
        content_types = [
            ("email_subject", {"max_length": 100}),
            ("email_body", {"template": "promotional"}),
            ("ad_headline", {"platform": "google", "max_chars": 30}),
            ("ad_description", {"platform": "facebook", "max_chars": 125}),
            ("blog_post", {"word_count": 500, "seo_keywords": ["marketing", "automation"]}),
            ("landing_page_copy", {"sections": ["hero", "features", "cta"]}),
            ("video_script", {"duration": 30, "style": "explainer"}),
            ("instagram_caption", {"include_hashtags": True, "max_hashtags": 10})
        ]
        
        for content_type, params in content_types:
            request_data = TestDataFactory.ai_content_data(
                workspace_id=str(workspace.id),
                content_type=content_type,
                parameters=params
            )
            
            response = await self.client.post(
                "/api/ai/content/generate",
                json=request_data,
                headers=auth_headers
            )
            
            data = self.assert_response_ok(response)
            assert "content" in data
            assert data["content_type"] == content_type
    
    async def test_brand_voice_application(self, auth_headers, workspace):
        """Test brand voice application in content generation."""
        # Create brand voice profile
        brand_voice = {
            "name": "Professional Tech Brand",
            "workspace_id": str(workspace.id),
            "personality_traits": ["innovative", "trustworthy", "expert"],
            "tone": "professional",
            "vocabulary_level": "intermediate",
            "avoid_words": ["cheap", "discount", "free"],
            "preferred_phrases": ["cutting-edge", "industry-leading", "innovative solution"],
            "examples": [
                "Our innovative platform transforms how businesses operate.",
                "Experience industry-leading performance with our solution."
            ]
        }
        
        response = await self.client.post(
            "/api/ai/brand-voice",
            json=brand_voice,
            headers=auth_headers
        )
        
        voice_data = self.assert_response_ok(response, 201)
        
        # Generate content with brand voice
        request_data = TestDataFactory.ai_content_data(
            workspace_id=str(workspace.id),
            brand_voice_id=voice_data["id"]
        )
        
        response = await self.client.post(
            "/api/ai/content/generate",
            json=request_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "brand_voice_applied" in data["metadata"]
        assert data["metadata"]["brand_voice_applied"] == True
    
    async def test_content_optimization(self, auth_headers, ai_content_request):
        """Test content optimization features."""
        request_data = ai_content_request.copy()
        request_data["optimize_for"] = ["seo", "engagement", "conversion"]
        
        response = await self.client.post(
            "/api/ai/content/generate",
            json=request_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "optimizations" in data["metadata"]
        
        optimizations = data["metadata"]["optimizations"]
        assert "seo_score" in optimizations
        assert "engagement_score" in optimizations
        assert "conversion_score" in optimizations
    
    async def test_content_templates(self, auth_headers, workspace):
        """Test using content templates."""
        # Create template
        template = {
            "name": "Product Launch Email",
            "workspace_id": str(workspace.id),
            "content_type": "email_body",
            "structure": {
                "sections": ["greeting", "announcement", "features", "cta"],
                "variables": ["product_name", "launch_date", "key_benefit"]
            }
        }
        
        response = await self.client.post(
            "/api/ai/templates",
            json=template,
            headers=auth_headers
        )
        
        template_data = self.assert_response_ok(response, 201)
        
        # Generate content with template
        request_data = {
            "template_id": template_data["id"],
            "workspace_id": str(workspace.id),
            "variables": {
                "product_name": "MarketingPro 2.0",
                "launch_date": "January 15th",
                "key_benefit": "50% faster campaign creation"
            }
        }
        
        response = await self.client.post(
            "/api/ai/content/from-template",
            json=request_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "content" in data
        assert "MarketingPro 2.0" in data["content"]
        assert "January 15th" in data["content"]
    
    async def test_content_translation(self, auth_headers, ai_content_request):
        """Test content translation."""
        # Generate original content
        response = await self.client.post(
            "/api/ai/content/generate",
            json=ai_content_request,
            headers=auth_headers
        )
        
        original_data = self.assert_response_ok(response)
        
        # Translate content
        translation_request = {
            "content": original_data["content"],
            "target_languages": ["es", "fr", "de"],
            "maintain_tone": True,
            "localize": True
        }
        
        response = await self.client.post(
            "/api/ai/content/translate",
            json=translation_request,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "translations" in data
        assert len(data["translations"]) == 3
        
        for lang in ["es", "fr", "de"]:
            assert lang in data["translations"]
            assert len(data["translations"][lang]) > 0
    
    async def test_content_ab_testing(self, auth_headers, workspace):
        """Test A/B testing content generation."""
        ab_test_request = {
            "workspace_id": str(workspace.id),
            "content_type": "email_subject",
            "variations_count": 5,
            "test_parameters": {
                "emotion": ["urgency", "curiosity", "benefit-focused"],
                "length": ["short", "medium"],
                "personalization": [True, False]
            },
            "base_prompt": "Promote our annual sale event"
        }
        
        response = await self.client.post(
            "/api/ai/content/ab-test",
            json=ab_test_request,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "test_id" in data
        assert "variations" in data
        assert len(data["variations"]) == 5
        
        for variation in data["variations"]:
            assert "variant_id" in variation
            assert "content" in variation
            assert "parameters_used" in variation
    
    async def test_content_plagiarism_check(self, auth_headers, ai_content_request):
        """Test plagiarism checking for generated content."""
        # Generate content
        response = await self.client.post(
            "/api/ai/content/generate",
            json=ai_content_request,
            headers=auth_headers
        )
        
        content_data = self.assert_response_ok(response)
        
        # Check for plagiarism
        response = await self.client.post(
            "/api/ai/content/plagiarism-check",
            json={"content": content_data["content"]},
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "originality_score" in data
        assert "flagged_sections" in data
        assert 0 <= data["originality_score"] <= 100
    
    async def test_content_sentiment_analysis(self, auth_headers, ai_content_request):
        """Test sentiment analysis on generated content."""
        response = await self.client.post(
            "/api/ai/content/generate",
            json=ai_content_request,
            headers=auth_headers
        )
        
        content_data = self.assert_response_ok(response)
        
        # Analyze sentiment
        response = await self.client.post(
            "/api/ai/content/sentiment",
            json={"content": content_data["content"]},
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "overall_sentiment" in data
        assert "sentiment_scores" in data
        assert "emotions_detected" in data
        
        scores = data["sentiment_scores"]
        assert "positive" in scores
        assert "negative" in scores
        assert "neutral" in scores
    
    async def test_content_history(self, auth_headers, workspace):
        """Test content generation history."""
        # Generate multiple pieces of content
        for i in range(5):
            request_data = TestDataFactory.ai_content_data(
                workspace_id=str(workspace.id),
                prompt=f"Test content {i}"
            )
            await self.client.post(
                "/api/ai/content/generate",
                json=request_data,
                headers=auth_headers
            )
        
        # Get history
        response = await self.client.get(
            f"/api/ai/content/history?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        self.assert_paginated_response(data)
        assert len(data["items"]) >= 5
        
        # Check history item structure
        item = data["items"][0]
        assert "id" in item
        assert "content" in item
        assert "content_type" in item
        assert "created_at" in item
        assert "metadata" in item
    
    async def test_content_feedback(self, auth_headers, ai_content_request):
        """Test content feedback system."""
        # Generate content
        response = await self.client.post(
            "/api/ai/content/generate",
            json=ai_content_request,
            headers=auth_headers
        )
        
        content_data = self.assert_response_ok(response)
        content_id = content_data["id"]
        
        # Submit feedback
        feedback = {
            "content_id": content_id,
            "rating": 4,
            "feedback_type": "quality",
            "comments": "Good content but could be more engaging",
            "improvements": {
                "tone": "more_casual",
                "length": "shorter"
            }
        }
        
        response = await self.client.post(
            "/api/ai/content/feedback",
            json=feedback,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["feedback_recorded"] == True
        assert "improvement_applied" in data
    
    async def test_content_validation_errors(self, auth_headers, workspace):
        """Test content generation validation errors."""
        # Missing required fields
        invalid_request = {"workspace_id": str(workspace.id)}
        
        response = await self.client.post(
            "/api/ai/content/generate",
            json=invalid_request,
            headers=auth_headers
        )
        
        self.assert_validation_error(response, "content_type")
        
        # Invalid content type
        invalid_request = TestDataFactory.ai_content_data(
            workspace_id=str(workspace.id),
            content_type="invalid_type"
        )
        
        response = await self.client.post(
            "/api/ai/content/generate",
            json=invalid_request,
            headers=auth_headers
        )
        
        self.assert_validation_error(response, "content_type")
    
    async def test_content_rate_limiting(self, auth_headers, ai_content_request):
        """Test rate limiting on AI content endpoints."""
        # AI endpoints typically have stricter limits
        await self.assert_rate_limited(
            "/api/ai/content/generate",
            auth_headers,
            limit=20
        )
    
    async def test_bulk_content_generation(self, auth_headers, workspace):
        """Test bulk content generation."""
        bulk_request = {
            "workspace_id": str(workspace.id),
            "requests": [
                {
                    "content_type": "social_post",
                    "platform": "facebook",
                    "prompt": "Announce summer sale"
                },
                {
                    "content_type": "email_subject",
                    "prompt": "Summer sale announcement"
                },
                {
                    "content_type": "ad_headline",
                    "platform": "google",
                    "prompt": "Summer sale - limited time"
                }
            ]
        }
        
        response = await self.client.post(
            "/api/ai/content/bulk-generate",
            json=bulk_request,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 202)
        assert "job_id" in data
        assert "status" in data
        assert data["status"] == "processing"
        assert "estimated_completion" in data