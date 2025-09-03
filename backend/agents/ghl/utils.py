"""GHL shared utilities and helper functions."""

import asyncio
import hashlib
import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse

import aiohttp
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings

logger = logging.getLogger(__name__)


class GHLUtils:
    """Shared utility functions for GHL automation agent modules."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.base_url = "https://services.leadconnectorhq.com"
        self.headers = {
            "Authorization": f"Bearer {settings.GHL_API_KEY}",
            "Content-Type": "application/json",
            "Version": "2021-07-28",
        }

    # ============================================================================
    # VALIDATION UTILITIES
    # ============================================================================

    async def validate_workspace(self, workspace_id: str) -> Dict[str, Any] | None:
        """Validate workspace exists and return workspace data."""
        try:
            if not workspace_id or not isinstance(workspace_id, str):
                return None

            # Check workspace in database
            from models.billing import Workspace

            result = await self.session.execute(
                select(Workspace).where(Workspace.id == workspace_id),
            )
            workspace = result.scalar_one_or_none()

            if not workspace:
                logger.warning(f"Workspace {workspace_id} not found")
                return None

            return {
                "id": workspace.id,
                "name": workspace.name,
                "status": workspace.status,
                "ghl_location_id": workspace.ghl_location_id,
            }

        except Exception as e:
            logger.error(f"Error validating workspace {workspace_id}: {e}")
            return None

    def validate_email(self, email: str) -> bool:
        """Validate email address format."""
        if not email or not isinstance(email, str):
            return False

        import re

        pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        return bool(re.match(pattern, email.strip().lower()))

    def validate_phone(self, phone: str) -> bool:
        """Validate phone number format."""
        if not phone or not isinstance(phone, str):
            return False

        import re

        # Remove all non-digit characters
        digits = re.sub(r"\D", "", phone)
        # Valid if 10-15 digits
        return 10 <= len(digits) <= 15

    def sanitize_text(self, text: str, max_length: int = 1000) -> str:
        """Sanitize and truncate text input."""
        if not text or not isinstance(text, str):
            return ""

        # Remove potentially harmful characters
        import re

        text = re.sub(r"[<>\"\'%;()&+]", "", text)
        text = text.strip()

        if len(text) > max_length:
            text = text[:max_length] + "..."

        return text

    # ============================================================================
    # GHL API UTILITIES
    # ============================================================================

    async def make_ghl_request(
        self,
        method: str,
        endpoint: str,
        data: Dict | None = None,
        params: Optional[Dict] = None,
        timeout: int = 30,
    ) -> Dict[str, Any]:
        """Make authenticated request to GHL API."""
        try:
            url = f"{self.base_url}/{endpoint.lstrip('/')}"

            async with (
                aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=timeout)
                ) as session,
                session.request(
                    method=method.upper(),
                    url=url,
                    headers=self.headers,
                    json=data if data else None,
                    params=params if params else None,
                ) as response,
            ):
                if response.status == 429:  # Rate limited
                    await asyncio.sleep(1)
                    return await self.make_ghl_request(
                        method, endpoint, data, params, timeout
                    )

                response_data = (
                    await response.json()
                    if response.content_type == "application/json"
                    else {}
                )

                if response.status >= 400:
                    logger.error(f"GHL API error {response.status}: {response_data}")
                    return {
                        "success": False,
                        "error": response_data,
                        "status_code": response.status,
                    }

                return {
                    "success": True,
                    "data": response_data,
                    "status_code": response.status,
                }

        except Exception as e:
            logger.error(f"Error making GHL API request to {endpoint}: {e}")
            return {"success": False, "error": str(e)}

    async def get_ghl_contact(self, contact_id: str) -> Dict[str, Any] | None:
        """Get GHL contact by ID."""
        result = await self.make_ghl_request("GET", f"/contacts/{contact_id}")
        return result.get("data", {}).get("contact") if result.get("success") else None

    async def update_ghl_contact(
        self, contact_id: str, updates: dict[str, Any]
    ) -> bool:
        """Update GHL contact with given data."""
        result = await self.make_ghl_request(
            "PUT",
            f"/contacts/{contact_id}",
            data=updates,
        )
        return result.get("success", False)

    async def add_ghl_contact_tag(self, contact_id: str, tag: str) -> bool:
        """Add tag to GHL contact."""
        if not tag or not isinstance(tag, str):
            return False

        result = await self.make_ghl_request(
            "POST",
            f"/contacts/{contact_id}/tags",
            data={"tags": [tag.strip()]},
        )
        return result.get("success", False)

    # ============================================================================
    # DATA PROCESSING UTILITIES
    # ============================================================================

    def generate_hash(self, data: str | Dict) -> str:
        """Generate MD5 hash from string or dict data."""
        if isinstance(data, dict):
            data = json.dumps(data, sort_keys=True)
        return hashlib.md5(data.encode()).hexdigest()

    def parse_datetime(self, dt_string: str) -> datetime | None:
        """Parse datetime string with multiple format support."""
        if not dt_string:
            return None

        formats = [
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%m/%d/%Y %H:%M:%S",
            "%m/%d/%Y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(dt_string, fmt).replace(tzinfo=UTC)
            except ValueError:
                continue

        logger.warning(f"Could not parse datetime: {dt_string}")
        return None

    def calculate_time_window(self, hours: int = 24) -> tuple[datetime, datetime]:
        """Calculate time window from now back to specified hours."""
        end_time = datetime.now(UTC)
        start_time = end_time - timedelta(hours=hours)
        return start_time, end_time

    def chunk_list(self, items: list[Any], chunk_size: int = 100) -> List[List[Any]]:
        """Split list into chunks of specified size."""
        if chunk_size <= 0:
            return [items]
        return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]

    # ============================================================================
    # SENTIMENT & TEXT ANALYSIS
    # ============================================================================

    def analyze_sentiment(self, text: str) -> dict[str, Any]:
        """Analyze sentiment of text using simple keyword-based approach."""
        if not text or not isinstance(text, str):
            return {"sentiment": "neutral", "confidence": 0.0}

        text = text.lower().strip()

        positive_words = [
            "good",
            "great",
            "excellent",
            "amazing",
            "love",
            "perfect",
            "awesome",
            "fantastic",
            "wonderful",
            "satisfied",
            "happy",
            "pleased",
        ]
        negative_words = [
            "bad",
            "terrible",
            "awful",
            "hate",
            "horrible",
            "disappointed",
            "angry",
            "frustrated",
            "upset",
            "dissatisfied",
        ]

        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)

        total_words = len(text.split())
        if total_words == 0:
            return {"sentiment": "neutral", "confidence": 0.0}

        if positive_count > negative_count:
            sentiment = "positive"
            confidence = min(positive_count / total_words * 2, 1.0)
        elif negative_count > positive_count:
            sentiment = "negative"
            confidence = min(negative_count / total_words * 2, 1.0)
        else:
            sentiment = "neutral"
            confidence = 0.5

        return {
            "sentiment": sentiment,
            "confidence": round(confidence, 2),
            "positive_indicators": positive_count,
            "negative_indicators": negative_count,
        }

    def extract_keywords(self, text: str, max_keywords: int = 10) -> list[str]:
        """Extract keywords from text using simple frequency analysis."""
        if not text or not isinstance(text, str):
            return []

        import re
        from collections import Counter

        # Remove common stop words
        stop_words = {
            "the",
            "a",
            "an",
            "and",
            "or",
            "but",
            "in",
            "on",
            "at",
            "to",
            "for",
            "of",
            "with",
            "by",
            "is",
            "are",
            "was",
            "were",
            "be",
            "been",
            "have",
            "has",
            "had",
            "do",
            "does",
            "did",
            "will",
            "would",
            "could",
            "should",
        }

        # Extract words (3+ characters, alphanumeric)
        words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
        filtered_words = [word for word in words if word not in stop_words]

        # Count frequency and return top keywords
        word_counts = Counter(filtered_words)
        return [word for word, count in word_counts.most_common(max_keywords)]

    # ============================================================================
    # METRICS & CALCULATION UTILITIES
    # ============================================================================

    def calculate_percentage(self, part: float, total: float) -> float:
        """Calculate percentage with zero division protection."""
        if total == 0:
            return 0.0
        return round((part / total) * 100, 2)

    def calculate_average(self, values: list[float]) -> float:
        """Calculate average with empty list protection."""
        if not values:
            return 0.0
        return round(sum(values) / len(values), 2)

    def calculate_growth_rate(self, old_value: float, new_value: float) -> float:
        """Calculate growth rate percentage."""
        if old_value == 0:
            return 0.0 if new_value == 0 else 100.0
        return round(((new_value - old_value) / old_value) * 100, 2)

    # ============================================================================
    # ERROR HANDLING & MONITORING
    # ============================================================================

    def create_error_response(
        self, error: str, details: Dict | None = None
    ) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            "success": False,
            "error": str(error),
            "details": details or {},
            "timestamp": datetime.now(UTC).isoformat(),
        }

    def create_success_response(
        self, data: Any, message: str | None = None
    ) -> Dict[str, Any]:
        """Create standardized success response."""
        return {
            "success": True,
            "data": data,
            "message": message,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    async def log_automation_event(
        self, workspace_id: str, event_type: str, details: dict[str, Any]
    ) -> None:
        """Log automation event for monitoring and debugging."""
        try:
            {
                "workspace_id": workspace_id,
                "event_type": event_type,
                "details": json.dumps(details),
                "occurred_at": datetime.now(UTC),
            }

            # Log to database if needed
            logger.info(
                f"Automation event [{event_type}] for workspace {workspace_id}: {details}",
            )

        except Exception as e:
            logger.error(f"Error logging automation event: {e}")


# Global utility functions for standalone use
def format_phone_number(phone: str) -> str:
    """Format phone number to standard format."""
    if not phone:
        return ""

    import re

    digits = re.sub(r"\D", "", phone)

    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    elif len(digits) == 11 and digits[0] == "1":
        return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    else:
        return phone


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length with suffix."""
    if not text or len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def safe_get(data: dict, *keys, default=None) -> Any:
    """Safely get nested dictionary value with fallback."""
    for key in keys:
        if isinstance(data, dict) and key in data:
            data = data[key]
        else:
            return default
    return data
