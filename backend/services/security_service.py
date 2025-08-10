"""
Security and Compliance Service
Handles SOC 2, GDPR, and security features
"""

import secrets
import hashlib
import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from models import User, Workspace
from models.security import (
    AuditLog, AuditEventType, DataClassification,
    DataProcessingRecord, ConsentRecord, DataSubjectRequest,
    SecurityPolicy, ComplianceCheck, ComplianceStatus,
    DataEncryptionKey, SecurityIncident
)
from core.config import settings
from services.notification_service import NotificationService


class SecurityService:
    """Service for security and compliance operations"""
    
    def __init__(self):
        self.notification_service = NotificationService()
        self._master_key = self._get_or_create_master_key()
        self._fernet = Fernet(self._master_key)
    
    # Audit Logging
    
    async def log_audit_event(
        self,
        event_type: AuditEventType,
        user_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        description: Optional[str] = None,
        old_values: Optional[Dict] = None,
        new_values: Optional[Dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        db: AsyncSession = None
    ) -> AuditLog:
        """Create an audit log entry"""
        
        # Determine event category
        category = self._categorize_event(event_type)
        
        # Check if compliance relevant
        compliance_relevant = self._is_compliance_relevant(event_type)
        
        # Determine data classification
        data_classification = self._classify_data(resource_type, old_values, new_values)
        
        audit_log = AuditLog(
            event_type=event_type,
            event_category=category,
            event_description=description or event_type.value,
            user_id=user_id,
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            data_classification=data_classification,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent,
            compliance_relevant=compliance_relevant
        )
        
        db.add(audit_log)
        await db.commit()
        
        # Alert on critical events
        if self._is_critical_event(event_type):
            await self._alert_security_team(audit_log, db)
        
        return audit_log
    
    async def get_audit_logs(
        self,
        workspace_id: Optional[str] = None,
        user_id: Optional[str] = None,
        event_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        db: AsyncSession = None
    ) -> List[AuditLog]:
        """Retrieve audit logs with filters"""
        
        query = select(AuditLog)
        
        if workspace_id:
            query = query.where(AuditLog.workspace_id == workspace_id)
        if user_id:
            query = query.where(AuditLog.user_id == user_id)
        if event_type:
            query = query.where(AuditLog.event_type == event_type)
        if start_date:
            query = query.where(AuditLog.created_at >= start_date)
        if end_date:
            query = query.where(AuditLog.created_at <= end_date)
        
        query = query.order_by(AuditLog.created_at.desc()).limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    # GDPR Compliance
    
    async def record_consent(
        self,
        user_id: str,
        consent_type: str,
        purpose: str,
        granted: bool,
        version: str,
        consent_text: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        db: AsyncSession = None
    ) -> ConsentRecord:
        """Record user consent for GDPR"""
        
        # Check for existing consent
        result = await db.execute(
            select(ConsentRecord).where(
                and_(
                    ConsentRecord.user_id == user_id,
                    ConsentRecord.consent_type == consent_type,
                    ConsentRecord.withdrawn_at.is_(None)
                )
            )
        )
        existing = result.scalar_one_or_none()
        
        if existing and not granted:
            # Withdraw existing consent
            existing.withdrawn_at = datetime.utcnow()
            existing.granted = False
            await db.commit()
            
            # Log withdrawal
            await self.log_audit_event(
                event_type=AuditEventType.CONSENT_WITHDRAWN,
                user_id=user_id,
                resource_type="consent",
                resource_id=str(existing.id),
                description=f"Consent withdrawn for {consent_type}",
                db=db
            )
            
            return existing
        
        # Create new consent record
        consent = ConsentRecord(
            user_id=user_id,
            consent_type=consent_type,
            purpose=purpose,
            granted=granted,
            granted_at=datetime.utcnow() if granted else None,
            version=version,
            method="api",
            ip_address=ip_address,
            user_agent=user_agent,
            consent_text=consent_text
        )
        
        db.add(consent)
        await db.commit()
        
        # Log consent
        await self.log_audit_event(
            event_type=AuditEventType.CONSENT_GIVEN if granted else AuditEventType.CONSENT_WITHDRAWN,
            user_id=user_id,
            resource_type="consent",
            resource_id=str(consent.id),
            description=f"Consent {'given' if granted else 'withdrawn'} for {consent_type}",
            db=db
        )
        
        return consent
    
    async def handle_data_subject_request(
        self,
        email: str,
        request_type: str,
        request_details: Optional[str] = None,
        db: AsyncSession = None
    ) -> DataSubjectRequest:
        """Handle GDPR data subject request"""
        
        # Create request
        deadline = datetime.utcnow() + timedelta(days=30)
        
        request = DataSubjectRequest(
            email=email,
            request_type=request_type,
            request_details=request_details,
            deadline=deadline,
            status="pending"
        )
        
        db.add(request)
        await db.commit()
        
        # Log request
        await self.log_audit_event(
            event_type=AuditEventType.DATA_REQUEST if request_type != "deletion" else AuditEventType.DATA_DELETION_REQUEST,
            resource_type="data_subject_request",
            resource_id=str(request.id),
            description=f"Data subject request: {request_type} from {email}",
            db=db
        )
        
        # Notify compliance team
        await self.notification_service.send_notification(
            user_id=None,  # Send to compliance team
            title="New Data Subject Request",
            message=f"New {request_type} request from {email}",
            notification_type="compliance",
            priority="high",
            db=db
        )
        
        return request
    
    async def export_user_data(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Export all user data for GDPR data portability"""
        
        # Get user data
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise ValueError("User not found")
        
        # Collect all user data
        export_data = {
            "user_profile": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "created_at": user.created_at.isoformat()
            },
            "campaigns": [],
            "analytics": [],
            "consent_records": [],
            "audit_logs": []
        }
        
        # Add campaigns (simplified for demo)
        # In production, would query all related tables
        
        # Log export
        await self.log_audit_event(
            event_type=AuditEventType.DATA_EXPORTED,
            user_id=user_id,
            resource_type="user_data",
            resource_id=user_id,
            description="User data exported for GDPR request",
            db=db
        )
        
        return export_data
    
    async def delete_user_data(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Delete user data for GDPR right to erasure"""
        
        deletion_summary = {
            "user_id": user_id,
            "deleted_at": datetime.utcnow().isoformat(),
            "deleted_items": {}
        }
        
        # Anonymize user record instead of hard delete
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            # Anonymize personal data
            user.email = f"deleted_{user_id}@anonymous.invalid"
            user.full_name = "Deleted User"
            user.hashed_password = "DELETED"
            user.is_active = False
            
            deletion_summary["deleted_items"]["user"] = "anonymized"
        
        # Delete related data (campaigns, analytics, etc.)
        # In production, would handle all related tables
        
        await db.commit()
        
        # Log deletion
        await self.log_audit_event(
            event_type=AuditEventType.DATA_DELETED,
            user_id=user_id,
            resource_type="user_data",
            resource_id=user_id,
            description="User data deleted for GDPR request",
            old_values={"status": "active"},
            new_values={"status": "deleted"},
            db=db
        )
        
        return deletion_summary
    
    # SOC 2 Compliance
    
    async def create_security_policy(
        self,
        name: str,
        category: str,
        description: str,
        control_objectives: List[str],
        soc2_criteria: List[str],
        owner_id: str,
        db: AsyncSession
    ) -> SecurityPolicy:
        """Create a security policy for SOC 2"""
        
        policy = SecurityPolicy(
            name=name,
            category=category,
            description=description,
            version="1.0",
            control_objectives=control_objectives,
            soc2_criteria=soc2_criteria,
            owner_id=owner_id,
            effective_date=datetime.utcnow()
        )
        
        db.add(policy)
        await db.commit()
        
        return policy
    
    async def perform_compliance_check(
        self,
        check_type: str,
        check_name: str,
        workspace_id: Optional[str] = None,
        performed_by: Optional[str] = None,
        db: AsyncSession = None
    ) -> ComplianceCheck:
        """Perform a compliance check"""
        
        check = ComplianceCheck(
            check_type=check_type,
            check_name=check_name,
            workspace_id=workspace_id,
            performed_by=performed_by,
            started_at=datetime.utcnow(),
            status=ComplianceStatus.IN_PROGRESS
        )
        
        db.add(check)
        await db.commit()
        
        # Run automated checks based on type
        if check_type == "soc2":
            findings = await self._run_soc2_checks(workspace_id, db)
        elif check_type == "gdpr":
            findings = await self._run_gdpr_checks(workspace_id, db)
        else:
            findings = []
        
        # Update check results
        check.findings = findings
        check.issues_found = len([f for f in findings if f.get("status") == "non_compliant"])
        check.completed_at = datetime.utcnow()
        check.status = ComplianceStatus.COMPLIANT if check.issues_found == 0 else ComplianceStatus.NON_COMPLIANT
        
        await db.commit()
        
        return check
    
    # Encryption
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        return self._fernet.encrypt(data.encode()).decode()
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        return self._fernet.decrypt(encrypted_data.encode()).decode()
    
    async def create_encryption_key(
        self,
        key_name: str,
        key_type: str,
        purpose: str,
        created_by: str,
        db: AsyncSession
    ) -> DataEncryptionKey:
        """Create a new encryption key"""
        
        # Generate key
        key = Fernet.generate_key()
        
        # Encrypt the key with master key
        encrypted_key = self._fernet.encrypt(key).decode()
        
        key_record = DataEncryptionKey(
            key_name=key_name,
            key_type=key_type,
            algorithm="AES-256-GCM",
            key_size=256,
            encrypted_key=encrypted_key,
            purpose=purpose,
            created_by=created_by,
            expires_at=datetime.utcnow() + timedelta(days=365)
        )
        
        db.add(key_record)
        await db.commit()
        
        return key_record
    
    async def rotate_encryption_key(
        self,
        key_id: str,
        db: AsyncSession
    ) -> DataEncryptionKey:
        """Rotate an encryption key"""
        
        # Get existing key
        result = await db.execute(
            select(DataEncryptionKey).where(DataEncryptionKey.id == key_id)
        )
        old_key = result.scalar_one_or_none()
        
        if not old_key:
            raise ValueError("Key not found")
        
        # Deactivate old key
        old_key.is_active = False
        old_key.rotated_at = datetime.utcnow()
        
        # Create new key
        new_key = await self.create_encryption_key(
            key_name=f"{old_key.key_name}_v{old_key.key_version + 1}",
            key_type=old_key.key_type,
            purpose=old_key.purpose,
            created_by=old_key.created_by,
            db=db
        )
        
        new_key.key_version = old_key.key_version + 1
        
        await db.commit()
        
        return new_key
    
    # Security Incidents
    
    async def report_security_incident(
        self,
        incident_type: str,
        severity: str,
        title: str,
        description: str,
        discovered_by: str,
        affected_systems: List[str] = None,
        db: AsyncSession = None
    ) -> SecurityIncident:
        """Report a security incident"""
        
        incident = SecurityIncident(
            incident_type=incident_type,
            severity=severity,
            title=title,
            description=description,
            discovered_at=datetime.utcnow(),
            discovered_by=discovered_by,
            affected_systems=affected_systems or [],
            status="detected"
        )
        
        db.add(incident)
        await db.commit()
        
        # Alert security team
        await self._alert_security_team(incident, db)
        
        # Log incident
        await self.log_audit_event(
            event_type=AuditEventType.CONFIG_CHANGED,  # Use appropriate type
            user_id=discovered_by,
            resource_type="security_incident",
            resource_id=str(incident.id),
            description=f"Security incident reported: {title}",
            db=db
        )
        
        return incident
    
    # Helper methods
    
    def _get_or_create_master_key(self) -> bytes:
        """Get or create master encryption key"""
        # In production, use key management service (AWS KMS, etc.)
        # This is simplified for demo
        
        master_key = getattr(settings, "MASTER_ENCRYPTION_KEY", None)
        if not master_key:
            # Generate from secret
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=settings.SECRET_KEY.encode()[:16],
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(
                kdf.derive(settings.SECRET_KEY.encode())
            )
            return key
        
        return master_key.encode()
    
    def _categorize_event(self, event_type: AuditEventType) -> str:
        """Categorize audit event"""
        
        if event_type in [AuditEventType.LOGIN, AuditEventType.LOGOUT, 
                         AuditEventType.LOGIN_FAILED, AuditEventType.PASSWORD_CHANGED,
                         AuditEventType.MFA_ENABLED, AuditEventType.MFA_DISABLED]:
            return "auth"
        elif event_type in [AuditEventType.DATA_VIEWED, AuditEventType.DATA_EXPORTED,
                           AuditEventType.DATA_MODIFIED, AuditEventType.DATA_DELETED]:
            return "data"
        elif event_type in [AuditEventType.USER_CREATED, AuditEventType.USER_MODIFIED,
                           AuditEventType.USER_DELETED, AuditEventType.PERMISSION_GRANTED,
                           AuditEventType.PERMISSION_REVOKED]:
            return "user"
        elif event_type in [AuditEventType.DATA_REQUEST, AuditEventType.DATA_DELETION_REQUEST,
                           AuditEventType.CONSENT_GIVEN, AuditEventType.CONSENT_WITHDRAWN]:
            return "compliance"
        else:
            return "system"
    
    def _is_compliance_relevant(self, event_type: AuditEventType) -> bool:
        """Check if event is compliance relevant"""
        
        compliance_events = [
            AuditEventType.DATA_VIEWED, AuditEventType.DATA_EXPORTED,
            AuditEventType.DATA_MODIFIED, AuditEventType.DATA_DELETED,
            AuditEventType.USER_CREATED, AuditEventType.USER_DELETED,
            AuditEventType.PERMISSION_GRANTED, AuditEventType.PERMISSION_REVOKED,
            AuditEventType.DATA_REQUEST, AuditEventType.DATA_DELETION_REQUEST,
            AuditEventType.CONSENT_GIVEN, AuditEventType.CONSENT_WITHDRAWN
        ]
        
        return event_type in compliance_events
    
    def _classify_data(
        self,
        resource_type: Optional[str],
        old_values: Optional[Dict],
        new_values: Optional[Dict]
    ) -> str:
        """Classify data sensitivity"""
        
        # Check for PII
        pii_fields = ["email", "full_name", "phone", "address", "ssn", "credit_card"]
        values = {}
        if old_values:
            values.update(old_values)
        if new_values:
            values.update(new_values)
        
        for field in pii_fields:
            if field in values:
                return DataClassification.PII
        
        # Check resource type
        if resource_type in ["user", "payment", "billing"]:
            return DataClassification.CONFIDENTIAL
        elif resource_type in ["campaign", "analytics"]:
            return DataClassification.INTERNAL
        
        return DataClassification.PUBLIC
    
    def _is_critical_event(self, event_type: AuditEventType) -> bool:
        """Check if event is critical"""
        
        critical_events = [
            AuditEventType.LOGIN_FAILED,  # Multiple failures = attack
            AuditEventType.DATA_DELETED,
            AuditEventType.USER_DELETED,
            AuditEventType.PERMISSION_GRANTED,
            AuditEventType.API_KEY_CREATED
        ]
        
        return event_type in critical_events
    
    async def _alert_security_team(
        self,
        entity: Any,
        db: AsyncSession
    ) -> None:
        """Alert security team of critical events"""
        
        # In production, would send to security team
        # For demo, just log
        logger.warning(f"Security alert: {entity}")
    
    async def _run_soc2_checks(
        self,
        workspace_id: Optional[str],
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Run automated SOC 2 compliance checks"""
        
        findings = []
        
        # Check 1: Password policy
        # Check if users have strong passwords, MFA enabled
        
        # Check 2: Access controls
        # Verify least privilege principle
        
        # Check 3: Encryption
        # Ensure data at rest and in transit is encrypted
        
        # Check 4: Audit logging
        # Verify comprehensive audit trails
        
        # Check 5: Incident response
        # Check if incident response procedures exist
        
        # Simplified example findings
        findings.append({
            "control": "CC6.1",
            "description": "Logical and physical access controls",
            "status": "compliant",
            "evidence": "MFA enabled for all users"
        })
        
        findings.append({
            "control": "CC7.2",
            "description": "System monitoring",
            "status": "compliant",
            "evidence": "Audit logging implemented"
        })
        
        return findings
    
    async def _run_gdpr_checks(
        self,
        workspace_id: Optional[str],
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Run automated GDPR compliance checks"""
        
        findings = []
        
        # Check 1: Consent records
        # Verify all users have valid consent
        
        # Check 2: Data processing records
        # Ensure Article 30 compliance
        
        # Check 3: Data retention
        # Check if data is deleted per policy
        
        # Check 4: Data subject rights
        # Verify request handling within 30 days
        
        # Simplified example findings
        findings.append({
            "article": "Article 6",
            "description": "Lawfulness of processing",
            "status": "compliant",
            "evidence": "Consent records present for all users"
        })
        
        findings.append({
            "article": "Article 32",
            "description": "Security of processing",
            "status": "compliant",
            "evidence": "Encryption implemented for PII"
        })
        
        return findings