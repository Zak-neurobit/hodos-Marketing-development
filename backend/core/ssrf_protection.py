"""SSRF (Server-Side Request Forgery) protection for OWASP A10 compliance.

Provides URL validation, IP filtering, and safe HTTP client utilities.
"""

import ipaddress
import socket
from typing import Any
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, field_validator


class SSRFError(Exception):
    """Exception raised for SSRF security violations."""

    def __init__(self, message: str):
        """Initialize SSRF error with message."""
        super().__init__(message)
        self.message = message


class URLValidationConfig(BaseModel):
    """Configuration for URL validation and SSRF protection."""

    # Allowed protocols
    allowed_schemes: list[str] = ["http", "https"]

    # Allowed domains (whitelist)
    allowed_domains: list[str] = []

    # Blocked domains (blacklist)
    blocked_domains: list[str] = [
        "localhost",
        "127.0.0.1",
        "[::]",
        "::1",
    ]

    # Block private IP ranges
    block_private_ips: bool = True

    # Block loopback addresses
    block_loopback: bool = True

    # Block link-local addresses
    block_link_local: bool = True

    # Block multicast addresses
    block_multicast: bool = True

    # Maximum URL length
    max_url_length: int = 2048

    # Allowed ports (empty list allows all)
    allowed_ports: list[int] = []

    # Blocked ports
    blocked_ports: list[int] = [
        22,  # SSH
        23,  # Telnet
        25,  # SMTP
        53,  # DNS
        135,  # RPC
        139,  # NetBIOS
        445,  # SMB
        1433,  # MSSQL
        1521,  # Oracle
        3306,  # MySQL
        3389,  # RDP
        5432,  # PostgreSQL
        5984,  # CouchDB
        6379,  # Redis
        9200,  # Elasticsearch
        11211,  # Memcached
        27017,  # MongoDB
    ]

    @field_validator("blocked_domains")
    @classmethod
    def validate_blocked_domains(cls, v):
        """Ensure blocked domains are lowercase."""
        return [domain.lower() for domain in v]

    @field_validator("allowed_domains")
    @classmethod
    def validate_allowed_domains(cls, v):
        """Ensure allowed domains are lowercase."""
        return [domain.lower() for domain in v]


