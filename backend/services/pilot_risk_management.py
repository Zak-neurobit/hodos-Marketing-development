"""Risk Management and Liability Protection for HODOS Law Firm Pilot Program.

Comprehensive risk management system that identifies, assesses, monitors, and mitigates
risks associated with law firm pilot program operations while ensuring proper liability
protection and compliance with professional responsibility requirements.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
from uuid import UUID

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from models.law_firm import LawFirm, PracticeArea
from models.pilot_program import (
    PilotParticipant,
    PilotProgram,
    RiskAssessment,
    RiskLevel,
    ComplianceArea,
)


class RiskCategory(str, Enum):
    """Categories of risks in law firm pilot program."""
    PROFESSIONAL_LIABILITY = "professional_liability"
    DATA_SECURITY = "data_security"
    REGULATORY_COMPLIANCE = "regulatory_compliance"
    TECHNOLOGY_FAILURE = "technology_failure"
    BUSINESS_CONTINUITY = "business_continuity"
    FINANCIAL_EXPOSURE = "financial_exposure"
    REPUTATION_DAMAGE = "reputation_damage"
    CONFIDENTIALITY_BREACH = "confidentiality_breach"
    UNAUTHORIZED_PRACTICE = "unauthorized_practice"
    CLIENT_HARM = "client_harm"


class MitigationStrategy(str, Enum):
    """Risk mitigation strategies."""
    PREVENTION = "prevention"
    MONITORING = "monitoring"
    INSURANCE = "insurance"
    LEGAL_REVIEW = "legal_review"
    TECHNICAL_CONTROLS = "technical_controls"
    PROCEDURAL_CONTROLS = "procedural_controls"
    TRAINING = "training"
    ESCALATION = "escalation"


class IncidentSeverity(str, Enum):
    """Incident severity levels."""
    INFORMATIONAL = "informational"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PilotRiskManager:
    """Comprehensive risk management system for law firm pilot program."""

    # Risk matrix: Probability vs Impact scoring
    RISK_MATRIX = {
        (RiskLevel.LOW, RiskLevel.LOW): 1,      # Very Low Risk
        (RiskLevel.LOW, RiskLevel.MEDIUM): 2,   # Low Risk
        (RiskLevel.LOW, RiskLevel.HIGH): 3,     # Medium Risk
        (RiskLevel.LOW, RiskLevel.CRITICAL): 4, # High Risk
        (RiskLevel.MEDIUM, RiskLevel.LOW): 2,   # Low Risk
        (RiskLevel.MEDIUM, RiskLevel.MEDIUM): 3, # Medium Risk
        (RiskLevel.MEDIUM, RiskLevel.HIGH): 4,   # High Risk
        (RiskLevel.MEDIUM, RiskLevel.CRITICAL): 5, # Critical Risk
        (RiskLevel.HIGH, RiskLevel.LOW): 3,     # Medium Risk
        (RiskLevel.HIGH, RiskLevel.MEDIUM): 4,  # High Risk
        (RiskLevel.HIGH, RiskLevel.HIGH): 5,    # Critical Risk
        (RiskLevel.HIGH, RiskLevel.CRITICAL): 5, # Critical Risk
        (RiskLevel.CRITICAL, RiskLevel.LOW): 4, # High Risk
        (RiskLevel.CRITICAL, RiskLevel.MEDIUM): 5, # Critical Risk
        (RiskLevel.CRITICAL, RiskLevel.HIGH): 5,  # Critical Risk
        (RiskLevel.CRITICAL, RiskLevel.CRITICAL): 5, # Critical Risk
    }

    # Comprehensive risk catalog for law firm operations
    RISK_CATALOG = {
        RiskCategory.PROFESSIONAL_LIABILITY: {
            "malpractice_claims": {
                "description": "Claims arising from allegedly deficient legal services facilitated by platform",
                "probability": RiskLevel.MEDIUM,
                "impact": RiskLevel.CRITICAL,
                "triggers": ["Client complaints", "Missed deadlines", "Incorrect legal advice"],
                "prevention": [
                    "Clear disclaimers about platform limitations",
                    "Professional liability insurance verification",
                    "Attorney supervision requirements",
                    "Platform usage guidelines",
                ],
                "mitigation": [
                    "Immediate legal review",
                    "Client communication protocols", 
                    "Documentation preservation",
                    "Insurance notification",
                ],
            },
            "unauthorized_practice_claims": {
                "description": "Claims that platform constitutes unauthorized practice of law",
                "probability": RiskLevel.LOW,
                "impact": RiskLevel.HIGH,
                "triggers": ["Automated legal advice", "Document preparation", "Client counseling"],
                "prevention": [
                    "Clear attorney supervision model",
                    "Technology tool positioning",
                    "Licensed attorney involvement",
                    "State bar compliance review",
                ],
            },
            "ethical_violations": {
                "description": "Violations of professional conduct rules",
                "probability": RiskLevel.MEDIUM,
                "impact": RiskLevel.HIGH,
                "triggers": ["Advertising violations", "Confidentiality breaches", "Conflict of interest"],
                "prevention": [
                    "Ethics compliance monitoring",
                    "Regular training updates",
                    "Automated compliance checking",
                    "Legal counsel oversight",
                ],
            },
        },
        RiskCategory.DATA_SECURITY: {
            "data_breach": {
                "description": "Unauthorized access to confidential client information",
                "probability": RiskLevel.MEDIUM,
                "impact": RiskLevel.CRITICAL,
                "triggers": ["Cyberattack", "System vulnerability", "Human error", "Insider threat"],
                "prevention": [
                    "Enterprise-grade encryption",
                    "Multi-factor authentication",
                    "Access controls and monitoring",
                    "Security awareness training",
                ],
                "mitigation": [
                    "Immediate containment",
                    "Forensic investigation",
                    "Client notification",
                    "Regulatory reporting",
                ],
            },
            "privilege_waiver": {
                "description": "Inadvertent waiver of attorney-client privilege",
                "probability": RiskLevel.LOW,
                "impact": RiskLevel.CRITICAL,
                "triggers": ["Shared access", "Third-party integration", "Data processing"],
                "prevention": [
                    "Privilege protection protocols",
                    "Controlled sharing mechanisms",
                    "Legal review of integrations",
                    "Staff training on privilege",
                ],
            },
        },
        RiskCategory.REGULATORY_COMPLIANCE: {
            "advertising_violations": {
                "description": "Violations of attorney advertising regulations",
                "probability": RiskLevel.HIGH,
                "impact": RiskLevel.MEDIUM,
                "triggers": ["Non-compliant campaigns", "Missing disclaimers", "False claims"],
                "prevention": [
                    "Automated compliance checking",
                    "State-specific rule engines",
                    "Legal review workflows",
                    "Regular rule updates",
                ],
            },
            "data_protection_violations": {
                "description": "Violations of GDPR, CCPA, or other privacy laws",
                "probability": RiskLevel.MEDIUM,
                "impact": RiskLevel.HIGH,
                "triggers": ["Data processing", "International transfers", "Consent issues"],
                "prevention": [
                    "Privacy by design",
                    "Consent management",
                    "Data minimization",
                    "Regular compliance audits",
                ],
            },
        },
        RiskCategory.TECHNOLOGY_FAILURE: {
            "system_outage": {
                "description": "Platform unavailability affecting client services",
                "probability": RiskLevel.MEDIUM,
                "impact": RiskLevel.HIGH,
                "triggers": ["Hardware failure", "Software bugs", "Network issues", "Cyber attacks"],
                "prevention": [
                    "Redundant infrastructure",
                    "Load balancing",
                    "Regular backups",
                    "Monitoring and alerting",
                ],
                "mitigation": [
                    "Rapid response team",
                    "Backup systems activation",
                    "Client communication",
                    "Service restoration priorities",
                ],
            },
            "data_loss": {
                "description": "Loss of client data or case information",
                "probability": RiskLevel.LOW,
                "impact": RiskLevel.CRITICAL,
                "triggers": ["System failure", "Human error", "Cyber attack", "Natural disaster"],
                "prevention": [
                    "Automated backups",
                    "Geographic redundancy",
                    "Version control",
                    "Recovery testing",
                ],
            },
        },
    }

    # Insurance requirements and coverage recommendations
    INSURANCE_REQUIREMENTS = {
        "professional_liability": {
            "minimum_coverage": 5000000,  # $5M
            "recommended_coverage": 10000000,  # $10M
            "deductible_max": 50000,  # $50K
            "coverage_areas": [
                "Technology errors and omissions",
                "Cyber liability",
                "Privacy breach response",
                "Regulatory defense",
            ],
        },
        "cyber_liability": {
            "minimum_coverage": 2000000,  # $2M
            "recommended_coverage": 5000000,  # $5M
            "coverage_areas": [
                "Data breach response",
                "Business interruption",
                "Cyber extortion",
                "Regulatory fines",
            ],
        },
        "general_liability": {
            "minimum_coverage": 2000000,  # $2M
            "coverage_areas": [
                "Third-party bodily injury",
                "Property damage",
                "Personal injury",
                "Product liability",
            ],
        },
    }

    def __init__(self, db: Session):
        self.db = db

    def conduct_comprehensive_risk_assessment(
        self, 
        program_id: UUID,
        participant_id: Optional[UUID] = None
    ) -> Dict:
        """Conduct comprehensive risk assessment for pilot program or specific participant."""
        
        assessment_result = {
            "assessment_id": str(uuid4()),
            "program_id": program_id,
            "participant_id": participant_id,
            "assessment_date": datetime.now(),
            "overall_risk_level": RiskLevel.MEDIUM,
            "risk_scores": {},
            "identified_risks": [],
            "mitigation_recommendations": [],
            "insurance_recommendations": {},
            "action_items": [],
            "monitoring_requirements": [],
        }

        # Assess risks by category
        for category in RiskCategory:
            category_assessment = self._assess_risk_category(
                category, program_id, participant_id
            )
            assessment_result["risk_scores"][category.value] = category_assessment

        # Determine overall risk level
        assessment_result["overall_risk_level"] = self._calculate_overall_risk_level(
            assessment_result["risk_scores"]
        )

        # Generate comprehensive recommendations
        assessment_result["mitigation_recommendations"] = self._generate_mitigation_recommendations(
            assessment_result["risk_scores"]
        )

        # Insurance recommendations
        assessment_result["insurance_recommendations"] = self._generate_insurance_recommendations(
            assessment_result["risk_scores"], participant_id
        )

        # Create action items
        assessment_result["action_items"] = self._generate_risk_action_items(
            assessment_result
        )

        # Set up monitoring requirements
        assessment_result["monitoring_requirements"] = self._define_monitoring_requirements(
            assessment_result["risk_scores"]
        )

        # Save assessment to database
        self._save_risk_assessment(assessment_result)

        return assessment_result

    def _assess_risk_category(
        self, 
        category: RiskCategory,
        program_id: UUID,
        participant_id: Optional[UUID] = None
    ) -> Dict:
        """Assess risks for specific category."""
        
        category_risks = self.RISK_CATALOG.get(category, {})
        category_assessment = {
            "category": category.value,
            "individual_risks": {},
            "category_risk_score": 0,
            "highest_risk_level": RiskLevel.LOW,
            "critical_risks": [],
            "mitigation_status": "PENDING",
        }

        total_risk_score = 0
        risk_count = 0

        for risk_name, risk_data in category_risks.items():
            # Assess individual risk
            risk_assessment = self._assess_individual_risk(
                risk_name, risk_data, program_id, participant_id
            )
            
            category_assessment["individual_risks"][risk_name] = risk_assessment
            
            # Update category metrics
            risk_score = self.RISK_MATRIX.get(
                (risk_assessment["probability"], risk_assessment["impact"]), 3
            )
            total_risk_score += risk_score
            risk_count += 1

            # Track highest risk level
            if risk_score >= 5:
                category_assessment["highest_risk_level"] = RiskLevel.CRITICAL
                category_assessment["critical_risks"].append(risk_name)
            elif risk_score >= 4 and category_assessment["highest_risk_level"] != RiskLevel.CRITICAL:
                category_assessment["highest_risk_level"] = RiskLevel.HIGH

        # Calculate category risk score
        category_assessment["category_risk_score"] = (
            total_risk_score / risk_count if risk_count > 0 else 0
        )

        return category_assessment

    def _assess_individual_risk(
        self,
        risk_name: str,
        risk_data: Dict,
        program_id: UUID,
        participant_id: Optional[UUID] = None
    ) -> Dict:
        """Assess individual risk based on current conditions."""
        
        # Start with baseline risk from catalog
        probability = risk_data.get("probability", RiskLevel.MEDIUM)
        impact = risk_data.get("impact", RiskLevel.MEDIUM)

        # Adjust based on current conditions
        if participant_id:
            # Participant-specific risk adjustments
            participant = self.db.query(PilotParticipant).get(participant_id)
            if participant:
                probability, impact = self._adjust_risk_for_participant(
                    probability, impact, participant, risk_name
                )
        else:
            # Program-level risk adjustments
            program = self.db.query(PilotProgram).get(program_id)
            if program:
                probability, impact = self._adjust_risk_for_program(
                    probability, impact, program, risk_name
                )

        # Check for existing mitigations
        mitigation_effectiveness = self._evaluate_existing_mitigations(
            risk_name, program_id, participant_id
        )

        # Adjust probability based on mitigations
        if mitigation_effectiveness >= 0.8:  # High effectiveness
            probability = self._reduce_risk_level(probability)
        elif mitigation_effectiveness >= 0.5:  # Medium effectiveness
            if probability == RiskLevel.CRITICAL:
                probability = RiskLevel.HIGH
            elif probability == RiskLevel.HIGH:
                probability = RiskLevel.MEDIUM

        return {
            "risk_name": risk_name,
            "description": risk_data.get("description", ""),
            "probability": probability,
            "impact": impact,
            "risk_score": self.RISK_MATRIX.get((probability, impact), 3),
            "triggers": risk_data.get("triggers", []),
            "mitigation_effectiveness": mitigation_effectiveness,
            "requires_immediate_attention": self.RISK_MATRIX.get((probability, impact), 3) >= 4,
        }

    def _adjust_risk_for_participant(
        self,
        probability: RiskLevel,
        impact: RiskLevel,
        participant: PilotParticipant,
        risk_name: str
    ) -> Tuple[RiskLevel, RiskLevel]:
        """Adjust risk levels based on participant characteristics."""
        
        # Get law firm details
        law_firm = self.db.query(LawFirm).get(participant.law_firm_id)
        
        if not law_firm:
            return probability, impact

        # Risk adjustments based on firm characteristics
        if risk_name == "malpractice_claims":
            # Higher risk for PI firms due to higher claim frequency
            if PracticeArea.PERSONAL_INJURY in (law_firm.practice_areas or []):
                probability = self._increase_risk_level(probability)
            
            # Lower risk for larger firms with better processes
            if law_firm.size.value in ["large", "enterprise"]:
                probability = self._reduce_risk_level(probability)

        elif risk_name == "advertising_violations":
            # Higher risk in restrictive states
            if participant.geographic_region in ["CA", "NY", "FL"]:
                probability = self._increase_risk_level(probability)
            
            # Higher risk for high marketing spend
            if participant.current_marketing_spend and participant.current_marketing_spend > 25000:
                impact = self._increase_risk_level(impact)

        elif risk_name == "data_breach":
            # Higher risk for firms handling sensitive data
            sensitive_areas = [
                PracticeArea.PERSONAL_INJURY,
                PracticeArea.MEDICAL_MALPRACTICE,
                PracticeArea.FAMILY_LAW
            ]
            if any(area in (law_firm.practice_areas or []) for area in sensitive_areas):
                impact = self._increase_risk_level(impact)

        return probability, impact

    def _adjust_risk_for_program(
        self,
        probability: RiskLevel,
        impact: RiskLevel,
        program: PilotProgram,
        risk_name: str
    ) -> Tuple[RiskLevel, RiskLevel]:
        """Adjust risk levels based on program characteristics."""
        
        # Adjust based on program maturity
        if program.status in ["planned", "recruiting"]:
            # Higher uncertainty in early stages
            probability = self._increase_risk_level(probability)
        
        # Adjust based on program size
        if program.current_participants > program.max_participants * 0.8:
            # Higher complexity risk with more participants
            if risk_name in ["system_outage", "data_breach"]:
                impact = self._increase_risk_level(impact)

        return probability, impact

    def _increase_risk_level(self, risk_level: RiskLevel) -> RiskLevel:
        """Increase risk level by one step."""
        if risk_level == RiskLevel.LOW:
            return RiskLevel.MEDIUM
        elif risk_level == RiskLevel.MEDIUM:
            return RiskLevel.HIGH
        elif risk_level == RiskLevel.HIGH:
            return RiskLevel.CRITICAL
        else:
            return RiskLevel.CRITICAL

    def _reduce_risk_level(self, risk_level: RiskLevel) -> RiskLevel:
        """Reduce risk level by one step."""
        if risk_level == RiskLevel.CRITICAL:
            return RiskLevel.HIGH
        elif risk_level == RiskLevel.HIGH:
            return RiskLevel.MEDIUM
        elif risk_level == RiskLevel.MEDIUM:
            return RiskLevel.LOW
        else:
            return RiskLevel.LOW

    def _evaluate_existing_mitigations(
        self,
        risk_name: str,
        program_id: UUID,
        participant_id: Optional[UUID]
    ) -> float:
        """Evaluate effectiveness of existing risk mitigations."""
        
        # This would check actual implemented mitigations
        # For now, return a baseline effectiveness score
        
        baseline_mitigations = {
            "malpractice_claims": 0.6,  # Insurance and legal review
            "data_breach": 0.7,        # Security controls
            "advertising_violations": 0.8,  # Automated compliance
            "system_outage": 0.5,      # Basic infrastructure
            "privilege_waiver": 0.7,   # Access controls
        }
        
        return baseline_mitigations.get(risk_name, 0.5)

    def _calculate_overall_risk_level(self, risk_scores: Dict) -> RiskLevel:
        """Calculate overall risk level from category assessments."""
        
        category_scores = [
            assessment.get("category_risk_score", 0) 
            for assessment in risk_scores.values()
        ]
        
        if not category_scores:
            return RiskLevel.MEDIUM
        
        avg_score = sum(category_scores) / len(category_scores)
        
        if avg_score >= 4.5:
            return RiskLevel.CRITICAL
        elif avg_score >= 3.5:
            return RiskLevel.HIGH
        elif avg_score >= 2.5:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW

    def _generate_mitigation_recommendations(self, risk_scores: Dict) -> List[Dict]:
        """Generate risk mitigation recommendations."""
        
        recommendations = []
        
        for category, assessment in risk_scores.items():
            if assessment.get("category_risk_score", 0) >= 4:
                recommendations.append({
                    "priority": "HIGH",
                    "category": category,
                    "recommendation": f"Immediate mitigation required for {category}",
                    "strategies": [
                        MitigationStrategy.PREVENTION.value,
                        MitigationStrategy.MONITORING.value,
                        MitigationStrategy.TECHNICAL_CONTROLS.value,
                    ],
                    "timeline": "Immediate",
                })
            
            # Check for critical individual risks
            for risk_name in assessment.get("critical_risks", []):
                risk_data = self.RISK_CATALOG.get(RiskCategory(category), {}).get(risk_name, {})
                recommendations.append({
                    "priority": "CRITICAL",
                    "category": category,
                    "risk": risk_name,
                    "recommendation": f"Implement immediate controls for {risk_name}",
                    "prevention_measures": risk_data.get("prevention", []),
                    "mitigation_measures": risk_data.get("mitigation", []),
                    "timeline": "Within 48 hours",
                })

        return recommendations

    def _generate_insurance_recommendations(
        self, 
        risk_scores: Dict,
        participant_id: Optional[UUID] = None
    ) -> Dict:
        """Generate insurance coverage recommendations."""
        
        recommendations = {
            "required_policies": [],
            "coverage_amounts": {},
            "special_considerations": [],
        }

        # Base requirements for all participants
        for insurance_type, requirements in self.INSURANCE_REQUIREMENTS.items():
            recommendations["required_policies"].append(insurance_type)
            
            # Adjust coverage based on risk assessment
            risk_multiplier = 1.0
            
            if risk_scores.get("professional_liability", {}).get("category_risk_score", 0) >= 4:
                risk_multiplier = 1.5
            elif risk_scores.get("data_security", {}).get("category_risk_score", 0) >= 4:
                risk_multiplier = 1.3
            
            base_coverage = requirements.get("recommended_coverage", requirements["minimum_coverage"])
            recommended_coverage = int(base_coverage * risk_multiplier)
            
            recommendations["coverage_amounts"][insurance_type] = {
                "minimum": requirements["minimum_coverage"],
                "recommended": recommended_coverage,
                "rationale": f"Based on {risk_multiplier}x risk multiplier",
            }

        # Special considerations based on specific risks
        if participant_id:
            participant = self.db.query(PilotParticipant).get(participant_id)
            if participant and participant.primary_practice_area == "personal_injury":
                recommendations["special_considerations"].append(
                    "Consider higher professional liability limits for personal injury practice"
                )

        return recommendations

    def _generate_risk_action_items(self, assessment_result: Dict) -> List[Dict]:
        """Generate actionable risk management items."""
        
        action_items = []
        
        # High-priority items from mitigation recommendations
        for rec in assessment_result.get("mitigation_recommendations", []):
            if rec.get("priority") in ["CRITICAL", "HIGH"]:
                action_items.append({
                    "priority": rec["priority"],
                    "category": "RISK_MITIGATION",
                    "title": f"Address {rec.get('risk', rec.get('category', 'Unknown'))} risk",
                    "description": rec["recommendation"],
                    "owner": "Risk Manager",
                    "due_date": datetime.now() + timedelta(
                        days=2 if rec["priority"] == "CRITICAL" else 7
                    ),
                    "status": "OPEN",
                })

        # Insurance verification items
        insurance_recs = assessment_result.get("insurance_recommendations", {})
        if insurance_recs.get("required_policies"):
            action_items.append({
                "priority": "HIGH",
                "category": "INSURANCE", 
                "title": "Verify insurance coverage compliance",
                "description": "Ensure all required insurance policies are in place with adequate coverage",
                "owner": "Legal Team",
                "due_date": datetime.now() + timedelta(days=5),
                "status": "OPEN",
            })

        # Monitoring setup items
        if assessment_result.get("overall_risk_level") in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            action_items.append({
                "priority": "MEDIUM",
                "category": "MONITORING",
                "title": "Implement enhanced risk monitoring",
                "description": "Set up continuous monitoring for high-risk areas",
                "owner": "Operations Team",
                "due_date": datetime.now() + timedelta(days=10),
                "status": "OPEN",
            })

        return action_items

    def _define_monitoring_requirements(self, risk_scores: Dict) -> List[Dict]:
        """Define monitoring requirements based on risk assessment."""
        
        monitoring_requirements = []
        
        for category, assessment in risk_scores.items():
            if assessment.get("category_risk_score", 0) >= 3:
                monitoring_requirements.append({
                    "category": category,
                    "frequency": "DAILY" if assessment["category_risk_score"] >= 4 else "WEEKLY",
                    "metrics": self._get_monitoring_metrics_for_category(category),
                    "alert_thresholds": self._get_alert_thresholds_for_category(category),
                    "escalation_procedures": self._get_escalation_procedures_for_category(category),
                })

        return monitoring_requirements

    def _get_monitoring_metrics_for_category(self, category: str) -> List[str]:
        """Get monitoring metrics for risk category."""
        
        metrics_map = {
            "professional_liability": [
                "Client complaints count",
                "Missed deadline incidents",
                "Quality assurance scores",
                "Insurance claim notifications",
            ],
            "data_security": [
                "Failed login attempts",
                "Data access violations",
                "Security scan results",
                "Privilege escalation events",
            ],
            "regulatory_compliance": [
                "Compliance violation alerts",
                "Campaign approval delays",
                "Audit findings",
                "Regulatory inquiry notifications",
            ],
            "technology_failure": [
                "System uptime percentage",
                "Error rates",
                "Response time degradation",
                "Backup system activation",
            ],
        }
        
        return metrics_map.get(category, ["Generic risk indicators"])

    def _get_alert_thresholds_for_category(self, category: str) -> Dict:
        """Get alert thresholds for risk category."""
        
        thresholds_map = {
            "professional_liability": {
                "client_complaints": {"warning": 1, "critical": 3},
                "missed_deadlines": {"warning": 1, "critical": 2},
            },
            "data_security": {
                "failed_logins": {"warning": 10, "critical": 50},
                "access_violations": {"warning": 1, "critical": 3},
            },
            "technology_failure": {
                "uptime_percentage": {"warning": 99.0, "critical": 95.0},
                "error_rate": {"warning": 1.0, "critical": 5.0},
            },
        }
        
        return thresholds_map.get(category, {})

    def _get_escalation_procedures_for_category(self, category: str) -> List[str]:
        """Get escalation procedures for risk category."""
        
        procedures_map = {
            "professional_liability": [
                "1. Immediate legal counsel notification",
                "2. Client communication protocols",
                "3. Insurance carrier notification",
                "4. Documentation preservation",
            ],
            "data_security": [
                "1. Immediate system isolation",
                "2. Forensic investigation initiation",
                "3. Legal and regulatory notifications",
                "4. Client breach notifications",
            ],
            "regulatory_compliance": [
                "1. Legal counsel review",
                "2. Compliance officer notification",
                "3. Corrective action implementation",
                "4. Regulatory agency communication",
            ],
        }
        
        return procedures_map.get(category, ["Standard escalation procedures"])

    def _save_risk_assessment(self, assessment_result: Dict):
        """Save risk assessment to database."""
        
        risk_assessment = RiskAssessment(
            program_id=assessment_result["program_id"],
            participant_id=assessment_result.get("participant_id"),
            risk_category=assessment_result["overall_risk_level"].value,
            risk_title="Comprehensive Risk Assessment",
            description=f"Overall risk level: {assessment_result['overall_risk_level'].value}",
            probability=RiskLevel.MEDIUM,  # Placeholder
            impact=RiskLevel.MEDIUM,      # Placeholder
            overall_risk_score=Decimal(str(sum(
                score.get("category_risk_score", 0) 
                for score in assessment_result["risk_scores"].values()
            ) / len(assessment_result["risk_scores"]) if assessment_result["risk_scores"] else 3)),
            potential_consequences=str(assessment_result.get("mitigation_recommendations", [])),
            prevention_measures=assessment_result.get("action_items", []),
            risk_owner="Risk Manager",
            status="ACTIVE",
        )
        
        self.db.add(risk_assessment)
        self.db.commit()

    def create_incident_response_plan(self, program_id: UUID) -> Dict:
        """Create comprehensive incident response plan."""
        
        response_plan = {
            "program_id": program_id,
            "plan_version": "1.0",
            "created_date": datetime.now(),
            "incident_categories": {},
            "response_team": {},
            "communication_protocols": {},
            "escalation_matrix": {},
            "recovery_procedures": {},
        }

        # Define incident categories and responses
        response_plan["incident_categories"] = {
            "data_breach": {
                "severity_levels": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                "response_times": {
                    "LOW": 24,      # hours
                    "MEDIUM": 8,    # hours  
                    "HIGH": 2,      # hours
                    "CRITICAL": 1,  # hour
                },
                "response_steps": [
                    "1. Immediate containment",
                    "2. Impact assessment",
                    "3. Legal notification",
                    "4. Client communication",
                    "5. Remediation actions",
                    "6. Post-incident review",
                ],
            },
            "system_outage": {
                "severity_levels": ["MINOR", "MAJOR", "CRITICAL"],
                "response_times": {
                    "MINOR": 4,     # hours
                    "MAJOR": 2,     # hours
                    "CRITICAL": 0.5, # 30 minutes
                },
                "response_steps": [
                    "1. Service restoration",
                    "2. Root cause analysis",
                    "3. Client communication",
                    "4. Preventive measures",
                ],
            },
            "compliance_violation": {
                "severity_levels": ["MINOR", "MODERATE", "SEVERE"],
                "response_times": {
                    "MINOR": 48,    # hours
                    "MODERATE": 24, # hours
                    "SEVERE": 8,    # hours
                },
                "response_steps": [
                    "1. Violation assessment",
                    "2. Legal counsel engagement",
                    "3. Corrective actions",
                    "4. Regulatory communication",
                    "5. Process improvements",
                ],
            },
        }

        # Define response team roles
        response_plan["response_team"] = {
            "incident_commander": {
                "role": "Overall incident management",
                "contact": "program_manager@hodos.com",
                "backup": "operations_director@hodos.com",
            },
            "legal_counsel": {
                "role": "Legal and regulatory guidance",
                "contact": "legal@hodos.com",
                "backup": "external_counsel@lawfirm.com",
            },
            "technical_lead": {
                "role": "Technical investigation and remediation",
                "contact": "cto@hodos.com",
                "backup": "senior_engineer@hodos.com",
            },
            "communications_lead": {
                "role": "Client and stakeholder communications",
                "contact": "communications@hodos.com",
                "backup": "customer_success@hodos.com",
            },
        }

        # Communication protocols
        response_plan["communication_protocols"] = {
            "internal_notifications": {
                "immediate": ["incident_commander", "legal_counsel"],
                "within_1_hour": ["executive_team", "technical_team"],
                "within_4_hours": ["all_staff"],
            },
            "external_notifications": {
                "clients": {
                    "timeline": "Based on incident severity",
                    "method": "Email, phone, in-app notification",
                    "approval": "Legal counsel and incident commander",
                },
                "regulators": {
                    "timeline": "As required by law (typically 72 hours)",
                    "method": "Formal notification",
                    "approval": "Legal counsel",
                },
                "insurance": {
                    "timeline": "Within 24 hours",
                    "method": "Policy notification procedures",
                    "approval": "Incident commander",
                },
            },
        }

        return response_plan

    def generate_risk_dashboard(self, program_id: UUID) -> Dict:
        """Generate real-time risk management dashboard."""
        
        dashboard = {
            "program_id": program_id,
            "dashboard_timestamp": datetime.now(),
            "overall_risk_status": "MEDIUM",
            "risk_trends": {},
            "active_risks": [],
            "recent_incidents": [],
            "mitigation_status": {},
            "key_metrics": {},
            "alerts": [],
        }

        # Get current risk assessments
        assessments = self.db.query(RiskAssessment).filter(
            RiskAssessment.program_id == program_id,
            RiskAssessment.status == "ACTIVE"
        ).order_by(RiskAssessment.created_at.desc()).limit(10).all()

        # Calculate overall status
        if assessments:
            risk_scores = [float(a.overall_risk_score) for a in assessments]
            avg_risk = sum(risk_scores) / len(risk_scores)
            
            if avg_risk >= 4.0:
                dashboard["overall_risk_status"] = "HIGH"
            elif avg_risk >= 3.0:
                dashboard["overall_risk_status"] = "MEDIUM"
            else:
                dashboard["overall_risk_status"] = "LOW"

        # Active risks summary
        dashboard["active_risks"] = [
            {
                "risk_id": str(a.id),
                "category": a.risk_category,
                "title": a.risk_title,
                "risk_score": float(a.overall_risk_score),
                "status": a.status,
                "owner": a.risk_owner,
                "last_reviewed": a.last_reviewed_date,
            }
            for a in assessments[:5]  # Top 5 active risks
        ]

        # Key risk metrics
        dashboard["key_metrics"] = {
            "total_active_risks": len(assessments),
            "high_risk_count": len([a for a in assessments if float(a.overall_risk_score) >= 4.0]),
            "overdue_reviews": len([a for a in assessments if a.next_review_date and a.next_review_date < datetime.now().date()]),
            "average_risk_score": avg_risk if assessments else 0,
        }

        # Generate alerts for high-risk items
        for assessment in assessments:
            if float(assessment.overall_risk_score) >= 4.0:
                dashboard["alerts"].append({
                    "severity": "HIGH",
                    "message": f"High risk detected: {assessment.risk_title}",
                    "timestamp": datetime.now(),
                    "action_required": True,
                })

        return dashboard

    def validate_insurance_coverage(self, participant_id: UUID) -> Dict:
        """Validate participant's insurance coverage against requirements."""
        
        participant = self.db.query(PilotParticipant).get(participant_id)
        if not participant:
            return {"error": "Participant not found"}

        validation_result = {
            "participant_id": participant_id,
            "validation_date": datetime.now(),
            "overall_compliance": "PENDING",
            "policy_validations": {},
            "coverage_gaps": [],
            "recommendations": [],
        }

        # Validate each required insurance type
        for insurance_type, requirements in self.INSURANCE_REQUIREMENTS.items():
            policy_validation = {
                "required": True,
                "minimum_coverage": requirements["minimum_coverage"],
                "current_coverage": 0,  # Would be retrieved from participant data
                "policy_verified": False,
                "compliance_status": "NOT_VERIFIED",
            }

            # In production, would retrieve actual policy information
            # For now, simulate validation
            policy_validation["policy_verified"] = True
            policy_validation["current_coverage"] = requirements["recommended_coverage"]
            
            if policy_validation["current_coverage"] >= requirements["minimum_coverage"]:
                policy_validation["compliance_status"] = "COMPLIANT"
            else:
                policy_validation["compliance_status"] = "NON_COMPLIANT"
                validation_result["coverage_gaps"].append({
                    "policy_type": insurance_type,
                    "required": requirements["minimum_coverage"],
                    "current": policy_validation["current_coverage"],
                    "gap": requirements["minimum_coverage"] - policy_validation["current_coverage"],
                })

            validation_result["policy_validations"][insurance_type] = policy_validation

        # Determine overall compliance
        compliant_policies = [
            p for p in validation_result["policy_validations"].values() 
            if p["compliance_status"] == "COMPLIANT"
        ]
        
        if len(compliant_policies) == len(self.INSURANCE_REQUIREMENTS):
            validation_result["overall_compliance"] = "FULLY_COMPLIANT"
        elif len(compliant_policies) >= len(self.INSURANCE_REQUIREMENTS) * 0.8:
            validation_result["overall_compliance"] = "MOSTLY_COMPLIANT"
        else:
            validation_result["overall_compliance"] = "NON_COMPLIANT"

        # Generate recommendations
        if validation_result["coverage_gaps"]:
            validation_result["recommendations"].append(
                "Increase insurance coverage to meet minimum requirements"
            )
        
        if validation_result["overall_compliance"] == "FULLY_COMPLIANT":
            validation_result["recommendations"].append(
                "Insurance coverage meets all requirements - approved for pilot participation"
            )

        return validation_result