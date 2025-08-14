"""Advanced test utilities and helpers for API testing."""
import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Callable, TypeVar, Tuple
from contextlib import asynccontextmanager
import random
import string

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

T = TypeVar('T')


class PerformanceTimer:
    """Context manager for measuring performance."""
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time
        if self.duration > 1:
            print(f"⚠️  {self.name} took {self.duration:.2f}s")
    
    @property
    def elapsed_ms(self) -> float:
        """Get elapsed time in milliseconds."""
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return (time.time() - self.start_time) * 1000


class APILoadTester:
    """Helper for load testing API endpoints."""
    
    def __init__(self, client: AsyncClient):
        self.client = client
        self.results = []
    
    async def run_concurrent_requests(
        self,
        endpoint: str,
        method: str = "GET",
        headers: Dict[str, str] = None,
        json_data: Any = None,
        num_requests: int = 100,
        max_concurrent: int = 10
    ) -> Dict[str, Any]:
        """Run concurrent requests and collect metrics."""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def make_request():
            async with semaphore:
                start = time.time()
                try:
                    if method == "GET":
                        response = await self.client.get(endpoint, headers=headers)
                    elif method == "POST":
                        response = await self.client.post(endpoint, headers=headers, json=json_data)
                    else:
                        response = await self.client.request(method, endpoint, headers=headers, json=json_data)
                    
                    duration = time.time() - start
                    return {
                        "status": response.status_code,
                        "duration": duration,
                        "success": 200 <= response.status_code < 300
                    }
                except Exception as e:
                    return {
                        "status": 0,
                        "duration": time.time() - start,
                        "success": False,
                        "error": str(e)
                    }
        
        # Run requests
        tasks = [make_request() for _ in range(num_requests)]
        results = await asyncio.gather(*tasks)
        
        # Calculate metrics
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]
        durations = [r["duration"] for r in successful]
        
        return {
            "total_requests": num_requests,
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": len(successful) / num_requests * 100,
            "avg_response_time": sum(durations) / len(durations) if durations else 0,
            "min_response_time": min(durations) if durations else 0,
            "max_response_time": max(durations) if durations else 0,
            "p95_response_time": sorted(durations)[int(len(durations) * 0.95)] if durations else 0,
            "requests_per_second": num_requests / sum(durations) if durations else 0
        }


