"""
Audit Middleware
Automatically logs all API requests and responses
"""

import time
import json
from typing import Callable, Optional
from uuid import uuid4

from fastapi import Request, Response
from fastapi.responses import StreamingResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from loguru import logger

from core.audit_logger import audit_logger, AuditEventType, AuditSeverity
from core.auth import get_current_user_optional


class AuditMiddleware(BaseHTTPMiddleware):
    """Middleware for automatic audit logging"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.exclude_paths = {
            "/health",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/favicon.ico"
        }
        self.sensitive_paths = {
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/auth/reset-password",
            "/api/v1/payments",
            "/api/v1/billing"
        }
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and log audit event"""
        
        # Skip excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)
            
        # Generate request ID
        request_id = str(uuid4())
        request.state.request_id = request_id
        
        # Start timer
        start_time = time.time()
        
        # Store request body for logging (if not too large)
        request_body = None
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                if int(request.headers.get("content-length", 0)) < 10240:  # 10KB limit
                    body = await request.body()
                    request._body = body  # Store for later use
                    request_body = body.decode("utf-8") if body else None
            except Exception:
                pass
                
        # Process request
        response = None
        error = None
        user = None
        
        try:
            # Get current user if authenticated
            if hasattr(request.state, "user"):
                user = request.state.user
            else:
                # Try to get user from token
                try:
                    from core.database import get_db
                    async for db in get_db():
                        user = await get_current_user_optional(request, db)
                        break
                except Exception:
                    pass
                    
            # Call next middleware/endpoint
            response = await call_next(request)
            
            # Capture response for logging
            response_body = None
            if response.status_code < 400:
                # Only log successful response bodies if small
                if hasattr(response, "body") and len(response.body) < 10240:
                    try:
                        response_body = response.body.decode("utf-8")
                    except Exception:
                        pass
                        
            return response
            
        except Exception as e:
            error = e
            logger.error(f"Request failed: {str(e)}")
            raise
            
        finally:
            # Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Determine event type and severity
            event_type, severity = self._determine_event_type(
                request, response, error
            )
            
            # Build metadata
            metadata = {
                "method": request.method,
                "path": request.url.path,
                "query_params": dict(request.query_params),
                "path_params": dict(request.path_params) if hasattr(request, "path_params") else {},
                "request_id": request_id,
                "user_agent": request.headers.get("user-agent"),
                "referer": request.headers.get("referer"),
                "content_type": request.headers.get("content-type"),
                "accept": request.headers.get("accept")
            }
            
            # Add request body if available and not sensitive
            if request_body and not self._is_sensitive_path(request.url.path):
                try:
                    metadata["request_body"] = json.loads(request_body)
                except Exception:
                    metadata["request_body"] = request_body[:1000]  # First 1000 chars
                    
            # Add response info
            if response:
                metadata["status_code"] = response.status_code
                metadata["response_headers"] = dict(response.headers)
                
                # Add response body for errors
                if response.status_code >= 400 and response_body:
                    try:
                        metadata["response_body"] = json.loads(response_body)
                    except Exception:
                        metadata["response_body"] = response_body[:1000]
                        
            # Add error info
            if error:
                metadata["error_type"] = type(error).__name__
                metadata["error_message"] = str(error)
                
            # Log audit event
            try:
                await audit_logger.log_event(
                    event_type=event_type,
                    severity=severity,
                    action=f"{request.method} {request.url.path}",
                    user_id=str(user.id) if user else None,
                    workspace_id=getattr(user, "workspace_id", None) if user else None,
                    ip_address=request.client.host if request.client else None,
                    outcome="failure" if error or (response and response.status_code >= 400) else "success",
                    duration_ms=duration_ms,
                    metadata=metadata,
                    request_id=request_id
                )
            except Exception as e:
                logger.error(f"Failed to log audit event: {str(e)}")
                
    def _determine_event_type(
        self,
        request: Request,
        response: Optional[Response],
        error: Optional[Exception]
    ) -> tuple[AuditEventType, AuditSeverity]:
        """Determine appropriate event type and severity"""
        
        path = request.url.path
        method = request.method
        
        # Authentication events
        if "/auth/" in path:
            if "login" in path:
                if error or (response and response.status_code == 401):
                    return AuditEventType.AUTH_FAILED, AuditSeverity.WARNING
                return AuditEventType.AUTH_LOGIN, AuditSeverity.INFO
            elif "logout" in path:
                return AuditEventType.AUTH_LOGOUT, AuditSeverity.INFO
            elif "password" in path:
                return AuditEventType.AUTH_PASSWORD_CHANGE, AuditSeverity.WARNING
            elif "mfa" in path:
                if "enable" in path:
                    return AuditEventType.AUTH_MFA_ENABLED, AuditSeverity.INFO
                elif "disable" in path:
                    return AuditEventType.AUTH_MFA_DISABLED, AuditSeverity.WARNING
                else:
                    return AuditEventType.AUTH_MFA_VERIFIED, AuditSeverity.INFO
                    
        # User management
        elif "/users/" in path:
            if method == "POST":
                return AuditEventType.USER_CREATED, AuditSeverity.INFO
            elif method == "PUT" or method == "PATCH":
                return AuditEventType.USER_UPDATED, AuditSeverity.INFO
            elif method == "DELETE":
                return AuditEventType.USER_DELETED, AuditSeverity.WARNING
                
        # Campaign operations
        elif "/campaigns/" in path:
            if method == "POST":
                return AuditEventType.CAMPAIGN_CREATED, AuditSeverity.INFO
            elif method == "PUT" or method == "PATCH":
                return AuditEventType.CAMPAIGN_UPDATED, AuditSeverity.INFO
            elif method == "DELETE":
                return AuditEventType.CAMPAIGN_DELETED, AuditSeverity.WARNING
            elif "start" in path:
                return AuditEventType.CAMPAIGN_STARTED, AuditSeverity.INFO
            elif "pause" in path:
                return AuditEventType.CAMPAIGN_PAUSED, AuditSeverity.INFO
                
        # Financial operations
        elif "/payment" in path or "/billing" in path:
            if "refund" in path:
                return AuditEventType.REFUND_PROCESSED, AuditSeverity.WARNING
            elif error or (response and response.status_code >= 400):
                return AuditEventType.PAYMENT_FAILED, AuditSeverity.ERROR
            else:
                return AuditEventType.PAYMENT_PROCESSED, AuditSeverity.INFO
                
        # API operations
        elif "/api-keys/" in path:
            if method == "POST":
                return AuditEventType.API_KEY_CREATED, AuditSeverity.WARNING
            elif method == "DELETE":
                return AuditEventType.API_KEY_REVOKED, AuditSeverity.WARNING
                
        # Integration events
        elif "/integrations/" in path:
            if "connect" in path:
                return AuditEventType.INTEGRATION_CONNECTED, AuditSeverity.INFO
            elif "disconnect" in path:
                return AuditEventType.INTEGRATION_DISCONNECTED, AuditSeverity.WARNING
            elif error:
                return AuditEventType.INTEGRATION_ERROR, AuditSeverity.ERROR
                
        # Error conditions
        if error:
            return AuditEventType.API_ERROR, AuditSeverity.ERROR
        elif response and response.status_code == 429:
            return AuditEventType.API_RATE_LIMIT_EXCEEDED, AuditSeverity.WARNING
        elif response and response.status_code == 403:
            return AuditEventType.PERMISSION_DENIED, AuditSeverity.WARNING
        elif response and response.status_code >= 500:
            return AuditEventType.SYSTEM_ERROR, AuditSeverity.ERROR
            
        # Default data operations
        if method == "GET":
            return AuditEventType.DATA_READ, AuditSeverity.INFO
        elif method == "POST":
            return AuditEventType.DATA_CREATED, AuditSeverity.INFO
        elif method in ["PUT", "PATCH"]:
            return AuditEventType.DATA_UPDATED, AuditSeverity.INFO
        elif method == "DELETE":
            return AuditEventType.DATA_DELETED, AuditSeverity.WARNING
            
        return AuditEventType.DATA_READ, AuditSeverity.INFO
        
    def _is_sensitive_path(self, path: str) -> bool:
        """Check if path contains sensitive data"""
        return any(sensitive in path for sensitive in self.sensitive_paths)