"""Legal Compliance Monitoring Service.

Comprehensive monitoring system for legal industry requirements including:
- Attorney-client privilege protection
- State bar compliance tracking
- Audit trail integrity monitoring  
- Legal document access control
- Client data processing compliance
"""

import asyncio
import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass
from enum import Enum

import redis.asyncio as redis
from loguru import logger
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from core.config_secure import settings
from core.database import get_db
from core.monitoring import (
    track_legal_compliance_event,
    track_attorney_client_privilege_access,
    track_state_bar_compliance,
    track_audit_trail_integrity,
    track_legal_document_access,
    track_client_data_processing,
    log_alert,
    SENTRY_AVAILABLE,
)

if SENTRY_AVAILABLE:
    import sentry_sdk


class DataClassification(Enum):
    """Data classification levels for legal industry."""
    PUBLIC = "public"
    INTERNAL = "internal" 
    CONFIDENTIAL = "confidential"
    PRIVILEGED = "privileged"
    ATTORNEY_CLIENT = "attorney_client"


class UserRole(Enum):
    """User roles in legal context."""
    ATTORNEY = "attorney"
    PARALEGAL = "paralegal"
    CLIENT = "client"
    ADMIN = "admin"
    SUPPORT = "support"
    EXTERNAL = "external"


class ComplianceViolationType(Enum):
    """Types of compliance violations."""
    PRIVILEGE_BREACH = "privilege_breach"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    DATA_RETENTION_VIOLATION = "data_retention_violation"
    STATE_BAR_VIOLATION = "state_bar_violation"
    AUDIT_TRAIL_COMPROMISE = "audit_trail_compromise"
    GDPR_VIOLATION = "gdpr_violation"
    HIPAA_VIOLATION = "hipaa_violation"


@dataclass
class ComplianceEvent:
    """Compliance monitoring event."""
    event_id: str
    event_type: str
    timestamp: datetime
    user_id: Optional[str]
    user_role: UserRole
    data_classification: DataClassification
    jurisdiction: str
    case_id: Optional[str]
    client_id: Optional[str]
    severity: str
    details: Dict[str, Any]
    violation_type: Optional[ComplianceViolationType] = None
    authorized: bool = True


@dataclass
class AuditTrailEntry:
    """Audit trail entry for legal compliance."""
    entry_id: str
    timestamp: datetime
    user_id: str
    user_role: UserRole
    action: str
    resource_type: str
    resource_id: str
    case_id: Optional[str]
    client_id: Optional[str]
    ip_address: str
    user_agent: str
    session_id: str
    data_accessed: bool
    privileged_data: bool
    compliance_framework: str
    jurisdiction: str
    retention_period: timedelta
    integrity_hash: str


