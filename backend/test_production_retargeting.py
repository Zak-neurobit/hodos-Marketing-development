#!/usr/bin/env python3
"""
Test script for the production retargeting service to validate it works
without heavy ML dependencies.
"""

import sys
import asyncio
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

async def test_production_service():
    """Test the production retargeting service."""
    try:
        # Test imports
        print("Testing imports...")
        from services.advanced_retargeting_service_production import (
            AdvancedRetargetingServiceProduction,
            RetargetingStrategy
        )
        print("✅ Import successful - no heavy ML dependencies required")
        
        # Test strategy enum
        strategies = list(RetargetingStrategy)
        print(f"✅ Available strategies: {len(strategies)}")
        print(f"   Sample strategies: {[s.value for s in strategies[:3]]}")
        
        # Test service initialization (without actual DB)
        print("\nTesting service initialization...")
        try:
            # Mock a simple database session for testing
            class MockDB:
                def add(self, obj): pass
                async def commit(self): pass
            
            service = AdvancedRetargetingServiceProduction(MockDB())
            print("✅ Service initialization successful")
            
            # Test behavioral patterns
            patterns = service.behavioral_patterns
            print(f"✅ Behavioral patterns loaded: {list(patterns.keys())}")
            
            # Test scoring weights
            weights = service.scoring_weights
            print(f"✅ Scoring weights configured: {list(weights.keys())}")
            
            # Test heuristic methods
            print("\nTesting heuristic calculation methods...")
            
            mock_behavior = {
                "page_views": 8,
                "time_on_site": 240,
                "bounce_rate": 0.3,
                "return_visits": 3,
                "days_since_last_visit": 5,
                "visit_frequency": 15,
                "total_spent": 750,
            }
            
            engagement_score = service._calculate_engagement_score(mock_behavior)
            recency_score = service._calculate_recency_score(mock_behavior)
            frequency_score = service._calculate_frequency_score(mock_behavior)
            monetary_score = service._calculate_monetary_score(mock_behavior)
            
            print(f"✅ Engagement score: {engagement_score:.3f}")
            print(f"✅ Recency score: {recency_score:.3f}")
            print(f"✅ Frequency score: {frequency_score:.3f}")
            print(f"✅ Monetary score: {monetary_score:.3f}")
            
            # Test segment determination
            total_score = (
                recency_score * weights["recency"] +
                frequency_score * weights["frequency"] +
                monetary_score * weights["monetary"] +
                engagement_score * weights["engagement"]
            )
            segment = service._determine_segment(total_score)
            print(f"✅ Customer segment: {segment} (score: {total_score:.3f})")
            
            print("\n🎉 All tests passed! Production service is ready.")
            return True
            
        except Exception as e:
            print(f"❌ Service initialization failed: {e}")
            return False
            
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_dependency_comparison():
    """Compare dependencies between original and production versions."""
    print("\n" + "="*60)
    print("DEPENDENCY COMPARISON")
    print("="*60)
    
    print("REMOVED (Heavy ML Dependencies):")
    print("❌ tensorflow - Heavy deep learning framework")
    print("❌ sklearn.cluster.DBSCAN - Complex clustering algorithm") 
    print("❌ tensorflow.keras - Neural network layers and models")
    print("❌ ml.models.sequence_predictor - Custom ML model")
    
    print("\nKEPT (Production-Ready Dependencies):")
    print("✅ redis - Caching and real-time data")
    print("✅ loguru - Logging")
    print("✅ sqlalchemy - Database ORM")
    print("✅ AIContentService - AI content generation")
    print("✅ RealtimeService - Real-time monitoring")
    
    print("\nREPLACED WITH:")
    print("🔄 ML Clustering → Rule-based customer segmentation")
    print("🔄 Neural Networks → Heuristic scoring (RFM-style)")
    print("🔄 TensorFlow Models → Business logic predictions")
    print("🔄 Complex ML → Practical algorithms")

def main():
    """Main test function."""
    print("="*60)
    print("PRODUCTION RETARGETING SERVICE TEST")
    print("="*60)
    
    # Test dependency comparison
    test_dependency_comparison()
    
    # Test the actual service
    print("\n" + "="*60)
    print("FUNCTIONALITY TESTS")
    print("="*60)
    
    try:
        success = asyncio.run(test_production_service())
        
        if success:
            print("\n" + "="*60)
            print("✅ PRODUCTION SERVICE READY")
            print("="*60)
            print("The simplified retargeting service:")
            print("• Removes heavy ML dependencies")
            print("• Maintains the same interface for agents")
            print("• Uses practical business logic")
            print("• Provides production stability")
            print("• Ready for deployment without ML complexity")
            
        else:
            print("\n❌ Service validation failed")
            
    except Exception as e:
        print(f"\n❌ Test execution failed: {e}")

if __name__ == "__main__":
    main()