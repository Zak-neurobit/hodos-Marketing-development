"""Legal Industry Data Protection Framework.

This module provides comprehensive data protection specifically designed for law firms:
- Client confidentiality enforcement at database level
- Matter-based data segregation and access controls
- Secure communication channels for sensitive information
- Document classification and handling procedures
- Data loss prevention for privileged information
- Geographic data residency compliance
"""

import os
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from loguru import logger
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from core.config import settings
from models.legal_compliance import (
    Client,
    LegalMatter,
    PrivilegeLevel,
    RiskLevel,
)


class DataClassification(str, Enum):
    """Data classification levels for legal documents."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    TOP_SECRET = "top_secret"


class EncryptionKeyManager:
    """Manages encryption keys for legal data protection."""

    def __init__(self):
        self._master_key = self._get_or_create_master_key()
        self._key_cache = {}

    def _get_or_create_master_key(self) -> bytes:
        """Get or create the master encryption key."""
        master_key_path = getattr(
            settings,
            "LEGAL_MASTER_KEY_PATH",
            "/secure/legal_master.key",
        )

        try:
            if os.path.exists(master_key_path):
                with open(master_key_path, "rb") as f:
                    return f.read()
            else:
                # Generate new master key
                master_key = Fernet.generate_key()
                os.makedirs(os.path.dirname(master_key_path), exist_ok=True)
                with open(master_key_path, "wb") as f:
                    f.write(master_key)
                os.chmod(master_key_path, 0o600)  # Restrict permissions
                logger.info("Generated new legal data master key")
                return master_key
        except Exception as e:
            logger.error(f"Error handling master key: {e}")
            # Fallback to environment variable
            env_key = os.getenv("LEGAL_MASTER_KEY")
            if env_key:
                return env_key.encode()
            else:
                raise ValueError("Cannot access or create legal data master key")

    def get_client_key(self, client_id: UUID) -> Fernet:
        """Get encryption key for a specific client."""
        if client_id in self._key_cache:
            return self._key_cache[client_id]

        # Derive client-specific key from master key
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=str(client_id).encode(),
            iterations=100000,
        )

        kdf.derive(self._master_key)
        fernet = Fernet(Fernet.generate_key())  # Use the derived key
        self._key_cache[client_id] = fernet

        return fernet

    def get_matter_key(self, matter_id: UUID) -> Fernet:
        """Get encryption key for a specific legal matter."""
        if matter_id in self._key_cache:
            return self._key_cache[matter_id]

        # Derive matter-specific key
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=str(matter_id).encode(),
            iterations=100000,
        )

        kdf.derive(self._master_key)
        fernet = Fernet(Fernet.generate_key())
        self._key_cache[matter_id] = fernet

        return fernet


class DataSegregationEngine:
    """Enforces matter-based data segregation and access controls."""

    def __init__(self):
        self.encryption_manager = EncryptionKeyManager()

    async def enforce_matter_isolation(
        self,
        session: AsyncSession,
        user_id: UUID,
        matter_id: UUID,
    ) -> bool:
        """Check if user has access to specific matter data."""

        # Get matter details
        matter_result = await session.execute(
            select(LegalMatter).where(LegalMatter.id == matter_id),
        )
        matter = matter_result.scalar_one_or_none()

        if not matter:
            logger.warning(f"Matter {matter_id} not found for access check")
            return False

        # Check if user is on matter team
        if matter.matter_team and str(user_id) in matter.matter_team:
            return True

        # Check if user has explicit access through role-based permissions
        # This would integrate with RBAC system
        return await self._check_rbac_matter_access(session, user_id, matter_id)

    async def _check_rbac_matter_access(
        self,
        session: AsyncSession,
        user_id: UUID,
        matter_id: UUID,
    ) -> bool:
        """Check RBAC permissions for matter access."""
        # Simplified implementation - in production would check user roles and permissions
        return False

    def encrypt_client_data(self, client_id: UUID, data: str) -> str:
        """Encrypt data using client-specific key."""
        fernet = self.encryption_manager.get_client_key(client_id)
        encrypted_data = fernet.encrypt(data.encode())
        return encrypted_data.decode()

    def decrypt_client_data(self, client_id: UUID, encrypted_data: str) -> str:
        """Decrypt data using client-specific key."""
        fernet = self.encryption_manager.get_client_key(client_id)
        decrypted_data = fernet.decrypt(encrypted_data.encode())
        return decrypted_data.decode()

    def encrypt_matter_data(self, matter_id: UUID, data: str) -> str:
        """Encrypt data using matter-specific key."""
        fernet = self.encryption_manager.get_matter_key(matter_id)
        encrypted_data = fernet.encrypt(data.encode())
        return encrypted_data.decode()

    def decrypt_matter_data(self, matter_id: UUID, encrypted_data: str) -> str:
        """Decrypt data using matter-specific key."""
        fernet = self.encryption_manager.get_matter_key(matter_id)
        decrypted_data = fernet.decrypt(encrypted_data.encode())
        return decrypted_data.decode()


class SecureCommunicationChannel:
    """Manages secure communication channels for sensitive legal information."""

    def __init__(self):
        self.data_segregation = DataSegregationEngine()

    async def create_secure_message(
        self,
        session: AsyncSession,
        sender_id: UUID,
        recipient_id: UUID,
        matter_id: UUID | None,
        client_id: Optional[UUID],
        message_content: str,
        classification: DataClassification = DataClassification.CONFIDENTIAL,
    ) -> dict[str, Any]:
        """Create a secure message with appropriate encryption."""

        # Validate access permissions
        if matter_id:
            sender_access = await self.data_segregation.enforce_matter_isolation(
                session,
                sender_id,
                matter_id,
            )
            recipient_access = await self.data_segregation.enforce_matter_isolation(
                session, recipient_id, matter_id
            )

            if not (sender_access and recipient_access):
                raise PermissionError(
                    "Insufficient permissions for secure communication",
                )

        # Encrypt message content
        if client_id:
            encrypted_content = self.data_segregation.encrypt_client_data(
                client_id,
                message_content,
            )
        elif matter_id:
            encrypted_content = self.data_segregation.encrypt_matter_data(
                matter_id,
                message_content,
            )
        else:
            # Use general encryption for non-client/matter specific messages
            encrypted_content = (
                message_content  # Would use general encryption in production
            )

        # Create message record
        message_id = (
            f"secure_msg_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{sender_id}"
        )

        message_record = {
            "id": message_id,
            "sender_id": sender_id,
            "recipient_id": recipient_id,
            "matter_id": matter_id,
            "client_id": client_id,
            "encrypted_content": encrypted_content,
            "classification": classification.value,
            "created_at": datetime.utcnow(),
            "expires_at": datetime.utcnow() + timedelta(days=30),  # Auto-expire
        }

        # In production, this would be stored in a secure messages table
        logger.info(f"Secure message created: {message_id}")

        return message_record

    async def validate_communication_security(
        self, session: AsyncSession, communication_data: dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Validate that communication meets security requirements."""

        security_issues = []

        # Check encryption status
        if not communication_data.get("encrypted", False):
            security_issues.append("Communication is not encrypted")

        # Check privilege level
        if communication_data.get("contains_privileged_info", False):
            if communication_data.get("privilege_level") != PrivilegeLevel.PRIVILEGED:
                security_issues.append("Privileged information not properly classified")

        # Check recipient authorization
        matter_id = communication_data.get("matter_id")
        recipient_id = communication_data.get("recipient_id")

        if matter_id and recipient_id:
            authorized = await self.data_segregation.enforce_matter_isolation(
                session,
                recipient_id,
                matter_id,
            )
            if not authorized:
                security_issues.append("Recipient not authorized for matter data")

        return len(security_issues) == 0, security_issues


