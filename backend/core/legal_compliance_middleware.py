"""Legal Compliance Middleware for Law Firm Marketing Platform.

CORS configuration, security headers, and compliance controls specifically
designed for legal industry requirements.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, Dict

from fastapi import Request, Response
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware

from .security_config import security_settings


class LegalCORSMiddleware:
    """Enhanced CORS middleware with legal industry compliance features."""

    def __init__(self):
        self.allowed_law_firm_domains = {
            # Common law firm domain patterns
            r".*\.law$",
            r".*\.legal$",
            r".*lawyers\.com$",
            r".*\.attorneys\.com$",
            r".*lawfirm\.com$",
            r".*legal\.com$",
        }

        # Compliance frameworks that restrict cross-origin requests
        self.compliance_restricted_endpoints = {
            "/api/v1/clients": {"gdpr", "attorney_client_privilege"},
            "/api/v1/cases": {"attorney_client_privilege", "work_product"},
            "/api/v1/billing": {"confidential", "gdpr"},
            "/api/v1/documents": {"attorney_client_privilege", "work_product"},
            "/api/v1/communications": {"attorney_client_privilege"},
        }

    def create_cors_middleware(self) -> CORSMiddleware:
        """Create CORS middleware with law firm specific settings."""
        # Get allowed origins from settings
        allowed_origins = security_settings.cors_origins or []

        # In development, allow localhost and common dev ports
        if security_settings.is_development:
            dev_origins = [
                "http://localhost:3000",
                "http://localhost:3001",
                "http://localhost:8000",
                "http://localhost:8080",
                "https://localhost:3000",
                "https://localhost:3001",
            ]
            allowed_origins.extend(dev_origins)

        return CORSMiddleware(
            allow_origins=allowed_origins,
            allow_credentials=True,  # Required for law firm authentication
            allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            allow_headers=[
                "Authorization",
                "Content-Type",
                "X-Requested-With",
                "X-CSRF-Token",
                "X-Client-ID",
                "X-Firm-ID",
                "X-Matter-ID",
                "X-Ethical-Wall-Group",
                "Accept",
                "Accept-Language",
                "Cache-Control",
            ],
            expose_headers=[
                "X-Total-Count",
                "X-Rate-Limit-Remaining",
                "X-Rate-Limit-Reset",
                "X-Session-Expires",
                "X-Compliance-Level",
                "X-Data-Classification",
            ],
            max_age=security_settings.cors_max_age,
        )

    def validate_origin_for_endpoint(
        self,
        origin: str,
        endpoint: str,
        compliance_level: str,
    ) -> bool:
        """Validate origin against endpoint-specific compliance requirements."""

        # Get compliance requirements for endpoint
        endpoint_requirements = self.compliance_restricted_endpoints.get(
            endpoint,
            set(),
        )

        # If endpoint has compliance restrictions
        if endpoint_requirements:
            # Check if current compliance level allows access
            if compliance_level not in endpoint_requirements:
                logger.warning(
                    f"Origin {origin} blocked from {endpoint} due to compliance level {compliance_level}",
                )
                return False

        return True


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Comprehensive security headers middleware for legal compliance."""

    def __init__(self, app):
        super().__init__(app)
        self.csp_nonce_cache = {}  # Cache for CSP nonces

        # Legal industry specific security policies
        self.legal_csp_policy = self._build_legal_csp_policy()
        self.legal_permissions_policy = self._build_legal_permissions_policy()

    async def dispatch(self, request: Request, call_next) -> Response:
        """Add comprehensive security headers to all responses."""
        response = await call_next(request)

        # Generate unique nonce for this request
        nonce = self._generate_csp_nonce()

        # Core security headers
        security_headers = {
            # Prevent MIME type sniffing
            "X-Content-Type-Options": "nosniff",
            # Prevent clickjacking
            "X-Frame-Options": "DENY",
            # XSS protection (legacy but still useful)
            "X-XSS-Protection": "1; mode=block",
            # Referrer policy for privacy
            "Referrer-Policy": "strict-origin-when-cross-origin",
            # Remove server information disclosure
            "Server": "LawFirm-API",
            # Prevent Adobe Flash/PDF policies
            "X-Permitted-Cross-Domain-Policies": "none",
            # IE specific - prevent file download execution
            "X-Download-Options": "noopen",
            # Disable DNS prefetching for privacy
            "X-DNS-Prefetch-Control": "off",
            # Prevent robots indexing (confidential data)
            "X-Robots-Tag": "noindex, nofollow, noarchive, nosnippet, noimageindex",
            # Custom legal compliance headers
            "X-Legal-Compliance": "attorney-client-privilege",
            "X-Data-Retention": f"{security_settings.compliance_config.data_retention_years}years",
            "X-Ethical-Wall-Enabled": "true"
            if security_settings.compliance_config.ethical_wall_enforcement
            else "false",
        }

        # HSTS (HTTP Strict Transport Security) - Force HTTPS
        if request.url.scheme == "https" or security_settings.is_production:
            hsts_value = (
                f"max-age={security_settings.security_headers.hsts_max_age_seconds}"
            )
            if security_settings.security_headers.hsts_include_subdomains:
                hsts_value += "; includeSubDomains"
            if security_settings.security_headers.hsts_preload:
                hsts_value += "; preload"
            security_headers["Strict-Transport-Security"] = hsts_value

        # Content Security Policy with nonce
        csp_policy = self.legal_csp_policy.replace("{nonce}", nonce)
        security_headers["Content-Security-Policy"] = csp_policy

        # Report-Only CSP for testing (optional)
        if not security_settings.is_production:
            security_headers["Content-Security-Policy-Report-Only"] = csp_policy

        # Permissions Policy (Feature Policy replacement)
        security_headers["Permissions-Policy"] = self.legal_permissions_policy

        # Cross-Origin policies
        security_headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        security_headers["Cross-Origin-Opener-Policy"] = "same-origin"
        security_headers["Cross-Origin-Resource-Policy"] = "same-site"

        # Cache control for sensitive endpoints
        if self._is_sensitive_endpoint(request.url.path):
            security_headers.update(
                {
                    "Cache-Control": "no-store, no-cache, must-revalidate, private, max-age=0",
                    "Pragma": "no-cache",
                    "Expires": "0",
                    "X-Data-Classification": "confidential",
                },
            )
        else:
            # Allow caching for public resources
            security_headers["Cache-Control"] = "public, max-age=300"
            security_headers["X-Data-Classification"] = "public"

        # Add custom headers from settings
        security_headers.update(security_settings.security_headers.additional_headers)

        # Apply all headers to response
        for header, value in security_headers.items():
            response.headers[header] = value

        # Log security header application
        if security_settings.audit_config.log_system_configuration_changes:
            await self._log_security_headers(request, len(security_headers))

        return response

    def _build_legal_csp_policy(self) -> str:
        """Build Content Security Policy for legal industry."""
        if security_settings.is_production:
            # Strict CSP for production
            directives = [
                "default-src 'self'",
                "script-src 'self' 'nonce-{nonce}' 'strict-dynamic'",
                "style-src 'self' 'nonce-{nonce}' https://fonts.googleapis.com",
                "font-src 'self' https://fonts.gstatic.com data:",
                "img-src 'self' data: https: blob:",
                "connect-src 'self' wss: https:",
                "media-src 'self' https: blob:",
                "object-src 'none'",
                "base-uri 'self'",
                "form-action 'self'",
                "frame-ancestors 'none'",  # Prevent embedding
                "frame-src 'none'",  # No iframes allowed
                "worker-src 'self'",
                "manifest-src 'self'",
                "upgrade-insecure-requests",
            ]

            # Add reporting if configured
            if security_settings.security_headers.csp_report_uri:
                directives.append(
                    f"report-uri {security_settings.security_headers.csp_report_uri}",
                )

        else:
            # More permissive for development
            directives = [
                "default-src 'self'",
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com",
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net",
                "font-src 'self' https://fonts.gstatic.com data:",
                "img-src 'self' data: blob: https:",
                "connect-src 'self' ws: wss: http: https:",
                "media-src 'self' blob: https:",
                "object-src 'none'",
                "base-uri 'self'",
                "form-action 'self'",
                "frame-ancestors 'self' http://localhost:* https://localhost:*",
            ]

        return "; ".join(directives)

    def _build_legal_permissions_policy(self) -> str:
        """Build Permissions Policy for legal industry privacy."""
        # Restrictive permissions for law firms
        permissions = [
            "camera=()",  # No camera access
            "microphone=()",  # No microphone access (unless explicitly needed)
            "geolocation=()",  # No location tracking
            "payment=()",  # No payment API access
            "usb=()",  # No USB access
            "magnetometer=()",  # No sensor access
            "gyroscope=()",
            "accelerometer=()",
            "ambient-light-sensor=()",
            "autoplay=(self)",  # Allow autoplay only on same origin
            "encrypted-media=(self)",  # Allow encrypted media on same origin
            "fullscreen=(self)",  # Allow fullscreen on same origin
            "picture-in-picture=()",  # No PiP
            "sync-xhr=()",  # No synchronous XHR (deprecated anyway)
            "clipboard-read=(self)",  # Allow clipboard read on same origin only
            "clipboard-write=(self)",  # Allow clipboard write on same origin only
            "web-share=(self)",  # Allow web share on same origin only
        ]

        return ", ".join(permissions)

    def _generate_csp_nonce(self) -> str:
        """Generate cryptographically secure nonce for CSP."""
        import secrets

        return secrets.token_urlsafe(16)

    def _is_sensitive_endpoint(self, path: str) -> bool:
        """Check if endpoint handles sensitive legal data."""
        sensitive_patterns = [
            "/api/v1/auth",
            "/api/v1/clients",
            "/api/v1/cases",
            "/api/v1/documents",
            "/api/v1/billing",
            "/api/v1/communications",
            "/api/v1/notes",
            "/api/v1/admin",
        ]
        return any(path.startswith(pattern) for pattern in sensitive_patterns)

    async def _log_security_headers(self, request: Request, header_count: int):
        """Log security header application for audit trail."""
        {
            "timestamp": datetime.now(UTC).isoformat(),
            "event_type": "security_headers_applied",
            "path": request.url.path,
            "method": request.method,
            "header_count": header_count,
            "client_ip": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", "unknown")[:100],
        }

        logger.info(
            f"Security headers applied: {header_count} headers for {request.url.path}",
        )


