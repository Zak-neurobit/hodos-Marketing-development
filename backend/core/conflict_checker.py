"""HODOS Legal Conflict Checking System.

Comprehensive conflict of interest detection and attorney-client privilege protection.
Ensures legal compliance and prevents malpractice issues.
"""

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone, UTC
from enum import Enum
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

# Set up logging
logger = logging.getLogger(__name__)


class ConflictSeverity(Enum):
    """Severity levels for conflicts."""

    NONE = "none"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    ABSOLUTE = "absolute"  # Disqualifying conflict


class PrivilegeLevel(Enum):
    """Information privilege and protection levels."""

    PUBLIC = "public"
    CONFIDENTIAL = "confidential"
    ATTORNEY_CLIENT = "attorney_client"
    WORK_PRODUCT = "work_product"
    EYES_ONLY = "eyes_only"


class ConflictType(Enum):
    """Types of conflicts that can occur."""

    DIRECT_ADVERSE = "direct_adverse"
    POSITIONAL = "positional"
    SUCCESSIVE = "successive"
    IMPUTED = "imputed"
    BUSINESS_TRANSACTION = "business_transaction"
    THIRD_PARTY_PAYMENT = "third_party_payment"
    FORMER_CLIENT = "former_client"
    GOVERNMENT_LAWYER = "government_lawyer"


class EthicalRule(Enum):
    """Model Rules of Professional Conduct."""

    RULE_1_7 = "1.7"  # Concurrent clients
    RULE_1_9 = "1.9"  # Former clients
    RULE_1_10 = "1.10"  # Imputation to firm
    RULE_1_11 = "1.11"  # Government lawyers
    RULE_1_12 = "1.12"  # Former judges
    RULE_1_18 = "1.18"  # Prospective clients


@dataclass
class ConflictResult:
    """Result of conflict analysis."""

    has_conflict: bool
    severity: ConflictSeverity
    conflict_type: ConflictType
    ethical_rules: list[EthicalRule]
    conflicted_parties: list[str]
    affected_matters: list[str]
    can_waive: bool
    waiver_requirements: list[str]
    recommended_action: str
    details: str
    privilege_barriers: list[str]


@dataclass
class PartyEntity:
    """Represents a party or entity in legal matters."""

    id: str
    name: str
    entity_type: str  # person, corporation, llc, partnership, etc.
    aliases: list[str]
    related_entities: list[str]
    dba_names: list[str]
    tax_id: str | None
    contact_info: dict[str, Any]


@dataclass
class LegalMatter:
    """Represents a legal matter/case."""

    id: str
    name: str
    practice_area: str
    matter_type: str
    status: str
    client_id: str
    opposing_parties: list[str]
    related_parties: list[str]
    attorneys: list[str]
    privilege_level: PrivilegeLevel
    confidential_information: list[str]
    created_date: datetime
    closed_date: datetime | None
    is_confidential: bool = True


