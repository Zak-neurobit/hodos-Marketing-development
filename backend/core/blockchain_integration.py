"""Blockchain Audit Integration
Integration layer between existing audit system and blockchain audit logging.
"""

import asyncio
from datetime import datetime, UTC
from typing import Any, Dict, Optional

from core.audit_logger import AuditEventType as StandardAuditEventType, audit_logger
from core.blockchain_audit import (
    AuditEventType as BlockchainEventType,
    blockchain_audit_logger,
    audit_helpers,
    audit_blockchain_context,
)

# Mapping between standard audit events and blockchain events
BLOCKCHAIN_EVENT_MAPPING = {
    # High-priority events that must go to blockchain
    StandardAuditEventType.CAMPAIGN_CREATED: BlockchainEventType.CAMPAIGN_CREATED,
    StandardAuditEventType.CAMPAIGN_UPDATED: BlockchainEventType.CAMPAIGN_MODIFIED,
    StandardAuditEventType.PAYMENT_PROCESSED: BlockchainEventType.PAYMENT_PROCESSED,
    StandardAuditEventType.REFUND_PROCESSED: BlockchainEventType.REFUND_ISSUED,
    StandardAuditEventType.SYSTEM_CONFIG_CHANGED: BlockchainEventType.SYSTEM_CONFIG_CHANGE,
    StandardAuditEventType.SECURITY_ALERT: BlockchainEventType.SYSTEM_SECURITY_EVENT,
    StandardAuditEventType.SECURITY_BREACH_ATTEMPT: BlockchainEventType.SYSTEM_SECURITY_EVENT,
    
    # Agent-related events (critical for AI transparency)
    "agent.decision": BlockchainEventType.AGENT_DECISION,
    "agent.action": BlockchainEventType.AGENT_ACTION,
    "agent.error": BlockchainEventType.AGENT_ERROR,
    "agent.budget_change": BlockchainEventType.AGENT_BUDGET_CHANGE,
}

# Events that require blockchain logging
CRITICAL_EVENT_TYPES = {
    StandardAuditEventType.CAMPAIGN_CREATED,
    StandardAuditEventType.CAMPAIGN_UPDATED,
    StandardAuditEventType.PAYMENT_PROCESSED,
    StandardAuditEventType.REFUND_PROCESSED,
    StandardAuditEventType.SYSTEM_CONFIG_CHANGED,
    StandardAuditEventType.SECURITY_ALERT,
    StandardAuditEventType.SECURITY_BREACH_ATTEMPT,
}


