"""
Mock dependencies for testing Agent Marketplace without external packages.
"""

import sys
from unittest.mock import Mock, MagicMock

# Mock Stripe
stripe_mock = Mock()
stripe_mock.api_key = ""
stripe_mock.PaymentIntent = Mock()
stripe_mock.PaymentIntent.create = Mock(return_value=Mock(status='succeeded', id='test_payment'))
stripe_mock.error = Mock()
stripe_mock.error.StripeError = Exception

# Mock cache_service
cache_service_mock = Mock()
cache_service_mock.get = MagicMock(return_value={})
cache_service_mock.set = MagicMock(return_value=True)
cache_service_mock.keys = MagicMock(return_value=[])
cache_service_mock.zadd = MagicMock(return_value=True)
cache_service_mock.zrevrange = MagicMock(return_value=[])
cache_service_mock.sadd = MagicMock(return_value=True)
cache_service_mock.sismember = MagicMock(return_value=False)

# Mock settings
settings_mock = Mock()
settings_mock.STRIPE_SECRET_KEY = "test_stripe_key"

# Mock stripe_service
stripe_service_mock = Mock()
stripe_service_mock.process_marketplace_payment = MagicMock(return_value={"success": True})

# Install mocks
sys.modules['stripe'] = stripe_mock
sys.modules['core.cache'] = Mock(cache_service=cache_service_mock)
sys.modules['core.config'] = Mock(settings=settings_mock)
sys.modules['services.stripe_service'] = Mock(stripe_service=stripe_service_mock)