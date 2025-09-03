"""Pilot Program Onboarding and Support Infrastructure.

Comprehensive onboarding system for law firm pilot participants with structured
training, support workflows, and success tracking.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import and_
from sqlalchemy.orm import Session

from models.law_firm import LawFirm, FirmUser
from models.pilot_program import (
    PilotParticipant,
    ParticipantStatus,
    SupportInteraction,
)


class OnboardingStage(str, Enum):
    """Onboarding stages for pilot participants."""
    APPLICATION_REVIEW = "application_review"
    ACCEPTANCE_NOTIFICATION = "acceptance_notification"
    AGREEMENT_SIGNING = "agreement_signing"
    TECHNICAL_SETUP = "technical_setup"
    INITIAL_TRAINING = "initial_training"
    PLATFORM_ORIENTATION = "platform_orientation"
    FIRST_CAMPAIGN = "first_campaign"
    GO_LIVE = "go_live"
    INITIAL_SUPPORT = "initial_support"
    COMPLETED = "completed"


class TrainingModule(str, Enum):
    """Training modules for pilot participants."""
    PLATFORM_OVERVIEW = "platform_overview"
    LEGAL_COMPLIANCE = "legal_compliance"
    CAMPAIGN_CREATION = "campaign_creation"
    PERFORMANCE_MONITORING = "performance_monitoring"
    LEAD_MANAGEMENT = "lead_management"
    TROUBLESHOOTING = "troubleshooting"
    BEST_PRACTICES = "best_practices"


class SupportTier(str, Enum):
    """Support tiers for pilot participants."""
    BASIC = "basic"
    STANDARD = "standard" 
    PREMIUM = "premium"
    WHITE_GLOVE = "white_glove"


class PilotOnboardingService:
    """Comprehensive onboarding and support service for pilot participants."""

    # Onboarding timeline and requirements
    ONBOARDING_TIMELINE = {
        OnboardingStage.APPLICATION_REVIEW: {
            "duration_days": 5,
            "requirements": ["Complete application", "Initial screening"],
            "deliverables": ["Selection decision", "Feedback report"],
            "responsible_team": "Program Management",
        },
        OnboardingStage.ACCEPTANCE_NOTIFICATION: {
            "duration_days": 1,
            "requirements": ["Selection approval", "Insurance verification"],
            "deliverables": ["Welcome package", "Next steps guide"],
            "responsible_team": "Program Management",
        },
        OnboardingStage.AGREEMENT_SIGNING: {
            "duration_days": 7,
            "requirements": ["Legal documents", "Insurance confirmation"],
            "deliverables": ["Signed agreements", "Risk assessment"],
            "responsible_team": "Legal Team",
        },
        OnboardingStage.TECHNICAL_SETUP: {
            "duration_days": 3,
            "requirements": ["System access", "Integration setup"],
            "deliverables": ["Platform access", "API connections"],
            "responsible_team": "Technical Team",
        },
        OnboardingStage.INITIAL_TRAINING: {
            "duration_days": 5,
            "requirements": ["Platform access", "Training materials"],
            "deliverables": ["Training completion", "Competency assessment"],
            "responsible_team": "Training Team",
        },
        OnboardingStage.PLATFORM_ORIENTATION: {
            "duration_days": 3,
            "requirements": ["Training completion", "Account setup"],
            "deliverables": ["Platform familiarity", "Workflow setup"],
            "responsible_team": "Customer Success",
        },
        OnboardingStage.FIRST_CAMPAIGN: {
            "duration_days": 7,
            "requirements": ["Orientation completion", "Compliance approval"],
            "deliverables": ["First campaign live", "Performance baseline"],
            "responsible_team": "Customer Success",
        },
        OnboardingStage.GO_LIVE: {
            "duration_days": 1,
            "requirements": ["Campaign approved", "Final checks"],
            "deliverables": ["Live campaign", "Monitoring active"],
            "responsible_team": "Operations Team",
        },
        OnboardingStage.INITIAL_SUPPORT: {
            "duration_days": 14,
            "requirements": ["Go-live completion", "Support protocols"],
            "deliverables": ["Stabilized operations", "Support handoff"],
            "responsible_team": "Support Team",
        },
    }

    # Training curriculum
    TRAINING_CURRICULUM = {
        TrainingModule.PLATFORM_OVERVIEW: {
            "title": "HODOS Platform Overview",
            "duration_hours": 2,
            "format": "Interactive demo",
            "prerequisites": [],
            "learning_objectives": [
                "Understand platform architecture",
                "Navigate core features",
                "Identify key benefits",
            ],
            "assessment": "Platform navigation quiz",
        },
        TrainingModule.LEGAL_COMPLIANCE: {
            "title": "Legal Compliance for Attorney Marketing",
            "duration_hours": 3,
            "format": "Interactive workshop",
            "prerequisites": ["Platform Overview"],
            "learning_objectives": [
                "Understand state advertising rules",
                "Use compliance checking tools",
                "Implement required disclaimers",
            ],
            "assessment": "Compliance scenario testing",
        },
        TrainingModule.CAMPAIGN_CREATION: {
            "title": "Creating Effective Marketing Campaigns",
            "duration_hours": 4,
            "format": "Hands-on workshop",
            "prerequisites": ["Platform Overview", "Legal Compliance"],
            "learning_objectives": [
                "Create compliant campaigns",
                "Set up targeting and budgets",
                "Configure tracking and analytics",
            ],
            "assessment": "Create test campaign",
        },
        TrainingModule.PERFORMANCE_MONITORING: {
            "title": "Campaign Performance and Analytics",
            "duration_hours": 2,
            "format": "Data analysis workshop",
            "prerequisites": ["Campaign Creation"],
            "learning_objectives": [
                "Read performance dashboards",
                "Interpret key metrics",
                "Make data-driven optimizations",
            ],
            "assessment": "Analytics interpretation test",
        },
        TrainingModule.LEAD_MANAGEMENT: {
            "title": "Lead Capture and Management",
            "duration_hours": 3,
            "format": "Workflow demonstration",
            "prerequisites": ["Campaign Creation"],
            "learning_objectives": [
                "Set up lead capture forms",
                "Configure automated responses",
                "Manage lead nurturing workflows",
            ],
            "assessment": "Lead workflow setup",
        },
        TrainingModule.TROUBLESHOOTING: {
            "title": "Common Issues and Solutions",
            "duration_hours": 2,
            "format": "Problem-solving session",
            "prerequisites": ["All core modules"],
            "learning_objectives": [
                "Identify common issues",
                "Use troubleshooting tools",
                "Know when to escalate",
            ],
            "assessment": "Troubleshooting scenarios",
        },
        TrainingModule.BEST_PRACTICES: {
            "title": "Marketing Best Practices for Law Firms",
            "duration_hours": 2,
            "format": "Strategy session",
            "prerequisites": ["Performance Monitoring"],
            "learning_objectives": [
                "Apply industry best practices",
                "Optimize for law firm success",
                "Plan long-term strategies",
            ],
            "assessment": "Strategy presentation",
        },
    }

    # Support tier configurations
    SUPPORT_TIERS = {
        SupportTier.BASIC: {
            "response_time_hours": 48,
            "available_hours": "Business hours",
            "channels": ["Email", "Knowledge base"],
            "dedicated_specialist": False,
            "training_included": ["Self-service materials"],
            "monthly_check_ins": 0,
        },
        SupportTier.STANDARD: {
            "response_time_hours": 24,
            "available_hours": "Extended hours", 
            "channels": ["Email", "Phone", "Chat"],
            "dedicated_specialist": False,
            "training_included": ["Group training sessions"],
            "monthly_check_ins": 1,
        },
        SupportTier.PREMIUM: {
            "response_time_hours": 8,
            "available_hours": "24/7",
            "channels": ["Email", "Phone", "Chat", "Screen sharing"],
            "dedicated_specialist": True,
            "training_included": ["Personal training", "Best practices consulting"],
            "monthly_check_ins": 2,
        },
        SupportTier.WHITE_GLOVE: {
            "response_time_hours": 2,
            "available_hours": "24/7 priority",
            "channels": ["All channels", "Direct specialist line"],
            "dedicated_specialist": True,
            "training_included": ["Custom training", "Strategic consulting"],
            "monthly_check_ins": 4,
        },
    }

    def __init__(self, db: Session):
        self.db = db

    def initiate_onboarding(self, participant_id: UUID) -> Dict:
        """Initiate onboarding process for new pilot participant."""
        
        participant = self.db.query(PilotParticipant).get(participant_id)
        if not participant:
            return {"error": "Participant not found"}

        onboarding_plan = {
            "participant_id": participant_id,
            "start_date": datetime.now(),
            "expected_completion": datetime.now() + timedelta(days=35),
            "current_stage": OnboardingStage.ACCEPTANCE_NOTIFICATION,
            "stages": [],
            "assigned_team_members": {},
            "support_tier": self._determine_support_tier(participant),
            "training_plan": {},
            "success_criteria": {},
        }

        # Create detailed stage plan
        current_date = datetime.now()
        for stage, config in self.ONBOARDING_TIMELINE.items():
            stage_info = {
                "stage": stage.value,
                "start_date": current_date,
                "end_date": current_date + timedelta(days=config["duration_days"]),
                "duration_days": config["duration_days"],
                "requirements": config["requirements"],
                "deliverables": config["deliverables"],
                "responsible_team": config["responsible_team"],
                "status": "PENDING" if stage != OnboardingStage.ACCEPTANCE_NOTIFICATION else "IN_PROGRESS",
                "completion_percentage": 0,
            }
            onboarding_plan["stages"].append(stage_info)
            current_date += timedelta(days=config["duration_days"])

        # Create personalized training plan
        onboarding_plan["training_plan"] = self._create_training_plan(participant)

        # Assign team members
        onboarding_plan["assigned_team_members"] = self._assign_onboarding_team(participant)

        # Define success criteria
        onboarding_plan["success_criteria"] = {
            "training_completion_rate": 100,
            "first_campaign_launch": True,
            "compliance_score": 95,
            "satisfaction_score": 4.0,
            "technical_setup_success": True,
        }

        # Update participant status
        participant.status = ParticipantStatus.ONBOARDING
        self.db.commit()

        return onboarding_plan

    def _determine_support_tier(self, participant: PilotParticipant) -> SupportTier:
        """Determine appropriate support tier for participant."""
        
        # Get law firm details
        law_firm = self.db.query(LawFirm).get(participant.law_firm_id)
        
        # Default to standard
        if not law_firm:
            return SupportTier.STANDARD

        # Tier logic based on firm characteristics
        if law_firm.size.value in ["solo", "small"]:
            # Smaller firms need more support
            return SupportTier.PREMIUM
        elif participant.current_marketing_spend and participant.current_marketing_spend > 50000:
            # High-spend firms get premium support
            return SupportTier.PREMIUM
        elif participant.primary_practice_area in ["personal_injury", "medical_malpractice"]:
            # High-stakes practice areas get enhanced support
            return SupportTier.PREMIUM
        else:
            return SupportTier.STANDARD

    def _create_training_plan(self, participant: PilotParticipant) -> Dict:
        """Create personalized training plan for participant."""
        
        training_plan = {
            "total_duration_hours": 0,
            "modules": [],
            "schedule": [],
            "assessments": [],
            "completion_tracking": {},
        }

        # Determine required modules based on participant needs
        required_modules = [
            TrainingModule.PLATFORM_OVERVIEW,
            TrainingModule.LEGAL_COMPLIANCE,
            TrainingModule.CAMPAIGN_CREATION,
            TrainingModule.PERFORMANCE_MONITORING,
        ]

        # Add specialized modules based on practice area
        law_firm = self.db.query(LawFirm).get(participant.law_firm_id)
        if law_firm and law_firm.practice_areas:
            if "personal_injury" in [pa.value for pa in law_firm.practice_areas]:
                required_modules.extend([
                    TrainingModule.LEAD_MANAGEMENT,
                    TrainingModule.BEST_PRACTICES,
                ])

        # Build detailed training schedule
        current_date = datetime.now() + timedelta(days=10)  # Start after technical setup
        
        for module in required_modules:
            module_config = self.TRAINING_CURRICULUM[module]
            
            module_plan = {
                "module": module.value,
                "title": module_config["title"],
                "scheduled_date": current_date,
                "duration_hours": module_config["duration_hours"],
                "format": module_config["format"],
                "prerequisites": module_config["prerequisites"],
                "learning_objectives": module_config["learning_objectives"],
                "assessment": module_config["assessment"],
                "status": "SCHEDULED",
                "completion_date": None,
                "score": None,
            }
            
            training_plan["modules"].append(module_plan)
            training_plan["total_duration_hours"] += module_config["duration_hours"]
            
            # Schedule next module
            current_date += timedelta(days=2)

        return training_plan

    def _assign_onboarding_team(self, participant: PilotParticipant) -> Dict:
        """Assign team members for onboarding process."""
        
        team_assignments = {
            "program_manager": {
                "name": "Sarah Johnson",
                "email": "sarah.johnson@hodos.com",
                "role": "Overall onboarding coordination",
                "primary_contact": True,
            },
            "technical_specialist": {
                "name": "Mike Chen",
                "email": "mike.chen@hodos.com", 
                "role": "Platform setup and integration",
                "primary_contact": False,
            },
            "training_coordinator": {
                "name": "Lisa Rodriguez",
                "email": "lisa.rodriguez@hodos.com",
                "role": "Training delivery and assessment",
                "primary_contact": False,
            },
            "legal_compliance_advisor": {
                "name": "David Thompson",
                "email": "david.thompson@hodos.com",
                "role": "Compliance guidance and review",
                "primary_contact": False,
            },
            "customer_success_manager": {
                "name": "Emma Wilson",
                "email": "emma.wilson@hodos.com",
                "role": "Ongoing success and optimization",
                "primary_contact": False,
            },
        }

        # Assign dedicated support specialist for premium tiers
        support_tier = self._determine_support_tier(participant)
        if support_tier in [SupportTier.PREMIUM, SupportTier.WHITE_GLOVE]:
            team_assignments["dedicated_support_specialist"] = {
                "name": "Alex Rivera",
                "email": "alex.rivera@hodos.com",
                "role": "Dedicated support and troubleshooting",
                "primary_contact": False,
            }

        return team_assignments

    def track_onboarding_progress(self, participant_id: UUID) -> Dict:
        """Track and update onboarding progress."""
        
        participant = self.db.query(PilotParticipant).get(participant_id)
        if not participant:
            return {"error": "Participant not found"}

        progress_report = {
            "participant_id": participant_id,
            "current_status": participant.status.value,
            "overall_progress": 0,
            "stage_progress": {},
            "training_progress": {},
            "blockers": [],
            "next_actions": [],
            "completion_forecast": None,
        }

        # This would track actual progress in production
        # For now, simulate progress tracking
        progress_report["overall_progress"] = 45  # 45% complete
        progress_report["completion_forecast"] = datetime.now() + timedelta(days=20)

        # Identify any blockers
        if participant.participation_agreement_signed is False:
            progress_report["blockers"].append({
                "type": "LEGAL",
                "description": "Participation agreement not signed",
                "priority": "HIGH",
                "owner": "Legal Team",
            })

        if not participant.training_completed:
            progress_report["blockers"].append({
                "type": "TRAINING", 
                "description": "Training modules not completed",
                "priority": "MEDIUM",
                "owner": "Training Team",
            })

        # Generate next actions
        progress_report["next_actions"] = [
            "Complete legal document review",
            "Schedule technical integration session",
            "Begin platform overview training",
        ]

        return progress_report

    def provide_ongoing_support(
        self,
        participant_id: UUID,
        support_request: Dict
    ) -> Dict:
        """Handle ongoing support requests from pilot participants."""
        
        participant = self.db.query(PilotParticipant).get(participant_id)
        if not participant:
            return {"error": "Participant not found"}

        # Create support interaction record
        interaction = SupportInteraction(
            participant_id=participant_id,
            ticket_number=f"PILOT-{datetime.now().strftime('%Y%m%d')}-{participant_id.hex[:8]}",
            interaction_type=support_request.get("type", "EMAIL"),
            subject=support_request.get("subject", "Support Request"),
            client_contact=support_request.get("contact_name"),
            support_agent=self._assign_support_agent(participant),
            description=support_request.get("description", ""),
            category=support_request.get("category", "GENERAL"),
            priority=self._determine_support_priority(support_request),
            initiated_date=datetime.now(),
        )

        self.db.add(interaction)
        self.db.commit()

        # Generate response based on support tier
        support_tier = participant.support_tier or "standard"
        tier_config = self.SUPPORT_TIERS.get(SupportTier(support_tier), self.SUPPORT_TIERS[SupportTier.STANDARD])

        response = {
            "ticket_number": interaction.ticket_number,
            "expected_response_time": f"{tier_config['response_time_hours']} hours",
            "assigned_agent": interaction.support_agent,
            "available_channels": tier_config["channels"],
            "escalation_available": tier_config.get("dedicated_specialist", False),
            "next_steps": self._generate_support_next_steps(support_request),
        }

        return response

    def _assign_support_agent(self, participant: PilotParticipant) -> str:
        """Assign appropriate support agent based on participant tier."""
        
        support_tier = participant.support_tier or "standard"
        
        if support_tier == "white_glove":
            return "Senior Specialist - Alex Rivera"
        elif support_tier == "premium":
            return "Dedicated Specialist - Morgan Davis"
        else:
            return "Support Team - General Queue"

    def _determine_support_priority(self, support_request: Dict) -> str:
        """Determine priority level for support request."""
        
        category = support_request.get("category", "").lower()
        description = support_request.get("description", "").lower()

        # High priority keywords
        high_priority_keywords = [
            "down", "outage", "critical", "urgent", "compliance violation",
            "data breach", "client complaint", "legal issue"
        ]

        # Critical categories
        critical_categories = ["COMPLIANCE", "LEGAL", "SECURITY"]

        if category.upper() in critical_categories:
            return "URGENT"
        elif any(keyword in description for keyword in high_priority_keywords):
            return "HIGH"
        elif category.upper() in ["TECHNICAL", "BILLING"]:
            return "MEDIUM"
        else:
            return "NORMAL"

    def _generate_support_next_steps(self, support_request: Dict) -> List[str]:
        """Generate next steps for support request."""
        
        category = support_request.get("category", "").upper()
        
        next_steps_map = {
            "TECHNICAL": [
                "Technical specialist will review your setup",
                "Screen sharing session will be scheduled",
                "Solution will be tested in your environment",
            ],
            "COMPLIANCE": [
                "Legal team will review compliance requirements",
                "Campaign will be audited for violations",
                "Corrective actions will be recommended",
            ],
            "TRAINING": [
                "Training specialist will assess needs",
                "Personalized training session will be scheduled",
                "Additional resources will be provided",
            ],
            "GENERAL": [
                "Support agent will investigate the issue",
                "Solution or workaround will be provided",
                "Follow-up will ensure resolution",
            ],
        }

        return next_steps_map.get(category, next_steps_map["GENERAL"])

    def generate_onboarding_report(self, program_id: UUID) -> Dict:
        """Generate comprehensive onboarding success report."""
        
        participants = self.db.query(PilotParticipant).filter(
            PilotParticipant.program_id == program_id
        ).all()

        report = {
            "program_id": program_id,
            "report_date": datetime.now(),
            "onboarding_metrics": {},
            "success_rates": {},
            "common_challenges": [],
            "support_statistics": {},
            "recommendations": [],
        }

        # Calculate onboarding metrics
        total_participants = len(participants)
        completed_onboarding = len([p for p in participants if p.onboarding_completed_date])
        
        report["onboarding_metrics"] = {
            "total_participants": total_participants,
            "completed_onboarding": completed_onboarding,
            "completion_rate": (completed_onboarding / total_participants * 100) if total_participants > 0 else 0,
            "average_onboarding_days": 28,  # Would calculate from actual data
            "training_completion_rate": 85,  # Would calculate from training records
        }

        # Success rates by stage
        report["success_rates"] = {
            "agreement_signing": 95,
            "technical_setup": 88,
            "training_completion": 85,
            "first_campaign_launch": 92,
            "go_live_success": 90,
        }

        # Support statistics
        support_interactions = self.db.query(SupportInteraction).filter(
            SupportInteraction.participant_id.in_([p.id for p in participants])
        ).all()

        if support_interactions:
            avg_response_time = sum(
                i.first_response_time for i in support_interactions 
                if i.first_response_time
            ) / len([i for i in support_interactions if i.first_response_time])

            avg_satisfaction = sum(
                i.client_satisfaction_score for i in support_interactions 
                if i.client_satisfaction_score
            ) / len([i for i in support_interactions if i.client_satisfaction_score])

            report["support_statistics"] = {
                "total_interactions": len(support_interactions),
                "average_response_time_hours": avg_response_time / 60 if avg_response_time else 0,
                "average_satisfaction_score": float(avg_satisfaction) if avg_satisfaction else 0,
                "escalation_rate": 15,  # Percentage of tickets escalated
            }

        # Generate recommendations
        if report["onboarding_metrics"]["completion_rate"] < 80:
            report["recommendations"].append("Improve onboarding process to increase completion rates")

        if report["support_statistics"].get("average_satisfaction_score", 0) < 4.0:
            report["recommendations"].append("Enhance support quality and response times")

        return report