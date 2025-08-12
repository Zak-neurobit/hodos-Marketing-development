"""
Security utilities and middleware
"""

import re
import time
import hashlib
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from functools import wraps

from fastapi import HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, validator
import redis.asyncio as redis

from core.config_secure import settings


# Password hashing
pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto",
    argon2__rounds=4,
    argon2__memory_cost=2048,
    argon2__parallelism=2,
)

# Token security
security = HTTPBearer()


class PasswordValidation(BaseModel):
    """Password validation rules"""
    password: str
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < settings.PASSWORD_MIN_LENGTH:
            raise ValueError(f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long")
        
        if settings.PASSWORD_REQUIRE_UPPERCASE and not re.search(r'[A-Z]', v):
            raise ValueError("Password must contain at least one uppercase letter")
        
        if settings.PASSWORD_REQUIRE_LOWERCASE and not re.search(r'[a-z]', v):
            raise ValueError("Password must contain at least one lowercase letter")
        
        if settings.PASSWORD_REQUIRE_NUMBERS and not re.search(r'\d', v):
            raise ValueError("Password must contain at least one number")
        
        if settings.PASSWORD_REQUIRE_SPECIAL and not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError("Password must contain at least one special character")
        
        # Check for common passwords
        common_passwords = ['password', '12345678', 'qwerty', 'abc123', 'password123']
        if v.lower() in common_passwords:
            raise ValueError("This password is too common. Please choose a more secure password")
        
        return v


class TokenData(BaseModel):
    """JWT token payload"""
    sub: str  # Subject (user ID)
    exp: datetime
    iat: datetime
    type: str = "access"
    
    # Additional claims
    email: Optional[str] = None
    workspace_id: Optional[str] = None
    permissions: list = []


def get_password_hash(password: str) -> str:
    """Hash password using Argon2"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)


def create_token(data: dict, token_type: str = "access") -> str:
    """Create JWT token"""
    to_encode = data.copy()
    
    if token_type == "access":
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    else:  # refresh token
        expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": token_type
    })
    
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> TokenData:
    """Decode and validate JWT token"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return TokenData(**payload)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


class RateLimiter:
    """Rate limiting implementation using Redis"""
    
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
    
    async def init(self):
        """Initialize Redis connection"""
        self.redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
    
    async def check_rate_limit(
        self, 
        key: str, 
        max_requests: int = settings.RATE_LIMIT_REQUESTS,
        window: int = settings.RATE_LIMIT_PERIOD
    ) -> bool:
        """Check if rate limit is exceeded"""
        if not self.redis:
            await self.init()
        
        pipe = self.redis.pipeline()
        now = time.time()
        window_start = now - window
        
        # Remove old entries
        pipe.zremrangebyscore(key, 0, window_start)
        # Add current request
        pipe.zadd(key, {str(now): now})
        # Count requests in window
        pipe.zcard(key)
        # Set expiry
        pipe.expire(key, window)
        
        results = await pipe.execute()
        request_count = results[2]
        
        return request_count <= max_requests
    
    async def get_rate_limit_info(self, key: str, max_requests: int, window: int) -> Dict[str, Any]:
        """Get rate limit information"""
        if not self.redis:
            await self.init()
        
        count = await self.redis.zcard(key)
        ttl = await self.redis.ttl(key)
        
        return {
            "limit": max_requests,
            "remaining": max(0, max_requests - count),
            "reset": int(time.time() + ttl) if ttl > 0 else int(time.time() + window),
            "window": window
        }


# Global rate limiter instance
rate_limiter = RateLimiter()


async def apply_rate_limit(
    request: Request,
    max_requests: int = settings.RATE_LIMIT_REQUESTS,
    window: int = settings.RATE_LIMIT_PERIOD,
    key_prefix: str = "rate_limit"
):
    """Apply rate limiting to request"""
    # Get client identifier (IP address or user ID)
    client_id = request.client.host
    
    # Check for authenticated user
    auth_header = request.headers.get("Authorization")
    if auth_header:
        try:
            scheme, token = auth_header.split()
            if scheme.lower() == "bearer":
                token_data = decode_token(token)
                client_id = token_data.sub
        except:
            pass
    
    key = f"{key_prefix}:{client_id}"
    
    # Check rate limit
    allowed = await rate_limiter.check_rate_limit(key, max_requests, window)
    
    if not allowed:
        # Get rate limit info for headers
        info = await rate_limiter.get_rate_limit_info(key, max_requests, window)
        
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={
                "X-RateLimit-Limit": str(info["limit"]),
                "X-RateLimit-Remaining": str(info["remaining"]),
                "X-RateLimit-Reset": str(info["reset"]),
                "Retry-After": str(info["reset"] - int(time.time()))
            }
        )


def sanitize_input(value: Any, max_length: int = 1000) -> str:
    """Sanitize user input to prevent injection attacks"""
    if not isinstance(value, str):
        value = str(value)
    
    # Remove null bytes
    value = value.replace('\x00', '')
    
    # Limit length
    value = value[:max_length]
    
    # Remove control characters
    value = ''.join(char for char in value if ord(char) >= 32 or char in '\n\r\t')
    
    # Basic HTML escaping
    value = value.replace('<', '&lt;').replace('>', '&gt;')
    
    return value.strip()


def hash_api_key(api_key: str) -> str:
    """Hash API key for storage"""
    return hashlib.sha256(api_key.encode()).hexdigest()


def generate_api_key() -> str:
    """Generate secure API key"""
    import secrets
    return f"hodos_{secrets.token_urlsafe(32)}"


class SecurityHeaders:
    """Security headers middleware"""
    
    @staticmethod
    async def add_security_headers(request: Request, call_next):
        """Add security headers to response"""
        response = await call_next(request)
        
        # Add security headers
        for header, value in settings.SECURITY_HEADERS.items():
            response.headers[header] = value
        
        # Additional production headers
        if settings.is_production:
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        return response


# Input validation schemas
class EmailStr(str):
    """Email validation"""
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not isinstance(v, str):
            raise TypeError('string required')
        
        # Basic email regex
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, v):
            raise ValueError('invalid email address')
        
        # Additional checks
        if len(v) > 255:
            raise ValueError('email address too long')
        
        return v.lower()


class SecureStr(str):
    """Secure string validation"""
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not isinstance(v, str):
            raise TypeError('string required')
        
        # Prevent common injection patterns
        dangerous_patterns = [
            r'<script',
            r'javascript:',
            r'onerror=',
            r'onclick=',
            r'<iframe',
            r'<object',
            r'<embed',
            r'<link',
            r'<meta',
            r'<style',
        ]
        
        v_lower = v.lower()
        for pattern in dangerous_patterns:
            if pattern in v_lower:
                raise ValueError(f'potentially dangerous content detected')
        
        return sanitize_input(v)