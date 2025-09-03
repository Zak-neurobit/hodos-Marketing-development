"""Database encryption implementation for legal industry compliance.

Provides encryption at rest, field-level encryption for PII, and key management.
"""

import logging
import os
import tempfile
from base64 import b64decode, b64encode
from typing import Any

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.types import String, TypeDecorator

from .config import settings

logger = logging.getLogger(__name__)

# Constants
BACKUP_PARTS_COUNT = 2


class DatabaseEncryption:
    """Database encryption manager for legal compliance."""

    def __init__(self):
        self._master_key: bytes | None = None
        self._fernet: Fernet | None = None
        self._public_key: rsa.RSAPublicKey | None = None
        self._private_key: rsa.RSAPrivateKey | None = None
        self._initialized = False

    def initialize(self) -> None:
        """Initialize encryption keys and setup."""
        if self._initialized:
            return

        try:
            # Initialize master key
            self._master_key = self._get_or_create_master_key()
            self._fernet = Fernet(self._master_key)

            # Initialize RSA keys for backup encryption
            self._initialize_rsa_keys()

            self._initialized = True
            logger.info("Database encryption initialized successfully")

        except Exception as e:
            logger.error("Failed to initialize database encryption: %s", e)
            raise

    def _get_or_create_master_key(self) -> bytes:
        """Get or create master encryption key."""
        key_file = "/etc/hodos/encryption.key"
        env_key = os.getenv("HODOS_ENCRYPTION_KEY")

        if env_key:
            # Use environment key (production)
            return b64decode(env_key.encode())

        if os.path.exists(key_file):
            # Load existing key file
            try:
                with open(key_file, "rb") as f:
                    return f.read()
            except Exception as e:
                logger.warning("Failed to read key file: %s", e)

        # Generate new key for development
        if settings.ENVIRONMENT == "production":
            raise ValueError(
                "HODOS_ENCRYPTION_KEY must be set in production. "
                "Generate with: python -c 'from cryptography.fernet import Fernet; "
                "print(Fernet.generate_key().decode())'",
            )

        key = Fernet.generate_key()

        # Save to local file for development
        temp_dir = tempfile.mkdtemp(prefix="hodos_")
        dev_key_file = os.path.join(temp_dir, "encryption.key")
        try:
            with open(dev_key_file, "wb") as f:
                f.write(key)
            logger.warning("Generated new encryption key saved to %s", dev_key_file)
        except Exception as e:
            logger.warning("Could not save key file: %s", e)

        return key

    def _initialize_rsa_keys(self) -> None:
        """Initialize RSA key pair for backup encryption."""
        private_key_path = "/etc/hodos/backup_private.pem"
        public_key_path = "/etc/hodos/backup_public.pem"

        # Check for existing keys
        if os.path.exists(private_key_path) and os.path.exists(public_key_path):
            try:
                with open(private_key_path, "rb") as f:
                    self._private_key = serialization.load_pem_private_key(
                        f.read(),
                        password=None,
                    )
                with open(public_key_path, "rb") as f:
                    self._public_key = serialization.load_pem_public_key(f.read())
                logger.info("Loaded existing RSA backup keys")
                return
            except Exception as e:
                logger.warning("Failed to load RSA keys: %s", e)

        # Generate new RSA key pair
        self._private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        self._public_key = self._private_key.public_key()

        # Save keys for production
        if settings.ENVIRONMENT == "production":
            try:
                os.makedirs("/etc/hodos", exist_ok=True, mode=0o700)

                # Save private key
                with open(private_key_path, "wb") as f:
                    pem = self._private_key.private_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PrivateFormat.PKCS8,
                        encryption_algorithm=serialization.NoEncryption(),
                    )
                    f.write(pem)
                os.chmod(private_key_path, 0o600)

                # Save public key
                with open(public_key_path, "wb") as f:
                    pem = self._public_key.public_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PublicFormat.SubjectPublicKeyInfo,
                    )
                    f.write(pem)
                os.chmod(public_key_path, 0o644)

                logger.info("Generated and saved RSA backup keys")
            except Exception as e:
                logger.error("Failed to save RSA keys: %s", e)

    def encrypt(self, value: str | bytes) -> str | None:
        """Encrypt a value using Fernet encryption."""
        if not self._initialized:
            self.initialize()

        if value is None:
            return None

        if isinstance(value, str):
            value = value.encode("utf-8")

        encrypted = self._fernet.encrypt(value)
        return b64encode(encrypted).decode("utf-8")

    def decrypt(self, encrypted_value: str) -> str | None:
        """Decrypt a value using Fernet encryption."""
        if not self._initialized:
            self.initialize()

        if encrypted_value is None:
            return None

        try:
            encrypted_bytes = b64decode(encrypted_value.encode("utf-8"))
            decrypted = self._fernet.decrypt(encrypted_bytes)
            return decrypted.decode("utf-8")
        except Exception as e:
            logger.error("Failed to decrypt value: %s", e)
            return None

    def encrypt_backup(self, data: bytes) -> bytes:
        """Encrypt backup data using RSA public key."""
        if not self._initialized:
            self.initialize()

        # For large data, use hybrid encryption
        # Generate symmetric key for data
        symmetric_key = Fernet.generate_key()
        fernet = Fernet(symmetric_key)

        # Encrypt data with symmetric key
        encrypted_data = fernet.encrypt(data)

        # Encrypt symmetric key with RSA public key
        encrypted_key = self._public_key.encrypt(
            symmetric_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )

        # Combine encrypted key and data
        return b64encode(encrypted_key) + b"|" + b64encode(encrypted_data)

    def decrypt_backup(self, encrypted_backup: bytes) -> bytes:
        """Decrypt backup data using RSA private key."""
        if not self._initialized:
            self.initialize()

        try:
            # Split encrypted key and data
            parts = encrypted_backup.split(b"|", 1)
            if len(parts) != BACKUP_PARTS_COUNT:
                raise ValueError("Invalid backup format")

            encrypted_key = b64decode(parts[0])
            encrypted_data = b64decode(parts[1])

            # Decrypt symmetric key with RSA private key
            symmetric_key = self._private_key.decrypt(
                encrypted_key,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None,
                ),
            )

            # Decrypt data with symmetric key
            fernet = Fernet(symmetric_key)
            return fernet.decrypt(encrypted_data)

        except Exception as e:
            logger.error("Failed to decrypt backup: %s", e)
            raise


