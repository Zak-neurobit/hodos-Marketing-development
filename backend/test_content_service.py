#!/usr/bin/env python3
"""
Test content generation service directly
"""

import asyncio
from services.content_generation import ContentGenerationService, Platform, ToneOfVoice

async def test_service():
    print("Testing content generation service directly...")
    
    service = ContentGenerationService()
    
    try:
        result = await service.generate_ad_copy(
            product_name="Test Product",
            product_description="A simple test product",
            target_audience="Everyone",
            platform=Platform.FACEBOOK,
            tone=ToneOfVoice.PROFESSIONAL
        )
        
        print("✅ Service working!")
        print(f"Result type: {type(result)}")
        print(f"Result keys: {result.keys() if isinstance(result, dict) else 'Not a dict'}")
        print(f"Result preview: {str(result)[:200]}...")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_service())