class ComplianceValidationMiddleware(BaseHTTPMiddleware):
    """Middleware to validate requests against legal compliance requirements."""

    def __init__(self, app):
        super().__init__(app)

        # Compliance validation rules
        self.compliance_rules = {
            "gdpr": {
                "required_headers": ["X-Consent-Given"],
                "data_processing_endpoints": ["/api/v1/clients", "/api/v1/analytics"],
                "retention_check": True,
            },
            "attorney_client_privilege": {
                "required_headers": ["X-Attorney-Client-Privileged"],
                "protected_endpoints": ["/api/v1/communications", "/api/v1/notes"],
                "audit_required": True,
            },
            "ethical_walls": {
                "required_headers": ["X-Ethical-Wall-Group"],
                "restricted_endpoints": ["/api/v1/clients", "/api/v1/cases"],
                "conflict_check": True,
            },
        }

    async def dispatch(self, request: Request, call_next) -> Response:
        """Validate request against compliance requirements."""
        # Check if endpoint requires compliance validation
        compliance_required = self._get_required_compliance(request.url.path)

        if compliance_required:
            # Validate compliance headers
            validation_result = await self._validate_compliance_headers(
                request,
                compliance_required,
            )

            if not validation_result["valid"]:
                logger.warning(
                    f"Compliance validation failed for {request.url.path}: {validation_result['reason']}",
                )

                from fastapi import HTTPException

                raise HTTPException(
                    status_code=403,
                    detail={
                        "error": "Compliance validation failed",
                        "message": validation_result["reason"],
                        "required_compliance": compliance_required,
                    },
                )

        response = await call_next(request)

        # Add compliance headers to response
        if compliance_required:
            response.headers["X-Compliance-Validated"] = ",".join(compliance_required)
            response.headers["X-Compliance-Timestamp"] = datetime.now(UTC).isoformat()

        return response

    def _get_required_compliance(self, path: str) -> list[str]:
        """Get required compliance frameworks for endpoint."""
        required = []

        for framework, rules in self.compliance_rules.items():
            endpoints = (
                rules.get("data_processing_endpoints", [])
                + rules.get("protected_endpoints", [])
                + rules.get("restricted_endpoints", [])
            )

            if any(path.startswith(endpoint) for endpoint in endpoints):
                required.append(framework)

        return required

    async def _validate_compliance_headers(
        self, request: Request, frameworks: list[str]
    ) -> Dict[str, Any]:
        """Validate required compliance headers are present."""

        for framework in frameworks:
            rules = self.compliance_rules.get(framework, {})
            required_headers = rules.get("required_headers", [])

            for header in required_headers:
                if header not in request.headers:
                    return {
                        "valid": False,
                        "reason": f"Missing required header: {header} for {framework} compliance",
                    }

        return {"valid": True}


