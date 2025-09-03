"""Advanced DDoS Protection with IP-based rate limiting and exponential backoff."""

import hashlib
import ipaddress
import time
from collections import defaultdict

import redis.asyncio as redis
from fastapi import HTTPException, Request, status
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings


class DDoSProtectionMiddleware(BaseHTTPMiddleware):
    """Advanced DDoS protection with multiple defense layers."""

    def __init__(self, app, redis_url: str | None = None):
        super().__init__(app)
        self.redis_url = redis_url or settings.REDIS_URL
        self.redis_client: redis.Redis | None = None

        # Configuration
        self.rate_limits = {
            "global": {"requests": 10000, "window": 60},  # 10k req/min globally
            "ip": {"requests": 100, "window": 60},  # 100 req/min per IP
            "subnet": {"requests": 500, "window": 60},  # 500 req/min per /24 subnet
            "burst": {"requests": 20, "window": 1},  # 20 req/sec burst limit
        }

        # Exponential backoff configuration
        self.backoff_base = 2  # Base multiplier
        self.backoff_max = 300  # Max backoff in seconds (5 minutes)

        # In-memory fallback for when Redis is down
        self.memory_store = defaultdict(lambda: {"count": 0, "reset_time": 0})

        # Suspicious patterns
        self.suspicious_patterns = [
            "bot",
            "crawler",
            "scanner",
            "nikto",
            "sqlmap",
            "havij",
            "acunetix",
            "nessus",
            "metasploit",
            "burp",
        ]

        # Blocked IPs/subnets (could be loaded from database)
        self.blocked_ips = set()
        self.blocked_subnets = []

    async def get_redis_client(self) -> redis.Redis | None:
        """Get Redis client for distributed rate limiting."""
        if not self.redis_client:
            try:
                self.redis_client = redis.from_url(
                    self.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
                await self.redis_client.ping()
            except Exception as e:
                logger.warning(f"Redis unavailable for DDoS protection: {e}")
                return None
        return self.redis_client

    async def dispatch(self, request: Request, call_next):
        """Check for DDoS attacks and apply protection."""
        # Get client IP
        client_ip = self._get_client_ip(request)

        # Check if IP is explicitly blocked
        if self._is_ip_blocked(client_ip):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )

        # Check user agent for suspicious patterns
        if self._is_suspicious_user_agent(request):
            await self._apply_penalty(client_ip, multiplier=5)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Suspicious activity detected",
            )

        # Apply rate limiting layers
        try:
            # Layer 1: Burst protection (per second)
            if not await self._check_rate_limit(
                f"burst:{client_ip}",
                self.rate_limits["burst"]["requests"],
                self.rate_limits["burst"]["window"],
            ):
                await self._apply_exponential_backoff(client_ip)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded - burst protection triggered",
                    headers={"Retry-After": "60"},
                )

            # Layer 2: IP-based rate limiting
            if not await self._check_rate_limit(
                f"ip:{client_ip}",
                self.rate_limits["ip"]["requests"],
                self.rate_limits["ip"]["window"],
            ):
                await self._apply_exponential_backoff(client_ip)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded for your IP",
                    headers={"Retry-After": "60"},
                )

            # Layer 3: Subnet-based rate limiting (/24)
            subnet = self._get_subnet(client_ip)
            if not await self._check_rate_limit(
                f"subnet:{subnet}",
                self.rate_limits["subnet"]["requests"],
                self.rate_limits["subnet"]["window"],
            ):
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded for your network",
                    headers={"Retry-After": "120"},
                )

            # Layer 4: Global rate limiting
            if not await self._check_rate_limit(
                "global",
                self.rate_limits["global"]["requests"],
                self.rate_limits["global"]["window"],
            ):
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Service temporarily unavailable due to high load",
                    headers={"Retry-After": "300"},
                )

            # Log potential DDoS patterns
            await self._analyze_traffic_pattern(client_ip, request)

            # Process request
            response = await call_next(request)

            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = str(
                self.rate_limits["ip"]["requests"],
            )
            response.headers["X-RateLimit-Window"] = str(
                self.rate_limits["ip"]["window"]
            )

            return response

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"DDoS protection error: {e}")
            # Fail open - allow request if protection fails
            return await call_next(request)

    def _get_client_ip(self, request: Request) -> str:
        """Extract real client IP from request."""
        # Check for proxy headers
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Take the first IP from the chain
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fallback to direct connection
        if request.client:
            return request.client.host

        return "unknown"

    def _get_subnet(self, ip: str) -> str:
        """Get /24 subnet for an IP address."""
        try:
            addr = ipaddress.ip_address(ip)
            if addr.version == 4:
                # Get /24 subnet
                network = ipaddress.ip_network(f"{ip}/24", strict=False)
                return str(network.network_address)
            else:
                # For IPv6, use /64
                network = ipaddress.ip_network(f"{ip}/64", strict=False)
                return str(network.network_address)
        except ValueError:
            return ip

    def _is_ip_blocked(self, ip: str) -> bool:
        """Check if IP is in blocklist."""
        if ip in self.blocked_ips:
            return True

        try:
            addr = ipaddress.ip_address(ip)
            for subnet in self.blocked_subnets:
                if addr in ipaddress.ip_network(subnet):
                    return True
        except ValueError:
            pass

        return False

    def _is_suspicious_user_agent(self, request: Request) -> bool:
        """Check if user agent contains suspicious patterns."""
        user_agent = request.headers.get("user-agent", "").lower()
        return any(pattern in user_agent for pattern in self.suspicious_patterns)

    async def _check_rate_limit(self, key: str, limit: int, window: int) -> bool:
        """Check rate limit using Redis or in-memory fallback."""
        redis_client = await self.get_redis_client()

        if redis_client:
            # Use Redis for distributed rate limiting
            try:
                pipe = redis_client.pipeline()
                now = time.time()
                pipe.zremrangebyscore(key, 0, now - window)
                pipe.zadd(key, {str(now): now})
                pipe.zcount(key, now - window, now)
                pipe.expire(key, window + 1)
                results = await pipe.execute()

                count = results[2]
                return count <= limit

            except Exception as e:
                logger.warning(f"Redis rate limit check failed: {e}")
                # Fall through to in-memory

        # In-memory fallback
        now = time.time()
        if self.memory_store[key]["reset_time"] < now:
            self.memory_store[key] = {"count": 0, "reset_time": now + window}

        self.memory_store[key]["count"] += 1
        return self.memory_store[key]["count"] <= limit

    async def _apply_exponential_backoff(self, ip: str) -> None:
        """Apply exponential backoff for repeat offenders."""
        redis_client = await self.get_redis_client()

        if redis_client:
            try:
                # Track violations
                violations_key = f"violations:{ip}"
                violations = await redis_client.incr(violations_key)
                await redis_client.expire(violations_key, 3600)  # Reset after 1 hour

                # Calculate backoff time
                backoff_time = min(self.backoff_base**violations, self.backoff_max)

                # Block IP for backoff period
                if backoff_time > 10:
                    block_key = f"blocked:{ip}"
                    await redis_client.setex(block_key, backoff_time, "1")
                    logger.warning(
                        f"IP {ip} blocked for {backoff_time}s (violation #{violations})",
                    )

            except Exception as e:
                logger.error(f"Failed to apply backoff: {e}")

    async def _apply_penalty(self, ip: str, multiplier: int = 2) -> None:
        """Apply penalty multiplier to an IP's rate limit."""
        redis_client = await self.get_redis_client()

        if redis_client:
            try:
                penalty_key = f"penalty:{ip}"
                await redis_client.setex(penalty_key, 3600, str(multiplier))
                logger.warning(f"Penalty applied to {ip}: {multiplier}x")
            except Exception:
                pass

    async def _analyze_traffic_pattern(self, ip: str, request: Request) -> None:
        """Analyze traffic patterns for DDoS detection."""
        redis_client = await self.get_redis_client()

        if redis_client:
            try:
                # Track request patterns
                pattern_key = f"pattern:{ip}"
                path_hash = hashlib.md5(request.url.path.encode()).hexdigest()[:8]

                pipe = redis_client.pipeline()
                pipe.hincrby(pattern_key, path_hash, 1)
                pipe.expire(pattern_key, 60)
                results = await pipe.execute()

                # Check for suspicious patterns
                if results[0] > 50:  # Same endpoint hit 50+ times in a minute
                    logger.warning(
                        f"Suspicious pattern detected from {ip}: "
                        f"endpoint {request.url.path} hit {results[0]} times",
                    )
                    await self._apply_penalty(ip, multiplier=3)

            except Exception as e:
                logger.error(f"Pattern analysis failed: {e}")


class DDoSProtector:
    """Standalone DDoS protection utilities."""

    @staticmethod
    async def block_ip(ip: str, duration: int = 3600) -> None:
        """Manually block an IP address."""
        try:
            redis_client = redis.from_url(settings.REDIS_URL)
            await redis_client.setex(f"blocked:{ip}", duration, "1")
            logger.info(f"IP {ip} blocked for {duration} seconds")
        except Exception as e:
            logger.error(f"Failed to block IP: {e}")

    @staticmethod
    async def unblock_ip(ip: str) -> None:
        """Manually unblock an IP address."""
        try:
            redis_client = redis.from_url(settings.REDIS_URL)
            await redis_client.delete(f"blocked:{ip}")
            logger.info(f"IP {ip} unblocked")
        except Exception as e:
            logger.error(f"Failed to unblock IP: {e}")

    @staticmethod
    async def get_blocked_ips() -> list[str]:
        """Get list of currently blocked IPs."""
        try:
            redis_client = redis.from_url(settings.REDIS_URL)
            keys = await redis_client.keys("blocked:*")
            return [key.split(":", 1)[1] for key in keys]
        except Exception as e:
            logger.error(f"Failed to get blocked IPs: {e}")
            return []