# Global encryption instance
db_encryption = DatabaseEncryption()


class EncryptedType(TypeDecorator):
    """SQLAlchemy type for encrypted fields."""

    impl = String
    cache_ok = True

    def __init__(self, length=None):
        # Encrypted strings are longer, so increase default length
        if length is None:
            length = 512
        super().__init__(length=length)

    def process_bind_param(self, value: Any, _dialect) -> str | None:
        """Encrypt value before storing in database."""
        if value is not None:
            return db_encryption.encrypt(str(value))
        return value

    def process_result_value(self, value: str | None, _dialect) -> str | None:
        """Decrypt value after retrieving from database."""
        if value is not None:
            return db_encryption.decrypt(value)
        return value


class PIIEncryptedType(EncryptedType):
    """Special encrypted type for PII data with audit logging."""

    def process_bind_param(self, value: Any, _dialect) -> str | None:
        """Encrypt PII value and log access."""
        if value is not None:
            # Log PII access for compliance
            logger.info(
                "PII data encrypted for storage",
                extra={
                    "event_type": "pii_encrypt",
                    "data_type": "pii",
                    "encrypted": True,
                },
            )
            return db_encryption.encrypt(str(value))
        return value

    def process_result_value(self, value: str | None, _dialect) -> str | None:
        """Decrypt PII value and log access."""
        if value is not None:
            # Log PII access for compliance
            logger.info(
                "PII data decrypted from storage",
                extra={
                    "event_type": "pii_decrypt",
                    "data_type": "pii",
                    "decrypted": True,
                },
            )
            return db_encryption.decrypt(value)
        return value


def setup_database_encryption():
    """Set up database-level encryption configuration."""

    @event.listens_for(Engine, "connect")
    def set_postgresql_encryption(dbapi_connection, _connection_record):
        """Configure PostgreSQL encryption settings on connect."""
        try:
            if "postgresql" in str(dbapi_connection.__class__):
                with dbapi_connection.cursor() as cursor:
                    # Enable SSL encryption for connections
                    if settings.ENVIRONMENT == "production":
                        cursor.execute("SET ssl_prefer_server_ciphers = on")
                        cursor.execute(
                            "SET ssl_ciphers = "
                            "'ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256'",
                        )

                    # Set security parameters
                    cursor.execute(
                        "SET log_statement = 'none'",
                    )  # Prevent SQL injection logging
                    cursor.execute(
                        "SET log_min_duration_statement = 1000",
                    )  # Log slow queries

        except Exception as e:
            logger.warning("Failed to set PostgreSQL encryption settings: %s", e)

    # Initialize encryption on startup
    if not db_encryption._initialized:
        db_encryption.initialize()
        logger.info("Database encryption setup completed")


def get_postgresql_tde_config() -> dict:
    """Get PostgreSQL Transparent Data Encryption configuration."""
    return {
        "postgresql.conf": {
            # TDE Settings
            "shared_preload_libraries": "pg_tde",
            "pg_tde.keyring_configuration": "/etc/hodos/keyring.conf",
            "pg_tde.debug": "off",
            # SSL Settings
            "ssl": "on",
            "ssl_cert_file": "/etc/ssl/certs/postgresql.crt",
            "ssl_key_file": "/etc/ssl/private/postgresql.key",
            "ssl_ca_file": "/etc/ssl/certs/ca.crt",
            "ssl_prefer_server_ciphers": "on",
            "ssl_ciphers": "ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256",
            # Logging
            "log_connections": "on",
            "log_disconnections": "on",
            "log_statement": "mod",  # Log modifications only
            "log_min_duration_statement": 1000,  # Log queries > 1 second
        },
        "keyring.conf": {
            "providers": "file",
            "provider_config": "/etc/hodos/keyring_data",
        },
    }


# Convenience functions for model encryption
def encrypted_field(length: int = 512) -> EncryptedType:
    """Create an encrypted field for regular data."""
    return EncryptedType(length=length)


def pii_encrypted_field(length: int = 512) -> PIIEncryptedType:
    """Create an encrypted field for PII data with audit logging."""
    return PIIEncryptedType(length=length)