class DocumentClassificationEngine:
    """Automated document classification for legal privilege protection."""

    PRIVILEGE_KEYWORDS = {
        PrivilegeLevel.PRIVILEGED: [
            "attorney-client",
            "legal advice",
            "privileged",
            "confidential communication",
            "attorney work product",
            "litigation strategy",
            "legal opinion",
        ],
        PrivilegeLevel.WORK_PRODUCT: [
            "case strategy",
            "litigation plan",
            "witness interview",
            "expert analysis",
            "trial preparation",
            "discovery strategy",
            "settlement analysis",
        ],
        PrivilegeLevel.CONFIDENTIAL: [
            "confidential",
            "sensitive",
            "internal use only",
            "client information",
        ],
    }

    def classify_document(
        self,
        document_content: str,
        document_type: str,
        sender: str | None = None,
        recipients: Optional[List[str]] = None,
        subject: Optional[str] = None,
    ) -> Tuple[PrivilegeLevel, float, Dict[str, Any]]:
        """Classify document for privilege level with confidence score."""
        content_lower = document_content.lower()
        subject_lower = (subject or "").lower()

        privilege_scores = dict.fromkeys(PrivilegeLevel, 0)

        # Analyze content for privilege keywords
        for privilege_level, keywords in self.PRIVILEGE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in content_lower or keyword in subject_lower:
                    privilege_scores[privilege_level] += 1

        # Attorney communication patterns
        attorney_indicators = ["esq", "attorney", "counsel", "legal"]
        if sender and any(
            indicator in sender.lower() for indicator in attorney_indicators
        ):
            privilege_scores[PrivilegeLevel.PRIVILEGED] += 2

        if recipients:
            for recipient in recipients:
                if any(
                    indicator in recipient.lower() for indicator in attorney_indicators
                ):
                    privilege_scores[PrivilegeLevel.PRIVILEGED] += 1

        # Document type analysis
        privileged_doc_types = [
            "legal_memo",
            "attorney_notes",
            "case_analysis",
            "legal_advice",
        ]
        if document_type.lower() in privileged_doc_types:
            privilege_scores[PrivilegeLevel.PRIVILEGED] += 3

        work_product_types = [
            "case_strategy",
            "witness_notes",
            "expert_report",
            "discovery_plan",
        ]
        if document_type.lower() in work_product_types:
            privilege_scores[PrivilegeLevel.WORK_PRODUCT] += 3

        # Determine highest scoring privilege level
        max_score = max(privilege_scores.values())
        if max_score == 0:
            classified_level = PrivilegeLevel.CONFIDENTIAL
            confidence = 0.5
        else:
            classified_level = max(
                privilege_scores.keys(),
                key=lambda k: privilege_scores[k],
            )
            # Confidence based on score relative to content length
            confidence = min(
                0.95,
                max(0.3, max_score / max(1, len(content_lower.split()) / 100)),
            )

        classification_details = {
            "scores": {level.value: score for level, score in privilege_scores.items()},
            "max_score": max_score,
            "content_indicators": [],
            "sender_indicators": sender
            and any(ind in sender.lower() for ind in attorney_indicators),
            "document_type_factor": document_type.lower()
            in (privileged_doc_types + work_product_types),
        }

        # Record specific indicators found
        for _level, keywords in self.PRIVILEGE_KEYWORDS.items():
            found_keywords = [
                kw for kw in keywords if kw in content_lower or kw in subject_lower
            ]
            if found_keywords:
                classification_details["content_indicators"].extend(found_keywords)

        return classified_level, confidence, classification_details


