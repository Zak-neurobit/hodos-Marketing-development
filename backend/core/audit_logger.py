"""
Advanced Audit Logging System
Comprehensive audit trail for security, compliance, and debugging
"""

import json
import asyncio
import hashlib
from typing import Dict, Any, Optional, List, Union
from datetime import datetime, timedelta
from enum import Enum
from contextlib import asynccontextmanager
import traceback
from uuid import uuid4

from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from loguru import logger
import redis.asyncio as redis
from pydantic import BaseModel, Field

from core.config import settings
from models import User


class AuditEventType(str, Enum):
    """Types of audit events"""
    # Authentication
    AUTH_LOGIN = "auth.login"
    AUTH_LOGOUT = "auth.logout"
    AUTH_FAILED = "auth.failed"
    AUTH_TOKEN_REFRESH = "auth.token_refresh"
    AUTH_PASSWORD_CHANGE = "auth.password_change"
    AUTH_MFA_ENABLED = "auth.mfa_enabled"
    AUTH_MFA_DISABLED = "auth.mfa_disabled"
    AUTH_MFA_VERIFIED = "auth.mfa_verified"
    
    # User Management
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    USER_ACTIVATED = "user.activated"
    USER_DEACTIVATED = "user.deactivated"
    USER_ROLE_CHANGED = "user.role_changed"
    
    # Data Access
    DATA_READ = "data.read"
    DATA_CREATED = "data.created"
    DATA_UPDATED = "data.updated"
    DATA_DELETED = "data.deleted"
    DATA_EXPORTED = "data.exported"
    DATA_IMPORTED = "data.imported"
    
    # Campaign Operations
    CAMPAIGN_CREATED = "campaign.created"
    CAMPAIGN_UPDATED = "campaign.updated"
    CAMPAIGN_DELETED = "campaign.deleted"
    CAMPAIGN_STARTED = "campaign.started"
    CAMPAIGN_PAUSED = "campaign.paused"
    CAMPAIGN_COMPLETED = "campaign.completed"
    
    # Financial
    PAYMENT_PROCESSED = "payment.processed"
    PAYMENT_FAILED = "payment.failed"
    SUBSCRIPTION_CREATED = "subscription.created"
    SUBSCRIPTION_UPDATED = "subscription.updated"
    SUBSCRIPTION_CANCELLED = "subscription.cancelled"
    REFUND_PROCESSED = "refund.processed"
    
    # API Operations
    API_KEY_CREATED = "api.key_created"
    API_KEY_REVOKED = "api.key_revoked"
    API_RATE_LIMIT_EXCEEDED = "api.rate_limit_exceeded"
    API_ERROR = "api.error"
    
    # Security
    SECURITY_ALERT = "security.alert"
    SECURITY_BREACH_ATTEMPT = "security.breach_attempt"
    PERMISSION_DENIED = "permission.denied"
    SUSPICIOUS_ACTIVITY = "suspicious.activity"
    
    # System
    SYSTEM_CONFIG_CHANGED = "system.config_changed"
    SYSTEM_MAINTENANCE = "system.maintenance"
    SYSTEM_ERROR = "system.error"
    SYSTEM_BACKUP = "system.backup"
    
    # Integration
    INTEGRATION_CONNECTED = "integration.connected"
    INTEGRATION_DISCONNECTED = "integration.disconnected"
    INTEGRATION_SYNC = "integration.sync"
    INTEGRATION_ERROR = "integration.error"


class AuditSeverity(str, Enum):
    """Severity levels for audit events"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditEvent(BaseModel):
    """Audit event model"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    event_type: AuditEventType
    severity: AuditSeverity = AuditSeverity.INFO
    user_id: Optional[str] = None
    workspace_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    action: str
    outcome: str = "success"
    duration_ms: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    error_details: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None
    correlation_id: Optional[str] = None
    fingerprint: Optional[str] = None