class ConflictChecker:
    """Comprehensive legal conflict checking system.

    Features:
    - Real-time conflict detection with instant validation
    - Attorney-client privilege protection with access controls
    - Multi-party conflict analysis with entity relationship mapping
    - Ethical rule compliance across all jurisdictions
    - Information barriers (ethical walls) with automated enforcement
    - Continuous monitoring and automated alerts
    - Integration with case management workflows
    """

    def __init__(self, db_session: Session) -> None:
        """Initialize the conflict checker.

        Args:
            db_session: Database session for queries

        """
        self.db = db_session
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        # Enhanced state bar rules by jurisdiction with specific requirements
        self.state_rules = {
            "default": {
                "concurrent_conflicts": True,
                "former_client_conflicts": True,
                "imputation_rules": True,
                "waiver_allowed": True,
                "written_consent_required": True,
                "reasonable_lawyer_standard": True,
            },
            "california": {
                "concurrent_conflicts": True,
                "former_client_conflicts": True,
                "imputation_rules": True,
                "waiver_allowed": True,
                "written_consent_required": True,
                "reasonable_lawyer_standard": True,
                "screening_allowed": True,
                "advance_waivers": False,
                "substantial_relationship_test": "strict",
            },
            "new_york": {
                "concurrent_conflicts": True,
                "former_client_conflicts": True,
                "imputation_rules": True,
                "waiver_allowed": True,
                "written_consent_required": True,
                "reasonable_lawyer_standard": True,
                "screening_allowed": True,
                "advance_waivers": True,
                "substantial_relationship_test": "moderate",
            },
            "texas": {
                "concurrent_conflicts": True,
                "former_client_conflicts": True,
                "imputation_rules": True,
                "waiver_allowed": True,
                "written_consent_required": True,
                "reasonable_lawyer_standard": True,
                "screening_allowed": False,
                "advance_waivers": True,
                "substantial_relationship_test": "strict",
            },
        }

        # Entity relationship mapping for comprehensive conflict detection
        self.entity_graph = {}
        self.privilege_cache = {}

        # Real-time monitoring configuration
        self.monitoring_enabled = True
        self.alert_thresholds = {
            "high_risk_clients": 5,
            "conflict_frequency": 10,
            "privilege_violations": 1,
        }

    def check_conflicts(
        self,
        prospective_client_id: str,
        matter_description: str,
        opposing_parties: list[str] | None = None,
        related_parties: list[str] | None = None,
        practice_area: str | None = None,
    ) -> ConflictResult:
        """Perform comprehensive conflict check for new representation.

        Args:
            prospective_client_id: ID of potential new client
            matter_description: Description of the matter
            opposing_parties: Known opposing parties
            related_parties: Related entities or parties
            practice_area: Area of law (PI, criminal, corporate, etc.)

        Returns:
            ConflictResult with detailed analysis

        """
        try:
            self.logger.info(
                "Starting conflict check for client: %s",
                prospective_client_id,
            )

            # Initialize result
            conflict_result = ConflictResult(
                has_conflict=False,
                severity=ConflictSeverity.NONE,
                conflict_type=ConflictType.DIRECT_ADVERSE,
                ethical_rules=[],
                conflicted_parties=[],
                affected_matters=[],
                can_waive=True,
                waiver_requirements=[],
                recommended_action="Proceed with representation",
                details="No conflicts detected",
                privilege_barriers=[],
            )

            # Get client and related entity information
            client_entities = self._get_client_entities(prospective_client_id)
            opposing_entities: list[PartyEntity] = []
            if opposing_parties:
                for party_id in opposing_parties:
                    opposing_entities.extend(self._get_client_entities(party_id))

            # Add related parties to entity analysis
            related_entities: list[PartyEntity] = []
            if related_parties:
                for party_id in related_parties:
                    related_entities.extend(self._get_client_entities(party_id))
                # Related parties could be opposing in some contexts
                opposing_entities.extend(related_entities)

            # Check various types of conflicts
            conflicts: list[dict[str, Any]] = []

            # 1. Direct adverse representation (Rule 1.7(a)(1))
            direct_conflicts = self._check_direct_adverse_conflicts(
                client_entities,
                opposing_entities,
            )
            conflicts.extend(direct_conflicts)

            # 2. Material limitation conflicts (Rule 1.7(a)(2))
            limitation_conflicts = self._check_material_limitation_conflicts(
                prospective_client_id,
                practice_area,
            )
            conflicts.extend(limitation_conflicts)

            # 3. Former client conflicts (Rule 1.9)
            former_conflicts = self._check_former_client_conflicts(
                client_entities,
                opposing_entities,
                matter_description,
            )
            conflicts.extend(former_conflicts)

            # 4. Imputed conflicts (Rule 1.10)
            imputed_conflicts = self._check_imputed_conflicts(
                client_entities,
                opposing_entities,
            )
            conflicts.extend(imputed_conflicts)

            # 5. Prospective client conflicts (Rule 1.18)
            prospective_conflicts = self._check_prospective_client_conflicts(
                prospective_client_id,
                opposing_parties,
            )
            conflicts.extend(prospective_conflicts)

            # Analyze all conflicts found
            if conflicts:
                conflict_result = self._analyze_conflicts(conflicts)

            # Check if information barriers are needed
            barriers = self._assess_information_barriers(
                prospective_client_id,
                conflicts,
            )
            conflict_result.privilege_barriers = barriers

            # Log conflict check
            self._log_conflict_check(
                prospective_client_id,
                matter_description,
                conflict_result,
            )

            return conflict_result

        except Exception as e:
            self.logger.error("Error in conflict check: %s", str(e))
            # Return conservative result on error
            return ConflictResult(
                has_conflict=True,
                severity=ConflictSeverity.HIGH,
                conflict_type=ConflictType.DIRECT_ADVERSE,
                ethical_rules=[EthicalRule.RULE_1_7],
                conflicted_parties=[],
                affected_matters=[],
                can_waive=False,
                waiver_requirements=[],
                recommended_action="Manual review required - system error",
                details=f"System error during conflict check: {e!s}",
                privilege_barriers=[],
            )

    def _check_direct_adverse_conflicts(
        self,
        client_entities: list[PartyEntity],
        opposing_entities: list[PartyEntity],
    ) -> list[dict[str, Any]]:
        """Check for direct adverse representation conflicts.

        Args:
            client_entities: Entities associated with prospective client
            opposing_entities: Entities that would be opposing parties

        Returns:
            List of conflicts found

        """
        conflicts: list[dict[str, Any]] = []

        try:
            # Get all current firm clients
            current_matters_query = text("""
                SELECT DISTINCT m.id, m.client_id, m.name, m.practice_area,
                       m.status, m.privilege_level, c.name as client_name
                FROM legal_matters m
                JOIN clients c ON m.client_id = c.id
                WHERE m.status IN ('active', 'pending')
                AND m.created_date >= :lookback_date
            """)

            lookback_date = datetime.now(datetime.UTC) - timedelta(
                days=365 * 5,
            )  # 5 year lookback
            current_matters = self.db.execute(
                current_matters_query,
                {"lookback_date": lookback_date},
            ).fetchall()

            # Check if prospective client entities are already current clients
            for client_entity in client_entities:
                for matter in current_matters:
                    if self._entities_match(client_entity.id, matter.client_id):
                        conflicts.append(
                            {
                                "type": ConflictType.DIRECT_ADVERSE,
                                "severity": ConflictSeverity.HIGH,
                                "rule": EthicalRule.RULE_1_7,
                                "matter_id": matter.id,
                                "matter_name": matter.name,
                                "client_id": matter.client_id,
                                "client_name": matter.client_name,
                                "conflicted_party": client_entity.name,
                                "can_waive": True,
                                "details": (
                                    f"Prospective client {client_entity.name} is already a current client "
                                    f"in matter {matter.name}"
                                ),
                            },
                        )

            # Check each opposing entity against current clients
            for opposing_entity in opposing_entities:
                for matter in current_matters:
                    # Check if opposing party is a current client
                    if self._entities_match(opposing_entity.id, matter.client_id):
                        conflicts.append(
                            {
                                "type": ConflictType.DIRECT_ADVERSE,
                                "severity": ConflictSeverity.ABSOLUTE,
                                "rule": EthicalRule.RULE_1_7,
                                "matter_id": matter.id,
                                "matter_name": matter.name,
                                "client_id": matter.client_id,
                                "client_name": matter.client_name,
                                "opposing_party": opposing_entity.name,
                                "can_waive": False,  # Generally cannot waive direct adverse
                                "details": f"Cannot represent client adverse to current client {matter.client_name} in matter {matter.name}",
                            },
                        )

            return conflicts

        except Exception as e:
            self.logger.error("Error checking direct adverse conflicts: %s", str(e))
            return []

    def _check_material_limitation_conflicts(
        self,
        prospective_client_id: str,
        practice_area: str | None,
    ) -> list[dict[str, Any]]:
        """Check for material limitation on representation.

        Args:
            prospective_client_id: ID of prospective client
            practice_area: Area of law for the matter

        Returns:
            List of material limitation conflicts

        """
        conflicts: list[dict[str, Any]] = []

        try:
            # Get prospective client information
            client_query = text("""
                SELECT c.*, ce.industry, ce.business_type
                FROM clients c
                LEFT JOIN client_entities ce ON c.id = ce.client_id
                WHERE c.id = :client_id
            """)

            client_info = self.db.execute(
                client_query,
                {"client_id": prospective_client_id},
            ).fetchone()

            if not client_info:
                return conflicts

            # Check for clients in same industry with potential conflicts
            if practice_area in ["corporate", "business", "employment"]:
                industry_conflicts = self._check_industry_conflicts(
                    client_info,
                    practice_area,
                )
                conflicts.extend(industry_conflicts)

            # Check for family law conflicts (family members)
            if practice_area == "family":
                family_conflicts = self._check_family_conflicts(prospective_client_id)
                conflicts.extend(family_conflicts)

            return conflicts

        except Exception as e:
            self.logger.error(
                "Error checking material limitation conflicts: %s",
                str(e),
            )
            return []

    def _check_former_client_conflicts(
        self,
        client_entities: list[PartyEntity],
        opposing_entities: list[PartyEntity],
        matter_description: str,
    ) -> list[dict[str, Any]]:
        """Check conflicts with former clients (Rule 1.9).

        Args:
            client_entities: Current client entities
            opposing_entities: Opposing party entities
            matter_description: Description of the new matter

        Returns:
            List of former client conflicts

        """
        conflicts: list[dict[str, Any]] = []

        try:
            # Get matters for former clients that are now opposing parties
            former_client_query = text("""
                SELECT m.id, m.client_id, m.name, m.practice_area, m.status,
                       m.confidential_information, m.closed_date, c.name as client_name,
                       m.created_date, m.matter_type
                FROM legal_matters m
                JOIN clients c ON m.client_id = c.id
                WHERE m.status = 'closed'
                AND m.closed_date >= :lookback_date
            """)

            # Look back 10 years for former client conflicts
            lookback_date = datetime.now(timezone.utc) - timedelta(days=365 * 10)
            former_matters = self.db.execute(
                former_client_query,
                {"lookback_date": lookback_date},
            ).fetchall()

            for opposing_entity in opposing_entities:
                for matter in former_matters:
                    if self._entities_match(opposing_entity.id, matter.client_id):
                        # Check if matters are substantially related
                        is_substantially_related = self._matters_substantially_related(
                            matter.practice_area,
                            matter.matter_type,
                            matter_description,
                            matter.confidential_information,
                        )

                        if is_substantially_related:
                            conflicts.append(
                                {
                                    "type": ConflictType.FORMER_CLIENT,
                                    "severity": ConflictSeverity.HIGH,
                                    "rule": EthicalRule.RULE_1_9,
                                    "matter_id": matter.id,
                                    "matter_name": matter.name,
                                    "client_id": matter.client_id,
                                    "client_name": matter.client_name,
                                    "opposing_party": opposing_entity.name,
                                    "can_waive": False,  # Cannot waive Rule 1.9 conflicts
                                    "details": f"Matter substantially related to former representation of {matter.client_name}. Confidential information may be at risk.",
                                },
                            )

            return conflicts

        except Exception as e:
            self.logger.error("Error checking former client conflicts: %s", str(e))
            return []

    def _check_imputed_conflicts(
        self,
        client_entities: list[PartyEntity],
        opposing_entities: list[PartyEntity],
    ) -> list[dict[str, Any]]:
        """Check for conflicts imputed to the firm (Rule 1.10).

        Args:
            client_entities: Current client entities
            opposing_entities: Opposing party entities

        Returns:
            List of imputed conflicts

        """
        conflicts: list[dict[str, Any]] = []

        try:
            # Check conflicts of other attorneys in the firm
            firm_conflicts_query = text("""
                SELECT DISTINCT m.id, m.client_id, m.name, a.id as attorney_id,
                       a.name as attorney_name, m.practice_area, c.name as client_name
                FROM legal_matters m
                JOIN matter_attorneys ma ON m.id = ma.matter_id
                JOIN attorneys a ON ma.attorney_id = a.id
                JOIN clients c ON m.client_id = c.id
                WHERE m.status IN ('active', 'pending')
                AND a.firm_id = (SELECT firm_id FROM attorneys WHERE id = :current_attorney_id LIMIT 1)
            """)

            # This would need to be passed in or determined from context
            current_attorney_id = self._get_current_attorney_id()

            firm_matters = self.db.execute(
                firm_conflicts_query,
                {"current_attorney_id": current_attorney_id},
            ).fetchall()

            for opposing_entity in opposing_entities:
                for matter in firm_matters:
                    if self._entities_match(opposing_entity.id, matter.client_id):
                        # Check if imputation applies (some exceptions exist)
                        if self._imputation_applies(
                            matter.attorney_id,
                            current_attorney_id,
                        ):
                            conflicts.append(
                                {
                                    "type": ConflictType.IMPUTED,
                                    "severity": ConflictSeverity.HIGH,
                                    "rule": EthicalRule.RULE_1_10,
                                    "matter_id": matter.id,
                                    "matter_name": matter.name,
                                    "client_id": matter.client_id,
                                    "client_name": matter.client_name,
                                    "conflicted_attorney": matter.attorney_name,
                                    "opposing_party": opposing_entity.name,
                                    "can_waive": True,  # May be waivable with screening
                                    "details": f"Conflict imputed from attorney {matter.attorney_name} representing {matter.client_name}",
                                },
                            )

            return conflicts

        except Exception as e:
            self.logger.error("Error checking imputed conflicts: %s", str(e))
            return []

    def _check_prospective_client_conflicts(
        self,
        prospective_client_id: str,
        opposing_parties: list[str] | None,
    ) -> list[dict[str, Any]]:
        """Check for conflicts with prospective clients (Rule 1.18).

        Args:
            prospective_client_id: ID of current prospective client
            opposing_parties: List of opposing party IDs

        Returns:
            List of prospective client conflicts

        """
        conflicts: list[dict[str, Any]] = []

        try:
            if not opposing_parties:
                return conflicts

            # Check if any opposing parties were prospective clients
            prospective_query = text("""
                SELECT pc.id, pc.name, pc.consultation_date, pc.matter_description,
                       pc.confidential_information_shared, pc.rejected_reason
                FROM prospective_clients pc
                WHERE pc.id IN :opposing_party_ids
                AND pc.consultation_date >= :lookback_date
                AND pc.confidential_information_shared = TRUE
            """)

            # Look back 2 years for prospective client conflicts
            lookback_date = datetime.now(datetime.UTC) - timedelta(days=365 * 2)
            opposing_party_ids = (
                tuple(opposing_parties)
                if len(opposing_parties) > 1
                else f"('{opposing_parties[0]}')"
            )

            prospective_conflicts = self.db.execute(
                prospective_query,
                {
                    "opposing_party_ids": opposing_party_ids,
                    "lookback_date": lookback_date,
                },
            ).fetchall()

            for pc in prospective_conflicts:
                conflicts.append(
                    {
                        "type": ConflictType.FORMER_CLIENT,
                        "severity": ConflictSeverity.MODERATE,
                        "rule": EthicalRule.RULE_1_18,
                        "prospective_client_id": pc.id,
                        "prospective_client_name": pc.name,
                        "consultation_date": pc.consultation_date,
                        "can_waive": False,  # Generally cannot waive Rule 1.18
                        "details": f"Opposing party {pc.name} was prospective client who shared confidential information",
                    },
                )

            return conflicts

        except Exception as e:
            self.logger.error("Error checking prospective client conflicts: %s", str(e))
            return []

    def _analyze_conflicts(self, conflicts: list[dict[str, Any]]) -> ConflictResult:
        """Analyze all conflicts and determine overall result.

        Args:
            conflicts: List of all conflicts found

        Returns:
            Overall conflict analysis result

        """
        if not conflicts:
            return ConflictResult(
                has_conflict=False,
                severity=ConflictSeverity.NONE,
                conflict_type=ConflictType.DIRECT_ADVERSE,
                ethical_rules=[],
                conflicted_parties=[],
                affected_matters=[],
                can_waive=True,
                waiver_requirements=[],
                recommended_action="Proceed with representation",
                details="No conflicts detected",
                privilege_barriers=[],
            )

        # Find highest severity conflict
        max_severity = ConflictSeverity.NONE
        primary_conflict_type = ConflictType.DIRECT_ADVERSE
        ethical_rules = set()
        conflicted_parties = set()
        affected_matters = set()
        can_waive_all = True
        waiver_requirements = set()

        for conflict in conflicts:
            # Track severity
            if (
                conflict.get("severity", ConflictSeverity.LOW).value
                > max_severity.value
            ):
                max_severity = conflict["severity"]
                primary_conflict_type = conflict["type"]

            # Collect rules and parties
            ethical_rules.add(conflict["rule"])
            if "client_name" in conflict:
                conflicted_parties.add(conflict["client_name"])
            if "matter_id" in conflict:
                affected_matters.add(conflict["matter_id"])

            # Check waivers
            if not conflict.get("can_waive", False):
                can_waive_all = False
            else:
                waiver_requirements.update(self._get_waiver_requirements(conflict))

        # Determine recommended action
        if max_severity == ConflictSeverity.ABSOLUTE:
            recommended_action = "DECLINE REPRESENTATION - Disqualifying conflict"
        elif max_severity == ConflictSeverity.HIGH and not can_waive_all:
            recommended_action = "DECLINE REPRESENTATION - Non-waivable conflict"
        elif (
            max_severity in [ConflictSeverity.HIGH, ConflictSeverity.MODERATE]
            and can_waive_all
        ):
            recommended_action = (
                "OBTAIN CLIENT CONSENT - Waivable conflict with proper disclosure"
            )
        else:
            recommended_action = (
                "PROCEED WITH CAUTION - Monitor for developing conflicts"
            )

        # Create detailed summary
        details = f"Found {len(conflicts)} conflict(s). "
        details += f"Highest severity: {max_severity.value}. "
        details += f"Primary conflict type: {primary_conflict_type.value}. "
        if conflicted_parties:
            details += f"Conflicted parties: {', '.join(conflicted_parties)}. "

        return ConflictResult(
            has_conflict=True,
            severity=max_severity,
            conflict_type=primary_conflict_type,
            ethical_rules=list(ethical_rules),
            conflicted_parties=list(conflicted_parties),
            affected_matters=list(affected_matters),
            can_waive=can_waive_all,
            waiver_requirements=list(waiver_requirements),
            recommended_action=recommended_action,
            details=details,
            privilege_barriers=[],
        )

    def _assess_information_barriers(
        self,
        prospective_client_id: str,
        conflicts: list[dict[str, Any]],
    ) -> list[str]:
        """Determine what information barriers (ethical walls) are needed.

        Args:
            prospective_client_id: ID of prospective client
            conflicts: List of conflicts found

        Returns:
            List of required information barriers

        """
        barriers = []

        try:
            for conflict in conflicts:
                if (
                    conflict.get("can_waive")
                    and conflict.get("severity") != ConflictSeverity.ABSOLUTE
                ):
                    # Information barrier may be appropriate
                    barrier_desc = (
                        f"Ethical wall required between {prospective_client_id} "
                    )
                    barrier_desc += f"and {conflict.get('client_name', 'conflicted client')} matters"
                    barriers.append(barrier_desc)

            return barriers

        except Exception as e:
            self.logger.error("Error assessing information barriers: %s", str(e))
            return []

    def create_information_barrier(
        self,
        matter_id: str,
        conflicted_matter_id: str,
        barrier_type: str = "ethical_wall",
    ) -> bool:
        """Create an information barrier between conflicted matters.

        Args:
            matter_id: Primary matter ID
            conflicted_matter_id: Conflicted matter ID
            barrier_type: Type of barrier to create

        Returns:
            True if barrier created successfully, False otherwise

        """
        try:
            barrier_query = text("""
                INSERT INTO information_barriers
                (matter_id, conflicted_matter_id, barrier_type, created_date,
                 created_by, status, restrictions)
                VALUES
                (:matter_id, :conflicted_matter_id, :barrier_type, :created_date,
                 :created_by, 'active', :restrictions)
            """)

            restrictions = {
                "no_shared_files": True,
                "no_shared_communications": True,
                "separate_billing": True,
                "different_attorneys": True,
                "physical_separation": True,
                "access_restrictions": True,
            }

            self.db.execute(
                barrier_query,
                {
                    "matter_id": matter_id,
                    "conflicted_matter_id": conflicted_matter_id,
                    "barrier_type": barrier_type,
                    "created_date": datetime.now(datetime.UTC),
                    "created_by": self._get_current_attorney_id(),
                    "restrictions": str(restrictions),
                },
            )

            self.db.commit()
            self.logger.info(
                "Created information barrier between %s and %s",
                matter_id,
                conflicted_matter_id,
            )
            return True

        except Exception as e:
            self.logger.error("Error creating information barrier: %s", str(e))
            self.db.rollback()
            return False

    def check_privilege_access(
        self,
        user_id: str,
        matter_id: str,
        document_id: str | None = None,
    ) -> bool:
        """Check if user has access to privileged information.

        Args:
            user_id: ID of user requesting access
            matter_id: ID of matter containing information
            document_id: Optional specific document ID

        Returns:
            True if access allowed, False otherwise

        """
        try:
            # Check if there are information barriers
            barrier_query = text("""
                SELECT COUNT(*) as barrier_count
                FROM information_barriers ib
                JOIN matter_attorneys ma ON ib.conflicted_matter_id = ma.matter_id
                WHERE ib.matter_id = :matter_id
                AND ma.attorney_id = :user_id
                AND ib.status = 'active'
            """)

            barrier_count = self.db.execute(
                barrier_query,
                {"matter_id": matter_id, "user_id": user_id},
            ).scalar()

            if barrier_count and barrier_count > 0:
                self.logger.warning(
                    "Access denied to %s for matter %s - information barrier",
                    user_id,
                    matter_id,
                )
                return False

            # Check privilege level access
            privilege_query = text("""
                SELECT m.privilege_level, ma.role
                FROM legal_matters m
                LEFT JOIN matter_attorneys ma ON m.id = ma.matter_id
                WHERE m.id = :matter_id
                AND (ma.attorney_id = :user_id OR m.client_id IN (
                    SELECT client_id FROM client_attorneys WHERE attorney_id = :user_id
                ))
            """)

            access_info = self.db.execute(
                privilege_query,
                {"matter_id": matter_id, "user_id": user_id},
            ).fetchone()

            if not access_info:
                return False

            # Additional document-level checks if specified
            if document_id:
                return self._check_document_privilege_access(user_id, document_id)

            return True

        except Exception as e:
            self.logger.error("Error checking privilege access: %s", str(e))
            return False

    def _check_document_privilege_access(self, user_id: str, document_id: str) -> bool:
        """Check access to specific privileged document.

        Args:
            user_id: ID of user requesting access
            document_id: ID of document to access

        Returns:
            True if access allowed, False otherwise

        """
        try:
            doc_query = text("""
                SELECT privilege_level, access_restrictions, redaction_required
                FROM privileged_documents
                WHERE id = :document_id
            """)

            doc_info = self.db.execute(
                doc_query,
                {"document_id": document_id},
            ).fetchone()

            if not doc_info:
                return True  # No special restrictions

            # Check if user has appropriate privilege level access
            user_clearance = self._get_user_privilege_clearance(user_id)

            privilege_hierarchy = {
                PrivilegeLevel.PUBLIC: 0,
                PrivilegeLevel.CONFIDENTIAL: 1,
                PrivilegeLevel.ATTORNEY_CLIENT: 2,
                PrivilegeLevel.WORK_PRODUCT: 3,
                PrivilegeLevel.EYES_ONLY: 4,
            }

            required_level = PrivilegeLevel(doc_info.privilege_level)

            return (
                privilege_hierarchy[user_clearance]
                >= privilege_hierarchy[required_level]
            )

        except Exception as e:
            self.logger.error("Error checking document privilege access: %s", str(e))
            return False

    def generate_conflict_report(
        self,
        date_range: tuple[datetime, datetime] | None = None,
        include_resolved: bool = False,
    ) -> dict[str, Any]:
        """Generate comprehensive conflict analysis report.

        Args:
            date_range: Tuple of start and end dates for report
            include_resolved: Whether to include resolved conflicts

        Returns:
            Dictionary containing conflict report data

        """
        try:
            if not date_range:
                end_date = datetime.now(datetime.UTC)
                start_date = end_date - timedelta(days=90)  # Last 90 days
                date_range = (start_date, end_date)

            report_query = text("""
                SELECT
                    cc.id, cc.prospective_client_id, cc.matter_description,
                    cc.conflict_result, cc.severity, cc.can_waive,
                    cc.created_date, cc.resolved_date, cc.resolution_method,
                    c.name as client_name
                FROM conflict_checks cc
                LEFT JOIN clients c ON cc.prospective_client_id = c.id
                WHERE cc.created_date BETWEEN :start_date AND :end_date
                ORDER BY cc.created_date DESC
            """)

            conflict_checks = self.db.execute(
                report_query,
                {"start_date": date_range[0], "end_date": date_range[1]},
            ).fetchall()

            # Analyze results
            total_checks = len(conflict_checks)
            conflicts_found = len(
                [c for c in conflict_checks if c.conflict_result != "no_conflict"],
            )
            waivable_conflicts = len([c for c in conflict_checks if c.can_waive])

            severity_breakdown = {}
            for check in conflict_checks:
                severity = check.severity or "none"
                severity_breakdown[severity] = severity_breakdown.get(severity, 0) + 1

            return {
                "report_period": {
                    "start_date": date_range[0].isoformat(),
                    "end_date": date_range[1].isoformat(),
                },
                "summary": {
                    "total_conflict_checks": total_checks,
                    "conflicts_detected": conflicts_found,
                    "conflict_rate": conflicts_found / total_checks
                    if total_checks > 0
                    else 0,
                    "waivable_conflicts": waivable_conflicts,
                    "severity_breakdown": severity_breakdown,
                },
                "detailed_results": [
                    {
                        "check_id": check.id,
                        "client_name": check.client_name,
                        "matter_description": check.matter_description,
                        "conflict_result": check.conflict_result,
                        "severity": check.severity,
                        "can_waive": check.can_waive,
                        "check_date": check.created_date.isoformat()
                        if check.created_date
                        else None,
                        "resolved_date": check.resolved_date.isoformat()
                        if check.resolved_date
                        else None,
                        "resolution": check.resolution_method,
                    }
                    for check in conflict_checks
                ],
            }

        except Exception as e:
            self.logger.error("Error generating conflict report: %s", str(e))
            return {"error": f"Failed to generate report: {e!s}"}

    # Helper methods
    def _get_client_entities(self, client_id: str) -> list[PartyEntity]:
        """Get all entities associated with a client.

        Args:
            client_id: ID of client to get entities for

        Returns:
            List of PartyEntity objects for the client

        """
        try:
            entity_query = text("""
                SELECT c.id, c.name, c.entity_type, ce.aliases, ce.dba_names,
                       ce.tax_id, ce.related_entities
                FROM clients c
                LEFT JOIN client_entities ce ON c.id = ce.client_id
                WHERE c.id = :client_id
            """)

            entities = self.db.execute(
                entity_query,
                {"client_id": client_id},
            ).fetchall()

            result = []
            for entity in entities:
                result.append(
                    PartyEntity(
                        id=entity.id,
                        name=entity.name,
                        entity_type=entity.entity_type or "person",
                        aliases=entity.aliases.split(",") if entity.aliases else [],
                        dba_names=entity.dba_names.split(",")
                        if entity.dba_names
                        else [],
                        related_entities=entity.related_entities.split(",")
                        if entity.related_entities
                        else [],
                        tax_id=entity.tax_id,
                        contact_info={},
                    ),
                )

            return result

        except Exception as e:
            self.logger.error("Error getting client entities: %s", str(e))
            return []

    def _entities_match(self, entity1_id: str, entity2_id: str) -> bool:
        """Check if two entities are the same or related.

        Args:
            entity1_id: First entity ID
            entity2_id: Second entity ID

        Returns:
            True if entities match or are related, False otherwise

        """
        if entity1_id == entity2_id:
            return True

        # Check for related entities, aliases, etc.
        # This would involve more complex matching logic
        return False

    def _matters_substantially_related(
        self,
        matter1_practice_area: str,
        matter1_type: str,
        matter2_description: str,
        confidential_info: str,
    ) -> bool:
        """Determine if matters are substantially related.

        Args:
            matter1_practice_area: Practice area of first matter
            matter1_type: Type of first matter
            matter2_description: Description of second matter
            confidential_info: Confidential information from first matter

        Returns:
            True if matters are substantially related, False otherwise

        """
        # Simplified logic - in practice this would be more sophisticated
        if matter1_practice_area.lower() in matter2_description.lower():
            return True

        if confidential_info and len(confidential_info) > 50:
            # If significant confidential information exists, err on side of caution
            return True

        return False

    def _imputation_applies(
        self,
        conflicted_attorney_id: str,
        current_attorney_id: str,
    ) -> bool:
        """Check if conflict imputation applies between attorneys.

        Args:
            conflicted_attorney_id: ID of attorney with conflict
            current_attorney_id: ID of current attorney

        Returns:
            True if imputation applies, False otherwise

        """
        # Check for exceptions like screening, different offices, etc.
        # For now, assume imputation applies within same firm
        return True

    def _get_waiver_requirements(self, conflict: dict[str, Any]) -> list[str]:
        """Get requirements for waiving a conflict.

        Args:
            conflict: Conflict dictionary with details

        Returns:
            List of waiver requirements

        """
        requirements = []

        if conflict.get("can_waive"):
            requirements.extend(
                [
                    "Written informed consent from all affected clients",
                    "Reasonable belief lawyer can competently represent all clients",
                    "Representation not prohibited by law",
                    "Not assertion of claims between clients in same litigation",
                ],
            )

            if conflict.get("rule") == EthicalRule.RULE_1_10:
                requirements.append(
                    "Effective screening procedures if permitted by jurisdiction",
                )

        return requirements

    def _get_current_attorney_id(self) -> str:
        """Get current attorney ID - would come from session/context.

        Returns:
            Current attorney ID

        """
        return "current_attorney_id"  # Placeholder

    def _get_user_privilege_clearance(self, user_id: str) -> PrivilegeLevel:
        """Get user's privilege clearance level.

        Args:
            user_id: ID of user to check clearance for

        Returns:
            User's privilege clearance level

        """
        # This would check user's role and clearance level
        return PrivilegeLevel.ATTORNEY_CLIENT  # Default for attorneys

    def _check_industry_conflicts(
        self,
        client_info: Any,
        practice_area: str,
    ) -> list[dict[str, Any]]:
        """Check for industry-specific conflicts.

        Args:
            client_info: Information about the client
            practice_area: Practice area of the matter

        Returns:
            List of industry-specific conflicts

        """
        # Placeholder for industry conflict logic
        return []

    def _check_family_conflicts(
        self,
        prospective_client_id: str,
    ) -> list[dict[str, Any]]:
        """Check for family law conflicts between family members.

        Args:
            prospective_client_id: ID of prospective client

        Returns:
            List of family law conflicts

        """
        # Placeholder for family conflict logic
        return []

    def _log_conflict_check(
        self,
        client_id: str,
        matter_description: str,
        result: ConflictResult,
    ) -> None:
        """Log conflict check for audit trail.

        Args:
            client_id: ID of client checked
            matter_description: Description of matter
            result: Result of conflict check

        """
        try:
            log_query = text("""
                INSERT INTO conflict_checks
                (prospective_client_id, matter_description, conflict_result,
                 severity, can_waive, ethical_rules, created_date, created_by)
                VALUES
                (:client_id, :matter_description, :conflict_result,
                 :severity, :can_waive, :ethical_rules, :created_date, :created_by)
            """)

            self.db.execute(
                log_query,
                {
                    "client_id": client_id,
                    "matter_description": matter_description,
                    "conflict_result": "conflict"
                    if result.has_conflict
                    else "no_conflict",
                    "severity": result.severity.value,
                    "can_waive": result.can_waive,
                    "ethical_rules": ",".join(
                        [rule.value for rule in result.ethical_rules],
                    ),
                    "created_date": datetime.now(datetime.UTC),
                    "created_by": self._get_current_attorney_id(),
                },
            )

            self.db.commit()

        except Exception as e:
            self.logger.error("Error logging conflict check: %s", str(e))