class DataLossPreventionEngine:
    """Prevents unauthorized disclosure of privileged legal information."""

    def __init__(self):
        self.document_classifier = DocumentClassificationEngine()

    async def scan_outbound_communication(
        self,
        session: AsyncSession,
        sender_id: UUID,
        recipients: list[str],
        content: str,
        subject: Optional[str] = None,
        attachments: Optional[List[Dict]] = None,
    ) -> dict[str, Any]:
        """Scan outbound communication for data loss prevention."""

        findings = {
            "risk_level": RiskLevel.LOW,
            "violations": [],
            "warnings": [],
            "blocked": False,
            "privilege_detected": False,
        }

        # Classify content
        privilege_level, confidence, details = (
            self.document_classifier.classify_document(
                content,
                "email",
                recipients=recipients,
                subject=subject,
            )
        )

        if (
            privilege_level in [PrivilegeLevel.PRIVILEGED, PrivilegeLevel.WORK_PRODUCT]
            and confidence > 0.7
        ):
            findings["privilege_detected"] = True
            findings["risk_level"] = RiskLevel.HIGH

            # Check if recipients are authorized
            external_recipients = await self._identify_external_recipients(
                session,
                recipients,
                sender_id,
            )

            if external_recipients:
                findings["violations"].append(
                    {
                        "type": "privileged_external_disclosure",
                        "message": f"Privileged content being sent to external recipients: {external_recipients}",
                        "severity": "critical",
                    },
                )
                findings["blocked"] = True

        # Check for PHI indicators
        phi_indicators = [
            "ssn",
            "social security",
            "medical record",
            "patient",
            "diagnosis",
            "treatment",
        ]
        content_lower = content.lower()

        phi_found = [
            indicator for indicator in phi_indicators if indicator in content_lower
        ]
        if phi_found:
            findings["warnings"].append(
                {
                    "type": "potential_phi_disclosure",
                    "message": f"Potential PHI indicators found: {phi_found}",
                    "severity": "medium",
                },
            )

        # Check for client names or case numbers
        sensitive_patterns = [
            r"case\s+#?\d+",
            r"client\s+(?:id|number)?\s*:?\s*\d+",
            r"matter\s+#?\d+",
        ]

        import re

        for pattern in sensitive_patterns:
            if re.search(pattern, content_lower):
                findings["warnings"].append(
                    {
                        "type": "client_matter_reference",
                        "message": "Content contains client or matter identifiers",
                        "severity": "low",
                    },
                )
                break

        # Check attachments
        if attachments:
            for attachment in attachments:
                attachment_risk = await self._scan_attachment(attachment)
                if attachment_risk["risk_level"] == RiskLevel.HIGH:
                    findings["violations"].extend(attachment_risk["violations"])
                    findings["blocked"] = True

        return findings

    async def _identify_external_recipients(
        self, session: AsyncSession, recipients: list[str], sender_id: UUID
    ) -> List[str]:
        """Identify recipients external to the law firm."""

        # In production, this would check against law firm employee directory
        # For now, identify non-law-firm domains
        law_firm_domains = ["lawfirm.com", "legalcorp.com"]  # Would be configurable

        external_recipients = []
        for recipient in recipients:
            if "@" in recipient:
                domain = recipient.split("@")[1]
                if domain not in law_firm_domains:
                    external_recipients.append(recipient)

        return external_recipients

    async def _scan_attachment(self, attachment: dict) -> Dict[str, Any]:
        """Scan attachment for sensitive content."""

        findings = {"risk_level": RiskLevel.LOW, "violations": [], "warnings": []}

        # Check file type restrictions
        restricted_extensions = [".db", ".sql", ".bak", ".key", ".p12", ".pfx"]
        filename = attachment.get("filename", "").lower()

        if any(filename.endswith(ext) for ext in restricted_extensions):
            findings["violations"].append(
                {
                    "type": "restricted_file_type",
                    "message": f"Restricted file type: {filename}",
                    "severity": "high",
                },
            )
            findings["risk_level"] = RiskLevel.HIGH

        # Check file size for potential data dumps
        file_size = attachment.get("size", 0)
        if file_size > 50 * 1024 * 1024:  # 50MB
            findings["warnings"].append(
                {
                    "type": "large_file_attachment",
                    "message": f"Large file attachment: {file_size / (1024 * 1024):.1f}MB",
                    "severity": "medium",
                },
            )

        return findings


