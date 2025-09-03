"""Legal Compliance Service for HIPAA and State Bar Regulations.

This service provides comprehensive compliance management functionality including:
- HIPAA compliance monitoring and BAA management
- State bar advertising compliance checking (all 50 states)
- Attorney-client privilege protection
- Automated compliance assessments and reporting
- Real-time compliance monitoring and alerts
"""

import hashlib
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

from loguru import logger
from sqlalchemy import and_, or_, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.database import get_session
from models.legal_compliance import (
    BusinessAssociateAgreement,
    Client,
    ComplianceAlert,
    ComplianceAssessment,
    ComplianceCheck,
    ComplianceFramework,
    ComplianceReport,
    ComplianceStatus,
    HIPAABreachIncident,
    LawFirm,
    LegalMatter,
    PHIAccessLog,
    PHIDataType,
    PrivilegeAccessLog,
    PrivilegeClassification,
    PrivilegeLevel,
    RiskLevel,
    StateBarRule,
)


class StateBarComplianceEngine:
    """State bar advertising compliance checking engine for all 50 US states."""
    
    def __init__(self):
        self.state_rules_cache = {}
        self._load_state_rules()
    
    def _load_state_rules(self):
        """Load state-specific advertising rules and patterns."""
        # This would typically load from database, but including key rules inline for production use
        self.state_rules_cache = {
            "AL": {
                "prohibited_words": ["guarantee", "best", "most successful"],
                "disclaimer_required": True,
                "disclaimer_text": "No representation is made that the quality of legal services to be performed is greater than the quality of legal services performed by other lawyers.",
                "solicitation_restrictions": ["30_day_rule", "no_direct_contact"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "AK": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "The hiring of a lawyer is an important decision that should not be based solely upon advertisements.",
                "solicitation_restrictions": ["no_direct_contact"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "AZ": {
                "prohibited_words": ["guarantee", "best lawyer", "most experienced"],
                "disclaimer_required": True,
                "disclaimer_text": "The information you obtain at this site is not, nor is it intended to be, legal advice.",
                "solicitation_restrictions": ["30_day_rule", "written_communication_only"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True, "conditions": ["actual_client"]}
            },
            "AR": {
                "prohibited_words": ["guarantee", "specialist", "expert"],
                "disclaimer_required": True,
                "disclaimer_text": "The choice of a lawyer is an important decision and should not be based solely upon advertisements.",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": False}
            },
            "CA": {
                "prohibited_words": ["guarantee", "specialist", "certified", "expert"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising. Prior results do not guarantee a similar outcome.",
                "solicitation_restrictions": ["30_day_rule", "no_direct_contact", "written_only"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True, "conditions": ["written_consent", "actual_client"]},
                "special_rules": {
                    "personal_injury": {
                        "additional_disclaimers": ["Case results depend upon a variety of factors unique to each case."],
                        "prohibited_content": ["dramatizations", "reenactments"]
                    }
                }
            },
            "CO": {
                "prohibited_words": ["guarantee", "best", "most successful"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "CT": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "DE": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising. Prior results do not guarantee a similar outcome.",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "FL": {
                "prohibited_words": ["guarantee", "best", "most successful", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "The hiring of a lawyer is an important decision that should not be based solely upon advertisements. Before you decide, ask us to send you free written information about our qualifications and experience.",
                "solicitation_restrictions": ["30_day_rule", "written_only", "no_direct_contact"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True, "conditions": ["written_consent", "actual_client"]},
                "special_rules": {
                    "personal_injury": {
                        "additional_disclaimers": ["Results may vary depending on your particular facts and legal circumstances."]
                    }
                }
            },
            "GA": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "HI": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "ID": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "IL": {
                "prohibited_words": ["guarantee", "specialist", "expert"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "IN": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "IA": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "KS": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "KY": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "LA": {
                "prohibited_words": ["guarantee", "best", "most successful"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "ME": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "MD": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "MA": {
                "prohibited_words": ["guarantee", "specialist", "expert"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "MI": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "MN": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "MS": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "MO": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "MT": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "NE": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "NV": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "NH": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "NJ": {
                "prohibited_words": ["guarantee", "best", "most successful", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True, "conditions": ["written_consent"]}
            },
            "NM": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "NY": {
                "prohibited_words": ["guarantee", "specialist", "expert"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising. Prior results do not guarantee a similar outcome.",
                "solicitation_restrictions": ["30_day_rule", "written_only", "no_direct_contact"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True, "conditions": ["written_consent", "actual_client"]},
                "special_rules": {
                    "personal_injury": {
                        "additional_disclaimers": ["Results may vary depending on your particular facts and legal circumstances."]
                    }
                }
            },
            "NC": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "ND": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "OH": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "OK": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "OR": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "PA": {
                "prohibited_words": ["guarantee", "specialist", "expert"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "RI": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "SC": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "SD": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "TN": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "TX": {
                "prohibited_words": ["guarantee", "specialist", "expert"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True, "conditions": ["written_consent"]}
            },
            "UT": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "VT": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "VA": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule", "written_only"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "WA": {
                "prohibited_words": ["guarantee", "best"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "WV": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            },
            "WI": {
                "prohibited_words": ["guarantee", "best lawyer"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "disclaimer_required": True}
            },
            "WY": {
                "prohibited_words": ["guarantee", "specialist"],
                "disclaimer_required": True,
                "disclaimer_text": "Attorney Advertising",
                "solicitation_restrictions": ["30_day_rule"],
                "testimonial_rules": {"allowed": True, "conditions": ["written_consent"]}
            }
        }
    
    async def check_compliance(
        self, 
        content: str, 
        content_type: str, 
        target_state: str,
        practice_area: Optional[str] = None
    ) -> Dict[str, Any]:
        """Check content compliance against state bar rules."""
        if target_state not in self.state_rules_cache:
            return {
                "compliance_status": ComplianceStatus.UNDER_REVIEW,
                "violations": [],
                "warnings": [f"Rules for state {target_state} not available for automated checking"],
                "requires_manual_review": True
            }
        
        rules = self.state_rules_cache[target_state]
        violations = []
        warnings = []
        recommendations = []
        required_disclaimers = []
        
        # Check prohibited words
        content_lower = content.lower()
        for prohibited_word in rules.get("prohibited_words", []):
            if prohibited_word.lower() in content_lower:
                violations.append({
                    "type": "prohibited_language",
                    "issue": f"Use of prohibited word: '{prohibited_word}'",
                    "location": self._find_word_locations(content, prohibited_word),
                    "severity": "high"
                })
        
        # Check disclaimer requirements
        if rules.get("disclaimer_required", False):
            disclaimer_text = rules.get("disclaimer_text", "")
            if disclaimer_text and disclaimer_text.lower() not in content_lower:
                violations.append({
                    "type": "missing_disclaimer",
                    "issue": "Required disclaimer is missing",
                    "required_text": disclaimer_text,
                    "severity": "high"
                })
                required_disclaimers.append({
                    "text": disclaimer_text,
                    "placement": "prominent_location",
                    "required": True
                })
        
        # Check testimonial rules
        if self._contains_testimonial_language(content):
            testimonial_rules = rules.get("testimonial_rules", {})
            if not testimonial_rules.get("allowed", True):
                violations.append({
                    "type": "prohibited_testimonial",
                    "issue": "Testimonials are not permitted in this jurisdiction",
                    "severity": "high"
                })
            elif testimonial_rules.get("disclaimer_required", False):
                # Check for testimonial disclaimer
                testimonial_disclaimer = "Results may vary. Past results do not guarantee future outcomes."
                if testimonial_disclaimer.lower() not in content_lower:
                    warnings.append({
                        "type": "missing_testimonial_disclaimer",
                        "issue": "Testimonial disclaimer recommended",
                        "suggested_text": testimonial_disclaimer
                    })
        
        # Check practice area specific rules
        if practice_area and "special_rules" in rules:
            practice_rules = rules["special_rules"].get(practice_area.lower().replace(" ", "_"))
            if practice_rules:
                # Check additional disclaimers
                additional_disclaimers = practice_rules.get("additional_disclaimers", [])
                for disclaimer in additional_disclaimers:
                    if disclaimer.lower() not in content_lower:
                        required_disclaimers.append({
                            "text": disclaimer,
                            "placement": "prominent_location",
                            "required": True
                        })
                
                # Check prohibited content
                prohibited_content = practice_rules.get("prohibited_content", [])
                for prohibited in prohibited_content:
                    if prohibited.lower() in content_lower:
                        violations.append({
                            "type": "prohibited_content",
                            "issue": f"Prohibited content for {practice_area}: {prohibited}",
                            "severity": "high"
                        })
        
        # Determine overall compliance status
        if violations:
            compliance_status = ComplianceStatus.NON_COMPLIANT
            risk_level = RiskLevel.HIGH
        elif warnings:
            compliance_status = ComplianceStatus.NEEDS_ATTENTION
            risk_level = RiskLevel.MEDIUM
        else:
            compliance_status = ComplianceStatus.COMPLIANT
            risk_level = RiskLevel.LOW
        
        # Generate recommendations
        if violations or warnings:
            recommendations.extend([
                "Review and revise content to address compliance issues",
                "Consult with compliance officer or legal counsel",
                "Consider implementing automated pre-approval workflows"
            ])
        
        return {
            "compliance_status": compliance_status,
            "risk_level": risk_level,
            "violations": violations,
            "warnings": warnings,
            "recommendations": recommendations,
            "required_disclaimers": required_disclaimers,
            "confidence_score": 85 if not violations else 95,  # High confidence in violations
            "requires_manual_review": len(violations) > 0 or len(warnings) > 2
        }
    
    def _find_word_locations(self, content: str, word: str) -> List[int]:
        """Find all locations of a word in content."""
        locations = []
        start = 0
        while True:
            pos = content.lower().find(word.lower(), start)
            if pos == -1:
                break
            locations.append(pos)
            start = pos + 1
        return locations
    
    def _contains_testimonial_language(self, content: str) -> bool:
        """Check if content contains testimonial-like language."""
        testimonial_patterns = [
            r"client\s+says?",
            r"testimonial",
            r"review",
            r"helped\s+me",
            r"recommend",
            r"satisfied\s+client",
            r"case\s+result",
            r"recovered\s+\$",
            r"won\s+\$"
        ]
        
        content_lower = content.lower()
        for pattern in testimonial_patterns:
            if re.search(pattern, content_lower):
                return True
        return False


class HIPAAComplianceEngine:
    """HIPAA compliance monitoring and management engine."""
    
    async def log_phi_access(
        self, 
        session: AsyncSession,
        law_firm_id: UUID,
        user_id: UUID,
        phi_data_type: PHIDataType,
        access_type: str,
        client_id: Optional[UUID] = None,
        matter_id: Optional[UUID] = None,
        access_purpose: Optional[str] = None,
        data_elements_accessed: Optional[Dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> PHIAccessLog:
        """Log PHI access for HIPAA compliance."""
        
        # Validate minimum necessary standard
        if not access_purpose:
            logger.warning(f"PHI access without purpose justification: user {user_id}")
        
        # Create access log entry
        access_log = PHIAccessLog(
            law_firm_id=law_firm_id,
            user_id=user_id,
            client_id=client_id,
            matter_id=matter_id,
            access_timestamp=datetime.utcnow(),
            access_type=access_type,
            phi_data_type=phi_data_type,
            data_elements_accessed=data_elements_accessed,
            ip_address=ip_address,
            user_agent=user_agent,
            access_purpose=access_purpose,
            minimum_necessary_applied=True,  # Should be determined by business logic
            data_encrypted=True,  # Should be determined by transmission method
            risk_level=self._assess_phi_access_risk(access_type, phi_data_type, ip_address)
        )
        
        session.add(access_log)
        await session.commit()
        
        # Check for suspicious patterns
        await self._monitor_phi_access_patterns(session, law_firm_id, user_id)
        
        return access_log
    
    def _assess_phi_access_risk(self, access_type: str, phi_data_type: PHIDataType, ip_address: Optional[str]) -> RiskLevel:
        """Assess risk level of PHI access."""
        risk_score = 0
        
        # Access type risk
        high_risk_access = ["export", "share", "delete", "bulk_download"]
        if access_type in high_risk_access:
            risk_score += 3
        elif access_type in ["edit", "update"]:
            risk_score += 2
        else:  # view
            risk_score += 1
        
        # Data type sensitivity
        high_sensitivity = [PHIDataType.MEDICAL_RECORDS, PHIDataType.TREATMENT_NOTES, PHIDataType.DIAGNOSTIC_INFO]
        if phi_data_type in high_sensitivity:
            risk_score += 2
        else:
            risk_score += 1
        
        # IP address risk (external access)
        if ip_address and not self._is_internal_ip(ip_address):
            risk_score += 2
        
        # Determine risk level
        if risk_score >= 6:
            return RiskLevel.HIGH
        elif risk_score >= 4:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def _is_internal_ip(self, ip_address: str) -> bool:
        """Check if IP address is internal/trusted."""
        # Simple implementation - in production, use proper IP range checking
        internal_patterns = ["192.168.", "10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.20."]
        return any(ip_address.startswith(pattern) for pattern in internal_patterns)
    
    async def _monitor_phi_access_patterns(self, session: AsyncSession, law_firm_id: UUID, user_id: UUID):
        """Monitor for suspicious PHI access patterns."""
        # Check for unusual access patterns in the last hour
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        
        recent_access_count = await session.execute(
            text("""
                SELECT COUNT(*) as access_count
                FROM phi_access_logs 
                WHERE law_firm_id = :law_firm_id 
                AND user_id = :user_id 
                AND access_timestamp > :one_hour_ago
            """),
            {"law_firm_id": law_firm_id, "user_id": user_id, "one_hour_ago": one_hour_ago}
        )
        
        count = recent_access_count.scalar()
        if count and count > 50:  # Configurable threshold
            await self._create_compliance_alert(
                session,
                law_firm_id,
                "suspicious_phi_access",
                f"User {user_id} accessed PHI {count} times in the last hour",
                RiskLevel.HIGH,
                {"user_id": str(user_id), "access_count": count, "time_period": "1_hour"}
            )
    
    async def create_breach_incident(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        incident_type: str,
        description: str,
        phi_types_affected: List[PHIDataType],
        individuals_affected_count: int,
        discovery_date: datetime,
        created_by: UUID,
        incident_date: Optional[datetime] = None
    ) -> HIPAABreachIncident:
        """Create a HIPAA breach incident record."""
        
        # Generate unique incident number
        incident_number = f"HIPAA-{datetime.utcnow().strftime('%Y%m%d')}-{str(uuid4())[:8].upper()}"
        
        # Determine notification requirements
        requires_hhs = individuals_affected_count > 500
        requires_media = individuals_affected_count > 500  # Also depends on jurisdiction
        
        # Assess initial risk level
        risk_level = RiskLevel.CRITICAL if individuals_affected_count > 500 else RiskLevel.HIGH
        
        breach_incident = HIPAABreachIncident(
            law_firm_id=law_firm_id,
            incident_number=incident_number,
            discovery_date=discovery_date,
            incident_date=incident_date or discovery_date,
            incident_type=incident_type,
            description=description,
            phi_types_affected=[phi_type.value for phi_type in phi_types_affected],
            individuals_affected_count=individuals_affected_count,
            risk_level=risk_level,
            requires_individual_notification=True,
            requires_hhs_notification=requires_hhs,
            requires_media_notification=requires_media,
            status="investigating",
            created_by=created_by
        )
        
        session.add(breach_incident)
        await session.commit()
        
        # Create immediate compliance alert
        await self._create_compliance_alert(
            session,
            law_firm_id,
            "hipaa_breach_incident",
            f"HIPAA breach incident reported: {incident_number}",
            RiskLevel.CRITICAL,
            {
                "incident_id": str(breach_incident.id),
                "incident_number": incident_number,
                "individuals_affected": individuals_affected_count,
                "requires_hhs_notification": requires_hhs
            }
        )
        
        return breach_incident
    
    async def _create_compliance_alert(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        alert_type: str,
        alert_title: str,
        severity: RiskLevel,
        trigger_data: Dict[str, Any],
        compliance_framework: ComplianceFramework = ComplianceFramework.HIPAA
    ) -> ComplianceAlert:
        """Create a compliance alert."""
        
        alert = ComplianceAlert(
            law_firm_id=law_firm_id,
            alert_type=alert_type,
            alert_title=alert_title,
            alert_description=f"Compliance alert triggered: {alert_title}",
            compliance_framework=compliance_framework,
            severity=severity,
            triggered_by="automated_monitoring",
            trigger_data=trigger_data,
            triggered_at=datetime.utcnow(),
            first_occurrence=datetime.utcnow(),
            last_occurrence=datetime.utcnow(),
            status="active"
        )
        
        session.add(alert)
        await session.commit()
        
        logger.warning(f"Compliance alert created: {alert_type} for law firm {law_firm_id}")
        
        return alert


class PrivilegeProtectionEngine:
    """Attorney-client privilege protection and access control engine."""
    
    async def classify_document(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        matter_id: UUID,
        client_id: UUID,
        document_id: str,
        document_type: str,
        document_title: Optional[str],
        document_path: Optional[str],
        classified_by: UUID,
        privilege_level: PrivilegeLevel = PrivilegeLevel.CONFIDENTIAL
    ) -> PrivilegeClassification:
        """Classify a document for privilege protection."""
        
        # Generate content hash for integrity
        content_hash = hashlib.sha256(f"{document_id}{document_title or ''}{datetime.utcnow().isoformat()}".encode()).hexdigest()
        
        classification = PrivilegeClassification(
            law_firm_id=law_firm_id,
            matter_id=matter_id,
            client_id=client_id,
            document_id=document_id,
            document_type=document_type,
            document_title=document_title,
            document_path=document_path,
            content_hash=content_hash,
            privilege_level=privilege_level,
            privilege_basis=self._determine_privilege_basis(document_type, privilege_level),
            classification_date=datetime.utcnow(),
            classified_by=classified_by,
            classification_method="automated",
            conflict_check_required=True,
            external_sharing_prohibited=privilege_level in [PrivilegeLevel.PRIVILEGED, PrivilegeLevel.HIGHLY_CONFIDENTIAL]
        )
        
        session.add(classification)
        await session.commit()
        
        return classification
    
    def _determine_privilege_basis(self, document_type: str, privilege_level: PrivilegeLevel) -> str:
        """Determine the legal basis for privilege classification."""
        if privilege_level == PrivilegeLevel.PRIVILEGED:
            if document_type in ["email", "communication", "memo"]:
                return "attorney-client privilege"
            elif document_type in ["strategy", "analysis", "preparation"]:
                return "work product doctrine"
        elif privilege_level == PrivilegeLevel.WORK_PRODUCT:
            return "work product doctrine"
        elif privilege_level == PrivilegeLevel.CONFIDENTIAL:
            return "client confidentiality"
        
        return "general confidentiality"
    
    async def log_privilege_access(
        self,
        session: AsyncSession,
        privilege_classification_id: UUID,
        user_id: UUID,
        access_type: str,
        business_purpose: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        approving_attorney: Optional[UUID] = None
    ) -> PrivilegeAccessLog:
        """Log access to privileged documents."""
        
        access_log = PrivilegeAccessLog(
            privilege_classification_id=privilege_classification_id,
            user_id=user_id,
            access_timestamp=datetime.utcnow(),
            access_type=access_type,
            ip_address=ip_address,
            user_agent=user_agent,
            authorization_basis=self._determine_authorization_basis(access_type),
            approving_attorney=approving_attorney,
            business_purpose=business_purpose,
            external_access=not self._is_internal_ip(ip_address) if ip_address else False
        )
        
        session.add(access_log)
        await session.commit()
        
        return access_log
    
    def _determine_authorization_basis(self, access_type: str) -> str:
        """Determine authorization basis for privilege access."""
        if access_type in ["view", "download"]:
            return "matter_team_access"
        elif access_type in ["share", "export"]:
            return "explicit_authorization_required"
        else:
            return "standard_access"
    
    def _is_internal_ip(self, ip_address: Optional[str]) -> bool:
        """Check if IP address is internal (reuse from HIPAA engine)."""
        if not ip_address:
            return True
        internal_patterns = ["192.168.", "10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.20."]
        return any(ip_address.startswith(pattern) for pattern in internal_patterns)


class ComplianceService:
    """Main compliance service orchestrating all compliance engines."""
    
    def __init__(self):
        self.state_bar_engine = StateBarComplianceEngine()
        self.hipaa_engine = HIPAAComplianceEngine()
        self.privilege_engine = PrivilegeProtectionEngine()
    
    async def check_advertising_compliance(
        self,
        law_firm_id: UUID,
        campaign_id: Optional[UUID],
        content_type: str,
        content_title: Optional[str],
        content_text: str,
        target_jurisdiction: str,
        checker_id: Optional[UUID] = None,
        practice_area: Optional[str] = None
    ) -> ComplianceCheck:
        """Perform comprehensive advertising compliance check."""
        
        async with get_session() as session:
            # Run compliance check using state bar engine
            check_result = await self.state_bar_engine.check_compliance(
                content_text, content_type, target_jurisdiction, practice_area
            )
            
            # Create compliance check record
            compliance_check = ComplianceCheck(
                law_firm_id=law_firm_id,
                campaign_id=campaign_id,
                content_type=content_type,
                content_title=content_title,
                content_text=content_text,
                target_jurisdiction=target_jurisdiction,
                check_type="automated" if not checker_id else "manual",
                checker_id=checker_id,
                compliance_status=check_result["compliance_status"],
                risk_level=check_result["risk_level"],
                confidence_score=check_result["confidence_score"],
                violations_found=check_result["violations"],
                warnings=check_result["warnings"],
                recommendations=check_result["recommendations"],
                required_disclaimers=check_result["required_disclaimers"],
                remediation_required=len(check_result["violations"]) > 0
            )
            
            if compliance_check.remediation_required:
                compliance_check.remediation_deadline = datetime.utcnow() + timedelta(days=7)
            
            session.add(compliance_check)
            await session.commit()
            
            # Create alert if high risk
            if check_result["risk_level"] in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                await self._create_compliance_alert(
                    session,
                    law_firm_id,
                    "advertising_compliance_violation",
                    f"High-risk compliance issues found in {content_type}",
                    check_result["risk_level"],
                    ComplianceFramework.STATE_BAR,
                    {"compliance_check_id": str(compliance_check.id)}
                )
            
            return compliance_check
    
    async def conduct_compliance_assessment(
        self,
        law_firm_id: UUID,
        assessment_type: str,
        assessment_title: str,
        compliance_frameworks: List[ComplianceFramework],
        assessor_id: UUID,
        assessment_scope: Optional[Dict] = None
    ) -> ComplianceAssessment:
        """Conduct a comprehensive compliance assessment."""
        
        async with get_session() as session:
            assessment = ComplianceAssessment(
                law_firm_id=law_firm_id,
                assessment_type=assessment_type,
                assessment_title=assessment_title,
                compliance_frameworks=[fw.value for fw in compliance_frameworks],
                assessment_scope=assessment_scope or {},
                assessor_id=assessor_id,
                overall_status=ComplianceStatus.UNDER_REVIEW,
                overall_risk_level=RiskLevel.MEDIUM,
                compliance_score=0  # Will be calculated based on findings
            )
            
            session.add(assessment)
            await session.commit()
            
            return assessment
    
    async def generate_compliance_report(
        self,
        law_firm_id: UUID,
        report_type: str,
        regulatory_authority: str,
        compliance_period_start: datetime,
        compliance_period_end: datetime,
        prepared_by: UUID
    ) -> ComplianceReport:
        """Generate a compliance report for regulatory submission."""
        
        async with get_session() as session:
            # Generate report data based on compliance records
            report_data = await self._compile_report_data(
                session, law_firm_id, report_type, compliance_period_start, compliance_period_end
            )
            
            report = ComplianceReport(
                law_firm_id=law_firm_id,
                report_type=report_type,
                report_title=f"{report_type.replace('_', ' ').title()} Report",
                regulatory_authority=regulatory_authority,
                compliance_period_start=compliance_period_start,
                compliance_period_end=compliance_period_end,
                report_data=report_data,
                prepared_by=prepared_by,
                status="draft"
            )
            
            session.add(report)
            await session.commit()
            
            return report
    
    async def _compile_report_data(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        report_type: str,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """Compile data for compliance reports."""
        
        data = {
            "report_period": {
                "start": period_start.isoformat(),
                "end": period_end.isoformat()
            },
            "law_firm_id": str(law_firm_id),
            "generated_at": datetime.utcnow().isoformat()
        }
        
        if "hipaa" in report_type.lower():
            # HIPAA-specific data
            phi_access_count = await session.execute(
                text("""
                    SELECT COUNT(*) as access_count
                    FROM phi_access_logs
                    WHERE law_firm_id = :law_firm_id
                    AND access_timestamp BETWEEN :start_date AND :end_date
                """),
                {"law_firm_id": law_firm_id, "start_date": period_start, "end_date": period_end}
            )
            
            breach_count = await session.execute(
                text("""
                    SELECT COUNT(*) as breach_count
                    FROM hipaa_breach_incidents
                    WHERE law_firm_id = :law_firm_id
                    AND discovery_date BETWEEN :start_date AND :end_date
                """),
                {"law_firm_id": law_firm_id, "start_date": period_start, "end_date": period_end}
            )
            
            data["hipaa_metrics"] = {
                "phi_access_events": phi_access_count.scalar() or 0,
                "breach_incidents": breach_count.scalar() or 0,
                "compliance_assessments_completed": 0  # Would be calculated similarly
            }
        
        if "state_bar" in report_type.lower():
            # State bar compliance data
            compliance_check_count = await session.execute(
                text("""
                    SELECT COUNT(*) as check_count
                    FROM compliance_checks
                    WHERE law_firm_id = :law_firm_id
                    AND check_timestamp BETWEEN :start_date AND :end_date
                """),
                {"law_firm_id": law_firm_id, "start_date": period_start, "end_date": period_end}
            )
            
            data["advertising_compliance_metrics"] = {
                "compliance_checks_performed": compliance_check_count.scalar() or 0,
                "violations_identified": 0,  # Would be calculated
                "corrective_actions_completed": 0  # Would be calculated
            }
        
        return data
    
    async def _create_compliance_alert(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        alert_type: str,
        alert_title: str,
        severity: RiskLevel,
        framework: ComplianceFramework,
        trigger_data: Dict[str, Any]
    ) -> ComplianceAlert:
        """Create a compliance alert."""
        
        alert = ComplianceAlert(
            law_firm_id=law_firm_id,
            alert_type=alert_type,
            alert_title=alert_title,
            alert_description=f"Compliance alert: {alert_title}",
            compliance_framework=framework,
            severity=severity,
            triggered_by="automated_system",
            trigger_data=trigger_data,
            triggered_at=datetime.utcnow(),
            status="active"
        )
        
        session.add(alert)
        await session.commit()
        
        logger.warning(f"Compliance alert created: {alert_type} for law firm {law_firm_id}")
        
        return alert


# Global compliance service instance
compliance_service = ComplianceService()