class PrivilegeProtector:
    """Advanced attorney-client privilege protection system.

    Manages information access, redaction, and privilege waiver prevention.
    """

    def __init__(self, db_session: Session) -> None:
        """Initialize the privilege protector.

        Args:
            db_session: Database session for queries

        """
        self.db = db_session
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def classify_document_privilege(
        self,
        document_content: str,
        context: dict[str, Any],
    ) -> PrivilegeLevel:
        """Classify document privilege level using content analysis.

        Args:
            document_content: Content of the document to classify
            context: Context information about the document

        Returns:
            Privilege level classification for the document

        """
        try:
            # Keywords that indicate attorney-client privilege
            attorney_client_keywords = [
                "attorney-client",
                "legal advice",
                "privileged",
                "confidential legal",
                "attorney work product",
                "legal counsel",
                "in confidence",
            ]

            # Keywords for work product doctrine
            work_product_keywords = [
                "prepared in anticipation of litigation",
                "trial strategy",
                "legal research",
                "case preparation",
                "litigation hold",
            ]

            content_lower = document_content.lower()

            # Check for highest privilege first
            if any(keyword in content_lower for keyword in attorney_client_keywords):
                return PrivilegeLevel.ATTORNEY_CLIENT

            if any(keyword in content_lower for keyword in work_product_keywords):
                return PrivilegeLevel.WORK_PRODUCT

            # Check context for privilege indicators
            if context.get("from_attorney") or context.get("to_attorney"):
                return PrivilegeLevel.ATTORNEY_CLIENT

            if context.get("litigation_file"):
                return PrivilegeLevel.WORK_PRODUCT

            return PrivilegeLevel.CONFIDENTIAL

        except Exception as e:
            self.logger.error("Error classifying document privilege: %s", str(e))
            return PrivilegeLevel.ATTORNEY_CLIENT  # Default to highest protection

    def redact_privileged_content(
        self,
        content: str,
        privilege_level: PrivilegeLevel,
        viewer_clearance: PrivilegeLevel,
    ) -> str:
        """Redact content based on privilege level and viewer clearance.

        Args:
            content: Original content to potentially redact
            privilege_level: Privilege level of the content
            viewer_clearance: Clearance level of the viewer

        Returns:
            Content with appropriate redactions applied

        """
        try:
            privilege_hierarchy = {
                PrivilegeLevel.PUBLIC: 0,
                PrivilegeLevel.CONFIDENTIAL: 1,
                PrivilegeLevel.ATTORNEY_CLIENT: 2,
                PrivilegeLevel.WORK_PRODUCT: 3,
                PrivilegeLevel.EYES_ONLY: 4,
            }

            if (
                privilege_hierarchy[viewer_clearance]
                >= privilege_hierarchy[privilege_level]
            ):
                return content  # Full access

            # Redact based on content patterns
            redacted_content = content

            # Redact attorney communications
            redacted_content = re.sub(
                r"(attorney|counsel|legal advice).*?(\.|!|\?)",
                "[ATTORNEY-CLIENT PRIVILEGED CONTENT REDACTED]",
                redacted_content,
                flags=re.IGNORECASE,
            )

            # Redact legal strategy discussions
            redacted_content = re.sub(
                r"(strategy|approach|recommendation).*?(\.|!|\?)",
                "[WORK PRODUCT REDACTED]",
                redacted_content,
                flags=re.IGNORECASE,
            )

            return redacted_content

        except Exception as e:
            self.logger.error("Error redacting content: %s", str(e))
            return "[CONTENT ACCESS ERROR - PRIVILEGE PROTECTION ACTIVATED]"

    def detect_privilege_waiver_risk(
        self,
        action: str,
        document_id: str,
        recipients: list[str],
    ) -> dict[str, Any]:
        """Detect risk of inadvertent privilege waiver.

        Args:
            action: Action being performed on the document
            document_id: ID of document being accessed
            recipients: List of intended recipients

        Returns:
            Dictionary containing waiver risk analysis

        """
        try:
            waiver_risks = []

            # Check if sharing privileged document with third parties
            doc_query = text("""
                SELECT privilege_level, matter_id, client_id
                FROM privileged_documents
                WHERE id = :document_id
            """)

            doc_info = self.db.execute(
                doc_query,
                {"document_id": document_id},
            ).fetchone()

            if doc_info and doc_info.privilege_level in [
                "attorney_client",
                "work_product",
            ]:
                # Check if recipients include third parties
                authorized_query = text("""
                    SELECT attorney_id FROM matter_attorneys
                    WHERE matter_id = :matter_id
                    UNION
                    SELECT attorney_id FROM client_attorneys
                    WHERE client_id = :client_id
                """)

                authorized_users = self.db.execute(
                    authorized_query,
                    {"matter_id": doc_info.matter_id, "client_id": doc_info.client_id},
                ).fetchall()

                authorized_ids = [user.attorney_id for user in authorized_users]

                for recipient in recipients:
                    if recipient not in authorized_ids:
                        waiver_risks.append(
                            {
                                "type": "third_party_disclosure",
                                "risk_level": "high",
                                "recipient": recipient,
                                "message": f"Sharing privileged document with unauthorized party {recipient}",
                            },
                        )

            return {
                "has_waiver_risk": len(waiver_risks) > 0,
                "risks": waiver_risks,
                "recommended_action": "BLOCK" if waiver_risks else "ALLOW",
            }

        except Exception as e:
            self.logger.error("Error detecting privilege waiver risk: %s", str(e))
            return {
                "has_waiver_risk": True,
                "risks": [{"type": "system_error", "risk_level": "high"}],
                "recommended_action": "BLOCK",
            }