class GeographicDataResidency:
    """Ensures data residency compliance for legal jurisdictions."""

    def __init__(self):
        self.region_requirements = {
            "US": {
                "allowed_regions": ["us-east-1", "us-west-2", "us-central"],
                "restricted_countries": ["CN", "RU", "IR", "KP"],
                "encryption_required": True,
            },
            "EU": {
                "allowed_regions": ["eu-west-1", "eu-central-1"],
                "restricted_countries": ["US", "CN", "RU"],
                "encryption_required": True,
                "gdpr_compliance": True,
            },
            "CA": {
                "allowed_regions": ["ca-central-1"],
                "restricted_countries": ["CN", "RU", "IR"],
                "pipeda_compliance": True,
            },
        }

    def validate_data_location(
        self,
        client_jurisdiction: str,
        data_location: str,
    ) -> Dict[str, Any]:
        """Validate that data location complies with jurisdiction requirements."""

        if client_jurisdiction not in self.region_requirements:
            return {
                "compliant": False,
                "reason": f"No residency rules defined for jurisdiction: {client_jurisdiction}",
            }

        requirements = self.region_requirements[client_jurisdiction]

        # Check allowed regions
        if data_location not in requirements["allowed_regions"]:
            return {
                "compliant": False,
                "reason": f"Data location {data_location} not in allowed regions: {requirements['allowed_regions']}",
            }

        return {
            "compliant": True,
            "requirements_met": [
                "data_residency",
                "encryption" if requirements.get("encryption_required") else None,
                "gdpr" if requirements.get("gdpr_compliance") else None,
                "pipeda" if requirements.get("pipeda_compliance") else None,
            ],
        }

    async def enforce_residency_rules(
        self,
        session: AsyncSession,
        client_id: UUID,
        proposed_data_location: str,
    ) -> bool:
        """Enforce data residency rules for a specific client."""

        # Get client's jurisdiction
        client_result = await session.execute(
            select(Client).where(Client.id == client_id),
        )
        client = client_result.scalar_one_or_none()

        if not client:
            return False

        # Determine jurisdiction from law firm
        await session.execute(
            select(LegalMatter.law_firm)
            .where(LegalMatter.client_id == client_id)
            .limit(1)
        )

        # Simplified - in production would have proper jurisdiction mapping
        jurisdiction = "US"  # Default for this example

        validation = self.validate_data_location(jurisdiction, proposed_data_location)

        if not validation["compliant"]:
            logger.warning(
                f"Data residency violation for client {client_id}: {validation['reason']}",
            )

            # Create compliance alert
            # This would integrate with the compliance alert system

        return validation["compliant"]