class IntegratedAuditLogger:
    """Integrated audit logger that handles both standard and blockchain logging."""
    
    def __init__(self):
        self.standard_logger = audit_logger
        self.blockchain_logger = blockchain_audit_logger
        self.helpers = audit_helpers
    
    async def initialize(self):
        """Initialize both audit systems."""
        await self.standard_logger.initialize()
        await self.blockchain_logger.initialize()
    
    async def log_event(
        self,
        event_type: StandardAuditEventType,
        action: str,
        user_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ):
        """Log event to both standard and blockchain audit systems."""
        
        # Always log to standard audit system
        await self.standard_logger.log_event(
            event_type=event_type,
            action=action,
            user_id=user_id,
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata,
            **kwargs
        )
        
        # Log critical events to blockchain
        if event_type in CRITICAL_EVENT_TYPES:
            blockchain_event_type = BLOCKCHAIN_EVENT_MAPPING.get(event_type)
            if blockchain_event_type:
                await self.blockchain_logger.log_critical_event(
                    event_type=blockchain_event_type,
                    action=action,
                    actor_id=user_id or "system",
                    actor_type="user" if user_id else "system",
                    workspace_id=workspace_id,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    metadata=metadata,
                )
    
    async def log_agent_event(
        self,
        agent_id: str,
        event_type: str,  # "decision", "action", "error", "budget_change"
        action: str,
        workspace_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Log agent-specific events (always goes to blockchain)."""
        
        # Map to blockchain event type
        blockchain_event_type = BLOCKCHAIN_EVENT_MAPPING.get(f"agent.{event_type}")
        if not blockchain_event_type:
            blockchain_event_type = BlockchainEventType.AGENT_ACTION
        
        # Log to blockchain (critical for AI transparency)
        await self.blockchain_logger.log_critical_event(
            event_type=blockchain_event_type,
            action=action,
            actor_id=agent_id,
            actor_type="agent",
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata,
        )
        
        # Also log to standard system for general tracking
        await self.standard_logger.log_event(
            event_type=StandardAuditEventType.SYSTEM_CONFIG_CHANGED,  # Generic fallback
            action=f"Agent {event_type}: {action}",
            user_id=agent_id,
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata={**(metadata or {}), "actor_type": "agent"},
        )
    
    async def log_financial_event(
        self,
        user_id: str,
        action: str,
        amount: float,
        currency: str = "USD",
        workspace_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Log financial events (always blockchain logged)."""
        
        financial_metadata = {
            "amount": amount,
            "currency": currency,
            **(metadata or {})
        }
        
        # Determine event type based on action
        if "budget" in action.lower():
            blockchain_event_type = BlockchainEventType.BUDGET_ALLOCATED
            standard_event_type = StandardAuditEventType.CAMPAIGN_UPDATED
        elif "payment" in action.lower():
            blockchain_event_type = BlockchainEventType.PAYMENT_PROCESSED
            standard_event_type = StandardAuditEventType.PAYMENT_PROCESSED
        elif "refund" in action.lower():
            blockchain_event_type = BlockchainEventType.REFUND_ISSUED
            standard_event_type = StandardAuditEventType.REFUND_PROCESSED
        else:
            blockchain_event_type = BlockchainEventType.BUDGET_SPENT
            standard_event_type = StandardAuditEventType.CAMPAIGN_UPDATED
        
        # Log to blockchain
        await self.blockchain_logger.log_critical_event(
            event_type=blockchain_event_type,
            action=action,
            actor_id=user_id,
            actor_type="user",
            workspace_id=workspace_id,
            resource_type="campaign" if campaign_id else "financial",
            resource_id=campaign_id,
            metadata=financial_metadata,
        )
        
        # Log to standard system
        await self.standard_logger.log_event(
            event_type=standard_event_type,
            action=action,
            user_id=user_id,
            workspace_id=workspace_id,
            resource_type="campaign" if campaign_id else "financial",
            resource_id=campaign_id,
            metadata=financial_metadata,
        )
    
    async def generate_compliance_report(
        self,
        framework: str,
        workspace_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Generate comprehensive compliance report."""
        
        # Get blockchain compliance report
        from core.blockchain_audit import ComplianceFramework
        framework_enum = ComplianceFramework(framework.lower())
        
        blockchain_report = await self.blockchain_logger.generate_compliance_report(
            framework=framework_enum,
            workspace_id=workspace_id,
            start_date=start_date,
            end_date=end_date,
        )
        
        # Get standard audit statistics
        standard_stats = await self.standard_logger.get_event_statistics(
            workspace_id=workspace_id,
            start_date=start_date,
            end_date=end_date,
        )
        
        # Combine reports
        return {
            "compliance_framework": framework,
            "report_generated": datetime.now(UTC).isoformat(),
            "blockchain_audit": blockchain_report,
            "standard_audit": standard_stats,
            "integrity_verification": await self.blockchain_logger.verify_chain_integrity(),
            "tampering_detection": await self.blockchain_logger.detect_tampering(),
        }
    
    async def export_immutable_proof(self, event_id: str) -> Dict[str, Any]:
        """Export cryptographic proof for an event."""
        return await self.blockchain_logger.export_immutable_proof(event_id)
    
    async def verify_system_integrity(self) -> Dict[str, Any]:
        """Comprehensive system integrity check."""
        return {
            "blockchain_integrity": await self.blockchain_logger.verify_chain_integrity(),
            "tampering_check": await self.blockchain_logger.detect_tampering(),
            "suspicious_activity": await self.standard_logger.get_suspicious_activity(),
            "checked_at": datetime.now(UTC).isoformat(),
        }


# Global integrated logger instance
integrated_audit_logger = IntegratedAuditLogger()


# Convenience decorators and context managers
class audit_critical_action:
    """Decorator for critical actions that need blockchain logging."""
    
    def __init__(
        self,
        action_description: str,
        event_type: BlockchainEventType = BlockchainEventType.SYSTEM_CONFIG_CHANGE,
        actor_type: str = "system",
    ):
        self.action_description = action_description
        self.event_type = event_type
        self.actor_type = actor_type
    
    def __call__(self, func):
        async def wrapper(*args, **kwargs):
            # Extract actor_id from function args/kwargs
            actor_id = kwargs.get("user_id") or kwargs.get("agent_id") or "system"
            workspace_id = kwargs.get("workspace_id")
            
            async with audit_blockchain_context(
                event_type=self.event_type,
                action=f"{self.action_description}: {func.__name__}",
                actor_id=str(actor_id),
                actor_type=self.actor_type,
                workspace_id=workspace_id,
                metadata={"function": func.__name__, "args_count": len(args)},
            ):
                return await func(*args, **kwargs)
        
        return wrapper


# Usage examples and helper functions
async def log_agent_decision(
    agent_id: str,
    decision: str,
    reasoning: str,
    confidence: float,
    workspace_id: Optional[str] = None,
    campaign_id: Optional[str] = None,
    financial_impact: Optional[float] = None,
):
    """High-level function to log AI agent decisions."""
    metadata = {
        "reasoning": reasoning,
        "confidence": confidence,
        "decision_timestamp": datetime.now(UTC).isoformat(),
    }
    
    if financial_impact:
        metadata["financial_impact"] = financial_impact
        metadata["requires_approval"] = financial_impact > 1000.0
    
    await integrated_audit_logger.log_agent_event(
        agent_id=agent_id,
        event_type="decision",
        action=decision,
        workspace_id=workspace_id,
        resource_type="campaign" if campaign_id else None,
        resource_id=campaign_id,
        metadata=metadata,
    )


async def log_budget_modification(
    user_id: str,
    campaign_id: str,
    old_budget: float,
    new_budget: float,
    reason: str,
    workspace_id: Optional[str] = None,
):
    """Log budget modifications with full audit trail."""
    change_amount = new_budget - old_budget
    change_percentage = (change_amount / old_budget * 100) if old_budget > 0 else 0
    
    await integrated_audit_logger.log_financial_event(
        user_id=user_id,
        action=f"Budget modified: {reason}",
        amount=change_amount,
        workspace_id=workspace_id,
        campaign_id=campaign_id,
        metadata={
            "old_budget": old_budget,
            "new_budget": new_budget,
            "change_amount": change_amount,
            "change_percentage": round(change_percentage, 2),
            "reason": reason,
            "requires_approval": abs(change_amount) > 5000.0,
        },
    )


async def log_compliance_checkpoint(
    checkpoint_type: str,
    framework: str,
    result: str,
    details: Dict[str, Any],
    workspace_id: Optional[str] = None,
):
    """Log compliance checkpoints."""
    await integrated_audit_logger.log_event(
        event_type=StandardAuditEventType.SYSTEM_CONFIG_CHANGED,
        action=f"Compliance checkpoint: {checkpoint_type}",
        workspace_id=workspace_id,
        metadata={
            "checkpoint_type": checkpoint_type,
            "framework": framework,
            "result": result,
            "details": details,
            "compliance_timestamp": datetime.now(UTC).isoformat(),
        },
    )


async def emergency_audit_lockdown():
    """Emergency function to lock down audit system and preserve evidence."""
    lockdown_event = {
        "timestamp": datetime.now(UTC).isoformat(),
        "action": "Emergency audit lockdown initiated",
        "reason": "Security incident or tampering detected",
        "blockchain_status": await blockchain_audit_logger.verify_chain_integrity(),
        "suspicious_activity": await audit_logger.get_suspicious_activity(),
    }
    
    # Log to blockchain immediately
    await blockchain_audit_logger.log_critical_event(
        event_type=BlockchainEventType.SYSTEM_SECURITY_EVENT,
        action="Emergency audit lockdown",
        actor_id="system",
        actor_type="system",
        metadata=lockdown_event,
    )
    
    # Force immediate block mining
    if blockchain_audit_logger.pending_events:
        await blockchain_audit_logger._mine_block()
    
    return lockdown_event


# Background monitoring task
async def start_audit_monitoring():
    """Start background monitoring for audit system health."""
    
    async def monitoring_loop():
        while True:
            try:
                # Check every 30 minutes
                await asyncio.sleep(1800)
                
                # Verify blockchain integrity
                integrity = await blockchain_audit_logger.verify_chain_integrity()
                if not integrity["is_valid"]:
                    await emergency_audit_lockdown()
                
                # Check for tampering
                tampering = await blockchain_audit_logger.detect_tampering()
                if tampering["tampering_detected"]:
                    await emergency_audit_lockdown()
                
                # Log health check
                await integrated_audit_logger.log_event(
                    event_type=StandardAuditEventType.SYSTEM_CONFIG_CHANGED,
                    action="Audit system health check",
                    metadata={
                        "blockchain_integrity": integrity["is_valid"],
                        "tampering_detected": tampering["tampering_detected"],
                        "total_blocks": len(blockchain_audit_logger.chain),
                        "pending_events": len(blockchain_audit_logger.pending_events),
                    },
                )
                
            except Exception as e:
                # Log monitoring errors
                await integrated_audit_logger.log_event(
                    event_type=StandardAuditEventType.SYSTEM_ERROR,
                    action="Audit monitoring error",
                    metadata={"error": str(e)},
                )
    
    # Start monitoring task
    asyncio.create_task(monitoring_loop())


# Easy-to-use API for different audit scenarios
class AuditAPI:
    """High-level API for common audit scenarios."""
    
    @staticmethod
    async def agent_decision(
        agent_id: str,
        decision: str,
        reasoning: str,
        confidence: float = 0.8,
        workspace_id: Optional[str] = None,
        **kwargs
    ):
        """Log AI agent decision with full audit trail."""
        return await log_agent_decision(
            agent_id=agent_id,
            decision=decision,
            reasoning=reasoning,
            confidence=confidence,
            workspace_id=workspace_id,
            **kwargs
        )
    
    @staticmethod
    async def budget_change(
        user_id: str,
        campaign_id: str,
        old_budget: float,
        new_budget: float,
        reason: str,
        workspace_id: Optional[str] = None,
    ):
        """Log budget changes with full audit trail."""
        return await log_budget_modification(
            user_id=user_id,
            campaign_id=campaign_id,
            old_budget=old_budget,
            new_budget=new_budget,
            reason=reason,
            workspace_id=workspace_id,
        )
    
    @staticmethod
    async def user_action(
        user_id: str,
        action: str,
        workspace_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Log user actions."""
        return await integrated_audit_logger.log_event(
            event_type=StandardAuditEventType.DATA_UPDATED,
            action=action,
            user_id=user_id,
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata,
        )
    
    @staticmethod
    async def compliance_report(
        framework: str,
        workspace_id: Optional[str] = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Generate compliance report."""
        end_date = datetime.now(UTC)
        start_date = end_date - datetime.timedelta(days=days)
        
        return await integrated_audit_logger.generate_compliance_report(
            framework=framework,
            workspace_id=workspace_id,
            start_date=start_date,
            end_date=end_date,
        )
    
    @staticmethod
    async def system_integrity() -> Dict[str, Any]:
        """Check system integrity."""
        return await integrated_audit_logger.verify_system_integrity()
    
    @staticmethod
    async def export_proof(event_id: str) -> Dict[str, Any]:
        """Export immutable proof for an event."""
        return await integrated_audit_logger.export_immutable_proof(event_id)


# Initialize the integrated system
async def initialize_integrated_audit():
    """Initialize the complete integrated audit system."""
    await integrated_audit_logger.initialize()
    await start_audit_monitoring()
    
    # Log system initialization
    await integrated_audit_logger.log_event(
        event_type=StandardAuditEventType.SYSTEM_CONFIG_CHANGED,
        action="Blockchain audit system initialized",
        metadata={
            "blockchain_enabled": True,
            "immutable_logging": True,
            "compliance_frameworks": ["soc2", "gdpr", "pci_dss"],
        },
    )


# Global audit API instance
audit_api = AuditAPI()