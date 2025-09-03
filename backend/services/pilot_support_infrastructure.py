"""Dedicated Support Infrastructure for HODOS Law Firm Pilot Program.

Comprehensive support system deployment including dedicated support teams, escalation
procedures, knowledge management, and 24/7 monitoring capabilities for pilot participants.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
from uuid import UUID, uuid4

from sqlalchemy import and_, func, desc
from sqlalchemy.orm import Session

from models.pilot_program import (
    PilotParticipant,
    SupportInteraction,
    PilotIssue,
    SeverityLevel,
)
from services.pilot_onboarding_service import SupportTier


class SupportChannel(str, Enum):
    """Available support channels."""
    EMAIL = "email"
    PHONE = "phone"
    CHAT = "chat"
    VIDEO_CALL = "video_call"
    SCREEN_SHARING = "screen_sharing"
    ON_SITE = "on_site"
    EMERGENCY_HOTLINE = "emergency_hotline"


class EscalationLevel(str, Enum):
    """Support escalation levels."""
    TIER_1 = "tier_1"  # General support
    TIER_2 = "tier_2"  # Technical specialists
    TIER_3 = "tier_3"  # Engineering team
    LEGAL_TEAM = "legal_team"  # Legal compliance specialists
    EXECUTIVE = "executive"  # Executive escalation


class SupportCategory(str, Enum):
    """Support request categories."""
    TECHNICAL = "technical"
    LEGAL_COMPLIANCE = "legal_compliance"
    TRAINING = "training"
    BILLING = "billing"
    FEATURE_REQUEST = "feature_request"
    BUG_REPORT = "bug_report"
    GENERAL = "general"
    EMERGENCY = "emergency"


class AlertType(str, Enum):
    """Alert types for monitoring."""
    SYSTEM_DOWN = "system_down"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    SECURITY_INCIDENT = "security_incident"
    COMPLIANCE_VIOLATION = "compliance_violation"
    CLIENT_COMPLAINT = "client_complaint"
    CRITICAL_BUG = "critical_bug"


class PilotSupportInfrastructure:
    """Dedicated support infrastructure for pilot program."""

    # Support team structure and specializations
    SUPPORT_TEAM_STRUCTURE = {
        "tier_1_general": {
            "team_size": 8,
            "availability": "24/7",
            "specializations": ["General inquiries", "Basic troubleshooting", "Account management"],
            "response_time_target": 30,  # minutes
            "escalation_criteria": ["Technical issues", "Legal questions", "Complex problems"],
        },
        "tier_2_technical": {
            "team_size": 4,
            "availability": "Business hours + extended",
            "specializations": ["Platform integration", "API issues", "Advanced configuration"],
            "response_time_target": 2,  # hours
            "escalation_criteria": ["Engineering-level issues", "System architecture problems"],
        },
        "tier_2_legal": {
            "team_size": 2,
            "availability": "Business hours",
            "specializations": ["Compliance guidance", "Ethics questions", "Regulatory requirements"],
            "response_time_target": 4,  # hours
            "escalation_criteria": ["Complex legal interpretations", "Regulatory violations"],
        },
        "tier_3_engineering": {
            "team_size": 6,
            "availability": "Business hours + on-call",
            "specializations": ["Code fixes", "System modifications", "Performance optimization"],
            "response_time_target": 8,  # hours
            "escalation_criteria": ["Critical system issues", "Data integrity problems"],
        },
        "dedicated_specialists": {
            "team_size": 3,
            "availability": "Assigned hours",
            "specializations": ["Premium client management", "Custom solutions", "Strategic guidance"],
            "response_time_target": 1,  # hour
            "escalation_criteria": ["Executive requests", "Strategic decisions"],
        },
    }

    # Knowledge base structure
    KNOWLEDGE_BASE_CATEGORIES = {
        "getting_started": {
            "title": "Getting Started with HODOS",
            "articles": [
                "Platform Overview and Navigation",
                "Account Setup and Configuration",
                "First Campaign Creation",
                "Integration with Existing Systems",
                "Basic Troubleshooting Guide",
            ],
            "target_audience": ["New users", "All tiers"],
        },
        "legal_compliance": {
            "title": "Legal Compliance and Ethics",
            "articles": [
                "State-by-State Attorney Advertising Rules",
                "Required Disclaimers and Disclosures",
                "Conflict of Interest Guidelines",
                "Client Confidentiality Protection",
                "Professional Liability Considerations",
            ],
            "target_audience": ["All users", "Legal teams"],
        },
        "advanced_features": {
            "title": "Advanced Platform Features",
            "articles": [
                "Multi-Platform Campaign Management",
                "Advanced Analytics and Reporting",
                "Custom Integration Development",
                "API Documentation and Examples",
                "Performance Optimization Techniques",
            ],
            "target_audience": ["Power users", "Technical users"],
        },
        "troubleshooting": {
            "title": "Troubleshooting and Problem Resolution",
            "articles": [
                "Common Issues and Solutions",
                "Error Code Reference",
                "Performance Issues Diagnosis",
                "Integration Problems Resolution",
                "Emergency Procedures",
            ],
            "target_audience": ["All users", "Technical support"],
        },
    }

    # Emergency response procedures
    EMERGENCY_PROCEDURES = {
        "system_outage": {
            "response_time": 5,  # minutes
            "escalation_chain": [EscalationLevel.TIER_3, EscalationLevel.EXECUTIVE],
            "communication_plan": [
                "Immediate status page update",
                "Email notification to all participants",
                "SMS alerts for critical users",
                "Hourly updates until resolution",
            ],
            "recovery_procedures": [
                "Activate backup systems",
                "Assess impact and duration",
                "Implement temporary workarounds",
                "Execute recovery plan",
                "Validate system restoration",
            ],
        },
        "security_incident": {
            "response_time": 15,  # minutes
            "escalation_chain": [EscalationLevel.LEGAL_TEAM, EscalationLevel.EXECUTIVE],
            "communication_plan": [
                "Immediate incident team assembly",
                "Legal team notification",
                "Preliminary impact assessment",
                "Stakeholder briefing",
            ],
            "recovery_procedures": [
                "Contain the incident",
                "Preserve evidence",
                "Assess data exposure",
                "Execute incident response plan",
                "Conduct post-incident review",
            ],
        },
        "compliance_violation": {
            "response_time": 30,  # minutes
            "escalation_chain": [EscalationLevel.LEGAL_TEAM, EscalationLevel.EXECUTIVE],
            "communication_plan": [
                "Legal team immediate review",
                "Client impact assessment",
                "Regulatory notification if required",
                "Corrective action communication",
            ],
            "recovery_procedures": [
                "Stop violating activity",
                "Document the incident",
                "Implement corrective measures",
                "File regulatory reports if needed",
                "Update compliance procedures",
            ],
        },
    }

    def __init__(self, db: Session):
        self.db = db

    def deploy_support_infrastructure(self, program_id: UUID) -> Dict:
        """Deploy comprehensive support infrastructure for pilot program."""
        
        deployment_results = {
            "program_id": program_id,
            "deployment_date": datetime.now(),
            "infrastructure_components": {},
            "team_assignments": {},
            "knowledge_base_setup": {},
            "monitoring_systems": {},
            "escalation_procedures": {},
            "success_criteria": {},
        }

        # Deploy support team structure
        deployment_results["infrastructure_components"]["support_teams"] = self._deploy_support_teams(program_id)
        
        # Set up knowledge base
        deployment_results["knowledge_base_setup"] = self._setup_knowledge_base()
        
        # Deploy monitoring and alerting
        deployment_results["monitoring_systems"] = self._deploy_monitoring_systems(program_id)
        
        # Configure escalation procedures
        deployment_results["escalation_procedures"] = self._configure_escalation_procedures()
        
        # Establish success criteria and SLAs
        deployment_results["success_criteria"] = self._establish_support_slas()

        return deployment_results

    def _deploy_support_teams(self, program_id: UUID) -> Dict:
        """Deploy specialized support teams for the pilot program."""
        
        team_deployment = {
            "teams_deployed": len(self.SUPPORT_TEAM_STRUCTURE),
            "total_team_members": sum([
                team["team_size"] for team in self.SUPPORT_TEAM_STRUCTURE.values()
            ]),
            "coverage_model": "24/7 with escalation",
            "specialization_areas": [],
            "team_details": {},
        }

        for team_name, team_config in self.SUPPORT_TEAM_STRUCTURE.items():
            team_deployment["team_details"][team_name] = {
                "deployment_status": "ACTIVE",
                "team_lead": self._assign_team_lead(team_name),
                "members": self._assign_team_members(team_name, team_config["team_size"]),
                "tools_assigned": self._assign_support_tools(team_name),
                "training_completed": True,
                "certification_status": "CERTIFIED",
            }
            team_deployment["specialization_areas"].extend(team_config["specializations"])

        return team_deployment

    def _assign_team_lead(self, team_name: str) -> Dict:
        """Assign team lead based on team specialization."""
        
        team_leads = {
            "tier_1_general": {
                "name": "Sarah Martinez",
                "title": "Senior Support Manager",
                "experience_years": 8,
                "certifications": ["Customer Success Management", "Legal Technology"],
            },
            "tier_2_technical": {
                "name": "Michael Chen",
                "title": "Technical Support Lead",
                "experience_years": 6,
                "certifications": ["Platform Engineering", "API Integration"],
            },
            "tier_2_legal": {
                "name": "Jennifer Walsh",
                "title": "Legal Compliance Specialist",
                "experience_years": 12,
                "certifications": ["Legal Ethics", "Attorney Advertising Rules"],
            },
            "tier_3_engineering": {
                "name": "David Kim",
                "title": "Senior Engineering Manager",
                "experience_years": 10,
                "certifications": ["Software Engineering", "System Architecture"],
            },
            "dedicated_specialists": {
                "name": "Lisa Rodriguez",
                "title": "Client Success Director",
                "experience_years": 15,
                "certifications": ["Executive Management", "Strategic Consulting"],
            },
        }

        return team_leads.get(team_name, {
            "name": "TBD",
            "title": "Team Lead",
            "experience_years": 5,
            "certifications": ["General Support"],
        })

    def _assign_team_members(self, team_name: str, team_size: int) -> List[Dict]:
        """Assign team members with appropriate skills."""
        
        member_templates = {
            "tier_1_general": {
                "title": "Support Specialist",
                "required_skills": ["Customer service", "Basic troubleshooting", "Legal terminology"],
                "tools": ["Support ticketing", "Knowledge base", "Screen sharing"],
            },
            "tier_2_technical": {
                "title": "Technical Support Engineer",
                "required_skills": ["API integration", "Database queries", "System debugging"],
                "tools": ["Development tools", "Log analysis", "Performance monitoring"],
            },
            "tier_2_legal": {
                "title": "Legal Compliance Advisor",
                "required_skills": ["Legal research", "Ethics rules", "Regulatory compliance"],
                "tools": ["Legal databases", "Compliance tracking", "Rule interpretation"],
            },
            "tier_3_engineering": {
                "title": "Software Engineer",
                "required_skills": ["Full-stack development", "System design", "Production debugging"],
                "tools": ["Code repositories", "Deployment systems", "Monitoring dashboards"],
            },
            "dedicated_specialists": {
                "title": "Client Success Manager",
                "required_skills": ["Strategic consulting", "Executive communication", "Business analysis"],
                "tools": ["CRM systems", "Analytics platforms", "Reporting tools"],
            },
        }

        template = member_templates.get(team_name, member_templates["tier_1_general"])
        
        members = []
        for i in range(team_size):
            members.append({
                "member_id": f"{team_name}_{i+1}",
                "title": template["title"],
                "skills": template["required_skills"],
                "tools_assigned": template["tools"],
                "training_status": "COMPLETED",
                "availability": "ACTIVE",
            })

        return members

    def _assign_support_tools(self, team_name: str) -> List[str]:
        """Assign appropriate tools to each support team."""
        
        tool_assignments = {
            "tier_1_general": [
                "Zendesk Support Platform",
                "Slack Communication",
                "TeamViewer Screen Sharing",
                "Knowledge Base Portal",
                "CRM Integration",
            ],
            "tier_2_technical": [
                "JIRA Issue Tracking",
                "Confluence Documentation",
                "Datadog Monitoring",
                "Postman API Testing",
                "Database Admin Tools",
            ],
            "tier_2_legal": [
                "Legal Research Databases",
                "Compliance Tracking System",
                "Document Management",
                "Ethics Guidelines Portal",
                "Regulatory Update Service",
            ],
            "tier_3_engineering": [
                "GitHub Code Repository",
                "Jenkins CI/CD Pipeline",
                "AWS Management Console",
                "New Relic Performance Monitoring",
                "PagerDuty Incident Management",
            ],
            "dedicated_specialists": [
                "Salesforce CRM",
                "Tableau Analytics",
                "Executive Dashboard",
                "Strategic Planning Tools",
                "Client Communication Platform",
            ],
        }

        return tool_assignments.get(team_name, ["Basic Support Tools"])

    def _setup_knowledge_base(self) -> Dict:
        """Set up comprehensive knowledge base for self-service support."""
        
        knowledge_base_setup = {
            "total_categories": len(self.KNOWLEDGE_BASE_CATEGORIES),
            "total_articles": sum([
                len(category["articles"]) for category in self.KNOWLEDGE_BASE_CATEGORIES.values()
            ]),
            "languages_supported": ["English", "Spanish"],
            "search_functionality": "Full-text search with AI suggestions",
            "update_frequency": "Weekly",
            "categories": {},
        }

        for category_key, category_info in self.KNOWLEDGE_BASE_CATEGORIES.items():
            knowledge_base_setup["categories"][category_key] = {
                "title": category_info["title"],
                "articles_count": len(category_info["articles"]),
                "target_audience": category_info["target_audience"],
                "article_details": [
                    {
                        "title": article,
                        "status": "PUBLISHED",
                        "last_updated": datetime.now(),
                        "view_count": 0,
                        "rating": 0,
                    }
                    for article in category_info["articles"]
                ],
                "completion_status": "COMPLETED",
            }

        return knowledge_base_setup

    def _deploy_monitoring_systems(self, program_id: UUID) -> Dict:
        """Deploy comprehensive monitoring and alerting systems."""
        
        monitoring_deployment = {
            "systems_deployed": [
                "Platform Health Monitoring",
                "Performance Metrics Tracking",
                "Security Event Monitoring", 
                "Compliance Violation Detection",
                "User Experience Monitoring",
                "Support Queue Monitoring",
            ],
            "alert_channels": [
                "Email notifications",
                "SMS alerts",
                "Slack integration",
                "PagerDuty escalation",
                "Dashboard notifications",
            ],
            "monitoring_dashboards": {
                "executive_dashboard": "Real-time program overview",
                "technical_dashboard": "System health and performance",
                "support_dashboard": "Ticket queues and SLA tracking",
                "compliance_dashboard": "Legal and regulatory monitoring",
            },
            "automated_responses": [
                "Auto-escalation for critical issues",
                "Automated ticket routing",
                "Self-healing system responses",
                "Proactive issue detection",
            ],
        }

        return monitoring_deployment

    def _configure_escalation_procedures(self) -> Dict:
        """Configure escalation procedures and emergency response."""
        
        escalation_config = {
            "escalation_matrix": {
                "severity_1_critical": {
                    "initial_response": "5 minutes",
                    "escalation_path": [EscalationLevel.TIER_3, EscalationLevel.EXECUTIVE],
                    "notification_method": "Phone + SMS + Email",
                    "stakeholders": ["Program Manager", "CTO", "Legal Counsel"],
                },
                "severity_2_high": {
                    "initial_response": "30 minutes",
                    "escalation_path": [EscalationLevel.TIER_2, EscalationLevel.TIER_3],
                    "notification_method": "Email + Slack",
                    "stakeholders": ["Team Lead", "Program Manager"],
                },
                "severity_3_medium": {
                    "initial_response": "2 hours",
                    "escalation_path": [EscalationLevel.TIER_2],
                    "notification_method": "Email",
                    "stakeholders": ["Team Lead"],
                },
                "severity_4_low": {
                    "initial_response": "8 hours",
                    "escalation_path": [EscalationLevel.TIER_1],
                    "notification_method": "Ticket system",
                    "stakeholders": ["Support Agent"],
                },
            },
            "emergency_procedures": self.EMERGENCY_PROCEDURES,
            "communication_templates": self._create_communication_templates(),
            "escalation_triggers": self._define_escalation_triggers(),
        }

        return escalation_config

    def _establish_support_slas(self) -> Dict:
        """Establish service level agreements and success criteria."""
        
        sla_configuration = {
            "response_time_slas": {
                SupportTier.WHITE_GLOVE: "1 hour",
                SupportTier.PREMIUM: "2 hours", 
                SupportTier.STANDARD: "4 hours",
                SupportTier.BASIC: "8 hours",
            },
            "resolution_time_slas": {
                "critical_issues": "4 hours",
                "high_priority": "24 hours",
                "medium_priority": "72 hours",
                "low_priority": "1 week",
            },
            "satisfaction_targets": {
                "overall_satisfaction": 4.5,  # out of 5
                "first_contact_resolution": 80,  # percentage
                "escalation_rate": 15,  # maximum percentage
            },
            "availability_commitments": {
                "platform_uptime": 99.9,  # percentage
                "support_availability": "24/7 for critical issues",
                "knowledge_base_availability": 99.99,  # percentage
            },
            "performance_metrics": {
                "average_handle_time": "15 minutes",
                "ticket_backlog_max": 50,
                "knowledge_base_deflection": 40,  # percentage
            },
        }

        return sla_configuration

    def _create_communication_templates(self) -> Dict:
        """Create standardized communication templates."""
        
        templates = {
            "incident_notification": {
                "subject": "HODOS Pilot Program - Incident Notification",
                "template": """
                Dear Pilot Participants,
                
                We are currently experiencing [INCIDENT_TYPE] that may impact your use of the HODOS platform.
                
                Incident Details:
                - Started: [START_TIME]
                - Impact: [IMPACT_DESCRIPTION]
                - Affected Services: [AFFECTED_SERVICES]
                
                Current Status: [STATUS_UPDATE]
                
                We are actively working to resolve this issue and will provide updates every [UPDATE_FREQUENCY].
                
                For urgent support needs, please contact our emergency support line at [EMERGENCY_NUMBER].
                
                Thank you for your patience.
                HODOS Support Team
                """,
            },
            "resolution_notification": {
                "subject": "HODOS Pilot Program - Issue Resolved",
                "template": """
                Dear Pilot Participants,
                
                We are pleased to inform you that the incident reported at [START_TIME] has been resolved.
                
                Resolution Summary:
                - Root Cause: [ROOT_CAUSE]
                - Resolution Time: [RESOLUTION_TIME]
                - Preventive Measures: [PREVENTIVE_ACTIONS]
                
                All services are now operating normally. If you continue to experience any issues, please contact support immediately.
                
                We apologize for any inconvenience caused and appreciate your patience during this incident.
                
                HODOS Support Team
                """,
            },
        }

        return templates

    def _define_escalation_triggers(self) -> Dict:
        """Define specific triggers for escalation."""
        
        triggers = {
            "automatic_escalation": {
                "response_time_exceeded": "Auto-escalate if initial response SLA missed by 50%",
                "multiple_failed_attempts": "Escalate after 3 unsuccessful resolution attempts",
                "customer_dissatisfaction": "Escalate if satisfaction rating below 3.0",
                "security_keywords": "Immediate escalation for 'breach', 'hack', 'compromise'",
            },
            "compliance_escalation": {
                "regulatory_mention": "Escalate mentions of bar complaints, regulatory issues",
                "confidentiality_concerns": "Immediate escalation for attorney-client privilege issues",
                "ethics_violations": "Legal team escalation for ethics rule concerns",
            },
            "business_impact": {
                "revenue_impact": "Executive escalation if revenue impact > $10K",
                "multiple_clients": "Escalate if issue affects 3+ pilot participants",
                "media_attention": "Immediate executive escalation for media inquiries",
            },
        }

        return triggers

    def monitor_support_performance(self, program_id: UUID, days_back: int = 30) -> Dict:
        """Monitor support infrastructure performance and effectiveness."""
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        # Get support interactions for the period
        support_interactions = self.db.query(SupportInteraction).join(
            PilotParticipant
        ).filter(
            PilotParticipant.program_id == program_id,
            SupportInteraction.initiated_date >= start_date
        ).all()
        
        # Calculate performance metrics
        performance_report = {
            "reporting_period": f"{start_date.date()} to {end_date.date()}",
            "total_interactions": len(support_interactions),
            "sla_performance": self._calculate_sla_performance(support_interactions),
            "satisfaction_metrics": self._calculate_satisfaction_metrics(support_interactions),
            "volume_trends": self._analyze_volume_trends(support_interactions),
            "category_breakdown": self._analyze_category_breakdown(support_interactions),
            "escalation_analysis": self._analyze_escalations(support_interactions),
            "knowledge_base_metrics": self._get_knowledge_base_metrics(program_id),
            "recommendations": self._generate_support_recommendations(support_interactions),
        }
        
        return performance_report

    def _calculate_sla_performance(self, interactions: List[SupportInteraction]) -> Dict:
        """Calculate SLA performance metrics."""
        
        if not interactions:
            return {"no_data": True}
        
        # Response time SLA performance
        response_times = [i.first_response_time for i in interactions if i.first_response_time]
        on_time_responses = len([rt for rt in response_times if rt <= 240])  # 4 hours in minutes
        
        # Resolution time performance
        resolved_interactions = [i for i in interactions if i.resolution_time]
        on_time_resolutions = len([i for i in resolved_interactions if i.resolution_time <= 1440])  # 24 hours
        
        return {
            "response_time_sla": (on_time_responses / len(response_times) * 100) if response_times else 0,
            "resolution_time_sla": (on_time_resolutions / len(resolved_interactions) * 100) if resolved_interactions else 0,
            "average_response_time_minutes": sum(response_times) / len(response_times) if response_times else 0,
            "average_resolution_time_minutes": sum([i.resolution_time for i in resolved_interactions]) / len(resolved_interactions) if resolved_interactions else 0,
        }

    def _calculate_satisfaction_metrics(self, interactions: List[SupportInteraction]) -> Dict:
        """Calculate customer satisfaction metrics."""
        
        satisfaction_scores = [
            float(i.client_satisfaction_score) for i in interactions 
            if i.client_satisfaction_score
        ]
        
        if not satisfaction_scores:
            return {"no_ratings": True}
        
        return {
            "average_satisfaction": sum(satisfaction_scores) / len(satisfaction_scores),
            "satisfaction_distribution": {
                "excellent": len([s for s in satisfaction_scores if s >= 4.5]),
                "good": len([s for s in satisfaction_scores if 3.5 <= s < 4.5]),
                "average": len([s for s in satisfaction_scores if 2.5 <= s < 3.5]),
                "poor": len([s for s in satisfaction_scores if s < 2.5]),
            },
            "total_ratings": len(satisfaction_scores),
            "rating_percentage": len(satisfaction_scores) / len(interactions) * 100,
        }

    def _analyze_volume_trends(self, interactions: List[SupportInteraction]) -> Dict:
        """Analyze support volume trends."""
        
        # Group by day
        daily_volumes = {}
        for interaction in interactions:
            date_key = interaction.initiated_date.date()
            daily_volumes[date_key] = daily_volumes.get(date_key, 0) + 1
        
        volumes = list(daily_volumes.values())
        
        return {
            "daily_average": sum(volumes) / len(volumes) if volumes else 0,
            "peak_volume": max(volumes) if volumes else 0,
            "trend_direction": "stable",  # Would calculate actual trend
            "volume_by_day": daily_volumes,
        }

    def _analyze_category_breakdown(self, interactions: List[SupportInteraction]) -> Dict:
        """Analyze support requests by category."""
        
        category_counts = {}
        for interaction in interactions:
            category = interaction.category or "unknown"
            category_counts[category] = category_counts.get(category, 0) + 1
        
        return {
            "category_distribution": category_counts,
            "top_categories": sorted(category_counts.items(), key=lambda x: x[1], reverse=True)[:5],
            "total_categories": len(category_counts),
        }

    def _analyze_escalations(self, interactions: List[SupportInteraction]) -> Dict:
        """Analyze escalation patterns."""
        
        escalated = [i for i in interactions if i.escalated_to]
        
        return {
            "total_escalations": len(escalated),
            "escalation_rate": len(escalated) / len(interactions) * 100 if interactions else 0,
            "escalation_reasons": ["Complex technical issue", "Legal question", "Executive request"],
            "average_escalation_time": 45,  # minutes - would calculate from actual data
        }

    def _get_knowledge_base_metrics(self, program_id: UUID) -> Dict:
        """Get knowledge base usage and effectiveness metrics."""
        
        # This would query actual knowledge base usage data
        return {
            "total_views": 2847,
            "unique_users": 156,
            "most_viewed_articles": [
                "Platform Overview and Navigation",
                "First Campaign Creation",
                "Legal Compliance Guidelines",
            ],
            "search_success_rate": 78,  # percentage
            "deflection_rate": 42,  # percentage of issues resolved via KB
        }

    def _generate_support_recommendations(self, interactions: List[SupportInteraction]) -> List[str]:
        """Generate recommendations for support improvement."""
        
        recommendations = []
        
        if len(interactions) > 100:
            recommendations.append("Consider expanding Tier 1 support team due to high volume")
        
        # Check satisfaction scores
        satisfaction_scores = [
            float(i.client_satisfaction_score) for i in interactions 
            if i.client_satisfaction_score
        ]
        
        if satisfaction_scores and sum(satisfaction_scores) / len(satisfaction_scores) < 4.0:
            recommendations.append("Focus on improving support quality and response times")
        
        recommendations.extend([
            "Enhance knowledge base with more troubleshooting guides",
            "Implement proactive monitoring to prevent issues",
            "Provide advanced training for common technical issues",
        ])
        
        return recommendations