class LegalComplianceMonitoringService:
    """Comprehensive legal compliance monitoring service."""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.compliance_rules: Dict[str, Any] = {}
        self.state_regulations: Dict[str, Dict[str, Any]] = {}
        self.privilege_patterns: Set[str] = set()
        self.audit_trail_buffer: List[AuditTrailEntry] = []
        self.integrity_check_interval = 300  # 5 minutes
        self.max_buffer_size = 1000
        
    async def initialize(self):
        """Initialize the compliance monitoring service."""
        try:
            # Initialize Redis connection for real-time monitoring
            self.redis_client = redis.from_url(settings.REDIS_URL)
            await self.redis_client.ping()
            logger.info("Legal compliance monitoring service connected to Redis")
            
            # Load compliance rules and regulations
            await self.load_compliance_rules()
            await self.load_state_regulations()
            await self.initialize_privilege_patterns()
            
            # Start background tasks
            asyncio.create_task(self.audit_trail_integrity_monitor())
            asyncio.create_task(self.compliance_violation_monitor())
            asyncio.create_task(self.state_bar_compliance_checker())
            
            logger.info("Legal compliance monitoring service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize legal compliance monitoring: {e}")
            raise
    
    async def load_compliance_rules(self):
        """Load legal industry compliance rules."""
        self.compliance_rules = {
            "attorney_client_privilege": {
                "protection_level": "maximum",
                "access_roles": [UserRole.ATTORNEY.value],
                "logging_required": True,
                "breach_alert_threshold": 1,
                "retention_period_years": 7,
            },
            "client_data_processing": {
                "gdpr_applicable": True,
                "purpose_limitation": True,
                "consent_required": True,
                "data_minimization": True,
                "storage_limitation_years": 7,
            },
            "state_bar_compliance": {
                "advertising_rules": True,
                "confidentiality_rules": True,
                "conflict_of_interest": True,
                "trust_accounting": True,
                "continuing_education": True,
            },
            "audit_trail_requirements": {
                "integrity_threshold": 95.0,
                "retention_period_years": 7,
                "immutability_required": True,
                "real_time_monitoring": True,
            }
        }
        logger.info("Legal compliance rules loaded")
    
    async def load_state_regulations(self):
        """Load state-specific legal regulations."""
        # This would typically load from a database or external service
        self.state_regulations = {
            "california": {
                "bar_rules": "California Rules of Professional Conduct",
                "advertising_restrictions": ["Rule 7.1", "Rule 7.3"],
                "client_funds_rules": "Rule 1.15",
                "confidentiality_rule": "Rule 1.6",
                "data_breach_notification_days": 30,
            },
            "new_york": {
                "bar_rules": "NY Rules of Professional Conduct",
                "advertising_restrictions": ["Rule 7.1", "Rule 7.3"],
                "client_funds_rules": "Rule 1.15",
                "confidentiality_rule": "Rule 1.6", 
                "data_breach_notification_days": 15,
            },
            "texas": {
                "bar_rules": "Texas Disciplinary Rules of Professional Conduct",
                "advertising_restrictions": ["Rule 7.02", "Rule 7.03"],
                "client_funds_rules": "Rule 1.14",
                "confidentiality_rule": "Rule 1.05",
                "data_breach_notification_days": 60,
            },
            "federal": {
                "bar_rules": "Model Rules of Professional Conduct",
                "hipaa_compliance": True,
                "gdpr_compliance": True,
                "sox_compliance": False,
            }
        }
        logger.info("State-specific legal regulations loaded")
    
    async def initialize_privilege_patterns(self):
        """Initialize attorney-client privilege detection patterns."""
        self.privilege_patterns = {
            # Communication patterns
            r'attorney[_\s]client[_\s]communication',
            r'privileged[_\s]communication',
            r'legal[_\s]advice',
            r'confidential[_\s]consultation',
            
            # Document patterns  
            r'attorney[_\s]work[_\s]product',
            r'litigation[_\s]strategy',
            r'settlement[_\s]negotiations',
            r'legal[_\s]opinion',
            r'counsel[_\s]memorandum',
            
            # Case-specific patterns
            r'case[_\s]strategy',
            r'defense[_\s]preparation',
            r'witness[_\s]preparation',
            r'plea[_\s]negotiation',
            r'discovery[_\s]strategy',
            
            # Financial patterns
            r'legal[_\s]fees',
            r'retainer[_\s]agreement',
            r'billing[_\s]records',
            r'trust[_\s]account',
        }
        logger.info("Attorney-client privilege patterns initialized")
    
    async def monitor_data_access(
        self,
        user_id: str,
        user_role: UserRole,
        resource_type: str,
        resource_id: str,
        action: str,
        data_classification: DataClassification,
        case_id: Optional[str] = None,
        client_id: Optional[str] = None,
        ip_address: str = "unknown",
        user_agent: str = "unknown",
        session_id: str = "unknown",
    ) -> ComplianceEvent:
        """Monitor data access for legal compliance."""
        
        event_id = f"access_{datetime.now(UTC).timestamp()}_{user_id}"
        timestamp = datetime.now(UTC)
        
        # Check if access is authorized
        authorized = await self.check_access_authorization(
            user_role, data_classification, action, case_id, client_id
        )
        
        # Detect privileged data access
        privileged_data = await self.detect_privileged_data(
            resource_type, resource_id, action
        )
        
        # Create compliance event
        event = ComplianceEvent(
            event_id=event_id,
            event_type="data_access",
            timestamp=timestamp,
            user_id=user_id,
            user_role=user_role,
            data_classification=data_classification,
            jurisdiction=await self.determine_jurisdiction(case_id),
            case_id=case_id,
            client_id=client_id,
            severity="high" if privileged_data else "medium",
            details={
                "resource_type": resource_type,
                "resource_id": resource_id,
                "action": action,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "session_id": session_id,
                "privileged_data": privileged_data,
            },
            authorized=authorized,
        )
        
        # Create audit trail entry
        audit_entry = AuditTrailEntry(
            entry_id=event_id,
            timestamp=timestamp,
            user_id=user_id,
            user_role=user_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            case_id=case_id,
            client_id=client_id,
            ip_address=ip_address,
            user_agent=user_agent,
            session_id=session_id,
            data_accessed=True,
            privileged_data=privileged_data,
            compliance_framework="legal_industry",
            jurisdiction=event.jurisdiction,
            retention_period=timedelta(days=365 * 7),  # 7 years
            integrity_hash=await self.calculate_integrity_hash(event),
        )
        
        # Add to audit trail buffer
        await self.add_audit_trail_entry(audit_entry)
        
        # Track privileged data access
        if privileged_data:
            track_attorney_client_privilege_access(
                access_type=action,
                data_type=resource_type,
                user_role=user_role.value,
                user_id=user_id,
                case_id=case_id,
                authorized=authorized,
            )
            
            if not authorized:
                event.violation_type = ComplianceViolationType.PRIVILEGE_BREACH
                await self.handle_compliance_violation(event)
        
        # Track legal document access
        if resource_type in ["legal_document", "case_file", "contract", "evidence"]:
            track_legal_document_access(
                document_type=resource_type,
                access_type=action,
                user_role=user_role.value,
                case_id=case_id,
                user_id=user_id,
                authorized=authorized,
            )
        
        # Track client data processing
        if data_classification in [DataClassification.CONFIDENTIAL, DataClassification.PRIVILEGED]:
            track_client_data_processing(
                processing_type=action,
                data_classification=data_classification.value,
                purpose="legal_services",
                user_id=user_id,
                client_id=client_id,
                authorized=authorized,
            )
        
        # Log compliance event
        track_legal_compliance_event(
            event_type="data_access",
            violation_type=event.violation_type.value if event.violation_type else None,
            severity=event.severity,
            jurisdiction=event.jurisdiction,
            user_id=user_id,
            case_id=case_id,
        )
        
        return event
    
    async def check_access_authorization(
        self,
        user_role: UserRole,
        data_classification: DataClassification,
        action: str,
        case_id: Optional[str] = None,
        client_id: Optional[str] = None,
    ) -> bool:
        """Check if user is authorized to access data."""
        
        # Attorney-client privileged data access rules
        if data_classification in [DataClassification.PRIVILEGED, DataClassification.ATTORNEY_CLIENT]:
            if user_role not in [UserRole.ATTORNEY]:
                return False
        
        # Confidential data access rules
        if data_classification == DataClassification.CONFIDENTIAL:
            if user_role not in [UserRole.ATTORNEY, UserRole.PARALEGAL]:
                return False
        
        # Case-specific access control
        if case_id and user_role != UserRole.ATTORNEY:
            # Check if user is assigned to the case
            authorized_for_case = await self.check_case_authorization(user_role, case_id)
            if not authorized_for_case:
                return False
        
        # Client-specific access control
        if client_id and user_role == UserRole.CLIENT:
            # Clients can only access their own data
            authorized_for_client = await self.check_client_authorization(user_role, client_id)
            if not authorized_for_client:
                return False
        
        return True
    
    async def detect_privileged_data(
        self,
        resource_type: str,
        resource_id: str,
        action: str,
    ) -> bool:
        """Detect if the data being accessed is attorney-client privileged."""
        
        # Check resource type patterns
        resource_combined = f"{resource_type}_{resource_id}_{action}".lower()
        
        for pattern in self.privilege_patterns:
            if re.search(pattern, resource_combined, re.IGNORECASE):
                return True
        
        # Additional checks based on resource type
        if resource_type in ["attorney_notes", "legal_strategy", "case_preparation", "client_communication"]:
            return True
        
        return False
    
    async def determine_jurisdiction(self, case_id: Optional[str] = None) -> str:
        """Determine legal jurisdiction for compliance purposes."""
        if case_id:
            # This would typically query the database for case jurisdiction
            # For now, defaulting to federal
            pass
        
        return "federal"
    
    async def calculate_integrity_hash(self, event: ComplianceEvent) -> str:
        """Calculate integrity hash for audit trail."""
        import hashlib
        
        # Create hash from event data
        event_data = f"{event.event_id}_{event.timestamp}_{event.user_id}_{event.event_type}"
        return hashlib.sha256(event_data.encode()).hexdigest()
    
    async def add_audit_trail_entry(self, entry: AuditTrailEntry):
        """Add entry to audit trail buffer."""
        self.audit_trail_buffer.append(entry)
        
        # Flush buffer if it gets too large
        if len(self.audit_trail_buffer) >= self.max_buffer_size:
            await self.flush_audit_trail_buffer()
    
    async def flush_audit_trail_buffer(self):
        """Flush audit trail buffer to persistent storage."""
        if not self.audit_trail_buffer:
            return
        
        try:
            # This would typically write to a secure, immutable audit log
            # For now, just log the entries
            for entry in self.audit_trail_buffer:
                logger.info(
                    f"Audit trail entry: {entry.action} by {entry.user_id}",
                    extra={
                        "audit_entry_id": entry.entry_id,
                        "user_role": entry.user_role.value,
                        "resource_type": entry.resource_type,
                        "privileged_data": entry.privileged_data,
                        "jurisdiction": entry.jurisdiction,
                        "integrity_hash": entry.integrity_hash,
                    }
                )
            
            # Clear buffer
            self.audit_trail_buffer.clear()
            logger.info(f"Flushed {len(self.audit_trail_buffer)} audit trail entries")
            
        except Exception as e:
            logger.error(f"Failed to flush audit trail buffer: {e}")
    
    async def handle_compliance_violation(self, event: ComplianceEvent):
        """Handle detected compliance violations."""
        
        # Log critical alert
        log_alert(
            alert_type="legal_compliance_violation",
            message=f"LEGAL COMPLIANCE VIOLATION: {event.violation_type.value if event.violation_type else 'unknown'} by user {event.user_id}",
            severity="critical",
            metadata={
                "event_id": event.event_id,
                "violation_type": event.violation_type.value if event.violation_type else None,
                "user_id": event.user_id,
                "user_role": event.user_role.value,
                "data_classification": event.data_classification.value,
                "case_id": event.case_id,
                "client_id": event.client_id,
                "jurisdiction": event.jurisdiction,
            },
        )
        
        # Send to Sentry
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_message(
                f"CRITICAL LEGAL COMPLIANCE VIOLATION: {event.violation_type.value if event.violation_type else 'unknown'}",
                level="fatal",
                extras={
                    "violation_details": event.details,
                    "requires_immediate_action": True,
                    "compliance_framework": "legal_industry",
                },
            )
        
        # Store violation in Redis for real-time alerting
        if self.redis_client:
            violation_key = f"legal_violation:{event.event_id}"
            await self.redis_client.setex(
                violation_key,
                86400,  # 24 hours
                json.dumps({
                    "event_id": event.event_id,
                    "timestamp": event.timestamp.isoformat(),
                    "violation_type": event.violation_type.value if event.violation_type else None,
                    "severity": event.severity,
                    "user_id": event.user_id,
                    "jurisdiction": event.jurisdiction,
                })
            )
    
    async def audit_trail_integrity_monitor(self):
        """Monitor audit trail integrity continuously."""
        while True:
            try:
                await asyncio.sleep(self.integrity_check_interval)
                
                # Check audit trail integrity
                integrity_score = await self.calculate_audit_trail_integrity()
                
                track_audit_trail_integrity(
                    trail_type="legal_compliance",
                    integrity_score=integrity_score,
                    issues_detected=[],
                )
                
                if integrity_score < 95.0:
                    logger.warning(f"Audit trail integrity score: {integrity_score}%")
                
            except Exception as e:
                logger.error(f"Audit trail integrity monitor error: {e}")
    
    async def compliance_violation_monitor(self):
        """Monitor for compliance violations in real-time."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Check for recent violations in Redis
                if self.redis_client:
                    violation_keys = await self.redis_client.keys("legal_violation:*")
                    
                    if violation_keys:
                        logger.warning(f"Active legal compliance violations: {len(violation_keys)}")
                        
                        # Process each violation
                        for key in violation_keys:
                            violation_data = await self.redis_client.get(key)
                            if violation_data:
                                violation = json.loads(violation_data)
                                await self.process_compliance_violation_alert(violation)
                
            except Exception as e:
                logger.error(f"Compliance violation monitor error: {e}")
    
    async def state_bar_compliance_checker(self):
        """Check state bar compliance requirements."""
        while True:
            try:
                await asyncio.sleep(3600)  # Check hourly
                
                # This would implement actual state bar compliance checks
                # For now, just log the check
                for state, regulations in self.state_regulations.items():
                    track_state_bar_compliance(
                        state=state,
                        check_type="automated_compliance_check",
                        result="passed",  # This would be actual check result
                        details=regulations,
                    )
                
            except Exception as e:
                logger.error(f"State bar compliance checker error: {e}")
    
    async def calculate_audit_trail_integrity(self) -> float:
        """Calculate audit trail integrity score."""
        # This would implement actual integrity calculation
        # For now, return a mock score
        return 98.5
    
    async def check_case_authorization(self, user_role: UserRole, case_id: str) -> bool:
        """Check if user is authorized for specific case."""
        # This would implement actual case authorization check
        # For now, return True for attorneys and paralegals
        return user_role in [UserRole.ATTORNEY, UserRole.PARALEGAL]
    
    async def check_client_authorization(self, user_role: UserRole, client_id: str) -> bool:
        """Check if user is authorized for specific client."""
        # This would implement actual client authorization check
        # For now, return True for clients accessing their own data
        return user_role == UserRole.CLIENT
    
    async def process_compliance_violation_alert(self, violation: Dict[str, Any]):
        """Process compliance violation alerts."""
        logger.warning(
            f"Processing compliance violation alert: {violation['violation_type']}",
            extra=violation
        )
    
    async def generate_compliance_report(
        self,
        start_date: datetime,
        end_date: datetime,
        jurisdiction: str = "federal",
    ) -> Dict[str, Any]:
        """Generate comprehensive compliance report."""
        
        report = {
            "report_id": f"compliance_report_{datetime.now(UTC).timestamp()}",
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "jurisdiction": jurisdiction,
            "generated_at": datetime.now(UTC).isoformat(),
            "compliance_status": "compliant",  # This would be calculated
            "violations": {
                "total": 0,  # This would be queried from data
                "by_type": {},
                "by_severity": {},
            },
            "audit_trail": {
                "integrity_score": 98.5,  # This would be calculated
                "entries_count": 0,  # This would be queried
                "issues": [],
            },
            "attorney_client_privilege": {
                "breaches": 0,  # This would be queried
                "unauthorized_access_attempts": 0,
            },
            "state_bar_compliance": {
                "status": "compliant",
                "last_check": datetime.now(UTC).isoformat(),
            },
            "recommendations": [],
        }
        
        return report
    
    async def shutdown(self):
        """Shutdown the compliance monitoring service."""
        try:
            # Flush any remaining audit trail entries
            await self.flush_audit_trail_buffer()
            
            # Close Redis connection
            if self.redis_client:
                await self.redis_client.close()
            
            logger.info("Legal compliance monitoring service shut down successfully")
            
        except Exception as e:
            logger.error(f"Error shutting down legal compliance monitoring: {e}")


# Global service instance
legal_compliance_service = LegalComplianceMonitoringService()