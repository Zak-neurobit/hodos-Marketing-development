"""Pilot Program Selection Service for HODOS Law Firm Validation Program.

Comprehensive selection framework for identifying and evaluating law firm participants
to ensure diverse, representative validation of HODOS platform capabilities.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from models.law_firm import FirmSize, LawFirm, PracticeArea
from models.pilot_program import (
    PilotParticipant,
    PilotProgram,
    SelectionCriteria,
    ParticipantStatus,
)


class LawFirmSelectionFramework:
    """Comprehensive framework for selecting diverse law firm pilot participants."""

    # Selection criteria weights and scoring
    DIVERSITY_CRITERIA = {
        "practice_area_diversity": {
            "weight": 0.25,
            "targets": {
                PracticeArea.PERSONAL_INJURY: 2,  # High-volume practice area
                PracticeArea.FAMILY_LAW: 1,
                PracticeArea.CRIMINAL_DEFENSE: 1,
                PracticeArea.IMMIGRATION: 1,
                PracticeArea.CORPORATE: 1,  # Different marketing needs
            }
        },
        "firm_size_diversity": {
            "weight": 0.20,
            "targets": {
                FirmSize.SOLO: 2,  # Solo practitioners
                FirmSize.SMALL: 2,  # 2-10 attorneys
                FirmSize.MEDIUM: 1,  # 11-50 attorneys
            }
        },
        "geographic_diversity": {
            "weight": 0.15,
            "targets": {
                "high_regulation": 2,  # CA, NY, FL - strict advertising rules
                "medium_regulation": 2,  # TX, IL, PA
                "low_regulation": 1,   # AZ, NV, UT - more permissive
            },
            "state_categories": {
                "high_regulation": ["CA", "NY", "FL", "NJ", "MA"],
                "medium_regulation": ["TX", "IL", "PA", "OH", "GA", "NC", "VA"],
                "low_regulation": ["AZ", "NV", "UT", "WY", "ID", "MT", "ND", "SD"],
            }
        },
        "marketing_maturity": {
            "weight": 0.15,
            "targets": {
                "beginner": 2,      # <$5K/month marketing spend
                "intermediate": 2,  # $5K-$25K/month
                "advanced": 1,      # >$25K/month
            }
        },
        "technology_adoption": {
            "weight": 0.10,
            "targets": {
                "early_adopter": 1,
                "mainstream": 3,
                "late_adopter": 1,
            }
        },
        "client_volume": {
            "weight": 0.15,
            "targets": {
                "high_volume": 2,    # >100 new clients/year
                "medium_volume": 2,  # 25-100 new clients/year
                "low_volume": 1,     # <25 new clients/year
            }
        }
    }

    # Qualification requirements (must meet to be eligible)
    MINIMUM_REQUIREMENTS = {
        "professional_liability_insurance": True,
        "active_bar_standing": True,
        "minimum_years_practice": 2,
        "marketing_budget_minimum": 2000,  # $2K/month minimum
        "technology_readiness": True,
        "compliance_history_clean": True,
    }

    # Risk factors that may disqualify or require additional scrutiny
    RISK_FACTORS = {
        "disciplinary_actions": {"weight": -50, "disqualifying": True},
        "malpractice_claims_recent": {"weight": -30, "disqualifying": False},
        "financial_instability": {"weight": -40, "disqualifying": True},
        "technology_resistance": {"weight": -20, "disqualifying": False},
        "unrealistic_expectations": {"weight": -25, "disqualifying": False},
        "insufficient_commitment": {"weight": -35, "disqualifying": True},
    }

    def __init__(self, db: Session):
        self.db = db

    def evaluate_applicant(self, law_firm: LawFirm, application_data: Dict) -> Dict:
        """Comprehensive evaluation of law firm applicant."""
        
        evaluation = {
            "firm_id": law_firm.id,
            "firm_name": law_firm.name,
            "evaluation_date": datetime.now(),
            "scores": {},
            "total_score": 0,
            "qualification_status": "PENDING",
            "diversity_contributions": {},
            "risk_assessment": {},
            "recommendations": [],
            "selection_priority": 0,
        }

        # 1. Check minimum qualifications
        qualification_result = self._check_minimum_qualifications(law_firm, application_data)
        evaluation["qualification_status"] = qualification_result["status"]
        evaluation["qualification_details"] = qualification_result["details"]
        
        if qualification_result["status"] == "DISQUALIFIED":
            evaluation["recommendations"].append("Does not meet minimum requirements")
            return evaluation

        # 2. Calculate diversity scores
        diversity_scores = self._calculate_diversity_scores(law_firm, application_data)
        evaluation["scores"]["diversity"] = diversity_scores
        evaluation["diversity_contributions"] = self._identify_diversity_contributions(
            law_firm, application_data
        )

        # 3. Assess strategic value
        strategic_score = self._calculate_strategic_value(law_firm, application_data)
        evaluation["scores"]["strategic_value"] = strategic_score

        # 4. Evaluate risk factors
        risk_assessment = self._assess_risk_factors(law_firm, application_data)
        evaluation["risk_assessment"] = risk_assessment
        evaluation["scores"]["risk_adjustment"] = risk_assessment["total_risk_score"]

        # 5. Calculate total score
        total_score = (
            diversity_scores["total_score"] + 
            strategic_score + 
            risk_assessment["total_risk_score"]
        )
        evaluation["total_score"] = total_score

        # 6. Generate recommendations
        evaluation["recommendations"] = self._generate_recommendations(evaluation)
        evaluation["selection_priority"] = self._calculate_selection_priority(evaluation)

        return evaluation

    def _check_minimum_qualifications(self, law_firm: LawFirm, application_data: Dict) -> Dict:
        """Check if firm meets minimum requirements for pilot participation."""
        
        details = {}
        disqualifications = []

        # Professional liability insurance
        insurance_coverage = application_data.get("professional_liability_coverage", 0)
        details["insurance_coverage"] = insurance_coverage
        if insurance_coverage < 1000000:  # $1M minimum
            disqualifications.append("Insufficient professional liability coverage")

        # Active bar standing
        bar_status = application_data.get("bar_standing_verified", False)
        details["bar_standing"] = bar_status
        if not bar_status:
            disqualifications.append("Bar standing not verified")

        # Years in practice
        years_practice = application_data.get("years_in_practice", 0)
        details["years_practice"] = years_practice
        if years_practice < self.MINIMUM_REQUIREMENTS["minimum_years_practice"]:
            disqualifications.append("Insufficient years in practice")

        # Marketing budget
        monthly_marketing_budget = application_data.get("monthly_marketing_budget", 0)
        details["monthly_marketing_budget"] = monthly_marketing_budget
        if monthly_marketing_budget < self.MINIMUM_REQUIREMENTS["marketing_budget_minimum"]:
            disqualifications.append("Insufficient marketing budget commitment")

        # Technology readiness
        tech_score = application_data.get("technology_readiness_score", 0)
        details["technology_readiness"] = tech_score
        if tech_score < 6:  # 6/10 minimum
            disqualifications.append("Insufficient technology readiness")

        # Clean compliance history
        compliance_issues = application_data.get("compliance_issues_count", 0)
        details["compliance_issues"] = compliance_issues
        if compliance_issues > 0:
            disqualifications.append("History of compliance issues")

        status = "QUALIFIED" if not disqualifications else "DISQUALIFIED"
        
        return {
            "status": status,
            "details": details,
            "disqualifications": disqualifications,
        }

    def _calculate_diversity_scores(self, law_firm: LawFirm, application_data: Dict) -> Dict:
        """Calculate scores based on diversity contribution."""
        
        scores = {}
        total_weighted_score = 0

        # Practice area diversity
        primary_practice = application_data.get("primary_practice_area")
        practice_score = self._score_practice_area_diversity(primary_practice)
        scores["practice_area"] = practice_score
        total_weighted_score += practice_score * self.DIVERSITY_CRITERIA["practice_area_diversity"]["weight"]

        # Firm size diversity  
        size_score = self._score_firm_size_diversity(law_firm.size)
        scores["firm_size"] = size_score
        total_weighted_score += size_score * self.DIVERSITY_CRITERIA["firm_size_diversity"]["weight"]

        # Geographic diversity
        state = application_data.get("primary_state")
        geo_score = self._score_geographic_diversity(state)
        scores["geographic"] = geo_score
        total_weighted_score += geo_score * self.DIVERSITY_CRITERIA["geographic_diversity"]["weight"]

        # Marketing maturity
        marketing_spend = application_data.get("monthly_marketing_budget", 0)
        maturity_score = self._score_marketing_maturity(marketing_spend)
        scores["marketing_maturity"] = maturity_score
        total_weighted_score += maturity_score * self.DIVERSITY_CRITERIA["marketing_maturity"]["weight"]

        # Technology adoption
        tech_score = application_data.get("technology_adoption_level", "mainstream")
        tech_diversity_score = self._score_technology_diversity(tech_score)
        scores["technology"] = tech_diversity_score
        total_weighted_score += tech_diversity_score * self.DIVERSITY_CRITERIA["technology_adoption"]["weight"]

        # Client volume diversity
        annual_clients = application_data.get("annual_new_clients", 0)
        volume_score = self._score_client_volume_diversity(annual_clients)
        scores["client_volume"] = volume_score
        total_weighted_score += volume_score * self.DIVERSITY_CRITERIA["client_volume"]["weight"]

        return {
            "individual_scores": scores,
            "total_score": total_weighted_score,
            "max_possible": 100,
        }

    def _score_practice_area_diversity(self, practice_area: str) -> float:
        """Score based on practice area diversity needs."""
        targets = self.DIVERSITY_CRITERIA["practice_area_diversity"]["targets"]
        
        # Get current program participants by practice area
        current_counts = self._get_current_practice_area_counts()
        
        if practice_area in targets:
            target_count = targets[practice_area]
            current_count = current_counts.get(practice_area, 0)
            
            if current_count < target_count:
                # Higher score for underrepresented areas
                shortage = target_count - current_count
                return min(100, 60 + (shortage * 20))
            else:
                # Lower score for overrepresented areas
                return 30
        
        return 40  # Average score for other practice areas

    def _score_firm_size_diversity(self, firm_size: FirmSize) -> float:
        """Score based on firm size diversity needs."""
        targets = self.DIVERSITY_CRITERIA["firm_size_diversity"]["targets"]
        current_counts = self._get_current_firm_size_counts()
        
        if firm_size in targets:
            target_count = targets[firm_size]
            current_count = current_counts.get(firm_size, 0)
            
            if current_count < target_count:
                shortage = target_count - current_count
                return min(100, 70 + (shortage * 15))
            else:
                return 40
        
        return 20  # Lower score for large firms (not target demographic)

    def _score_geographic_diversity(self, state: str) -> float:
        """Score based on geographic and regulatory diversity."""
        state_categories = self.DIVERSITY_CRITERIA["geographic_diversity"]["state_categories"]
        current_counts = self._get_current_geographic_counts()
        
        # Determine regulation category
        regulation_category = None
        for category, states in state_categories.items():
            if state in states:
                regulation_category = category
                break
        
        if regulation_category:
            targets = self.DIVERSITY_CRITERIA["geographic_diversity"]["targets"]
            target_count = targets[regulation_category]
            current_count = current_counts.get(regulation_category, 0)
            
            if current_count < target_count:
                shortage = target_count - current_count
                return min(100, 60 + (shortage * 20))
            else:
                return 35
        
        return 50  # Average score for other states

    def _score_marketing_maturity(self, monthly_spend: float) -> float:
        """Score based on marketing maturity diversity."""
        if monthly_spend < 5000:
            category = "beginner"
        elif monthly_spend <= 25000:
            category = "intermediate"
        else:
            category = "advanced"
        
        targets = self.DIVERSITY_CRITERIA["marketing_maturity"]["targets"]
        current_counts = self._get_current_marketing_maturity_counts()
        
        target_count = targets[category]
        current_count = current_counts.get(category, 0)
        
        if current_count < target_count:
            shortage = target_count - current_count
            return min(100, 65 + (shortage * 17.5))
        else:
            return 45

    def _score_technology_diversity(self, tech_level: str) -> float:
        """Score based on technology adoption diversity."""
        targets = self.DIVERSITY_CRITERIA["technology_adoption"]["targets"]
        current_counts = self._get_current_technology_counts()
        
        if tech_level in targets:
            target_count = targets[tech_level]
            current_count = current_counts.get(tech_level, 0)
            
            if current_count < target_count:
                shortage = target_count - current_count
                return min(100, 60 + (shortage * 20))
            else:
                return 40
        
        return 30

    def _score_client_volume_diversity(self, annual_clients: int) -> float:
        """Score based on client volume diversity."""
        if annual_clients > 100:
            category = "high_volume"
        elif annual_clients >= 25:
            category = "medium_volume"
        else:
            category = "low_volume"
        
        targets = self.DIVERSITY_CRITERIA["client_volume"]["targets"]
        current_counts = self._get_current_client_volume_counts()
        
        target_count = targets[category]
        current_count = current_counts.get(category, 0)
        
        if current_count < target_count:
            shortage = target_count - current_count
            return min(100, 65 + (shortage * 17.5))
        else:
            return 45

    def _calculate_strategic_value(self, law_firm: LawFirm, application_data: Dict) -> float:
        """Calculate strategic value score for pilot program."""
        
        score = 0
        
        # Market influence and referral potential
        referral_network_size = application_data.get("referral_network_size", 0)
        if referral_network_size > 50:
            score += 15
        elif referral_network_size > 20:
            score += 10
        elif referral_network_size > 5:
            score += 5
        
        # Innovation willingness
        innovation_score = application_data.get("innovation_willingness", 5)  # 1-10 scale
        score += innovation_score * 2  # Up to 20 points
        
        # Feedback quality potential
        feedback_history = application_data.get("detailed_feedback_history", False)
        if feedback_history:
            score += 10
        
        # Case complexity (good for stress testing)
        case_complexity = application_data.get("average_case_complexity", "medium")
        if case_complexity == "complex":
            score += 15
        elif case_complexity == "medium":
            score += 10
        else:
            score += 5
        
        # Marketing sophistication (helps validate advanced features)
        marketing_channels = len(application_data.get("current_marketing_channels", []))
        if marketing_channels >= 5:
            score += 10
        elif marketing_channels >= 3:
            score += 7
        elif marketing_channels >= 1:
            score += 3
        
        # Growth trajectory
        growth_rate = application_data.get("annual_growth_rate", 0)
        if growth_rate > 20:
            score += 10
        elif growth_rate > 10:
            score += 7
        elif growth_rate > 0:
            score += 3
        
        return min(100, score)

    def _assess_risk_factors(self, law_firm: LawFirm, application_data: Dict) -> Dict:
        """Assess risk factors that could impact pilot success."""
        
        risk_scores = {}
        total_risk_score = 0
        risk_flags = []
        
        # Disciplinary actions
        disciplinary_actions = application_data.get("disciplinary_actions", 0)
        if disciplinary_actions > 0:
            risk_scores["disciplinary_actions"] = self.RISK_FACTORS["disciplinary_actions"]["weight"]
            risk_flags.append("History of disciplinary actions")
        
        # Recent malpractice claims
        malpractice_claims = application_data.get("malpractice_claims_last_3_years", 0)
        if malpractice_claims > 2:
            risk_scores["malpractice_claims"] = self.RISK_FACTORS["malpractice_claims_recent"]["weight"]
            risk_flags.append("Multiple recent malpractice claims")
        
        # Financial stability
        financial_score = application_data.get("financial_stability_score", 8)  # 1-10 scale
        if financial_score < 5:
            risk_scores["financial_instability"] = self.RISK_FACTORS["financial_instability"]["weight"]
            risk_flags.append("Financial instability indicators")
        
        # Technology resistance
        tech_comfort = application_data.get("technology_comfort_level", 7)  # 1-10 scale
        if tech_comfort < 4:
            risk_scores["technology_resistance"] = self.RISK_FACTORS["technology_resistance"]["weight"]
            risk_flags.append("Low technology comfort level")
        
        # Unrealistic expectations
        expectation_score = application_data.get("realistic_expectations_score", 7)
        if expectation_score < 5:
            risk_scores["unrealistic_expectations"] = self.RISK_FACTORS["unrealistic_expectations"]["weight"]
            risk_flags.append("Potentially unrealistic expectations")
        
        # Commitment level
        commitment_indicators = application_data.get("commitment_score", 8)
        if commitment_indicators < 6:
            risk_scores["insufficient_commitment"] = self.RISK_FACTORS["insufficient_commitment"]["weight"]
            risk_flags.append("Insufficient commitment indicators")
        
        total_risk_score = sum(risk_scores.values())
        
        # Check for disqualifying factors
        disqualifying_risks = []
        for risk, score in risk_scores.items():
            if self.RISK_FACTORS[risk]["disqualifying"]:
                disqualifying_risks.append(risk)
        
        return {
            "individual_risk_scores": risk_scores,
            "total_risk_score": total_risk_score,
            "risk_flags": risk_flags,
            "disqualifying_risks": disqualifying_risks,
            "risk_level": self._categorize_risk_level(total_risk_score),
        }

    def _categorize_risk_level(self, total_risk_score: float) -> str:
        """Categorize overall risk level."""
        if total_risk_score >= -20:
            return "LOW"
        elif total_risk_score >= -50:
            return "MEDIUM"
        elif total_risk_score >= -80:
            return "HIGH"
        else:
            return "CRITICAL"

    def _generate_recommendations(self, evaluation: Dict) -> List[str]:
        """Generate selection recommendations based on evaluation."""
        
        recommendations = []
        total_score = evaluation["total_score"]
        risk_assessment = evaluation["risk_assessment"]
        
        # Score-based recommendations
        if total_score >= 80:
            recommendations.append("STRONGLY RECOMMEND - High value candidate")
        elif total_score >= 60:
            recommendations.append("RECOMMEND - Good candidate with valuable contributions")
        elif total_score >= 40:
            recommendations.append("CONDITIONAL - Consider if diversity needs met")
        else:
            recommendations.append("NOT RECOMMENDED - Low overall value")
        
        # Risk-based recommendations
        if risk_assessment["disqualifying_risks"]:
            recommendations.append("DISQUALIFY - Contains disqualifying risk factors")
        elif risk_assessment["risk_level"] == "HIGH":
            recommendations.append("CAUTION - High risk, requires additional oversight")
        elif risk_assessment["risk_level"] == "MEDIUM":
            recommendations.append("MONITOR - Medium risk, standard monitoring")
        
        # Diversity-specific recommendations
        diversity_score = evaluation["scores"]["diversity"]["total_score"]
        if diversity_score >= 70:
            recommendations.append("HIGH DIVERSITY VALUE - Fills important gaps")
        elif diversity_score <= 30:
            recommendations.append("LOW DIVERSITY VALUE - Redundant with current mix")
        
        return recommendations

    def _calculate_selection_priority(self, evaluation: Dict) -> int:
        """Calculate selection priority (1-100, higher is better)."""
        
        base_score = evaluation["total_score"]
        diversity_bonus = max(0, evaluation["scores"]["diversity"]["total_score"] - 50)
        risk_penalty = abs(min(0, evaluation["risk_assessment"]["total_risk_score"])) / 2
        
        priority = base_score + diversity_bonus - risk_penalty
        
        # Boost for high-value diversity contributions
        if evaluation["scores"]["diversity"]["total_score"] >= 80:
            priority += 15
        
        return int(max(1, min(100, priority)))

    # Helper methods for getting current participant distributions
    def _get_current_practice_area_counts(self) -> Dict:
        """Get current practice area distribution."""
        # This would query current pilot participants
        # For now, return empty dict (assuming this is first pilot)
        return {}

    def _get_current_firm_size_counts(self) -> Dict:
        """Get current firm size distribution."""
        return {}

    def _get_current_geographic_counts(self) -> Dict:
        """Get current geographic distribution."""
        return {}

    def _get_current_marketing_maturity_counts(self) -> Dict:
        """Get current marketing maturity distribution."""
        return {}

    def _get_current_technology_counts(self) -> Dict:
        """Get current technology adoption distribution."""
        return {}

    def _get_current_client_volume_counts(self) -> Dict:
        """Get current client volume distribution."""
        return {}

    def select_participants(self, program_id: UUID, max_participants: int = 5) -> List[Dict]:
        """Select optimal mix of participants for pilot program."""
        
        # Get all qualified applicants
        qualified_applicants = self.db.query(PilotParticipant).filter(
            and_(
                PilotParticipant.program_id == program_id,
                PilotParticipant.status == ParticipantStatus.APPLIED,
            )
        ).all()

        # Evaluate all applicants
        evaluations = []
        for participant in qualified_applicants:
            law_firm = self.db.query(LawFirm).get(participant.law_firm_id)
            # In real implementation, get application_data from participant record
            application_data = {}  # Would be populated from participant data
            
            evaluation = self.evaluate_applicant(law_firm, application_data)
            evaluation["participant_id"] = participant.id
            evaluations.append(evaluation)

        # Select optimal combination
        selected = self._optimize_participant_selection(evaluations, max_participants)
        
        return selected

    def _optimize_participant_selection(self, evaluations: List[Dict], max_participants: int) -> List[Dict]:
        """Optimize participant selection for maximum diversity and value."""
        
        # Sort by selection priority
        evaluations.sort(key=lambda x: x["selection_priority"], reverse=True)
        
        selected = []
        diversity_tracker = {
            "practice_areas": {},
            "firm_sizes": {},
            "geographic_regions": {},
            "marketing_maturity": {},
        }
        
        # Greedy selection with diversity constraints
        for evaluation in evaluations:
            if len(selected) >= max_participants:
                break
                
            # Check if this adds meaningful diversity or is high value
            adds_diversity = self._check_diversity_addition(evaluation, diversity_tracker)
            is_high_value = evaluation["total_score"] >= 70
            
            if adds_diversity or is_high_value or len(selected) < 3:  # Ensure minimum
                selected.append(evaluation)
                self._update_diversity_tracker(evaluation, diversity_tracker)
        
        return selected

    def _check_diversity_addition(self, evaluation: Dict, diversity_tracker: Dict) -> bool:
        """Check if candidate adds meaningful diversity."""
        # Implementation would check if candidate fills gaps in current selection
        return True  # Simplified for this example

    def _update_diversity_tracker(self, evaluation: Dict, diversity_tracker: Dict):
        """Update diversity tracking after selection."""
        # Implementation would update counters based on selected candidate
        pass

    def generate_selection_report(self, program_id: UUID) -> Dict:
        """Generate comprehensive selection process report."""
        
        program = self.db.query(PilotProgram).get(program_id)
        
        report = {
            "program_id": program_id,
            "program_name": program.name,
            "generation_date": datetime.now(),
            "selection_summary": {},
            "diversity_analysis": {},
            "risk_analysis": {},
            "recommendations": [],
        }

        # Get all participants and their evaluations
        participants = self.db.query(PilotParticipant).filter(
            PilotParticipant.program_id == program_id
        ).all()

        # Analyze selection results
        report["selection_summary"] = {
            "total_applications": len([p for p in participants if p.status == ParticipantStatus.APPLIED]),
            "total_accepted": len([p for p in participants if p.status == ParticipantStatus.ACCEPTED]),
            "total_rejected": len([p for p in participants if p.status == ParticipantStatus.REJECTED]),
            "selection_rate": 0,  # Calculate based on above
        }

        # Diversity analysis of selected participants
        selected_participants = [p for p in participants if p.status == ParticipantStatus.ACCEPTED]
        report["diversity_analysis"] = self._analyze_selection_diversity(selected_participants)

        # Risk analysis
        report["risk_analysis"] = self._analyze_selection_risks(selected_participants)

        # Strategic recommendations
        report["recommendations"] = self._generate_selection_recommendations(report)

        return report

    def _analyze_selection_diversity(self, participants: List[PilotParticipant]) -> Dict:
        """Analyze diversity of selected participants."""
        
        analysis = {
            "practice_area_distribution": {},
            "firm_size_distribution": {},
            "geographic_distribution": {},
            "marketing_maturity_distribution": {},
            "diversity_score": 0,
        }

        # Calculate distributions
        for participant in participants:
            law_firm = self.db.query(LawFirm).get(participant.law_firm_id)
            
            # Practice area
            if participant.primary_practice_area:
                analysis["practice_area_distribution"][participant.primary_practice_area] = (
                    analysis["practice_area_distribution"].get(participant.primary_practice_area, 0) + 1
                )
            
            # Firm size
            if law_firm.size:
                analysis["firm_size_distribution"][law_firm.size.value] = (
                    analysis["firm_size_distribution"].get(law_firm.size.value, 0) + 1
                )
            
            # Geographic
            if participant.geographic_region:
                analysis["geographic_distribution"][participant.geographic_region] = (
                    analysis["geographic_distribution"].get(participant.geographic_region, 0) + 1
                )

        # Calculate diversity score (higher is more diverse)
        diversity_score = 0
        total_categories = 4
        
        for distribution in [
            analysis["practice_area_distribution"],
            analysis["firm_size_distribution"], 
            analysis["geographic_distribution"],
            analysis["marketing_maturity_distribution"]
        ]:
            if distribution:
                # Higher entropy = more diverse
                entropy = self._calculate_entropy(list(distribution.values()))
                diversity_score += entropy
        
        analysis["diversity_score"] = diversity_score / total_categories * 100

        return analysis

    def _calculate_entropy(self, values: List[int]) -> float:
        """Calculate entropy as measure of diversity."""
        import math
        
        total = sum(values)
        if total == 0:
            return 0
        
        entropy = 0
        for value in values:
            if value > 0:
                p = value / total
                entropy -= p * math.log2(p)
        
        return entropy

    def _analyze_selection_risks(self, participants: List[PilotParticipant]) -> Dict:
        """Analyze risks of selected participant mix."""
        
        analysis = {
            "overall_risk_level": "MEDIUM",
            "high_risk_participants": 0,
            "risk_mitigation_needed": [],
            "monitoring_recommendations": [],
        }

        high_risk_count = 0
        for participant in participants:
            # In real implementation, would get risk assessment from evaluation
            # For now, assume medium risk
            pass

        analysis["high_risk_participants"] = high_risk_count
        
        if high_risk_count > 2:
            analysis["overall_risk_level"] = "HIGH"
            analysis["risk_mitigation_needed"].append("Additional support resources")
            analysis["monitoring_recommendations"].append("Weekly check-ins for high-risk participants")
        
        return analysis

    def _generate_selection_recommendations(self, report: Dict) -> List[str]:
        """Generate recommendations based on selection analysis."""
        
        recommendations = []
        
        diversity_score = report["diversity_analysis"]["diversity_score"]
        if diversity_score < 60:
            recommendations.append("Consider additional recruitment to improve diversity")
        
        risk_level = report["risk_analysis"]["overall_risk_level"]
        if risk_level == "HIGH":
            recommendations.append("Implement enhanced monitoring and support protocols")
        
        selection_rate = report["selection_summary"]["selection_rate"]
        if selection_rate < 0.2:  # Less than 20%
            recommendations.append("Review selection criteria - may be too restrictive")
        elif selection_rate > 0.8:  # More than 80%
            recommendations.append("Consider raising standards for better candidate quality")
        
        return recommendations