class DataRetentionMiddleware(BaseHTTPMiddleware):
    """Middleware to handle legal data retention requirements."""

    def __init__(self, app):
        super().__init__(app)

        # Data retention policies by endpoint
        self.retention_policies = {
            "/api/v1/clients": {"years": 7, "classification": "confidential"},
            "/api/v1/cases": {
                "years": 10,
                "classification": "attorney_client_privileged",
            },
            "/api/v1/billing": {"years": 7, "classification": "confidential"},
            "/api/v1/communications": {
                "years": 7,
                "classification": "attorney_client_privileged",
            },
            "/api/v1/documents": {"years": 7, "classification": "work_product"},
            "/api/v1/analytics": {"years": 2, "classification": "internal"},
        }

    async def dispatch(self, request: Request, call_next) -> Response:
        """Add data retention headers to responses."""
        response = await call_next(request)

        # Find matching retention policy
        retention_policy = None
        for endpoint_pattern, policy in self.retention_policies.items():
            if request.url.path.startswith(endpoint_pattern):
                retention_policy = policy
                break

        if retention_policy:
            # Calculate retention end date
            retention_end = datetime.now(UTC) + timedelta(
                days=365 * retention_policy["years"],
            )

            # Add retention headers
            response.headers["X-Data-Retention-Years"] = str(retention_policy["years"])
            response.headers["X-Data-Retention-Until"] = retention_end.isoformat()
            response.headers["X-Data-Classification"] = retention_policy[
                "classification"
            ]
            response.headers["X-Destruction-Required"] = (
                "true"
                if security_settings.compliance_config.data_destruction_after_retention
                else "false"
            )

        return response


def create_legal_compliance_stack(app):
    """Create complete legal compliance middleware stack."""
    # 1. CORS middleware (must be first)
    cors_middleware = LegalCORSMiddleware()
    app.add_middleware(
        CORSMiddleware,
        **cors_middleware.create_cors_middleware().__dict__,
    )

    # 2. Data retention middleware
    app.add_middleware(DataRetentionMiddleware)

    # 3. Compliance validation middleware
    app.add_middleware(ComplianceValidationMiddleware)

    # 4. Security headers middleware (last, so headers are added to all responses)
    app.add_middleware(SecurityHeadersMiddleware)

    logger.info("Legal compliance middleware stack initialized")

    return app
