"""Legal Compliance Validation System for HODOS Law Firm Pilot Program.

Comprehensive attorney advertising compliance validation system that ensures all marketing
campaigns and activities comply with state-specific legal advertising rules and professional
responsibility requirements during pilot program testing.
"""

import re
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple
from uuid import UUID

from sqlalchemy.orm import Session

from models.law_firm import LawFirm, PracticeArea
from models.pilot_program import ComplianceArea, ComplianceValidation


class ViolationType(str, Enum):
    """Types of attorney advertising violations."""
    PROHIBITED_CONTENT = "prohibited_content"
    MISSING_DISCLAIMERS = "missing_disclaimers"
    FALSE_ADVERTISING = "false_advertising"
    SOLICITATION_VIOLATION = "solicitation_violation"
    FEE_ADVERTISING_VIOLATION = "fee_advertising_violation"
    TESTIMONIAL_VIOLATION = "testimonial_violation"
    SPECIALIZATION_CLAIM = "specialization_claim"
    GUARANTEE_CLAIM = "guarantee_claim"
    COMPARISON_VIOLATION = "comparison_violation"
    PRIVACY_VIOLATION = "privacy_violation"


class ComplianceRiskLevel(str, Enum):
    """Risk levels for compliance violations."""
    INFORMATIONAL = "informational"
    LOW = "low" 
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class LegalComplianceValidator:
    """Comprehensive legal compliance validation for attorney advertising."""

    # State-specific attorney advertising rules database
    STATE_ADVERTISING_RULES = {
        "CA": {  # California - Very Restrictive
            "requires_disclaimers": True,
            "disclaimer_text": "Attorney Advertising",
            "prohibits_guarantees": True,
            "prohibits_testimonials": False,
            "requires_outcomes_disclaimer": True,
            "outcomes_disclaimer": "No guarantee of similar results",
            "prohibits_solicitation": True,
            "solicitation_cooling_period": 30,  # days
            "requires_specialization_certification": True,
            "prohibits_dramatizations": True,
            "requires_fee_disclaimers": True,
            "prohibits_free_consultation_ads": False,
            "requires_responsible_attorney": True,
            "prohibits_comparisons": False,
            "max_testimonial_age": 24,  # months
        },
        "NY": {  # New York - Very Restrictive  
            "requires_disclaimers": True,
            "disclaimer_text": "Attorney Advertising",
            "prohibits_guarantees": True,
            "prohibits_testimonials": False,
            "requires_outcomes_disclaimer": True,
            "outcomes_disclaimer": "Prior results do not guarantee a similar outcome",
            "prohibits_solicitation": True,
            "solicitation_cooling_period": 30,
            "requires_specialization_certification": True,
            "prohibits_dramatizations": True,
            "requires_fee_disclaimers": True,
            "prohibits_free_consultation_ads": False,
            "requires_responsible_attorney": True,
            "prohibits_comparisons": True,
            "max_testimonial_age": 36,
        },
        "FL": {  # Florida - Restrictive
            "requires_disclaimers": True,
            "disclaimer_text": "Attorney Advertising",
            "prohibits_guarantees": True,
            "prohibits_testimonials": False,
            "requires_outcomes_disclaimer": True,
            "outcomes_disclaimer": "The hiring of a lawyer is an important decision that should not be based solely upon advertisements",
            "prohibits_solicitation": True,
            "solicitation_cooling_period": 30,
            "requires_specialization_certification": False,
            "prohibits_dramatizations": False,
            "requires_fee_disclaimers": True,
            "prohibits_free_consultation_ads": False,
            "requires_responsible_attorney": True,
            "prohibits_comparisons": False,
            "max_testimonial_age": 24,
        },
        "TX": {  # Texas - Moderate
            "requires_disclaimers": False,
            "disclaimer_text": "",
            "prohibits_guarantees": True,
            "prohibits_testimonials": False,
            "requires_outcomes_disclaimer": True,
            "outcomes_disclaimer": "Past results do not guarantee future results",
            "prohibits_solicitation": True,
            "solicitation_cooling_period": 30,
            "requires_specialization_certification": False,
            "prohibits_dramatizations": False,
            "requires_fee_disclaimers": False,
            "prohibits_free_consultation_ads": False,
            "requires_responsible_attorney": False,
            "prohibits_comparisons": False,
            "max_testimonial_age": 36,
        },
        "AZ": {  # Arizona - Permissive
            "requires_disclaimers": False,
            "disclaimer_text": "",
            "prohibits_guarantees": True,
            "prohibits_testimonials": False,
            "requires_outcomes_disclaimer": False,
            "outcomes_disclaimer": "",
            "prohibits_solicitation": False,
            "solicitation_cooling_period": 0,
            "requires_specialization_certification": False,
            "prohibits_dramatizations": False,
            "requires_fee_disclaimers": False,
            "prohibits_free_consultation_ads": False,
            "requires_responsible_attorney": False,
            "prohibits_comparisons": False,
            "max_testimonial_age": 60,
        },
    }

    # Prohibited words and phrases by category
    PROHIBITED_CONTENT = {
        "guarantees": [
            "guarantee", "guaranteed", "we guarantee", "100% success",
            "we'll win", "assured victory", "certain outcome", "promise victory",
            "no fees unless we win and guarantee results", "guaranteed compensation"
        ],
        "superlatives": [
            "best lawyer", "top attorney", "number one", "#1", "premier",
            "leading", "most successful", "highest rated", "award winning"
        ],
        "medical_claims": [
            "doctor recommended", "medical expert", "health specialist",
            "medical authority", "clinical experience"
        ],
        "outcome_predictions": [
            "you will receive", "we will get you", "you deserve",
            "entitled to", "owed compensation", "guaranteed settlement"
        ],
        "fear_mongering": [
            "act now or lose your rights", "time is running out",
            "don't let them get away", "they're counting on you not knowing"
        ]
    }

    # Required disclaimers by practice area
    PRACTICE_AREA_DISCLAIMERS = {
        PracticeArea.PERSONAL_INJURY: [
            "Every case is different. Prior results do not guarantee future outcomes.",
            "The outcome of an individual case depends on a variety of factors unique to that case."
        ],
        PracticeArea.MEDICAL_MALPRACTICE: [
            "Medical malpractice cases are complex and require expert analysis.",
            "Consultation with qualified medical experts is essential."
        ],
        PracticeArea.CRIMINAL_DEFENSE: [
            "The outcome of a criminal case depends on the unique circumstances of each case.",
            "This information should not be considered legal advice for any specific case."
        ],
        PracticeArea.BANKRUPTCY: [
            "Bankruptcy is a serious legal matter with lasting consequences.",
            "Individual results may vary based on specific financial circumstances."
        ]
    }

    def __init__(self, db: Session):
        self.db = db

    def validate_campaign_compliance(
        self, 
        campaign_content: Dict, 
        law_firm: LawFirm, 
        state: str,
        practice_areas: List[PracticeArea]
    ) -> Dict:
        """Comprehensive compliance validation for marketing campaign."""
        
        validation_result = {
            "campaign_id": campaign_content.get("campaign_id"),
            "validation_timestamp": datetime.now(),
            "overall_compliance": "PENDING",
            "compliance_score": 0,
            "violations": [],
            "warnings": [],
            "recommendations": [],
            "required_changes": [],
            "state_rules_applied": state,
            "risk_level": ComplianceRiskLevel.LOW,
        }

        # Get state-specific rules
        state_rules = self.STATE_ADVERTISING_RULES.get(state, self.STATE_ADVERTISING_RULES["TX"])
        
        # Perform comprehensive validation checks
        self._validate_prohibited_content(campaign_content, validation_result)
        self._validate_disclaimers(campaign_content, state_rules, validation_result)
        self._validate_testimonials(campaign_content, state_rules, validation_result)
        self._validate_fee_advertising(campaign_content, state_rules, validation_result)
        self._validate_specialization_claims(campaign_content, state_rules, validation_result)
        self._validate_solicitation_compliance(campaign_content, state_rules, validation_result)
        self._validate_practice_area_specific(campaign_content, practice_areas, validation_result)
        
        # Calculate overall compliance
        self._calculate_compliance_score(validation_result)
        self._determine_risk_level(validation_result)
        self._generate_recommendations(validation_result, state_rules)

        return validation_result

    def _validate_prohibited_content(self, campaign_content: Dict, result: Dict):
        """Check for prohibited words and phrases."""
        
        full_text = " ".join([
            campaign_content.get("headline", ""),
            campaign_content.get("description", ""),
            campaign_content.get("call_to_action", ""),
            " ".join(campaign_content.get("keywords", []))
        ]).lower()

        for category, phrases in self.PROHIBITED_CONTENT.items():
            for phrase in phrases:
                if phrase.lower() in full_text:
                    violation = {
                        "type": ViolationType.PROHIBITED_CONTENT,
                        "category": category,
                        "phrase": phrase,
                        "location": "content",
                        "severity": "HIGH" if category in ["guarantees", "outcome_predictions"] else "MEDIUM",
                        "description": f"Prohibited phrase '{phrase}' found in campaign content",
                        "required_action": "Remove or replace prohibited phrase"
                    }
                    result["violations"].append(violation)

    def _validate_disclaimers(self, campaign_content: Dict, state_rules: Dict, result: Dict):
        """Validate required disclaimers are present."""
        
        if state_rules.get("requires_disclaimers", False):
            required_disclaimer = state_rules.get("disclaimer_text", "")
            content_text = campaign_content.get("disclaimer", "")
            
            if required_disclaimer.lower() not in content_text.lower():
                violation = {
                    "type": ViolationType.MISSING_DISCLAIMERS,
                    "severity": "HIGH",
                    "description": f"Required disclaimer '{required_disclaimer}' is missing",
                    "required_action": f"Add disclaimer: '{required_disclaimer}'",
                    "location": "disclaimer_section"
                }
                result["violations"].append(violation)

        if state_rules.get("requires_outcomes_disclaimer", False):
            outcomes_disclaimer = state_rules.get("outcomes_disclaimer", "")
            content_text = " ".join([
                campaign_content.get("description", ""),
                campaign_content.get("disclaimer", "")
            ])
            
            if outcomes_disclaimer.lower() not in content_text.lower():
                violation = {
                    "type": ViolationType.MISSING_DISCLAIMERS,
                    "severity": "HIGH", 
                    "description": "Required outcomes disclaimer is missing",
                    "required_action": f"Add disclaimer: '{outcomes_disclaimer}'",
                    "location": "disclaimer_section"
                }
                result["violations"].append(violation)

        if state_rules.get("requires_responsible_attorney", False):
            if not campaign_content.get("responsible_attorney"):
                violation = {
                    "type": ViolationType.MISSING_DISCLAIMERS,
                    "severity": "MEDIUM",
                    "description": "Responsible attorney information is missing",
                    "required_action": "Include name of responsible attorney",
                    "location": "attorney_information"
                }
                result["violations"].append(violation)

    def _validate_testimonials(self, campaign_content: Dict, state_rules: Dict, result: Dict):
        """Validate testimonial compliance."""
        
        testimonials = campaign_content.get("testimonials", [])
        
        if state_rules.get("prohibits_testimonials", False) and testimonials:
            for i, testimonial in enumerate(testimonials):
                violation = {
                    "type": ViolationType.TESTIMONIAL_VIOLATION,
                    "severity": "HIGH",
                    "description": "Testimonials are prohibited in this jurisdiction",
                    "required_action": "Remove all testimonials",
                    "location": f"testimonial_{i+1}"
                }
                result["violations"].append(violation)
        
        elif testimonials:
            max_age_months = state_rules.get("max_testimonial_age", 36)
            
            for i, testimonial in enumerate(testimonials):
                # Check testimonial age
                testimonial_date = testimonial.get("date")
                if testimonial_date:
                    age_months = (datetime.now() - testimonial_date).days / 30
                    if age_months > max_age_months:
                        violation = {
                            "type": ViolationType.TESTIMONIAL_VIOLATION,
                            "severity": "MEDIUM",
                            "description": f"Testimonial is too old ({age_months:.1f} months > {max_age_months} allowed)",
                            "required_action": "Update with more recent testimonial or remove",
                            "location": f"testimonial_{i+1}"
                        }
                        result["violations"].append(violation)
                
                # Check for prohibited content in testimonials
                testimonial_text = testimonial.get("content", "").lower()
                if any(phrase in testimonial_text for phrase in self.PROHIBITED_CONTENT["guarantees"]):
                    violation = {
                        "type": ViolationType.TESTIMONIAL_VIOLATION,
                        "severity": "HIGH",
                        "description": "Testimonial contains prohibited guarantee language",
                        "required_action": "Remove guarantee language from testimonial",
                        "location": f"testimonial_{i+1}"
                    }
                    result["violations"].append(violation)

    def _validate_fee_advertising(self, campaign_content: Dict, state_rules: Dict, result: Dict):
        """Validate fee-related advertising compliance."""
        
        fee_content = campaign_content.get("fee_information", {})
        
        if fee_content:
            # Check for required fee disclaimers
            if state_rules.get("requires_fee_disclaimers", False):
                if not fee_content.get("disclaimer"):
                    violation = {
                        "type": ViolationType.FEE_ADVERTISING_VIOLATION,
                        "severity": "HIGH",
                        "description": "Fee advertising requires disclaimer",
                        "required_action": "Add fee structure disclaimer",
                        "location": "fee_information"
                    }
                    result["violations"].append(violation)
            
            # Check for misleading fee claims
            fee_text = str(fee_content).lower()
            misleading_phrases = ["no fee guarantee", "free if you don't win", "always free"]
            
            for phrase in misleading_phrases:
                if phrase in fee_text:
                    violation = {
                        "type": ViolationType.FEE_ADVERTISING_VIOLATION,
                        "severity": "MEDIUM",
                        "description": f"Potentially misleading fee claim: '{phrase}'",
                        "required_action": "Clarify fee structure with appropriate disclaimers",
                        "location": "fee_information"
                    }
                    result["violations"].append(violation)

        # Check "free consultation" claims
        if state_rules.get("prohibits_free_consultation_ads", False):
            full_text = " ".join([
                campaign_content.get("headline", ""),
                campaign_content.get("description", ""),
                campaign_content.get("call_to_action", "")
            ]).lower()
            
            if "free consultation" in full_text:
                violation = {
                    "type": ViolationType.FEE_ADVERTISING_VIOLATION,
                    "severity": "HIGH",
                    "description": "Free consultation advertising is prohibited",
                    "required_action": "Remove free consultation claims",
                    "location": "content"
                }
                result["violations"].append(violation)

    def _validate_specialization_claims(self, campaign_content: Dict, state_rules: Dict, result: Dict):
        """Validate specialization and certification claims."""
        
        full_text = " ".join([
            campaign_content.get("headline", ""),
            campaign_content.get("description", ""),
        ]).lower()

        specialization_indicators = [
            "specialist", "specializing", "certified", "board certified",
            "expert", "expertise", "specialized practice"
        ]

        for indicator in specialization_indicators:
            if indicator in full_text:
                if state_rules.get("requires_specialization_certification", False):
                    # Check if proper certification is documented
                    certifications = campaign_content.get("attorney_certifications", [])
                    if not certifications:
                        violation = {
                            "type": ViolationType.SPECIALIZATION_CLAIM,
                            "severity": "HIGH",
                            "description": f"Specialization claim '{indicator}' requires documented certification",
                            "required_action": "Provide certification documentation or remove claim",
                            "location": "content"
                        }
                        result["violations"].append(violation)
                else:
                    # Warning for jurisdictions that don't require but scrutinize
                    warning = {
                        "type": "SPECIALIZATION_WARNING",
                        "description": f"Specialization claim '{indicator}' should be substantiated",
                        "recommendation": "Consider adding disclaimer about specialization basis",
                        "location": "content"
                    }
                    result["warnings"].append(warning)

    def _validate_solicitation_compliance(self, campaign_content: Dict, state_rules: Dict, result: Dict):
        """Validate solicitation rules compliance."""
        
        if state_rules.get("prohibits_solicitation", False):
            # Check targeting parameters for direct solicitation
            targeting = campaign_content.get("targeting", {})
            
            # Check for accident-related targeting that might violate solicitation rules
            keywords = targeting.get("keywords", [])
            prohibited_keywords = [
                "recent accident", "car crash victim", "injured person",
                "hospital patient", "accident victim"
            ]
            
            for keyword in keywords:
                if any(prohibited in keyword.lower() for prohibited in prohibited_keywords):
                    violation = {
                        "type": ViolationType.SOLICITATION_VIOLATION,
                        "severity": "CRITICAL",
                        "description": f"Keyword targeting '{keyword}' may violate solicitation rules",
                        "required_action": "Remove targeted keywords that identify accident victims",
                        "location": "targeting_keywords"
                    }
                    result["violations"].append(violation)
            
            # Check for immediate action language that could be solicitation
            urgency_phrases = [
                "call now", "act immediately", "time sensitive", 
                "limited time", "expires soon"
            ]
            
            call_to_action = campaign_content.get("call_to_action", "").lower()
            for phrase in urgency_phrases:
                if phrase in call_to_action:
                    warning = {
                        "type": "SOLICITATION_WARNING",
                        "description": f"Urgency language '{phrase}' may be inappropriate for accident-related advertising",
                        "recommendation": "Consider softer call-to-action language",
                        "location": "call_to_action"
                    }
                    result["warnings"].append(warning)

    def _validate_practice_area_specific(
        self, 
        campaign_content: Dict, 
        practice_areas: List[PracticeArea], 
        result: Dict
    ):
        """Validate practice area specific compliance requirements."""
        
        for practice_area in practice_areas:
            required_disclaimers = self.PRACTICE_AREA_DISCLAIMERS.get(practice_area, [])
            
            existing_disclaimers = campaign_content.get("disclaimer", "")
            
            for required_disclaimer in required_disclaimers:
                # Check if similar disclaimer exists (fuzzy match)
                if not self._fuzzy_disclaimer_match(required_disclaimer, existing_disclaimers):
                    violation = {
                        "type": ViolationType.MISSING_DISCLAIMERS,
                        "severity": "MEDIUM",
                        "description": f"Practice area disclaimer missing for {practice_area.value}",
                        "required_action": f"Add disclaimer: '{required_disclaimer}'",
                        "location": "disclaimer_section",
                        "practice_area": practice_area.value
                    }
                    result["violations"].append(violation)

    def _fuzzy_disclaimer_match(self, required: str, existing: str) -> bool:
        """Check if existing disclaimer covers required content."""
        # Simple implementation - in production would use more sophisticated matching
        required_words = set(required.lower().split())
        existing_words = set(existing.lower().split())
        
        # If 70% of required words are present, consider it matched
        overlap = len(required_words.intersection(existing_words))
        return overlap / len(required_words) >= 0.7 if required_words else False

    def _calculate_compliance_score(self, result: Dict):
        """Calculate overall compliance score."""
        
        total_violations = len(result["violations"])
        critical_violations = len([v for v in result["violations"] if v.get("severity") == "CRITICAL"])
        high_violations = len([v for v in result["violations"] if v.get("severity") == "HIGH"])
        medium_violations = len([v for v in result["violations"] if v.get("severity") == "MEDIUM"])
        
        # Start with perfect score and deduct for violations
        score = 100
        
        # Heavy penalty for critical violations
        score -= critical_violations * 40
        
        # Significant penalty for high violations  
        score -= high_violations * 15
        
        # Moderate penalty for medium violations
        score -= medium_violations * 8
        
        # Small penalty for warnings
        score -= len(result["warnings"]) * 3
        
        result["compliance_score"] = max(0, score)
        
        # Determine overall compliance status
        if score >= 95:
            result["overall_compliance"] = "FULLY_COMPLIANT"
        elif score >= 80:
            result["overall_compliance"] = "MOSTLY_COMPLIANT" 
        elif score >= 60:
            result["overall_compliance"] = "PARTIALLY_COMPLIANT"
        else:
            result["overall_compliance"] = "NON_COMPLIANT"

    def _determine_risk_level(self, result: Dict):
        """Determine overall risk level."""
        
        critical_count = len([v for v in result["violations"] if v.get("severity") == "CRITICAL"])
        high_count = len([v for v in result["violations"] if v.get("severity") == "HIGH"])
        
        if critical_count > 0:
            result["risk_level"] = ComplianceRiskLevel.CRITICAL
        elif high_count >= 3:
            result["risk_level"] = ComplianceRiskLevel.HIGH
        elif high_count >= 1 or result["compliance_score"] < 70:
            result["risk_level"] = ComplianceRiskLevel.MEDIUM
        elif result["compliance_score"] < 90:
            result["risk_level"] = ComplianceRiskLevel.LOW
        else:
            result["risk_level"] = ComplianceRiskLevel.INFORMATIONAL

    def _generate_recommendations(self, result: Dict, state_rules: Dict):
        """Generate compliance improvement recommendations."""
        
        recommendations = []
        
        # High-priority fixes
        critical_violations = [v for v in result["violations"] if v.get("severity") == "CRITICAL"]
        if critical_violations:
            recommendations.append("URGENT: Address all critical violations before campaign launch")
        
        high_violations = [v for v in result["violations"] if v.get("severity") == "HIGH"]
        if high_violations:
            recommendations.append("HIGH PRIORITY: Fix high-severity violations to ensure compliance")
        
        # General recommendations based on state rules
        if state_rules.get("requires_disclaimers"):
            recommendations.append("Ensure all required disclaimers are prominently displayed")
        
        if state_rules.get("prohibits_solicitation"):
            recommendations.append("Review targeting to avoid potential solicitation violations")
        
        # Best practices
        if result["compliance_score"] < 90:
            recommendations.append("Consider legal review before campaign launch")
        
        if len(result["warnings"]) > 3:
            recommendations.append("Address warnings to improve overall compliance posture")
        
        result["recommendations"] = recommendations

    def validate_platform_compliance(self, law_firm: LawFirm, state: str) -> Dict:
        """Validate overall platform compliance for law firm."""
        
        validation_result = {
            "firm_id": law_firm.id,
            "validation_date": datetime.now(),
            "state": state,
            "compliance_areas": {},
            "overall_score": 0,
            "risk_assessment": {},
            "action_items": [],
        }

        # Validate different compliance areas
        compliance_areas = [
            ComplianceArea.ATTORNEY_ADVERTISING,
            ComplianceArea.CLIENT_CONFIDENTIALITY, 
            ComplianceArea.CONFLICT_OF_INTEREST,
            ComplianceArea.DATA_PROTECTION,
            ComplianceArea.FEE_ARRANGEMENTS,
        ]

        for area in compliance_areas:
            area_validation = self._validate_compliance_area(law_firm, state, area)
            validation_result["compliance_areas"][area.value] = area_validation

        # Calculate overall score
        area_scores = [area["score"] for area in validation_result["compliance_areas"].values()]
        validation_result["overall_score"] = sum(area_scores) / len(area_scores) if area_scores else 0

        # Generate risk assessment
        validation_result["risk_assessment"] = self._assess_platform_compliance_risk(validation_result)

        # Generate action items
        validation_result["action_items"] = self._generate_compliance_action_items(validation_result)

        return validation_result

    def _validate_compliance_area(self, law_firm: LawFirm, state: str, area: ComplianceArea) -> Dict:
        """Validate specific compliance area."""
        
        area_result = {
            "area": area.value,
            "score": 85,  # Default score - would be calculated based on specific checks
            "issues": [],
            "recommendations": [],
            "last_updated": datetime.now(),
        }

        if area == ComplianceArea.ATTORNEY_ADVERTISING:
            # Validate advertising compliance setup
            state_rules = self.STATE_ADVERTISING_RULES.get(state, self.STATE_ADVERTISING_RULES["TX"])
            
            if state_rules.get("requires_disclaimers") and not law_firm.legal_name:
                area_result["issues"].append("Firm legal name not properly configured for disclaimers")
                area_result["score"] -= 15
            
            area_result["recommendations"].append("Ensure all campaigns include required state disclaimers")

        elif area == ComplianceArea.CLIENT_CONFIDENTIALITY:
            # Validate confidentiality protections
            area_result["recommendations"].append("Implement attorney-client privilege protection measures")
            area_result["score"] = 90  # High score for this area

        elif area == ComplianceArea.DATA_PROTECTION:
            # Validate data protection measures
            area_result["recommendations"].append("Ensure GDPR and state privacy law compliance")
            area_result["score"] = 80

        return area_result

    def _assess_platform_compliance_risk(self, validation_result: Dict) -> Dict:
        """Assess overall compliance risk for platform usage."""
        
        overall_score = validation_result["overall_score"]
        
        risk_assessment = {
            "overall_risk": "MEDIUM",
            "risk_factors": [],
            "mitigation_strategies": [],
        }

        if overall_score < 70:
            risk_assessment["overall_risk"] = "HIGH"
            risk_assessment["risk_factors"].append("Multiple compliance areas below acceptable thresholds")
        elif overall_score < 85:
            risk_assessment["overall_risk"] = "MEDIUM"
            risk_assessment["risk_factors"].append("Some compliance areas need attention")
        else:
            risk_assessment["overall_risk"] = "LOW"

        # Add mitigation strategies
        risk_assessment["mitigation_strategies"] = [
            "Regular compliance monitoring and auditing",
            "Automated compliance checking for all campaigns", 
            "Legal review workflow for high-risk campaigns",
            "Staff training on compliance requirements",
        ]

        return risk_assessment

    def _generate_compliance_action_items(self, validation_result: Dict) -> List[Dict]:
        """Generate actionable compliance improvement items."""
        
        action_items = []
        
        for area_name, area_data in validation_result["compliance_areas"].items():
            if area_data["score"] < 80:
                action_items.append({
                    "priority": "HIGH",
                    "area": area_name,
                    "description": f"Improve {area_name} compliance score",
                    "current_score": area_data["score"],
                    "target_score": 85,
                    "estimated_effort": "2-4 hours",
                })

        # Add general action items
        if validation_result["overall_score"] < 85:
            action_items.append({
                "priority": "MEDIUM",
                "area": "GENERAL",
                "description": "Comprehensive compliance review and improvement",
                "current_score": validation_result["overall_score"],
                "target_score": 90,
                "estimated_effort": "4-8 hours",
            })

        return action_items

    def generate_compliance_report(self, program_id: UUID, participant_id: Optional[UUID] = None) -> Dict:
        """Generate comprehensive compliance report for pilot program."""
        
        report = {
            "program_id": program_id,
            "participant_id": participant_id,
            "report_date": datetime.now(),
            "summary": {},
            "detailed_findings": {},
            "trending_analysis": {},
            "recommendations": [],
        }

        # Get compliance validations
        query = self.db.query(ComplianceValidation).filter(
            ComplianceValidation.program_id == program_id
        )
        
        if participant_id:
            query = query.filter(ComplianceValidation.participant_id == participant_id)
            
        validations = query.all()

        # Analyze compliance data
        report["summary"] = self._analyze_compliance_summary(validations)
        report["detailed_findings"] = self._analyze_detailed_findings(validations)
        report["trending_analysis"] = self._analyze_compliance_trends(validations)
        report["recommendations"] = self._generate_report_recommendations(report)

        return report

    def _analyze_compliance_summary(self, validations: List[ComplianceValidation]) -> Dict:
        """Analyze compliance validation summary statistics."""
        
        if not validations:
            return {"total_validations": 0}

        total_validations = len(validations)
        compliant_validations = len([v for v in validations if v.compliance_status == "COMPLIANT"])
        
        summary = {
            "total_validations": total_validations,
            "compliant_count": compliant_validations,
            "compliance_rate": (compliant_validations / total_validations * 100) if total_validations > 0 else 0,
            "average_score": sum(v.compliance_score or 0 for v in validations) / total_validations,
            "violations_found": sum(v.violations_found for v in validations),
        }

        # Group by compliance area
        area_stats = {}
        for validation in validations:
            area = validation.compliance_area.value
            if area not in area_stats:
                area_stats[area] = {"count": 0, "compliant": 0, "score_sum": 0}
            
            area_stats[area]["count"] += 1
            if validation.compliance_status == "COMPLIANT":
                area_stats[area]["compliant"] += 1
            area_stats[area]["score_sum"] += validation.compliance_score or 0

        # Calculate area-specific rates
        for area, stats in area_stats.items():
            stats["compliance_rate"] = (stats["compliant"] / stats["count"] * 100) if stats["count"] > 0 else 0
            stats["average_score"] = stats["score_sum"] / stats["count"] if stats["count"] > 0 else 0

        summary["by_compliance_area"] = area_stats

        return summary

    def _analyze_detailed_findings(self, validations: List[ComplianceValidation]) -> Dict:
        """Analyze detailed compliance findings."""
        
        findings = {
            "common_violations": {},
            "state_specific_issues": {},
            "severity_distribution": {},
        }

        # This would analyze the JSON data in violation_details
        # For now, return basic structure
        return findings

    def _analyze_compliance_trends(self, validations: List[ComplianceValidation]) -> Dict:
        """Analyze compliance trends over time."""
        
        trends = {
            "improvement_over_time": {},
            "recurring_issues": [],
            "best_performing_areas": [],
            "areas_needing_attention": [],
        }

        # This would analyze temporal trends in compliance scores
        # For now, return basic structure
        return trends

    def _generate_report_recommendations(self, report: Dict) -> List[str]:
        """Generate recommendations based on compliance report analysis."""
        
        recommendations = []
        
        summary = report.get("summary", {})
        compliance_rate = summary.get("compliance_rate", 0)
        
        if compliance_rate < 80:
            recommendations.append("URGENT: Implement immediate compliance improvement measures")
        elif compliance_rate < 90:
            recommendations.append("Focus on addressing most common violation types")
        else:
            recommendations.append("Maintain current compliance standards with continuous monitoring")
        
        # Add area-specific recommendations
        area_stats = summary.get("by_compliance_area", {})
        for area, stats in area_stats.items():
            if stats["compliance_rate"] < 75:
                recommendations.append(f"Prioritize improvement in {area} compliance")

        return recommendations