class AuditLogger:
    """Advanced audit logging service"""
    
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self.buffer: List[AuditEvent] = []
        self.buffer_size = 100
        self.flush_interval = 5  # seconds
        self.retention_days = {
            AuditSeverity.DEBUG: 7,
            AuditSeverity.INFO: 30,
            AuditSeverity.WARNING: 90,
            AuditSeverity.ERROR: 180,
            AuditSeverity.CRITICAL: 365
        }
        self.sensitive_fields = {
            "password", "token", "secret", "api_key", "credit_card",
            "ssn", "bank_account", "private_key"
        }
        
    async def initialize(self):
        """Initialize the audit logger"""
        self.redis = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            decode_responses=True
        )
        
        # Start background flush task
        asyncio.create_task(self._flush_worker())
        
        logger.info("Audit logger initialized")
        
    async def log_event(
        self,
        event_type: AuditEventType,
        action: str,
        user_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        outcome: str = "success",
        duration_ms: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        error_details: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ) -> AuditEvent:
        """Log an audit event"""
        
        # Extract request details
        ip_address = None
        user_agent = None
        session_id = None
        request_id = None
        
        if request:
            ip_address = request.client.host if request.client else None
            user_agent = request.headers.get("User-Agent")
            session_id = request.headers.get("X-Session-ID")
            request_id = request.headers.get("X-Request-ID")
            
        # Sanitize metadata
        if metadata:
            metadata = self._sanitize_data(metadata)
            
        # Create audit event
        event = AuditEvent(
            event_type=event_type,
            severity=severity,
            user_id=user_id,
            workspace_id=workspace_id,
            ip_address=ip_address,
            user_agent=user_agent,
            session_id=session_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            outcome=outcome,
            duration_ms=duration_ms,
            metadata=metadata or {},
            error_details=error_details,
            request_id=request_id,
            correlation_id=request_id  # Can be overridden
        )
        
        # Generate fingerprint for deduplication
        event.fingerprint = self._generate_fingerprint(event)
        
        # Add to buffer
        self.buffer.append(event)
        
        # Flush if buffer is full
        if len(self.buffer) >= self.buffer_size:
            await self._flush_buffer()
            
        # Log critical events immediately
        if severity == AuditSeverity.CRITICAL:
            await self._flush_buffer()
            
        return event
        
    async def log_request(
        self,
        request: Request,
        response: Response,
        duration_ms: int,
        user: Optional[User] = None,
        error: Optional[Exception] = None
    ):
        """Log API request/response"""
        
        # Determine event type and severity
        if error:
            event_type = AuditEventType.API_ERROR
            severity = AuditSeverity.ERROR
            outcome = "failure"
            error_details = {
                "error_type": type(error).__name__,
                "error_message": str(error),
                "traceback": traceback.format_exc()
            }
        else:
            event_type = AuditEventType.DATA_READ  # Default, can be more specific
            severity = AuditSeverity.INFO
            outcome = "success"
            error_details = None
            
        # Extract metadata
        metadata = {
            "method": request.method,
            "path": request.url.path,
            "query_params": dict(request.query_params),
            "status_code": response.status_code,
            "response_size": response.headers.get("content-length", 0)
        }
        
        # Log event
        await self.log_event(
            event_type=event_type,
            action=f"{request.method} {request.url.path}",
            user_id=str(user.id) if user else None,
            workspace_id=getattr(user, "workspace_id", None) if user else None,
            severity=severity,
            outcome=outcome,
            duration_ms=duration_ms,
            metadata=metadata,
            error_details=error_details,
            request=request
        )
        
    async def search_events(
        self,
        workspace_id: Optional[str] = None,
        user_id: Optional[str] = None,
        event_types: Optional[List[AuditEventType]] = None,
        severities: Optional[List[AuditSeverity]] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        outcome: Optional[str] = None,
        ip_address: Optional[str] = None,
        search_query: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditEvent]:
        """Search audit events"""
        
        # Build search pattern
        pattern = "audit:event:*"
        if workspace_id:
            pattern = f"audit:event:{workspace_id}:*"
            
        events = []
        
        # Scan Redis for matching events
        async for key in self.redis.scan_iter(match=pattern):
            event_data = await self.redis.get(key)
            if event_data:
                try:
                    event = AuditEvent.parse_raw(event_data)
                    
                    # Apply filters
                    if user_id and event.user_id != user_id:
                        continue
                    if event_types and event.event_type not in event_types:
                        continue
                    if severities and event.severity not in severities:
                        continue
                    if resource_type and event.resource_type != resource_type:
                        continue
                    if resource_id and event.resource_id != resource_id:
                        continue
                    if outcome and event.outcome != outcome:
                        continue
                    if ip_address and event.ip_address != ip_address:
                        continue
                        
                    # Date filters
                    if start_date and event.timestamp < start_date:
                        continue
                    if end_date and event.timestamp > end_date:
                        continue
                        
                    # Text search in action and metadata
                    if search_query:
                        search_text = f"{event.action} {json.dumps(event.metadata)}".lower()
                        if search_query.lower() not in search_text:
                            continue
                            
                    events.append(event)
                    
                except Exception as e:
                    logger.error(f"Error parsing audit event: {str(e)}")
                    
        # Sort by timestamp descending
        events.sort(key=lambda x: x.timestamp, reverse=True)
        
        # Apply pagination
        return events[offset:offset + limit]
        
    async def get_event_statistics(
        self,
        workspace_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get audit event statistics"""
        
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
            
        events = await self.search_events(
            workspace_id=workspace_id,
            start_date=start_date,
            end_date=end_date,
            limit=10000  # Reasonable limit for statistics
        )
        
        # Calculate statistics
        stats = {
            "total_events": len(events),
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "by_type": {},
            "by_severity": {},
            "by_outcome": {},
            "by_user": {},
            "by_resource_type": {},
            "top_actions": {},
            "error_rate": 0,
            "average_duration_ms": 0
        }
        
        total_duration = 0
        duration_count = 0
        
        for event in events:
            # By type
            if event.event_type not in stats["by_type"]:
                stats["by_type"][event.event_type] = 0
            stats["by_type"][event.event_type] += 1
            
            # By severity
            if event.severity not in stats["by_severity"]:
                stats["by_severity"][event.severity] = 0
            stats["by_severity"][event.severity] += 1
            
            # By outcome
            if event.outcome not in stats["by_outcome"]:
                stats["by_outcome"][event.outcome] = 0
            stats["by_outcome"][event.outcome] += 1
            
            # By user
            if event.user_id:
                if event.user_id not in stats["by_user"]:
                    stats["by_user"][event.user_id] = 0
                stats["by_user"][event.user_id] += 1
                
            # By resource type
            if event.resource_type:
                if event.resource_type not in stats["by_resource_type"]:
                    stats["by_resource_type"][event.resource_type] = 0
                stats["by_resource_type"][event.resource_type] += 1
                
            # Top actions
            if event.action not in stats["top_actions"]:
                stats["top_actions"][event.action] = 0
            stats["top_actions"][event.action] += 1
            
            # Duration
            if event.duration_ms:
                total_duration += event.duration_ms
                duration_count += 1
                
        # Calculate error rate
        if stats["total_events"] > 0:
            error_count = stats["by_outcome"].get("failure", 0)
            stats["error_rate"] = (error_count / stats["total_events"]) * 100
            
        # Calculate average duration
        if duration_count > 0:
            stats["average_duration_ms"] = total_duration / duration_count
            
        # Sort and limit top actions
        stats["top_actions"] = dict(
            sorted(stats["top_actions"].items(), key=lambda x: x[1], reverse=True)[:10]
        )
        
        # Sort and limit top users
        stats["by_user"] = dict(
            sorted(stats["by_user"].items(), key=lambda x: x[1], reverse=True)[:10]
        )
        
        return stats
        
    async def get_user_activity(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[AuditEvent]:
        """Get activity for a specific user"""
        
        return await self.search_events(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        
    async def get_suspicious_activity(
        self,
        workspace_id: Optional[str] = None,
        threshold: int = 5
    ) -> List[Dict[str, Any]]:
        """Detect suspicious activity patterns"""
        
        suspicious = []
        
        # Get recent events
        start_date = datetime.utcnow() - timedelta(hours=1)
        events = await self.search_events(
            workspace_id=workspace_id,
            start_date=start_date,
            limit=1000
        )
        
        # Group by user and IP
        user_activity = {}
        ip_activity = {}
        
        for event in events:
            # Track failed authentications
            if event.event_type == AuditEventType.AUTH_FAILED:
                key = f"{event.user_id or 'anonymous'}:{event.ip_address}"
                if key not in user_activity:
                    user_activity[key] = []
                user_activity[key].append(event)
                
            # Track rate limit violations
            if event.event_type == AuditEventType.API_RATE_LIMIT_EXCEEDED:
                if event.ip_address and event.ip_address not in ip_activity:
                    ip_activity[event.ip_address] = []
                ip_activity[event.ip_address].append(event)
                
        # Check for suspicious patterns
        for key, failures in user_activity.items():
            if len(failures) >= threshold:
                suspicious.append({
                    "type": "multiple_auth_failures",
                    "user_id": failures[0].user_id,
                    "ip_address": failures[0].ip_address,
                    "count": len(failures),
                    "events": failures
                })
                
        for ip, violations in ip_activity.items():
            if len(violations) >= threshold:
                suspicious.append({
                    "type": "rate_limit_abuse",
                    "ip_address": ip,
                    "count": len(violations),
                    "events": violations
                })
                
        return suspicious
        
    async def export_audit_log(
        self,
        workspace_id: str,
        format: str = "json",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> bytes:
        """Export audit log for compliance"""
        
        events = await self.search_events(
            workspace_id=workspace_id,
            start_date=start_date,
            end_date=end_date,
            limit=10000  # Reasonable export limit
        )
        
        if format == "json":
            data = {
                "export_date": datetime.utcnow().isoformat(),
                "workspace_id": workspace_id,
                "event_count": len(events),
                "events": [event.dict() for event in events]
            }
            return json.dumps(data, indent=2, default=str).encode()
            
        elif format == "csv":
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Header
            writer.writerow([
                "Timestamp", "Event Type", "Severity", "User ID",
                "IP Address", "Action", "Outcome", "Resource Type",
                "Resource ID", "Duration (ms)", "Metadata"
            ])
            
            # Data
            for event in events:
                writer.writerow([
                    event.timestamp.isoformat(),
                    event.event_type,
                    event.severity,
                    event.user_id or "",
                    event.ip_address or "",
                    event.action,
                    event.outcome,
                    event.resource_type or "",
                    event.resource_id or "",
                    event.duration_ms or "",
                    json.dumps(event.metadata)
                ])
                
            return output.getvalue().encode()
            
        else:
            raise ValueError(f"Unsupported format: {format}")
            
    async def cleanup_old_events(self):
        """Clean up old audit events based on retention policy"""
        
        deleted_count = 0
        
        for severity, retention_days in self.retention_days.items():
            cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
            
            # Find and delete old events
            pattern = "audit:event:*"
            async for key in self.redis.scan_iter(match=pattern):
                event_data = await self.redis.get(key)
                if event_data:
                    try:
                        event = AuditEvent.parse_raw(event_data)
                        if event.severity == severity and event.timestamp < cutoff_date:
                            await self.redis.delete(key)
                            deleted_count += 1
                    except Exception as e:
                        logger.error(f"Error processing event for cleanup: {str(e)}")
                        
        logger.info(f"Cleaned up {deleted_count} old audit events")
        return deleted_count
        
    def _sanitize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive information from data"""
        
        sanitized = {}
        
        for key, value in data.items():
            # Check if key contains sensitive field
            if any(sensitive in key.lower() for sensitive in self.sensitive_fields):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_data(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    self._sanitize_data(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
                
        return sanitized
        
    def _generate_fingerprint(self, event: AuditEvent) -> str:
        """Generate fingerprint for event deduplication"""
        
        fingerprint_data = f"{event.event_type}:{event.user_id}:{event.action}:{event.resource_type}:{event.resource_id}"
        return hashlib.sha256(fingerprint_data.encode()).hexdigest()[:16]
        
    async def _flush_buffer(self):
        """Flush buffered events to storage"""
        
        if not self.buffer:
            return
            
        events_to_flush = self.buffer[:]
        self.buffer.clear()
        
        for event in events_to_flush:
            try:
                # Store in Redis with TTL based on severity
                ttl = self.retention_days.get(event.severity, 30) * 86400
                key = f"audit:event:{event.workspace_id or 'global'}:{event.id}"
                
                await self.redis.setex(
                    key,
                    ttl,
                    event.json()
                )
                
                # Also store in time-series index for efficient querying
                score = event.timestamp.timestamp()
                await self.redis.zadd(
                    f"audit:timeline:{event.workspace_id or 'global'}",
                    {event.id: score}
                )
                
                # Store by event type for filtering
                await self.redis.sadd(
                    f"audit:type:{event.event_type}",
                    event.id
                )
                
                # Store by user for user activity tracking
                if event.user_id:
                    await self.redis.zadd(
                        f"audit:user:{event.user_id}",
                        {event.id: score}
                    )
                    
            except Exception as e:
                logger.error(f"Error flushing audit event: {str(e)}")
                
    async def _flush_worker(self):
        """Background worker to flush buffer periodically"""
        
        while True:
            try:
                await asyncio.sleep(self.flush_interval)
                await self._flush_buffer()
            except Exception as e:
                logger.error(f"Error in flush worker: {str(e)}")


# Global audit logger instance
audit_logger = AuditLogger()


@asynccontextmanager
async def audit_context(
    event_type: AuditEventType,
    action: str,
    **kwargs
):
    """Context manager for audit logging with automatic timing"""
    
    start_time = datetime.utcnow()
    error = None
    
    try:
        yield
    except Exception as e:
        error = e
        raise
    finally:
        duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        
        await audit_logger.log_event(
            event_type=event_type,
            action=action,
            duration_ms=duration_ms,
            outcome="failure" if error else "success",
            error_details={
                "error_type": type(error).__name__,
                "error_message": str(error)
            } if error else None,
            **kwargs
        )