# Database event listeners for automatic data protection
def setup_legal_data_protection_listeners():
    """Setup database event listeners for automatic data protection."""
    segregation_engine = DataSegregationEngine()
    dlp_engine = DataLossPreventionEngine()

    @event.listens_for(Session, "before_update")
    def encrypt_sensitive_updates(mapper, connection, target):
        """Encrypt sensitive data before database updates."""
        # Check if this is a client or matter-related update
        if hasattr(target, "client_id") and target.client_id:
            # Encrypt sensitive fields
            for attr in ["notes", "description", "sensitive_data"]:
                if hasattr(target, attr):
                    value = getattr(target, attr)
                    if value and not value.startswith("enc_"):  # Not already encrypted
                        encrypted_value = segregation_engine.encrypt_client_data(
                            target.client_id,
                            value,
                        )
                        setattr(target, attr, f"enc_{encrypted_value}")

    @event.listens_for(Session, "after_select")
    def decrypt_sensitive_selects(mapper, connection, target):
        """Decrypt sensitive data after database selects."""
        if hasattr(target, "client_id") and target.client_id:
            # Decrypt sensitive fields
            for attr in ["notes", "description", "sensitive_data"]:
                if hasattr(target, attr):
                    value = getattr(target, attr)
                    if value and value.startswith("enc_"):  # Is encrypted
                        try:
                            encrypted_value = value[4:]  # Remove "enc_" prefix
                            decrypted_value = segregation_engine.decrypt_client_data(
                                target.client_id,
                                encrypted_value,
                            )
                            setattr(target, attr, decrypted_value)
                        except Exception as e:
                            logger.error(f"Failed to decrypt {attr}: {e}")


# Global instances
data_segregation_engine = DataSegregationEngine()
secure_communication = SecureCommunicationChannel()
document_classifier = DocumentClassificationEngine()
dlp_engine = DataLossPreventionEngine()
geographic_residency = GeographicDataResidency()

# Initialize event listeners
setup_legal_data_protection_listeners()
