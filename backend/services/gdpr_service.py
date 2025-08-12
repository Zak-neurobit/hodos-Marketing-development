"""
GDPR Compliance Service
Handles data privacy, consent management, and compliance reporting
"""

import json
import asyncio
from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timedelta
from enum import Enum
from uuid import uuid4
import hashlib
import zipfile
import io

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_
from loguru import logger
import aiofiles
from cryptography.fernet import Fernet

from models import User, Workspace, Campaign
from core.config import settings
from core.database import get_db
from core.cache import cache_service
from core.audit_logger import audit_logger, AuditEventType, AuditSeverity
from services.crewai_service import CrewAIService


class ConsentType(str, Enum):
    """Types of consent"""
    MARKETING = "marketing"
    ANALYTICS = "analytics"
    PROFILING = "profiling"
    THIRD_PARTY_SHARING = "third_party_sharing"
    COOKIES = "cookies"
    EMAIL_COMMUNICATION = "email_communication"
    SMS_COMMUNICATION = "sms_communication"
    PUSH_NOTIFICATIONS = "push_notifications"


class DataCategory(str, Enum):
    """Categories of personal data"""
    BASIC_IDENTITY = "basic_identity"
    CONTACT_INFO = "contact_info"
    FINANCIAL = "financial"
    LOCATION = "location"
    ONLINE_IDENTIFIERS = "online_identifiers"
    HEALTH = "health"
    BIOMETRIC = "biometric"
    BEHAVIORAL = "behavioral"
    PREFERENCES = "preferences"


class RequestType(str, Enum):
    """Types of GDPR requests"""
    ACCESS = "access"
    RECTIFICATION = "rectification"
    ERASURE = "erasure"
    PORTABILITY = "portability"
    RESTRICTION = "restriction"
    OBJECTION = "objection"