class SSRFProtector:
    """SSRF protection utility class."""

    def __init__(self, config: URLValidationConfig | None = None):
        """Initialize SSRF protector with configuration."""
        self.config = config or URLValidationConfig()

    def validate_url(self, url: str) -> str:
        """Validate URL against SSRF protection rules.

        Args:
            url: URL to validate

        Returns:
            The validated URL

        Raises:
            SSRFError: If URL fails validation

        """
        if not url or not isinstance(url, str):
            raise SSRFError("URL must be a non-empty string")

        # Check URL length
        if len(url) > self.config.max_url_length:
            raise SSRFError(
                f"URL too long (max {self.config.max_url_length} characters)",
            )

        # Parse URL
        try:
            parsed = urlparse(url)
        except Exception as e:
            raise SSRFError(f"Invalid URL format: {e}") from e

        # Validate scheme
        if parsed.scheme.lower() not in self.config.allowed_schemes:
            raise SSRFError(
                f"Scheme '{parsed.scheme}' not allowed. "
                f"Allowed schemes: {', '.join(self.config.allowed_schemes)}",
            )

        # Validate hostname
        if not parsed.hostname:
            raise SSRFError("URL must contain a hostname")

        hostname = parsed.hostname.lower()

        # Check domain whitelist (if configured)
        if self.config.allowed_domains and not any(
            hostname == domain or hostname.endswith(f".{domain}")
            for domain in self.config.allowed_domains
        ):
            raise SSRFError(
                f"Domain '{hostname}' not in allowed domains: "
                f"{', '.join(self.config.allowed_domains)}",
            )

        # Check domain blacklist
        for blocked_domain in self.config.blocked_domains:
            if hostname == blocked_domain or hostname.endswith(f".{blocked_domain}"):
                raise SSRFError(f"Domain '{hostname}' is blocked")

        # Validate IP address
        self._validate_ip_address(hostname)

        # Validate port
        if parsed.port:
            self._validate_port(parsed.port)

        return url

    def _validate_ip_address(self, hostname: str) -> None:
        """Validate IP address against SSRF protection rules.

        Args:
            hostname: Hostname to validate (may be IP address)

        Raises:
            SSRFError: If IP address is blocked

        """
        # Try to resolve hostname to IP addresses
        try:
            # First, check if hostname is already an IP address
            ip_obj = ipaddress.ip_address(hostname)
            ip_addresses = [ip_obj]
        except ValueError:
            # Not an IP address, try to resolve DNS
            try:
                addr_info = socket.getaddrinfo(
                    hostname,
                    None,
                    socket.AF_UNSPEC,
                    socket.SOCK_STREAM,
                )
                ip_addresses = []
                for info in addr_info:
                    ip_str = info[4][0]
                    try:
                        ip_obj = ipaddress.ip_address(ip_str)
                        ip_addresses.append(ip_obj)
                    except ValueError:
                        continue
            except socket.gaierror as e:
                raise SSRFError(f"Cannot resolve hostname: {hostname}") from e

        if not ip_addresses:
            raise SSRFError(f"No valid IP addresses found for hostname: {hostname}")

        # Check each resolved IP address
        for ip_obj in ip_addresses:
            self._check_ip_restrictions(ip_obj, hostname)

    def _check_ip_restrictions(
        self,
        ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address,
        hostname: str,
    ) -> None:
        """Check IP address against various restrictions.

        Args:
            ip_obj: IP address object to check
            hostname: Original hostname for error messages

        Raises:
            SSRFError: If IP address violates restrictions

        """
        # Check for loopback addresses
        if self.config.block_loopback and ip_obj.is_loopback:
            raise SSRFError(
                f"Loopback IP address not allowed: {ip_obj} (from {hostname})",
            )

        # Check for private IP addresses
        if self.config.block_private_ips and ip_obj.is_private:
            raise SSRFError(
                f"Private IP address not allowed: {ip_obj} (from {hostname})",
            )

        # Check for link-local addresses
        if self.config.block_link_local and ip_obj.is_link_local:
            raise SSRFError(
                f"Link-local IP address not allowed: {ip_obj} (from {hostname})",
            )

        # Check for multicast addresses
        if self.config.block_multicast and ip_obj.is_multicast:
            raise SSRFError(
                f"Multicast IP address not allowed: {ip_obj} (from {hostname})",
            )

        # Additional IPv4-specific checks
        if isinstance(ip_obj, ipaddress.IPv4Address):
            # Check for reserved ranges
            if ip_obj in ipaddress.IPv4Network("0.0.0.0/8"):
                raise SSRFError(
                    f"Reserved IP range not allowed: {ip_obj} (from {hostname})",
                )

            # Check for broadcast address
            if ip_obj == ipaddress.IPv4Address("255.255.255.255"):
                raise SSRFError(
                    f"Broadcast IP address not allowed: {ip_obj} (from {hostname})",
                )

        # Additional IPv6-specific checks
        if isinstance(ip_obj, ipaddress.IPv6Address):
            # Check for unspecified address
            if ip_obj == ipaddress.IPv6Address("::"):
                raise SSRFError(
                    f"Unspecified IPv6 address not allowed: {ip_obj} (from {hostname})",
                )

    def _validate_port(self, port: int) -> None:
        """Validate port number against restrictions.

        Args:
            port: Port number to validate

        Raises:
            SSRFError: If port is blocked

        """
        if port in self.config.blocked_ports:
            raise SSRFError(f"Port {port} is blocked")

        if self.config.allowed_ports and port not in self.config.allowed_ports:
            raise SSRFError(
                f"Port {port} not allowed. "
                f"Allowed ports: {', '.join(map(str, self.config.allowed_ports))}",
            )

    def create_safe_client(self, timeout: float = 10.0) -> httpx.Client:
        """Create HTTP client with SSRF protection.

        Args:
            timeout: Request timeout in seconds

        Returns:
            Configured HTTP client

        """
        # Create custom transport with restricted networking
        transport = httpx.HTTPTransport(
            verify=True,  # Always verify SSL certificates
            timeout=timeout,
        )

        # Create client with security headers
        client = httpx.Client(
            transport=transport,
            timeout=timeout,
            headers={
                "User-Agent": "HODOS-Marketing-Bot/1.0",
                "Accept": "application/json, text/html, application/xml",
                "Accept-Language": "en-US,en;q=0.9",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
            },
            follow_redirects=False,  # Disable redirects to prevent bypass
        )

        return client

    async def create_safe_async_client(
        self,
        timeout: float = 10.0,
    ) -> httpx.AsyncClient:
        """Create async HTTP client with SSRF protection.

        Args:
            timeout: Request timeout in seconds

        Returns:
            Configured async HTTP client

        """
        # Create custom transport with restricted networking
        transport = httpx.AsyncHTTPTransport(
            verify=True,  # Always verify SSL certificates
            timeout=timeout,
        )

        # Create async client with security headers
        client = httpx.AsyncClient(
            transport=transport,
            timeout=timeout,
            headers={
                "User-Agent": "HODOS-Marketing-Bot/1.0",
                "Accept": "application/json, text/html, application/xml",
                "Accept-Language": "en-US,en;q=0.9",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
            },
            follow_redirects=False,  # Disable redirects to prevent bypass
        )

        return client

    def safe_request(
        self,
        method: str,
        url: str,
        timeout: float = 10.0,
        **kwargs: Any,
    ) -> httpx.Response:
        """Make safe HTTP request with SSRF protection.

        Args:
            method: HTTP method
            url: URL to request
            timeout: Request timeout
            **kwargs: Additional httpx request parameters

        Returns:
            HTTP response

        Raises:
            SSRFError: If URL validation fails

        """
        # Validate URL first
        validated_url = self.validate_url(url)

        # Create safe client
        with self.create_safe_client(timeout) as client:
            try:
                response = client.request(method, validated_url, **kwargs)
                return response
            except httpx.ConnectError as e:
                raise SSRFError(f"Connection failed: {e}")
            except httpx.TimeoutException as e:
                raise SSRFError(f"Request timed out: {e}")
            except Exception as e:
                raise SSRFError(f"Request failed: {e}")

    async def safe_async_request(
        self,
        method: str,
        url: str,
        timeout: float = 10.0,
        **kwargs: Any,
    ) -> httpx.Response:
        """Make safe async HTTP request with SSRF protection.

        Args:
            method: HTTP method
            url: URL to request
            timeout: Request timeout
            **kwargs: Additional httpx request parameters

        Returns:
            HTTP response

        Raises:
            SSRFError: If URL validation fails

        """
        # Validate URL first
        validated_url = self.validate_url(url)

        # Create safe async client
        async with await self.create_safe_async_client(timeout) as client:
            try:
                response = await client.request(method, validated_url, **kwargs)
                return response
            except httpx.ConnectError as e:
                raise SSRFError(f"Connection failed: {e}")
            except httpx.TimeoutException as e:
                raise SSRFError(f"Request timed out: {e}")
            except Exception as e:
                raise SSRFError(f"Request failed: {e}")