class DataGenerator:
    """Advanced data generation utilities."""
    
    @staticmethod
    def generate_time_series_data(
        start_date: datetime,
        end_date: datetime,
        interval: str = "daily",
        base_value: float = 1000,
        volatility: float = 0.2,
        trend: float = 0.01
    ) -> List[Dict[str, Any]]:
        """Generate realistic time series data with trends."""
        data = []
        current = start_date
        value = base_value
        
        while current <= end_date:
            # Apply trend and random variation
            value = value * (1 + trend) + random.gauss(0, base_value * volatility)
            value = max(0, value)  # Ensure non-negative
            
            data.append({
                "timestamp": current.isoformat(),
                "value": round(value, 2),
                "date": current.date().isoformat()
            })
            
            # Move to next interval
            if interval == "hourly":
                current += timedelta(hours=1)
            elif interval == "daily":
                current += timedelta(days=1)
            elif interval == "weekly":
                current += timedelta(weeks=1)
            else:
                current += timedelta(days=1)
        
        return data
    
    @staticmethod
    def generate_funnel_data(
        stages: List[str],
        initial_value: int = 10000,
        conversion_rates: Optional[List[float]] = None
    ) -> Dict[str, Any]:
        """Generate marketing funnel data."""
        if conversion_rates is None:
            conversion_rates = [0.5, 0.3, 0.2, 0.1][:len(stages) - 1]
        
        funnel = []
        current_value = initial_value
        
        for i, stage in enumerate(stages):
            funnel.append({
                "stage": stage,
                "value": current_value,
                "conversion_rate": conversion_rates[i] if i < len(conversion_rates) else None
            })
            
            if i < len(conversion_rates):
                current_value = int(current_value * conversion_rates[i])
        
        return {
            "funnel": funnel,
            "overall_conversion": funnel[-1]["value"] / initial_value * 100
        }
    
    @staticmethod
    def generate_ab_test_data(
        variants: List[str],
        sample_size: int = 1000,
        baseline_conversion: float = 0.05,
        effect_sizes: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """Generate A/B test results."""
        results = {}
        
        for variant in variants:
            # Apply effect size if specified
            conversion_rate = baseline_conversion
            if effect_sizes and variant in effect_sizes:
                conversion_rate *= (1 + effect_sizes[variant])
            
            # Generate conversions with some randomness
            conversions = sum(
                1 for _ in range(sample_size) 
                if random.random() < conversion_rate
            )
            
            results[variant] = {
                "sample_size": sample_size,
                "conversions": conversions,
                "conversion_rate": conversions / sample_size,
                "confidence_interval": {
                    "lower": max(0, (conversions / sample_size) - 0.02),
                    "upper": min(1, (conversions / sample_size) + 0.02)
                }
            }
        
        # Calculate statistical significance
        control = results.get(variants[0], {})
        for variant in variants[1:]:
            if variant in results:
                # Simplified significance calculation
                diff = results[variant]["conversion_rate"] - control["conversion_rate"]
                results[variant]["lift"] = diff / control["conversion_rate"] * 100
                results[variant]["significant"] = abs(diff) > 0.01
        
        return results


class MockDataBuilder:
    """Builder pattern for creating complex mock data."""
    
    def __init__(self):
        self.data = {}
    
    def with_field(self, key: str, value: Any) -> 'MockDataBuilder':
        """Add a field to the mock data."""
        self.data[key] = value
        return self
    
    def with_nested(self, key: str, builder: 'MockDataBuilder') -> 'MockDataBuilder':
        """Add nested mock data."""
        self.data[key] = builder.build()
        return self
    
    def with_list(self, key: str, items: List[Any]) -> 'MockDataBuilder':
        """Add a list field."""
        self.data[key] = items
        return self
    
    def with_random_id(self, key: str = "id") -> 'MockDataBuilder':
        """Add a random UUID."""
        import uuid
        self.data[key] = str(uuid.uuid4())
        return self
    
    def with_timestamp(self, key: str = "created_at") -> 'MockDataBuilder':
        """Add current timestamp."""
        self.data[key] = datetime.utcnow().isoformat()
        return self
    
    def build(self) -> Dict[str, Any]:
        """Build the final mock data."""
        return self.data.copy()


class APIResponseValidator:
    """Validate API responses against schemas."""
    
    @staticmethod
    def validate_schema(data: Dict[str, Any], schema: Dict[str, Any]) -> List[str]:
        """Validate data against a schema and return errors."""
        errors = []
        
        def validate_field(field_data: Any, field_schema: Dict[str, Any], path: str = ""):
            field_type = field_schema.get("type")
            required = field_schema.get("required", False)
            
            if field_data is None and required:
                errors.append(f"{path} is required but missing")
                return
            
            if field_data is None:
                return
            
            # Type validation
            type_map = {
                "string": str,
                "integer": int,
                "number": (int, float),
                "boolean": bool,
                "array": list,
                "object": dict
            }
            
            expected_type = type_map.get(field_type)
            if expected_type and not isinstance(field_data, expected_type):
                errors.append(f"{path} should be {field_type} but is {type(field_data).__name__}")
            
            # Nested object validation
            if field_type == "object" and "properties" in field_schema:
                for prop, prop_schema in field_schema["properties"].items():
                    validate_field(
                        field_data.get(prop) if isinstance(field_data, dict) else None,
                        prop_schema,
                        f"{path}.{prop}" if path else prop
                    )
            
            # Array validation
            elif field_type == "array" and "items" in field_schema:
                if isinstance(field_data, list):
                    for i, item in enumerate(field_data):
                        validate_field(item, field_schema["items"], f"{path}[{i}]")
        
        # Validate top-level properties
        if "properties" in schema:
            for field, field_schema in schema["properties"].items():
                validate_field(data.get(field), field_schema, field)
        
        return errors


class TestDataManager:
    """Manage test data lifecycle and cleanup."""
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        self.created_resources = []
    
    async def create_resource(self, model_class: type, **kwargs) -> Any:
        """Create a resource and track it for cleanup."""
        resource = model_class(**kwargs)
        self.db_session.add(resource)
        await self.db_session.commit()
        await self.db_session.refresh(resource)
        
        self.created_resources.append((model_class, resource.id))
        return resource
    
    async def cleanup(self):
        """Clean up all created resources."""
        for model_class, resource_id in reversed(self.created_resources):
            try:
                resource = await self.db_session.get(model_class, resource_id)
                if resource:
                    await self.db_session.delete(resource)
                    await self.db_session.commit()
            except Exception as e:
                print(f"Failed to cleanup {model_class.__name__} {resource_id}: {e}")
        
        self.created_resources.clear()


@asynccontextmanager
async def temporary_campaign(client: AsyncClient, headers: dict, workspace_id: str):
    """Context manager for creating temporary campaigns."""
    from tests.factories import CampaignFactory
    
    # Create campaign
    campaign_data = CampaignFactory.create_campaign_data(workspace_id)
    response = await client.post(
        "/api/campaigns/",
        json=campaign_data,
        headers=headers
    )
    campaign = response.json()
    
    try:
        yield campaign
    finally:
        # Cleanup
        await client.delete(
            f"/api/campaigns/{campaign['id']}",
            headers=headers
        )


def assert_datetime_recent(
    datetime_str: str,
    max_age_seconds: int = 60,
    message: str = "Datetime is not recent"
):
    """Assert that a datetime string represents a recent timestamp."""
    dt = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
    age = datetime.utcnow() - dt.replace(tzinfo=None)
    assert age.total_seconds() < max_age_seconds, f"{message}: {datetime_str} is {age.total_seconds()}s old"


def generate_mock_webhook_payload(event_type: str, **kwargs) -> Dict[str, Any]:
    """Generate mock webhook payloads for testing."""
    payloads = {
        "campaign.created": {
            "event": "campaign.created",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "campaign_id": kwargs.get("campaign_id", "test_campaign_123"),
                "name": kwargs.get("name", "Test Campaign"),
                "status": "draft"
            }
        },
        "campaign.activated": {
            "event": "campaign.activated",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "campaign_id": kwargs.get("campaign_id", "test_campaign_123"),
                "activated_at": datetime.utcnow().isoformat()
            }
        },
        "metrics.threshold_exceeded": {
            "event": "metrics.threshold_exceeded",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "metric": kwargs.get("metric", "spend"),
                "threshold": kwargs.get("threshold", 1000),
                "current_value": kwargs.get("current_value", 1250),
                "campaign_id": kwargs.get("campaign_id", "test_campaign_123")
            }
        }
    }
    
    return payloads.get(event_type, {
        "event": event_type,
        "timestamp": datetime.utcnow().isoformat(),
        "data": kwargs
    })


class RateLimitTester:
    """Test rate limiting behavior."""
    
    @staticmethod
    async def test_rate_limit(
        client: AsyncClient,
        endpoint: str,
        headers: dict,
        expected_limit: int,
        window_seconds: int = 60
    ) -> Dict[str, Any]:
        """Test rate limit enforcement."""
        results = {
            "requests_made": 0,
            "requests_succeeded": 0,
            "rate_limited_at": None,
            "rate_limit_headers": {}
        }
        
        # Make requests until rate limited
        for i in range(expected_limit + 10):
            response = await client.get(endpoint, headers=headers)
            results["requests_made"] += 1
            
            if response.status_code == 429:
                results["rate_limited_at"] = i
                results["rate_limit_headers"] = {
                    "limit": response.headers.get("X-RateLimit-Limit"),
                    "remaining": response.headers.get("X-RateLimit-Remaining"),
                    "reset": response.headers.get("X-RateLimit-Reset")
                }
                break
            elif response.status_code < 400:
                results["requests_succeeded"] += 1
        
        return results