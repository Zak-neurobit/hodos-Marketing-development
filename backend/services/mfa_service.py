"""
Multi-Factor Authentication Service
Comprehensive 2FA/MFA implementation with multiple authentication methods
"""

import pyotp
import qrcode
import io
import base64
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import secrets
import hashlib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import aiosmtplib
from twilio.rest import Client
import aioredis
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import json
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from core.config import settings
from models import User


class MFAService:
    """Multi-factor authentication service supporting multiple methods."""
    
    def __init__(self):
        # Initialize encryption
        self.cipher_suite = self._init_encryption()
        
        # Redis for temporary storage
        self.redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"
        
        # Twilio for SMS (optional)
        self.twilio_client = None
        if hasattr(settings, 'TWILIO_ACCOUNT_SID'):
            self.twilio_client = Client(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN
            )
        
        # MFA configuration
        self.mfa_methods = {
            "totp": {
                "name": "Authenticator App",
                "description": "Use Google Authenticator, Authy, or similar apps",
                "enabled": True
            },
            "sms": {
                "name": "SMS",
                "description": "Receive codes via text message",
                "enabled": bool(self.twilio_client)
            },
            "email": {
                "name": "Email",
                "description": "Receive codes via email",
                "enabled": True
            },
            "backup_codes": {
                "name": "Backup Codes",
                "description": "One-time use recovery codes",
                "enabled": True
            },
            "webauthn": {
                "name": "Security Key",
                "description": "Use a hardware security key (FIDO2/WebAuthn)",
                "enabled": True
            },
            "push": {
                "name": "Push Notification",
                "description": "Approve login from mobile app",
                "enabled": False  # Requires mobile app
            }
        }
        
        # Security settings
        self.totp_window = 1  # Allow 1 step before/after for clock drift
        self.code_length = 6
        self.code_validity_minutes = 5
        self.max_attempts = 3
        self.lockout_minutes = 15
        self.backup_codes_count = 10
    
    def _init_encryption(self) -> Fernet:
        """Initialize encryption for sensitive data."""
        # Derive key from secret
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'hodos_mfa_salt',  # In production, use random salt
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(
            kdf.derive(settings.SECRET_KEY.encode())
        )
        return Fernet(key)
    
    async def setup_totp(
        self,
        user_id: str,
        user_email: str,
        issuer: str = "HODOS Marketing"
    ) -> Dict[str, Any]:
        """Setup TOTP (Time-based One-Time Password) for user."""
        # Generate secret
        secret = pyotp.random_base32()
        
        # Create TOTP URI
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(
            name=user_email,
            issuer_name=issuer
        )
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(provisioning_uri)
        qr.make(fit=True)
        
        # Convert QR code to base64 image
        img_buffer = io.BytesIO()
        img = qr.make_image(fill_color="black", back_color="white")
        img.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        qr_code_base64 = base64.b64encode(img_buffer.getvalue()).decode()
        
        # Encrypt and store secret temporarily
        encrypted_secret = self.cipher_suite.encrypt(secret.encode())
        
        # Store in Redis temporarily (expires in 10 minutes)
        async with aioredis.from_url(self.redis_url) as redis:
            await redis.setex(
                f"mfa:totp:setup:{user_id}",
                600,  # 10 minutes
                encrypted_secret
            )
        
        return {
            "qr_code": f"data:image/png;base64,{qr_code_base64}",
            "secret": secret,  # Only for manual entry
            "provisioning_uri": provisioning_uri,
            "setup_key": self._generate_setup_key(user_id)
        }
    
    async def verify_totp_setup(
        self,
        user_id: str,
        code: str,
        setup_key: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Verify TOTP setup with user-provided code."""
        # Verify setup key
        if not self._verify_setup_key(user_id, setup_key):
            return {"success": False, "error": "Invalid setup key"}
        
        # Get encrypted secret from Redis
        async with aioredis.from_url(self.redis_url) as redis:
            encrypted_secret = await redis.get(f"mfa:totp:setup:{user_id}")
        
        if not encrypted_secret:
            return {"success": False, "error": "Setup session expired"}
        
        # Decrypt secret
        secret = self.cipher_suite.decrypt(encrypted_secret).decode()
        
        # Verify code
        totp = pyotp.TOTP(secret)
        if not totp.verify(code, window=self.totp_window):
            return {"success": False, "error": "Invalid code"}
        
        # Store encrypted secret in database
        await self._store_totp_secret(user_id, encrypted_secret, db)
        
        # Generate backup codes
        backup_codes = self.generate_backup_codes(self.backup_codes_count)
        await self._store_backup_codes(user_id, backup_codes, db)
        
        # Clean up Redis
        async with aioredis.from_url(self.redis_url) as redis:
            await redis.delete(f"mfa:totp:setup:{user_id}")
        
        return {
            "success": True,
            "backup_codes": backup_codes,
            "message": "TOTP authentication enabled successfully"
        }
    
    async def verify_totp(
        self,
        user_id: str,
        code: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Verify TOTP code for login."""
        # Check rate limiting
        if await self._is_locked_out(user_id):
            return {
                "success": False,
                "error": "Too many failed attempts. Please try again later.",
                "locked_until": await self._get_lockout_time(user_id)
            }
        
        # Get encrypted secret from database
        encrypted_secret = await self._get_totp_secret(user_id, db)
        if not encrypted_secret:
            return {"success": False, "error": "TOTP not configured"}
        
        # Decrypt and verify
        secret = self.cipher_suite.decrypt(encrypted_secret).decode()
        totp = pyotp.TOTP(secret)
        
        if totp.verify(code, window=self.totp_window):
            await self._reset_failed_attempts(user_id)
            return {"success": True}
        else:
            await self._record_failed_attempt(user_id)
            remaining_attempts = await self._get_remaining_attempts(user_id)
            return {
                "success": False,
                "error": "Invalid code",
                "remaining_attempts": remaining_attempts
            }
    
    async def send_sms_code(
        self,
        user_id: str,
        phone_number: str
    ) -> Dict[str, Any]:
        """Send SMS verification code."""
        if not self.twilio_client:
            return {"success": False, "error": "SMS not configured"}
        
        # Generate code
        code = self._generate_numeric_code()
        
        # Store in Redis with expiration
        async with aioredis.from_url(self.redis_url) as redis:
            await redis.setex(
                f"mfa:sms:{user_id}",
                self.code_validity_minutes * 60,
                code
            )
        
        # Send SMS
        try:
            message = self.twilio_client.messages.create(
                body=f"Your HODOS verification code is: {code}",
                from_=settings.TWILIO_PHONE_NUMBER,
                to=phone_number
            )
            
            return {
                "success": True,
                "message_sid": message.sid,
                "expires_in": self.code_validity_minutes * 60
            }
        except Exception as e:
            logger.error(f"SMS send error: {str(e)}")
            return {"success": False, "error": "Failed to send SMS"}
    
    async def send_email_code(
        self,
        user_id: str,
        email: str
    ) -> Dict[str, Any]:
        """Send email verification code."""
        # Generate code
        code = self._generate_numeric_code()
        
        # Store in Redis with expiration
        async with aioredis.from_url(self.redis_url) as redis:
            await redis.setex(
                f"mfa:email:{user_id}",
                self.code_validity_minutes * 60,
                code
            )
        
        # Create email
        msg = MIMEMultipart('alternative')
        msg['Subject'] = 'Your HODOS Verification Code'
        msg['From'] = settings.EMAIL_FROM
        msg['To'] = email
        
        # HTML content
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background-color: #f8f9fa; padding: 20px; text-align: center;">
                <h1 style="color: #007bff;">HODOS Marketing</h1>
            </div>
            <div style="padding: 20px;">
                <h2>Verification Code</h2>
                <p>Your verification code is:</p>
                <div style="background-color: #f8f9fa; padding: 20px; text-align: center; font-size: 32px; font-weight: bold; letter-spacing: 5px;">
                    {code}
                </div>
                <p>This code will expire in {self.code_validity_minutes} minutes.</p>
                <p style="color: #6c757d; font-size: 14px;">
                    If you didn't request this code, please ignore this email.
                </p>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html, 'html'))
        
        # Send email
        try:
            await aiosmtplib.send(
                msg,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                use_tls=True
            )
            
            return {
                "success": True,
                "expires_in": self.code_validity_minutes * 60
            }
        except Exception as e:
            logger.error(f"Email send error: {str(e)}")
            return {"success": False, "error": "Failed to send email"}
    
    async def verify_code(
        self,
        user_id: str,
        code: str,
        method: str  # 'sms' or 'email'
    ) -> Dict[str, Any]:
        """Verify SMS or email code."""
        # Check rate limiting
        if await self._is_locked_out(user_id):
            return {
                "success": False,
                "error": "Too many failed attempts. Please try again later.",
                "locked_until": await self._get_lockout_time(user_id)
            }
        
        # Get stored code
        async with aioredis.from_url(self.redis_url) as redis:
            stored_code = await redis.get(f"mfa:{method}:{user_id}")
        
        if not stored_code:
            return {"success": False, "error": "Code expired or not found"}
        
        if stored_code.decode() == code:
            # Delete used code
            async with aioredis.from_url(self.redis_url) as redis:
                await redis.delete(f"mfa:{method}:{user_id}")
            
            await self._reset_failed_attempts(user_id)
            return {"success": True}
        else:
            await self._record_failed_attempt(user_id)
            remaining_attempts = await self._get_remaining_attempts(user_id)
            return {
                "success": False,
                "error": "Invalid code",
                "remaining_attempts": remaining_attempts
            }
    
    def generate_backup_codes(self, count: int = 10) -> List[str]:
        """Generate backup codes."""
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric code
            code = ''.join(secrets.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789') for _ in range(8))
            # Format as XXXX-XXXX
            formatted_code = f"{code[:4]}-{code[4:]}"
            codes.append(formatted_code)
        return codes
    
    async def verify_backup_code(
        self,
        user_id: str,
        code: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Verify and consume backup code."""
        # Normalize code (remove hyphens)
        normalized_code = code.replace('-', '').upper()
        
        # Get user's backup codes
        backup_codes = await self._get_backup_codes(user_id, db)
        
        if not backup_codes:
            return {"success": False, "error": "No backup codes configured"}
        
        # Hash the provided code
        code_hash = hashlib.sha256(normalized_code.encode()).hexdigest()
        
        # Check if code exists and hasn't been used
        for stored_code in backup_codes:
            if stored_code['hash'] == code_hash and not stored_code['used']:
                # Mark as used
                await self._mark_backup_code_used(user_id, code_hash, db)
                
                # Count remaining codes
                remaining = sum(1 for c in backup_codes if not c['used'] and c['hash'] != code_hash)
                
                return {
                    "success": True,
                    "remaining_codes": remaining,
                    "warning": "Generate new backup codes" if remaining < 3 else None
                }
        
        return {"success": False, "error": "Invalid or already used backup code"}
    
    async def regenerate_backup_codes(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Regenerate backup codes for user."""
        # Generate new codes
        new_codes = self.generate_backup_codes(self.backup_codes_count)
        
        # Store hashed codes
        await self._store_backup_codes(user_id, new_codes, db)
        
        return {
            "success": True,
            "backup_codes": new_codes,
            "count": len(new_codes)
        }
    
    async def setup_webauthn(
        self,
        user_id: str,
        user_email: str
    ) -> Dict[str, Any]:
        """Initialize WebAuthn registration."""
        # Generate challenge
        challenge = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8')
        
        # Store challenge in Redis
        async with aioredis.from_url(self.redis_url) as redis:
            await redis.setex(
                f"mfa:webauthn:challenge:{user_id}",
                300,  # 5 minutes
                challenge
            )
        
        # Registration options
        options = {
            "challenge": challenge,
            "rp": {
                "name": "HODOS Marketing",
                "id": settings.DOMAIN
            },
            "user": {
                "id": base64.urlsafe_b64encode(user_id.encode()).decode('utf-8'),
                "name": user_email,
                "displayName": user_email.split('@')[0]
            },
            "pubKeyCredParams": [
                {"type": "public-key", "alg": -7},   # ES256
                {"type": "public-key", "alg": -257}  # RS256
            ],
            "authenticatorSelection": {
                "authenticatorAttachment": "cross-platform",
                "userVerification": "preferred"
            },
            "timeout": 60000,
            "attestation": "direct"
        }
        
        return {
            "success": True,
            "options": options
        }
    
    async def verify_webauthn_registration(
        self,
        user_id: str,
        credential_id: str,
        public_key: str,
        attestation_object: str,
        client_data_json: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Verify WebAuthn registration and store credential."""
        # Get challenge from Redis
        async with aioredis.from_url(self.redis_url) as redis:
            challenge = await redis.get(f"mfa:webauthn:challenge:{user_id}")
        
        if not challenge:
            return {"success": False, "error": "Challenge expired"}
        
        # In production, use a proper WebAuthn library like python-fido2
        # This is a simplified version
        
        # Store credential
        credential_data = {
            "credential_id": credential_id,
            "public_key": public_key,
            "created_at": datetime.now().isoformat()
        }
        
        await self._store_webauthn_credential(user_id, credential_data, db)
        
        # Clean up challenge
        async with aioredis.from_url(self.redis_url) as redis:
            await redis.delete(f"mfa:webauthn:challenge:{user_id}")
        
        return {
            "success": True,
            "credential_id": credential_id,
            "message": "Security key registered successfully"
        }
    
    async def get_user_mfa_methods(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Get user's configured MFA methods."""
        user = await db.get(User, user_id)
        if not user:
            return {"error": "User not found"}
        
        configured_methods = []
        
        # Check TOTP
        if await self._has_totp_configured(user_id, db):
            configured_methods.append({
                "method": "totp",
                "name": self.mfa_methods["totp"]["name"],
                "configured_at": user.totp_configured_at
            })
        
        # Check phone for SMS
        if user.phone_number and user.phone_verified:
            configured_methods.append({
                "method": "sms",
                "name": self.mfa_methods["sms"]["name"],
                "phone_number": self._mask_phone(user.phone_number)
            })
        
        # Email is always available
        configured_methods.append({
            "method": "email",
            "name": self.mfa_methods["email"]["name"],
            "email": self._mask_email(user.email)
        })
        
        # Check backup codes
        backup_codes = await self._get_backup_codes(user_id, db)
        if backup_codes:
            remaining = sum(1 for c in backup_codes if not c['used'])
            configured_methods.append({
                "method": "backup_codes",
                "name": self.mfa_methods["backup_codes"]["name"],
                "remaining_codes": remaining
            })
        
        # Check WebAuthn
        if await self._has_webauthn_configured(user_id, db):
            configured_methods.append({
                "method": "webauthn",
                "name": self.mfa_methods["webauthn"]["name"],
                "credentials_count": await self._count_webauthn_credentials(user_id, db)
            })
        
        return {
            "user_id": user_id,
            "mfa_enabled": user.mfa_enabled,
            "configured_methods": configured_methods,
            "available_methods": [
                method for method, config in self.mfa_methods.items()
                if config["enabled"] and method not in [m["method"] for m in configured_methods]
            ]
        }
    
    async def disable_mfa_method(
        self,
        user_id: str,
        method: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Disable a specific MFA method."""
        if method == "totp":
            await self._remove_totp_secret(user_id, db)
        elif method == "backup_codes":
            await self._remove_backup_codes(user_id, db)
        elif method == "webauthn":
            await self._remove_webauthn_credentials(user_id, db)
        else:
            return {"success": False, "error": f"Cannot disable {method}"}
        
        # Check if user has other methods enabled
        remaining_methods = await self._count_configured_methods(user_id, db)
        
        # If no other methods, disable MFA entirely
        if remaining_methods == 0:
            await db.execute(
                update(User).where(User.id == user_id).values(mfa_enabled=False)
            )
            await db.commit()
        
        return {
            "success": True,
            "method_disabled": method,
            "mfa_enabled": remaining_methods > 0
        }
    
    # Helper methods
    
    def _generate_numeric_code(self) -> str:
        """Generate numeric verification code."""
        return ''.join(secrets.choice('0123456789') for _ in range(self.code_length))
    
    def _generate_setup_key(self, user_id: str) -> str:
        """Generate setup verification key."""
        data = f"{user_id}:{datetime.now().isoformat()}:{secrets.token_hex(8)}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _verify_setup_key(self, user_id: str, setup_key: str) -> bool:
        """Verify setup key (simplified - in production use proper verification)."""
        return len(setup_key) == 16
    
    def _mask_phone(self, phone: str) -> str:
        """Mask phone number for display."""
        if len(phone) < 4:
            return "***"
        return f"***{phone[-4:]}"
    
    def _mask_email(self, email: str) -> str:
        """Mask email for display."""
        local, domain = email.split('@')
        if len(local) <= 3:
            masked_local = "*" * len(local)
        else:
            masked_local = local[:2] + "*" * (len(local) - 3) + local[-1]
        return f"{masked_local}@{domain}"
    
    async def _is_locked_out(self, user_id: str) -> bool:
        """Check if user is locked out due to failed attempts."""
        async with aioredis.from_url(self.redis_url) as redis:
            lockout = await redis.get(f"mfa:lockout:{user_id}")
        return bool(lockout)
    
    async def _get_lockout_time(self, user_id: str) -> Optional[datetime]:
        """Get lockout expiration time."""
        async with aioredis.from_url(self.redis_url) as redis:
            ttl = await redis.ttl(f"mfa:lockout:{user_id}")
        if ttl > 0:
            return datetime.now() + timedelta(seconds=ttl)
        return None
    
    async def _record_failed_attempt(self, user_id: str):
        """Record failed MFA attempt."""
        async with aioredis.from_url(self.redis_url) as redis:
            attempts_key = f"mfa:attempts:{user_id}"
            attempts = await redis.incr(attempts_key)
            await redis.expire(attempts_key, 3600)  # Reset after 1 hour
            
            if attempts >= self.max_attempts:
                # Lock out user
                await redis.setex(
                    f"mfa:lockout:{user_id}",
                    self.lockout_minutes * 60,
                    "locked"
                )
    
    async def _get_remaining_attempts(self, user_id: str) -> int:
        """Get remaining MFA attempts."""
        async with aioredis.from_url(self.redis_url) as redis:
            attempts = await redis.get(f"mfa:attempts:{user_id}")
        if attempts:
            return max(0, self.max_attempts - int(attempts))
        return self.max_attempts
    
    async def _reset_failed_attempts(self, user_id: str):
        """Reset failed attempt counter."""
        async with aioredis.from_url(self.redis_url) as redis:
            await redis.delete(f"mfa:attempts:{user_id}")
            await redis.delete(f"mfa:lockout:{user_id}")
    
    # Database operations (simplified - in production use proper models)
    
    async def _store_totp_secret(self, user_id: str, encrypted_secret: bytes, db: AsyncSession):
        """Store encrypted TOTP secret in database."""
        await db.execute(
            update(User).where(User.id == user_id).values(
                totp_secret=encrypted_secret,
                totp_configured_at=datetime.now(),
                mfa_enabled=True
            )
        )
        await db.commit()
    
    async def _get_totp_secret(self, user_id: str, db: AsyncSession) -> Optional[bytes]:
        """Get encrypted TOTP secret from database."""
        result = await db.execute(
            select(User.totp_secret).where(User.id == user_id)
        )
        row = result.first()
        return row[0] if row and row[0] else None
    
    async def _has_totp_configured(self, user_id: str, db: AsyncSession) -> bool:
        """Check if user has TOTP configured."""
        secret = await self._get_totp_secret(user_id, db)
        return bool(secret)
    
    async def _remove_totp_secret(self, user_id: str, db: AsyncSession):
        """Remove TOTP configuration."""
        await db.execute(
            update(User).where(User.id == user_id).values(
                totp_secret=None,
                totp_configured_at=None
            )
        )
        await db.commit()
    
    async def _store_backup_codes(self, user_id: str, codes: List[str], db: AsyncSession):
        """Store backup codes (hashed) in database."""
        # Hash codes
        hashed_codes = []
        for code in codes:
            normalized = code.replace('-', '').upper()
            code_hash = hashlib.sha256(normalized.encode()).hexdigest()
            hashed_codes.append({
                "hash": code_hash,
                "used": False,
                "created_at": datetime.now().isoformat()
            })
        
        # Store as JSON (in production, use proper table)
        await db.execute(
            update(User).where(User.id == user_id).values(
                backup_codes=json.dumps(hashed_codes)
            )
        )
        await db.commit()
    
    async def _get_backup_codes(self, user_id: str, db: AsyncSession) -> Optional[List[Dict]]:
        """Get backup codes from database."""
        result = await db.execute(
            select(User.backup_codes).where(User.id == user_id)
        )
        row = result.first()
        if row and row[0]:
            return json.loads(row[0])
        return None
    
    async def _mark_backup_code_used(self, user_id: str, code_hash: str, db: AsyncSession):
        """Mark backup code as used."""
        codes = await self._get_backup_codes(user_id, db)
        if codes:
            for code in codes:
                if code['hash'] == code_hash:
                    code['used'] = True
                    code['used_at'] = datetime.now().isoformat()
            
            await db.execute(
                update(User).where(User.id == user_id).values(
                    backup_codes=json.dumps(codes)
                )
            )
            await db.commit()
    
    async def _remove_backup_codes(self, user_id: str, db: AsyncSession):
        """Remove all backup codes."""
        await db.execute(
            update(User).where(User.id == user_id).values(backup_codes=None)
        )
        await db.commit()
    
    async def _store_webauthn_credential(self, user_id: str, credential: Dict, db: AsyncSession):
        """Store WebAuthn credential."""
        # In production, use proper table
        result = await db.execute(
            select(User.webauthn_credentials).where(User.id == user_id)
        )
        row = result.first()
        
        credentials = json.loads(row[0]) if row and row[0] else []
        credentials.append(credential)
        
        await db.execute(
            update(User).where(User.id == user_id).values(
                webauthn_credentials=json.dumps(credentials)
            )
        )
        await db.commit()
    
    async def _has_webauthn_configured(self, user_id: str, db: AsyncSession) -> bool:
        """Check if user has WebAuthn configured."""
        result = await db.execute(
            select(User.webauthn_credentials).where(User.id == user_id)
        )
        row = result.first()
        return bool(row and row[0] and json.loads(row[0]))
    
    async def _count_webauthn_credentials(self, user_id: str, db: AsyncSession) -> int:
        """Count WebAuthn credentials."""
        result = await db.execute(
            select(User.webauthn_credentials).where(User.id == user_id)
        )
        row = result.first()
        if row and row[0]:
            return len(json.loads(row[0]))
        return 0
    
    async def _remove_webauthn_credentials(self, user_id: str, db: AsyncSession):
        """Remove all WebAuthn credentials."""
        await db.execute(
            update(User).where(User.id == user_id).values(webauthn_credentials=None)
        )
        await db.commit()
    
    async def _count_configured_methods(self, user_id: str, db: AsyncSession) -> int:
        """Count configured MFA methods."""
        count = 0
        
        if await self._has_totp_configured(user_id, db):
            count += 1
        
        codes = await self._get_backup_codes(user_id, db)
        if codes and any(not c['used'] for c in codes):
            count += 1
        
        if await self._has_webauthn_configured(user_id, db):
            count += 1
        
        # Email/SMS always available as fallback
        count += 1
        
        return count