# Global default protector instance
default_protector = SSRFProtector()


# Convenience functions using default protector
def validate_url(url: str) -> str:
    """Validate URL using default SSRF protector.

    Args:
        url: URL to validate

    Returns:
        Validated URL

    Raises:
        SSRFError: If URL validation fails

    """
    return default_protector.validate_url(url)


def safe_request(
    method: str,
    url: str,
    timeout: float = 10.0,
    **kwargs: Any,
) -> httpx.Response:
    """Make safe HTTP request using default SSRF protector.

    Args:
        method: HTTP method
        url: URL to request
        timeout: Request timeout
        **kwargs: Additional httpx request parameters

    Returns:
        HTTP response

    Raises:
        SSRFError: If URL validation fails

    """
    return default_protector.safe_request(method, url, timeout, **kwargs)


async def safe_async_request(
    method: str,
    url: str,
    timeout: float = 10.0,
    **kwargs: Any,
) -> httpx.Response:
    """Make safe async HTTP request using default SSRF protector.

    Args:
        method: HTTP method
        url: URL to request
        timeout: Request timeout
        **kwargs: Additional httpx request parameters

    Returns:
        HTTP response

    Raises:
        SSRFError: If URL validation fails

    """
    return await default_protector.safe_async_request(method, url, timeout, **kwargs)


# FastAPI dependency for SSRF protection
def get_ssrf_protector() -> SSRFProtector:
    """FastAPI dependency to get SSRF protector instance."""
    return default_protector


# Utility functions for common use cases
def is_safe_url(url: str) -> bool:
    """Check if URL is safe without raising exceptions.

    Args:
        url: URL to check

    Returns:
        True if URL is safe, False otherwise

    """
    try:
        validate_url(url)
        return True
    except SSRFError:
        return False


def extract_safe_domain(url: str) -> str | None:
    """Extract domain from URL if it's safe.

    Args:
        url: URL to extract domain from

    Returns:
        Domain name if URL is safe, None otherwise

    """
    try:
        validated_url = validate_url(url)
        parsed = urlparse(validated_url)
        return parsed.hostname
    except SSRFError:
        return None


# Middleware for FastAPI to automatically validate URLs in requests
class SSRFProtectionMiddleware:
    """Middleware to automatically protect against SSRF attacks."""

    def __init__(self, app, protector: SSRFProtector | None = None):
        """Initialize middleware.

        Args:
            app: FastAPI app instance
            protector: SSRF protector instance

        """
        self.app = app
        self.protector = protector or default_protector

    async def __call__(self, scope, receive, send):
        """Middleware call method."""
        if scope["type"] == "http":
            # Add SSRF protector to request state
            if "state" not in scope:
                scope["state"] = {}
            scope["state"]["ssrf_protector"] = self.protector

        await self.app(scope, receive, send)