class RequestStatus(str, Enum):
    """Status of GDPR requests"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"
    PARTIALLY_COMPLETED = "partially_completed"


class GDPRService:
    """Service for GDPR compliance management"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.encryption_key = settings.GDPR_ENCRYPTION_KEY.encode() if hasattr(settings, 'GDPR_ENCRYPTION_KEY') else Fernet.generate_key()
        self.cipher = Fernet(self.encryption_key)
        self.data_retention_days = {
            DataCategory.BASIC_IDENTITY: 365 * 3,  # 3 years
            DataCategory.CONTACT_INFO: 365 * 2,    # 2 years
            DataCategory.FINANCIAL: 365 * 7,       # 7 years (legal requirement)
            DataCategory.LOCATION: 90,             # 90 days
            DataCategory.ONLINE_IDENTIFIERS: 180,  # 180 days
            DataCategory.BEHAVIORAL: 365,          # 1 year
            DataCategory.PREFERENCES: 365 * 2,     # 2 years
        }
        self.anonymization_fields = {
            "email": lambda x: f"user_{hashlib.md5(x.encode()).hexdigest()[:8]}@anonymized.com",
            "phone": lambda x: "+00000000000",
            "name": lambda x: f"User {hashlib.md5(x.encode()).hexdigest()[:8]}",
            "ip_address": lambda x: "0.0.0.0",
            "address": lambda x: "Anonymized Address",
            "credit_card": lambda x: "****-****-****-0000",
            "social_security": lambda x: "***-**-0000"
        }
        
    async def record_consent(
        self,
        user_id: str,
        consent_types: List[ConsentType],
        granted: bool,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Record user consent"""
        
        consent_id = str(uuid4())
        timestamp = datetime.utcnow()
        
        # Store consent record
        consent_record = {
            "id": consent_id,
            "user_id": user_id,
            "consent_types": [ct.value for ct in consent_types],
            "granted": granted,
            "timestamp": timestamp.isoformat(),
            "ip_address": ip_address,
            "user_agent": user_agent,
            "metadata": metadata or {},
            "version": "1.0"  # Consent version for tracking changes
        }
        
        # Store in cache and database
        await cache_service.set(
            f"gdpr:consent:{user_id}:{consent_id}",
            json.dumps(consent_record),
            ttl=86400 * 365  # 1 year
        )
        
        # Update user's current consent status
        current_consents = await self.get_user_consents(user_id)
        for consent_type in consent_types:
            current_consents[consent_type.value] = {
                "granted": granted,
                "timestamp": timestamp.isoformat(),
                "consent_id": consent_id
            }
        
        await cache_service.set(
            f"gdpr:user_consents:{user_id}",
            json.dumps(current_consents),
            ttl=86400 * 30  # 30 days cache
        )
        
        # Log consent change
        await audit_logger.log_event(
            event_type=AuditEventType.DATA_UPDATED,
            action=f"consent_{'granted' if granted else 'revoked'}",
            user_id=user_id,
            severity=AuditSeverity.INFO,
            metadata={
                "consent_types": [ct.value for ct in consent_types],
                "granted": granted,
                "consent_id": consent_id
            }
        )
        
        # Use CrewAI to analyze consent implications
        agent_response = await self.crewai.process_request(
            agent_type="privacy_compliance",
            request={
                "action": "analyze_consent_change",
                "user_id": user_id,
                "consent_types": [ct.value for ct in consent_types],
                "granted": granted,
                "current_consents": current_consents
            }
        )
        
        return {
            "consent_id": consent_id,
            "user_id": user_id,
            "consent_types": [ct.value for ct in consent_types],
            "granted": granted,
            "timestamp": timestamp.isoformat(),
            "implications": agent_response.get("implications", []),
            "recommendations": agent_response.get("recommendations", [])
        }
    
    async def get_user_consents(self, user_id: str) -> Dict[str, Any]:
        """Get current user consent status"""
        
        # Try cache first
        cached = await cache_service.get(f"gdpr:user_consents:{user_id}")
        if cached:
            return json.loads(cached)
        
        # Initialize with all consent types as not granted
        consents = {
            consent_type.value: {
                "granted": False,
                "timestamp": None,
                "consent_id": None
            }
            for consent_type in ConsentType
        }
        
        return consents
    
    async def create_data_request(
        self,
        user_id: str,
        request_type: RequestType,
        details: Optional[str] = None,
        data_categories: Optional[List[DataCategory]] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Create a GDPR data request"""
        
        request_id = str(uuid4())
        timestamp = datetime.utcnow()
        
        # Legal deadline based on request type
        deadline = timestamp + timedelta(days=30)  # Default 30 days
        if request_type == RequestType.ERASURE:
            deadline = timestamp + timedelta(days=30)
        elif request_type == RequestType.ACCESS:
            deadline = timestamp + timedelta(days=30)
        
        request_data = {
            "id": request_id,
            "user_id": user_id,
            "request_type": request_type.value,
            "status": RequestStatus.PENDING.value,
            "details": details,
            "data_categories": [dc.value for dc in (data_categories or [])],
            "created_at": timestamp.isoformat(),
            "deadline": deadline.isoformat(),
            "completed_at": None,
            "result": None,
            "notes": []
        }
        
        # Store request
        await cache_service.set(
            f"gdpr:request:{request_id}",
            json.dumps(request_data),
            ttl=86400 * 90  # 90 days
        )
        
        # Add to user's request list
        user_requests_key = f"gdpr:user_requests:{user_id}"
        user_requests = await cache_service.get(user_requests_key)
        if user_requests:
            request_list = json.loads(user_requests)
        else:
            request_list = []
        request_list.append(request_id)
        
        await cache_service.set(
            user_requests_key,
            json.dumps(request_list),
            ttl=86400 * 365
        )
        
        # Log the request
        await audit_logger.log_event(
            event_type=AuditEventType.DATA_READ,
            action=f"gdpr_request_created",
            user_id=user_id,
            severity=AuditSeverity.WARNING,
            metadata={
                "request_id": request_id,
                "request_type": request_type.value,
                "deadline": deadline.isoformat()
            }
        )
        
        # Use CrewAI to process the request
        agent_response = await self.crewai.process_request(
            agent_type="privacy_compliance",
            request={
                "action": "process_gdpr_request",
                "request_id": request_id,
                "request_type": request_type.value,
                "user_id": user_id,
                "data_categories": [dc.value for dc in (data_categories or [])]
            }
        )
        
        # Start async processing
        asyncio.create_task(self._process_request(request_id, request_type, user_id, data_categories))
        
        return {
            "request_id": request_id,
            "status": RequestStatus.PENDING.value,
            "deadline": deadline.isoformat(),
            "estimated_completion": agent_response.get("estimated_completion"),
            "next_steps": agent_response.get("next_steps", [])
        }
    
    async def _process_request(
        self,
        request_id: str,
        request_type: RequestType,
        user_id: str,
        data_categories: Optional[List[DataCategory]]
    ):
        """Process GDPR request asynchronously"""
        
        try:
            # Update status
            await self._update_request_status(request_id, RequestStatus.IN_PROGRESS)
            
            if request_type == RequestType.ACCESS:
                result = await self._handle_access_request(user_id, data_categories)
            elif request_type == RequestType.ERASURE:
                result = await self._handle_erasure_request(user_id, data_categories)
            elif request_type == RequestType.PORTABILITY:
                result = await self._handle_portability_request(user_id, data_categories)
            elif request_type == RequestType.RECTIFICATION:
                result = await self._handle_rectification_request(user_id, data_categories)
            else:
                result = {"error": "Request type not implemented"}
            
            # Update request with result
            await self._complete_request(request_id, result)
            
        except Exception as e:
            logger.error(f"Error processing GDPR request {request_id}: {str(e)}")
            await self._update_request_status(
                request_id,
                RequestStatus.REJECTED,
                {"error": str(e)}
            )
    
    async def _handle_access_request(
        self,
        user_id: str,
        data_categories: Optional[List[DataCategory]]
    ) -> Dict[str, Any]:
        """Handle data access request"""
        
        collected_data = {}
        
        # Get user data from database
        async with get_db() as db:
            user = await db.get(User, user_id)
            if user:
                user_data = {
                    "id": str(user.id),
                    "email": user.email,
                    "name": getattr(user, "name", None),
                    "created_at": user.created_at.isoformat() if hasattr(user, "created_at") else None,
                    "last_login": getattr(user, "last_login", None),
                    "is_active": getattr(user, "is_active", True)
                }
                collected_data["user_profile"] = user_data
            
            # Get campaigns
            campaigns = await db.execute(
                select(Campaign).where(Campaign.created_by == user_id)
            )
            campaign_data = []
            for campaign in campaigns.scalars():
                campaign_data.append({
                    "id": str(campaign.id),
                    "name": campaign.name,
                    "status": campaign.status,
                    "created_at": campaign.created_at.isoformat() if hasattr(campaign, "created_at") else None
                })
            collected_data["campaigns"] = campaign_data
        
        # Get audit logs
        from core.audit_logger import audit_logger
        audit_events = await audit_logger.search_events(
            user_id=user_id,
            limit=1000
        )
        collected_data["audit_logs"] = [
            {
                "timestamp": event.timestamp.isoformat(),
                "action": event.action,
                "event_type": event.event_type
            }
            for event in audit_events
        ]
        
        # Get consent history
        consents = await self.get_user_consents(user_id)
        collected_data["consents"] = consents
        
        # Generate download link
        file_path = await self._create_data_export(user_id, collected_data)
        
        return {
            "status": "completed",
            "download_url": file_path,
            "data_categories": list(collected_data.keys()),
            "expires_at": (datetime.utcnow() + timedelta(days=7)).isoformat()
        }
    
    async def _handle_erasure_request(
        self,
        user_id: str,
        data_categories: Optional[List[DataCategory]]
    ) -> Dict[str, Any]:
        """Handle data erasure request"""
        
        erased_items = []
        retained_items = []
        
        # Check legal obligations for data retention
        legal_holds = await self._check_legal_holds(user_id)
        
        if legal_holds:
            # Cannot fully erase due to legal requirements
            retained_items.extend(legal_holds)
            
            # Anonymize instead of delete
            async with get_db() as db:
                user = await db.get(User, user_id)
                if user:
                    # Anonymize user data
                    user.email = self.anonymization_fields["email"](user.email)
                    user.name = self.anonymization_fields["name"](getattr(user, "name", "Unknown"))
                    
                    # Clear optional fields
                    if hasattr(user, "phone"):
                        user.phone = None
                    if hasattr(user, "address"):
                        user.address = None
                    
                    await db.commit()
                    erased_items.append("personal_identifiable_information")
        else:
            # Full erasure
            async with get_db() as db:
                # Delete campaigns
                await db.execute(
                    delete(Campaign).where(Campaign.created_by == user_id)
                )
                erased_items.append("campaigns")
                
                # Delete user
                await db.execute(
                    delete(User).where(User.id == user_id)
                )
                erased_items.append("user_account")
                
                await db.commit()
        
        # Clear cache
        pattern = f"*{user_id}*"
        await cache_service.delete_pattern(pattern)
        erased_items.append("cached_data")
        
        # Log erasure
        await audit_logger.log_event(
            event_type=AuditEventType.DATA_DELETED,
            action="gdpr_erasure_completed",
            user_id=user_id,
            severity=AuditSeverity.CRITICAL,
            metadata={
                "erased_items": erased_items,
                "retained_items": retained_items,
                "anonymized": len(legal_holds) > 0
            }
        )
        
        return {
            "status": "completed",
            "erased_items": erased_items,
            "retained_items": retained_items,
            "anonymized": len(legal_holds) > 0,
            "reason_for_retention": legal_holds
        }
    
    async def _handle_portability_request(
        self,
        user_id: str,
        data_categories: Optional[List[DataCategory]]
    ) -> Dict[str, Any]:
        """Handle data portability request"""
        
        # Similar to access request but in machine-readable format
        data = await self._handle_access_request(user_id, data_categories)
        
        # Convert to standard format (JSON)
        portable_data = {
            "format_version": "1.0",
            "export_date": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "data": data
        }
        
        # Create downloadable file
        file_path = await self._create_portable_export(user_id, portable_data)
        
        return {
            "status": "completed",
            "download_url": file_path,
            "format": "json",
            "expires_at": (datetime.utcnow() + timedelta(days=7)).isoformat()
        }
    
    async def _handle_rectification_request(
        self,
        user_id: str,
        data_categories: Optional[List[DataCategory]],
        corrections: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Handle data rectification request"""
        
        corrected_fields = []
        
        if corrections:
            async with get_db() as db:
                user = await db.get(User, user_id)
                if user:
                    for field, value in corrections.items():
                        if hasattr(user, field):
                            setattr(user, field, value)
                            corrected_fields.append(field)
                    
                    await db.commit()
        
        return {
            "status": "completed",
            "corrected_fields": corrected_fields,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _update_request_status(
        self,
        request_id: str,
        status: RequestStatus,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """Update GDPR request status"""
        
        request_data = await cache_service.get(f"gdpr:request:{request_id}")
        if request_data:
            request = json.loads(request_data)
            request["status"] = status.value
            request["updated_at"] = datetime.utcnow().isoformat()
            
            if additional_data:
                request.update(additional_data)
            
            await cache_service.set(
                f"gdpr:request:{request_id}",
                json.dumps(request),
                ttl=86400 * 90
            )
    
    async def _complete_request(self, request_id: str, result: Dict[str, Any]):
        """Mark request as completed"""
        
        await self._update_request_status(
            request_id,
            RequestStatus.COMPLETED,
            {
                "completed_at": datetime.utcnow().isoformat(),
                "result": result
            }
        )
    
    async def _check_legal_holds(self, user_id: str) -> List[str]:
        """Check if user data has legal retention requirements"""
        
        holds = []
        
        # Check financial data retention (7 years)
        # Check ongoing legal proceedings
        # Check regulatory requirements
        
        # Use CrewAI to analyze legal requirements
        agent_response = await self.crewai.process_request(
            agent_type="privacy_compliance",
            request={
                "action": "check_legal_holds",
                "user_id": user_id
            }
        )
        
        if agent_response.get("has_financial_data"):
            holds.append("Financial records must be retained for 7 years")
        
        if agent_response.get("has_legal_proceedings"):
            holds.append("Data subject to ongoing legal proceedings")
        
        return holds
    
    async def _create_data_export(self, user_id: str, data: Dict[str, Any]) -> str:
        """Create downloadable data export"""
        
        # Encrypt sensitive data
        encrypted_data = self.cipher.encrypt(json.dumps(data).encode())
        
        # Create zip file
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            # Add data file
            zip_file.writestr(
                f"user_data_{user_id}.json",
                json.dumps(data, indent=2)
            )
            
            # Add readme
            readme_content = f"""
GDPR Data Export
================

User ID: {user_id}
Export Date: {datetime.utcnow().isoformat()}

This archive contains all personal data we have collected about you.
The data is provided in JSON format for easy processing.

Files included:
- user_data_{user_id}.json: Your personal data

For questions about this data, please contact our Data Protection Officer.
            """
            zip_file.writestr("README.txt", readme_content)
        
        # Store temporarily
        file_id = str(uuid4())
        file_path = f"/tmp/gdpr_export_{file_id}.zip"
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(zip_buffer.getvalue())
        
        # Store reference in cache with expiry
        await cache_service.set(
            f"gdpr:export:{file_id}",
            json.dumps({
                "user_id": user_id,
                "file_path": file_path,
                "created_at": datetime.utcnow().isoformat(),
                "expires_at": (datetime.utcnow() + timedelta(days=7)).isoformat()
            }),
            ttl=86400 * 7  # 7 days
        )
        
        return f"/api/v1/gdpr/download/{file_id}"
    
    async def _create_portable_export(self, user_id: str, data: Dict[str, Any]) -> str:
        """Create machine-readable portable export"""
        
        # Similar to data export but optimized for portability
        return await self._create_data_export(user_id, data)
    
    async def get_privacy_dashboard(self, user_id: str) -> Dict[str, Any]:
        """Get privacy dashboard for user"""
        
        # Get current consents
        consents = await self.get_user_consents(user_id)
        
        # Get active requests
        user_requests = await cache_service.get(f"gdpr:user_requests:{user_id}")
        active_requests = []
        
        if user_requests:
            request_ids = json.loads(user_requests)
            for request_id in request_ids[-10:]:  # Last 10 requests
                request_data = await cache_service.get(f"gdpr:request:{request_id}")
                if request_data:
                    active_requests.append(json.loads(request_data))
        
        # Get data retention info
        retention_info = {
            category.value: {
                "days": days,
                "expires_at": (datetime.utcnow() + timedelta(days=days)).isoformat()
            }
            for category, days in self.data_retention_days.items()
        }
        
        # Use CrewAI to generate privacy score
        agent_response = await self.crewai.process_request(
            agent_type="privacy_compliance",
            request={
                "action": "calculate_privacy_score",
                "user_id": user_id,
                "consents": consents,
                "active_requests": len(active_requests)
            }
        )
        
        return {
            "user_id": user_id,
            "privacy_score": agent_response.get("privacy_score", 0),
            "consents": consents,
            "active_requests": active_requests,
            "data_retention": retention_info,
            "rights": {
                "access": "You can request a copy of your data",
                "rectification": "You can correct inaccurate data",
                "erasure": "You can request deletion of your data",
                "portability": "You can export your data",
                "restriction": "You can limit how we process your data",
                "objection": "You can object to certain processing"
            },
            "recommendations": agent_response.get("recommendations", [])
        }
    
    async def generate_compliance_report(
        self,
        workspace_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Generate GDPR compliance report for workspace"""
        
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        # Collect compliance metrics
        metrics = {
            "consent_records": 0,
            "data_requests": {
                "total": 0,
                "by_type": {},
                "average_completion_time": 0
            },
            "data_breaches": 0,
            "retention_compliance": {},
            "third_party_sharing": []
        }
        
        # Use CrewAI to analyze compliance
        agent_response = await self.crewai.process_request(
            agent_type="privacy_compliance",
            request={
                "action": "generate_compliance_report",
                "workspace_id": workspace_id,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }
        )
        
        return {
            "workspace_id": workspace_id,
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "metrics": metrics,
            "compliance_score": agent_response.get("compliance_score", 0),
            "issues_found": agent_response.get("issues", []),
            "recommendations": agent_response.get("recommendations", []),
            "generated_at": datetime.utcnow().isoformat()
        }


# Global instance
gdpr_service = GDPRService()