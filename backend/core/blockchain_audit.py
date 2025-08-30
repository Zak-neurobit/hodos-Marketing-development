"""Blockchain Audit Logging System
Immutable audit trail using cryptographic hash chains, Merkle trees, and smart contracts.
SOC2, GDPR, and compliance-ready with tamper detection.
"""

import asyncio
import hashlib
import json
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

try:
    import aiofiles
except ImportError:
    # Fallback to synchronous file operations for testing
    aiofiles = None

import logging
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
from pydantic import BaseModel, Field

try:
    from loguru import logger
except ImportError:
    # Fallback to standard logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

try:
    from core.config import settings
except ImportError:
    # Fallback settings for testing
    class MockSettings:
        REDIS_HOST = "localhost"
        REDIS_PORT = 6379
        REDIS_PASSWORD = None
    settings = MockSettings()


class AuditEventType(str, Enum):
    """Critical audit event types that require blockchain logging."""
    
    # Agent Events (High Priority)
    AGENT_DECISION = "agent.decision"
    AGENT_ACTION = "agent.action"
    AGENT_ERROR = "agent.error"
    AGENT_BUDGET_CHANGE = "agent.budget_change"
    
    # Campaign Events
    CAMPAIGN_CREATED = "campaign.created"
    CAMPAIGN_MODIFIED = "campaign.modified"
    CAMPAIGN_BUDGET_CHANGED = "campaign.budget_changed"
    CAMPAIGN_DELETED = "campaign.deleted"
    
    # User Critical Actions
    USER_PRIVILEGE_ESCALATION = "user.privilege_escalation"
    USER_DATA_ACCESS = "user.data_access"
    USER_FINANCIAL_ACTION = "user.financial_action"
    
    # System Events
    SYSTEM_CONFIG_CHANGE = "system.config_change"
    SYSTEM_SECURITY_EVENT = "system.security_event"
    SYSTEM_COMPLIANCE_CHECK = "system.compliance_check"
    
    # Financial Events
    BUDGET_ALLOCATED = "budget.allocated"
    BUDGET_SPENT = "budget.spent"
    PAYMENT_PROCESSED = "payment.processed"
    REFUND_ISSUED = "refund.issued"


class ComplianceFramework(str, Enum):
    """Supported compliance frameworks."""
    SOC2 = "soc2"
    GDPR = "gdpr"
    PCI_DSS = "pci_dss"
    HIPAA = "hipaa"
    ISO27001 = "iso27001"


@dataclass
class BlockchainEvent:
    """Immutable blockchain audit event."""
    
    # Event identification
    id: str
    timestamp: datetime
    event_type: AuditEventType
    
    # Content
    action: str
    actor_id: str  # User, agent, or system ID
    actor_type: str  # "user", "agent", "system"
    
    # Context
    workspace_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = None
    
    # Blockchain fields
    block_number: int = 0
    previous_hash: str = ""
    merkle_root: str = ""
    digital_signature: str = ""
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class MerkleTree:
    """Merkle tree implementation for batch event verification."""
    
    def __init__(self, events: List[BlockchainEvent]):
        self.events = events
        self.tree = self._build_tree()
        self.root = self.tree[0] if self.tree else ""
    
    def _hash(self, data: str) -> str:
        """Create SHA-256 hash."""
        return hashlib.sha256(data.encode()).hexdigest()
    
    def _build_tree(self) -> List[str]:
        """Build Merkle tree from events."""
        if not self.events:
            return []
        
        # Create leaf hashes
        leaves = [self._hash(json.dumps(asdict(event), sort_keys=True)) 
                 for event in self.events]
        
        tree = leaves[:]
        
        # Build tree bottom-up
        while len(tree) > 1:
            next_level = []
            
            # Process pairs
            for i in range(0, len(tree), 2):
                if i + 1 < len(tree):
                    combined = tree[i] + tree[i + 1]
                else:
                    combined = tree[i] + tree[i]  # Duplicate for odd number
                
                next_level.append(self._hash(combined))
            
            tree = next_level
        
        return tree
    
    def get_proof(self, event_index: int) -> List[str]:
        """Get Merkle proof for event at index."""
        if event_index >= len(self.events):
            return []
        
        proof = []
        current_index = event_index
        current_level = [self._hash(json.dumps(asdict(event), sort_keys=True)) 
                        for event in self.events]
        
        while len(current_level) > 1:
            # Find sibling
            if current_index % 2 == 0:
                # Even index, sibling is on the right
                if current_index + 1 < len(current_level):
                    proof.append(current_level[current_index + 1])
                else:
                    proof.append(current_level[current_index])  # Self if odd length
            else:
                # Odd index, sibling is on the left
                proof.append(current_level[current_index - 1])
            
            # Move to next level
            next_level = []
            for i in range(0, len(current_level), 2):
                if i + 1 < len(current_level):
                    combined = current_level[i] + current_level[i + 1]
                else:
                    combined = current_level[i] + current_level[i]
                
                next_level.append(self._hash(combined))
            
            current_level = next_level
            current_index //= 2
        
        return proof
    
    def verify_proof(self, event: BlockchainEvent, proof: List[str], event_index: int) -> bool:
        """Verify Merkle proof for an event."""
        current_hash = self._hash(json.dumps(asdict(event), sort_keys=True))
        current_index = event_index
        
        for sibling_hash in proof:
            if current_index % 2 == 0:
                combined = current_hash + sibling_hash
            else:
                combined = sibling_hash + current_hash
            
            current_hash = self._hash(combined)
            current_index //= 2
        
        return current_hash == self.root


class SmartContract:
    """Smart contract for audit event validation and rules."""
    
    def __init__(self, name: str, rules: Dict[str, Any]):
        self.name = name
        self.rules = rules
        self.creation_time = datetime.now(UTC)
    
    def validate_event(self, event: BlockchainEvent) -> tuple[bool, List[str]]:
        """Validate event against contract rules."""
        violations = []
        
        # Check required fields
        if "required_fields" in self.rules:
            for field in self.rules["required_fields"]:
                if not getattr(event, field, None):
                    violations.append(f"Missing required field: {field}")
        
        # Check actor permissions
        if "actor_permissions" in self.rules:
            actor_rules = self.rules["actor_permissions"].get(event.actor_type, {})
            allowed_events = actor_rules.get("allowed_events", [])
            
            if allowed_events and event.event_type not in allowed_events:
                violations.append(f"Actor {event.actor_type} not allowed to perform {event.event_type}")
        
        # Check financial limits
        if "financial_limits" in self.rules and event.event_type in [
            AuditEventType.BUDGET_ALLOCATED, 
            AuditEventType.BUDGET_SPENT
        ]:
            amount = event.metadata.get("amount", 0)
            limit = self.rules["financial_limits"].get("max_single_transaction", float('inf'))
            
            if amount > limit:
                violations.append(f"Transaction amount {amount} exceeds limit {limit}")
        
        # Check time constraints
        if "time_constraints" in self.rules:
            constraints = self.rules["time_constraints"]
            current_hour = datetime.now(UTC).hour
            
            if "business_hours_only" in constraints and constraints["business_hours_only"]:
                if not (9 <= current_hour <= 17):
                    violations.append(f"Action not allowed outside business hours: {current_hour}")
        
        return len(violations) == 0, violations


class BlockchainAuditLogger:
    """Immutable blockchain audit logging system."""
    
    def __init__(self):
        self.chain: List[Dict[str, Any]] = []
        self.pending_events: List[BlockchainEvent] = []
        self.smart_contracts: Dict[str, SmartContract] = {}
        self.private_key: Optional[RSAPrivateKey] = None
        self.public_key: Optional[RSAPublicKey] = None
        self.block_size = 10  # Events per block
        self.chain_file = "blockchain_audit.json"
        
        # Initialize default smart contracts
        self._initialize_smart_contracts()
    
    async def initialize(self):
        """Initialize the blockchain audit system."""
        # Generate or load cryptographic keys
        await self._setup_cryptography()
        
        # Load existing blockchain
        await self._load_blockchain()
        
        # Start block mining worker
        asyncio.create_task(self._mining_worker())
        
        logger.info("Blockchain audit logger initialized")
    
    async def log_critical_event(
        self,
        event_type: AuditEventType,
        action: str,
        actor_id: str,
        actor_type: str = "user",
        workspace_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> BlockchainEvent:
        """Log a critical event to the blockchain."""
        
        # Validate input parameters
        if not action or not actor_id:
            raise ValueError("Action and actor_id are required")
        
        if len(action) > 500:
            raise ValueError("Action description too long (max 500 chars)")
        
        # Sanitize metadata
        if metadata:
            metadata = self._sanitize_metadata(metadata)
        
        # Create blockchain event
        event = BlockchainEvent(
            id=str(uuid4()),
            timestamp=datetime.now(UTC),
            event_type=event_type,
            action=action,
            actor_id=actor_id,
            actor_type=actor_type,
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata or {},
        )
        
        # Validate against smart contracts
        for contract_name, contract in self.smart_contracts.items():
            is_valid, violations = contract.validate_event(event)
            if not is_valid:
                logger.warning(f"Smart contract {contract_name} violations: {violations}")
                event.metadata["contract_violations"] = violations
        
        # Add to pending events
        self.pending_events.append(event)
        
        # Mine block if we have enough events
        if len(self.pending_events) >= self.block_size:
            await self._mine_block()
        
        logger.info(f"Blockchain event logged: {event_type} by {actor_type}:{actor_id}")
        return event
    
    async def verify_chain_integrity(self) -> Dict[str, Any]:
        """Verify the integrity of the entire blockchain."""
        verification_result = {
            "is_valid": True,
            "total_blocks": len(self.chain),
            "total_events": sum(len(block.get("events", [])) for block in self.chain),
            "violations": [],
            "last_verified": datetime.now(UTC).isoformat(),
        }
        
        # Verify hash chain
        for i, block in enumerate(self.chain):
            # Verify previous hash link
            if i > 0:
                expected_prev_hash = self._calculate_block_hash(self.chain[i - 1])
                if block["previous_hash"] != expected_prev_hash:
                    verification_result["is_valid"] = False
                    verification_result["violations"].append({
                        "type": "hash_chain_broken",
                        "block_number": i,
                        "expected": expected_prev_hash,
                        "actual": block["previous_hash"],
                    })
            
            # Verify block hash
            calculated_hash = self._calculate_block_hash(block)
            if block["block_hash"] != calculated_hash:
                verification_result["is_valid"] = False
                verification_result["violations"].append({
                    "type": "block_hash_invalid",
                    "block_number": i,
                    "expected": calculated_hash,
                    "actual": block["block_hash"],
                })
            
            # Verify Merkle root
            events = [BlockchainEvent(**event_data) for event_data in block["events"]]
            merkle_tree = MerkleTree(events)
            if block["merkle_root"] != merkle_tree.root:
                verification_result["is_valid"] = False
                verification_result["violations"].append({
                    "type": "merkle_root_invalid",
                    "block_number": i,
                    "expected": merkle_tree.root,
                    "actual": block["merkle_root"],
                })
            
            # Verify digital signature
            if not await self._verify_signature(block):
                verification_result["is_valid"] = False
                verification_result["violations"].append({
                    "type": "signature_invalid",
                    "block_number": i,
                })
        
        return verification_result
    
    async def detect_tampering(self) -> Dict[str, Any]:
        """Detect any signs of tampering in the audit log."""
        tampering_report = {
            "tampering_detected": False,
            "suspicious_patterns": [],
            "integrity_check": await self.verify_chain_integrity(),
            "checked_at": datetime.now(UTC).isoformat(),
        }
        
        # Check for suspicious patterns
        recent_events = await self.query_events(
            start_date=datetime.now(UTC) - timedelta(hours=24)
        )
        
        # Pattern 1: Unusual deletion patterns
        delete_events = [e for e in recent_events 
                        if "delete" in e.action.lower() or "remove" in e.action.lower()]
        if len(delete_events) > 10:  # Threshold
            tampering_report["suspicious_patterns"].append({
                "type": "excessive_deletions",
                "count": len(delete_events),
                "events": [e.id for e in delete_events[:5]],  # Sample
            })
        
        # Pattern 2: Rapid privilege changes
        priv_events = [e for e in recent_events 
                      if e.event_type == AuditEventType.USER_PRIVILEGE_ESCALATION]
        if len(priv_events) > 5:
            tampering_report["suspicious_patterns"].append({
                "type": "rapid_privilege_changes",
                "count": len(priv_events),
            })
        
        # Pattern 3: Off-hours activity
        off_hours_events = [e for e in recent_events 
                           if e.timestamp.hour < 6 or e.timestamp.hour > 22]
        if len(off_hours_events) > 20:
            tampering_report["suspicious_patterns"].append({
                "type": "excessive_off_hours_activity",
                "count": len(off_hours_events),
            })
        
        # Update overall tampering status
        tampering_report["tampering_detected"] = (
            not tampering_report["integrity_check"]["is_valid"] or
            len(tampering_report["suspicious_patterns"]) > 0
        )
        
        return tampering_report
    
    async def query_events(
        self,
        workspace_id: Optional[str] = None,
        actor_id: Optional[str] = None,
        event_types: Optional[List[AuditEventType]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        resource_type: Optional[str] = None,
        limit: int = 1000,
    ) -> List[BlockchainEvent]:
        """Query events from the blockchain with filtering."""
        
        all_events = []
        
        # Extract events from all blocks
        for block in self.chain:
            for event_data in block["events"]:
                event = BlockchainEvent(**event_data)
                
                # Apply filters
                if workspace_id and event.workspace_id != workspace_id:
                    continue
                if actor_id and event.actor_id != actor_id:
                    continue
                if event_types and event.event_type not in event_types:
                    continue
                if resource_type and event.resource_type != resource_type:
                    continue
                if start_date and event.timestamp < start_date:
                    continue
                if end_date and event.timestamp > end_date:
                    continue
                
                all_events.append(event)
        
        # Sort by timestamp (newest first) and apply limit
        all_events.sort(key=lambda x: x.timestamp, reverse=True)
        return all_events[:limit]
    
    async def generate_compliance_report(
        self,
        framework: ComplianceFramework,
        workspace_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Generate compliance report for specified framework."""
        
        if not start_date:
            start_date = datetime.now(UTC) - timedelta(days=30)
        if not end_date:
            end_date = datetime.now(UTC)
        
        # Get events for the period
        events = await self.query_events(
            workspace_id=workspace_id,
            start_date=start_date,
            end_date=end_date,
            limit=10000,
        )
        
        report = {
            "framework": framework,
            "workspace_id": workspace_id,
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "generated_at": datetime.now(UTC).isoformat(),
            "total_events": len(events),
            "blockchain_integrity": await self.verify_chain_integrity(),
            "compliance_metrics": {},
        }
        
        # Framework-specific metrics
        if framework == ComplianceFramework.SOC2:
            report["compliance_metrics"] = await self._generate_soc2_metrics(events)
        elif framework == ComplianceFramework.GDPR:
            report["compliance_metrics"] = await self._generate_gdpr_metrics(events)
        elif framework == ComplianceFramework.PCI_DSS:
            report["compliance_metrics"] = await self._generate_pci_metrics(events)
        
        return report
    
    async def export_immutable_proof(
        self,
        event_id: str,
    ) -> Dict[str, Any]:
        """Export cryptographic proof for a specific event."""
        
        # Find the event in the blockchain
        for block_index, block in enumerate(self.chain):
            for event_index, event_data in enumerate(block["events"]):
                if event_data["id"] == event_id:
                    event = BlockchainEvent(**event_data)
                    
                    # Get Merkle proof
                    block_events = [BlockchainEvent(**e) for e in block["events"]]
                    merkle_tree = MerkleTree(block_events)
                    merkle_proof = merkle_tree.get_proof(event_index)
                    
                    return {
                        "event": asdict(event),
                        "block_number": block_index,
                        "block_hash": block["block_hash"],
                        "merkle_root": block["merkle_root"],
                        "merkle_proof": merkle_proof,
                        "digital_signature": block["signature"],
                        "verification_instructions": {
                            "1": "Verify event hash matches Merkle proof",
                            "2": "Verify Merkle root in block",
                            "3": "Verify block signature with public key",
                            "4": "Verify block hash chain integrity",
                        },
                        "exported_at": datetime.now(UTC).isoformat(),
                    }
        
        raise ValueError(f"Event {event_id} not found in blockchain")
    
    def _initialize_smart_contracts(self):
        """Initialize default smart contracts."""
        
        # Financial Controls Contract
        financial_contract = SmartContract(
            name="financial_controls",
            rules={
                "required_fields": ["actor_id", "action"],
                "financial_limits": {
                    "max_single_transaction": 10000.00,
                    "max_daily_spend": 50000.00,
                },
                "actor_permissions": {
                    "agent": {
                        "allowed_events": [
                            AuditEventType.AGENT_DECISION,
                            AuditEventType.AGENT_ACTION,
                            AuditEventType.BUDGET_SPENT,
                        ],
                    },
                    "user": {
                        "allowed_events": [
                            AuditEventType.CAMPAIGN_CREATED,
                            AuditEventType.CAMPAIGN_MODIFIED,
                            AuditEventType.BUDGET_ALLOCATED,
                        ],
                    },
                },
            },
        )
        
        # Security Controls Contract
        security_contract = SmartContract(
            name="security_controls",
            rules={
                "required_fields": ["actor_id", "action", "timestamp"],
                "time_constraints": {
                    "business_hours_only": False,  # 24/7 for security events
                },
                "actor_permissions": {
                    "system": {
                        "allowed_events": [
                            AuditEventType.SYSTEM_SECURITY_EVENT,
                            AuditEventType.SYSTEM_CONFIG_CHANGE,
                        ],
                    },
                },
            },
        )
        
        self.smart_contracts["financial_controls"] = financial_contract
        self.smart_contracts["security_controls"] = security_contract
    
    async def _setup_cryptography(self):
        """Setup cryptographic keys for signing."""
        try:
            # Try to load existing keys
            if aiofiles:
                async with aiofiles.open("blockchain_private_key.pem", "rb") as f:
                    private_key_bytes = await f.read()
            else:
                with open("blockchain_private_key.pem", "rb") as f:
                    private_key_bytes = f.read()
            
            self.private_key = serialization.load_pem_private_key(
                private_key_bytes, password=None
            )
            self.public_key = self.private_key.public_key()
        except FileNotFoundError:
            # Generate new keys
            self.private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048,
            )
            self.public_key = self.private_key.public_key()
            
            # Save private key
            private_key_bytes = self.private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
            
            if aiofiles:
                async with aiofiles.open("blockchain_private_key.pem", "wb") as f:
                    await f.write(private_key_bytes)
            else:
                with open("blockchain_private_key.pem", "wb") as f:
                    f.write(private_key_bytes)
            
            # Save public key
            public_key_bytes = self.public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
            
            if aiofiles:
                async with aiofiles.open("blockchain_public_key.pem", "wb") as f:
                    await f.write(public_key_bytes)
            else:
                with open("blockchain_public_key.pem", "wb") as f:
                    f.write(public_key_bytes)
    
    async def _load_blockchain(self):
        """Load existing blockchain from file."""
        try:
            if aiofiles:
                async with aiofiles.open(self.chain_file, "r") as f:
                    content = await f.read()
            else:
                with open(self.chain_file, "r") as f:
                    content = f.read()
            
            self.chain = json.loads(content)
            logger.info(f"Loaded blockchain with {len(self.chain)} blocks")
        except FileNotFoundError:
            # Initialize genesis block
            genesis_block = await self._create_genesis_block()
            self.chain = [genesis_block]
            await self._save_blockchain()
            logger.info("Created genesis block")
    
    async def _create_genesis_block(self) -> Dict[str, Any]:
        """Create the genesis block."""
        genesis_event = BlockchainEvent(
            id=str(uuid4()),
            timestamp=datetime.now(UTC),
            event_type=AuditEventType.SYSTEM_CONFIG_CHANGE,
            action="Blockchain audit system initialized",
            actor_id="system",
            actor_type="system",
            metadata={"genesis": True, "version": "1.0"},
        )
        
        merkle_tree = MerkleTree([genesis_event])
        
        block = {
            "block_number": 0,
            "timestamp": datetime.now(UTC).isoformat(),
            "previous_hash": "0" * 64,  # Genesis has no previous hash
            "merkle_root": merkle_tree.root,
            "events": [asdict(genesis_event)],
            "nonce": 0,
            "block_hash": "",
            "signature": "",
        }
        
        # Calculate block hash
        block["block_hash"] = self._calculate_block_hash(block)
        
        # Sign the block
        block["signature"] = await self._sign_block(block)
        
        return block
    
    async def _mine_block(self):
        """Mine a new block with pending events."""
        if not self.pending_events:
            return
        
        # Get previous block hash
        previous_hash = self.chain[-1]["block_hash"] if self.chain else "0" * 64
        
        # Create Merkle tree
        merkle_tree = MerkleTree(self.pending_events)
        
        # Create block
        block = {
            "block_number": len(self.chain),
            "timestamp": datetime.now(UTC).isoformat(),
            "previous_hash": previous_hash,
            "merkle_root": merkle_tree.root,
            "events": [asdict(event) for event in self.pending_events],
            "nonce": 0,
            "block_hash": "",
            "signature": "",
        }
        
        # Simple proof-of-work (find hash with leading zeros)
        block["nonce"] = await self._proof_of_work(block)
        
        # Calculate final block hash
        block["block_hash"] = self._calculate_block_hash(block)
        
        # Sign the block
        block["signature"] = await self._sign_block(block)
        
        # Add to chain
        self.chain.append(block)
        
        # Clear pending events
        self.pending_events.clear()
        
        # Save blockchain
        await self._save_blockchain()
        
        logger.info(f"Mined block {block['block_number']} with {len(block['events'])} events")
    
    async def _proof_of_work(self, block: Dict[str, Any], difficulty: int = 2) -> int:
        """Simple proof-of-work algorithm."""
        nonce = 0
        target = "0" * difficulty
        
        while True:
            block["nonce"] = nonce
            block_hash = self._calculate_block_hash(block)
            
            if block_hash.startswith(target):
                return nonce
            
            nonce += 1
            
            # Prevent infinite loops
            if nonce > 1000000:
                break
        
        return nonce
    
    def _calculate_block_hash(self, block: Dict[str, Any]) -> str:
        """Calculate hash for a block."""
        # Create hash input (exclude hash and signature fields)
        hash_input = {
            "block_number": block["block_number"],
            "timestamp": block["timestamp"],
            "previous_hash": block["previous_hash"],
            "merkle_root": block["merkle_root"],
            "events": block["events"],
            "nonce": block["nonce"],
        }
        
        hash_string = json.dumps(hash_input, sort_keys=True)
        return hashlib.sha256(hash_string.encode()).hexdigest()
    
    async def _sign_block(self, block: Dict[str, Any]) -> str:
        """Digitally sign a block."""
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding
        
        # Create signature input
        signature_input = {
            "block_number": block["block_number"],
            "block_hash": block["block_hash"],
            "merkle_root": block["merkle_root"],
            "timestamp": block["timestamp"],
        }
        
        message = json.dumps(signature_input, sort_keys=True).encode()
        
        signature = self.private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        return signature.hex()
    
    async def _verify_signature(self, block: Dict[str, Any]) -> bool:
        """Verify digital signature of a block."""
        try:
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.asymmetric import padding
            
            # Create signature input
            signature_input = {
                "block_number": block["block_number"],
                "block_hash": block["block_hash"],
                "merkle_root": block["merkle_root"],
                "timestamp": block["timestamp"],
            }
            
            message = json.dumps(signature_input, sort_keys=True).encode()
            signature = bytes.fromhex(block["signature"])
            
            self.public_key.verify(
                signature,
                message,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return True
        except Exception:
            return False
    
    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive information from metadata."""
        sensitive_keys = {
            "password", "token", "secret", "api_key", "private_key",
            "credit_card", "ssn", "bank_account", "auth_token",
        }
        
        sanitized = {}
        for key, value in metadata.items():
            if any(sensitive in key.lower() for sensitive in sensitive_keys):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_metadata(value)
            elif isinstance(value, str) and len(value) > 1000:
                sanitized[key] = value[:1000] + "... [TRUNCATED]"
            else:
                sanitized[key] = value
        
        return sanitized
    
    async def _save_blockchain(self):
        """Save blockchain to file."""
        if aiofiles:
            async with aiofiles.open(self.chain_file, "w") as f:
                await f.write(json.dumps(self.chain, indent=2, default=str))
        else:
            with open(self.chain_file, "w") as f:
                f.write(json.dumps(self.chain, indent=2, default=str))
    
    async def _mining_worker(self):
        """Background worker to mine blocks periodically."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Mine block if we have pending events and enough time has passed
                if self.pending_events:
                    oldest_event = min(self.pending_events, key=lambda x: x.timestamp)
                    age_minutes = (datetime.now(UTC) - oldest_event.timestamp).total_seconds() / 60
                    
                    if age_minutes >= 5:  # Mine after 5 minutes even if not full
                        await self._mine_block()
                
            except Exception as e:
                logger.error(f"Error in mining worker: {e}")
    
    async def _generate_soc2_metrics(self, events: List[BlockchainEvent]) -> Dict[str, Any]:
        """Generate SOC2 compliance metrics."""
        return {
            "security_principle": {
                "access_control_events": len([e for e in events 
                                            if e.event_type == AuditEventType.USER_PRIVILEGE_ESCALATION]),
                "authentication_events": len([e for e in events 
                                            if "auth" in e.event_type.lower()]),
                "failed_access_attempts": len([e for e in events 
                                             if "failed" in e.action.lower()]),
            },
            "availability_principle": {
                "system_uptime_events": len([e for e in events 
                                           if e.event_type == AuditEventType.SYSTEM_CONFIG_CHANGE]),
                "error_events": len([e for e in events 
                                   if e.event_type == AuditEventType.AGENT_ERROR]),
            },
            "processing_integrity": {
                "data_validation_events": len([e for e in events 
                                             if "validation" in e.action.lower()]),
                "integrity_checks": len([e for e in events 
                                       if e.event_type == AuditEventType.SYSTEM_COMPLIANCE_CHECK]),
            },
            "confidentiality": {
                "data_access_events": len([e for e in events 
                                         if e.event_type == AuditEventType.USER_DATA_ACCESS]),
                "export_events": len([e for e in events 
                                    if "export" in e.action.lower()]),
            },
        }
    
    async def _generate_gdpr_metrics(self, events: List[BlockchainEvent]) -> Dict[str, Any]:
        """Generate GDPR compliance metrics."""
        return {
            "data_processing_lawfulness": {
                "consent_events": len([e for e in events 
                                     if "consent" in e.action.lower()]),
                "legitimate_interest_events": len([e for e in events 
                                                 if "legitimate" in e.action.lower()]),
            },
            "data_subject_rights": {
                "access_requests": len([e for e in events 
                                      if "data access request" in e.action.lower()]),
                "deletion_requests": len([e for e in events 
                                        if "deletion request" in e.action.lower()]),
                "portability_requests": len([e for e in events 
                                           if "portability" in e.action.lower()]),
            },
            "data_protection": {
                "encryption_events": len([e for e in events 
                                        if "encrypt" in e.action.lower()]),
                "breach_notifications": len([e for e in events 
                                           if e.event_type == AuditEventType.SYSTEM_SECURITY_EVENT]),
            },
        }
    
    async def _generate_pci_metrics(self, events: List[BlockchainEvent]) -> Dict[str, Any]:
        """Generate PCI DSS compliance metrics."""
        return {
            "access_control": {
                "card_data_access": len([e for e in events 
                                       if "payment" in e.action.lower()]),
                "privilege_changes": len([e for e in events 
                                        if e.event_type == AuditEventType.USER_PRIVILEGE_ESCALATION]),
            },
            "network_security": {
                "firewall_events": len([e for e in events 
                                      if "firewall" in e.action.lower()]),
                "network_config_changes": len([e for e in events 
                                             if "network" in e.action.lower()]),
            },
            "vulnerability_management": {
                "security_scans": len([e for e in events 
                                     if "scan" in e.action.lower()]),
                "patch_events": len([e for e in events 
                                   if "patch" in e.action.lower()]),
            },
        }


# Convenience functions for common audit events
class AuditHelpers:
    """Helper functions for common audit scenarios."""
    
    def __init__(self, blockchain_logger: BlockchainAuditLogger):
        self.logger = blockchain_logger
    
    async def log_agent_decision(
        self,
        agent_id: str,
        decision: str,
        reasoning: str,
        workspace_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
        impact_amount: Optional[float] = None,
    ):
        """Log AI agent decision making."""
        metadata = {
            "reasoning": reasoning,
            "decision_confidence": "high",  # Could be calculated
        }
        
        if impact_amount:
            metadata["financial_impact"] = impact_amount
        
        await self.logger.log_critical_event(
            event_type=AuditEventType.AGENT_DECISION,
            action=f"Agent decision: {decision}",
            actor_id=agent_id,
            actor_type="agent",
            workspace_id=workspace_id,
            resource_type="campaign" if campaign_id else None,
            resource_id=campaign_id,
            metadata=metadata,
        )
    
    async def log_budget_change(
        self,
        user_id: str,
        campaign_id: str,
        old_budget: float,
        new_budget: float,
        workspace_id: Optional[str] = None,
    ):
        """Log budget modifications."""
        await self.logger.log_critical_event(
            event_type=AuditEventType.CAMPAIGN_BUDGET_CHANGED,
            action=f"Budget changed from ${old_budget} to ${new_budget}",
            actor_id=user_id,
            actor_type="user",
            workspace_id=workspace_id,
            resource_type="campaign",
            resource_id=campaign_id,
            metadata={
                "old_budget": old_budget,
                "new_budget": new_budget,
                "change_amount": new_budget - old_budget,
                "change_percentage": ((new_budget - old_budget) / old_budget) * 100 if old_budget > 0 else 0,
            },
        )
    
    async def log_user_action(
        self,
        user_id: str,
        action: str,
        workspace_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Log critical user actions."""
        await self.logger.log_critical_event(
            event_type=AuditEventType.USER_DATA_ACCESS,
            action=action,
            actor_id=user_id,
            actor_type="user",
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata,
        )
    
    async def log_compliance_checkpoint(
        self,
        checkpoint_type: str,
        result: str,
        workspace_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        """Log compliance checkpoints."""
        await self.logger.log_critical_event(
            event_type=AuditEventType.SYSTEM_COMPLIANCE_CHECK,
            action=f"Compliance checkpoint: {checkpoint_type}",
            actor_id="system",
            actor_type="system",
            workspace_id=workspace_id,
            metadata={
                "checkpoint_type": checkpoint_type,
                "result": result,
                "details": details or {},
            },
        )


# Global instances
blockchain_audit_logger = BlockchainAuditLogger()
audit_helpers = AuditHelpers(blockchain_audit_logger)


# Context manager for automatic audit logging
class audit_blockchain_context:
    """Context manager for automatic blockchain audit logging."""
    
    def __init__(
        self,
        event_type: AuditEventType,
        action: str,
        actor_id: str,
        actor_type: str = "user",
        **kwargs,
    ):
        self.event_type = event_type
        self.action = action
        self.actor_id = actor_id
        self.actor_type = actor_type
        self.kwargs = kwargs
        self.start_time = None
        self.error = None
    
    async def __aenter__(self):
        self.start_time = time.time()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        duration_ms = int((time.time() - self.start_time) * 1000)
        
        if exc_type:
            self.error = str(exc_val)
            self.kwargs["metadata"] = self.kwargs.get("metadata", {})
            self.kwargs["metadata"]["error"] = self.error
            self.kwargs["metadata"]["error_type"] = exc_type.__name__
        
        self.kwargs["metadata"] = self.kwargs.get("metadata", {})
        self.kwargs["metadata"]["duration_ms"] = duration_ms
        
        await blockchain_audit_logger.log_critical_event(
            event_type=self.event_type,
            action=self.action,
            actor_id=self.actor_id,
            actor_type=self.actor_type,
            **self.kwargs,
        )


# Integration with existing audit logger
async def initialize_blockchain_audit():
    """Initialize blockchain audit logging."""
    await blockchain_audit_logger.initialize()
    
    # Schedule periodic integrity checks
    asyncio.create_task(_periodic_integrity_check())


async def _periodic_integrity_check():
    """Periodic integrity verification."""
    while True:
        try:
            await asyncio.sleep(3600)  # Check every hour
            
            integrity_result = await blockchain_audit_logger.verify_chain_integrity()
            if not integrity_result["is_valid"]:
                logger.critical(f"BLOCKCHAIN INTEGRITY VIOLATION: {integrity_result['violations']}")
                
                # Log the integrity violation to the blockchain itself
                await blockchain_audit_logger.log_critical_event(
                    event_type=AuditEventType.SYSTEM_SECURITY_EVENT,
                    action="Blockchain integrity violation detected",
                    actor_id="system",
                    actor_type="system",
                    metadata=integrity_result,
                )
            
            # Check for tampering
            tampering_result = await blockchain_audit_logger.detect_tampering()
            if tampering_result["tampering_detected"]:
                logger.critical(f"TAMPERING DETECTED: {tampering_result}")
                
                await blockchain_audit_logger.log_critical_event(
                    event_type=AuditEventType.SYSTEM_SECURITY_EVENT,
                    action="Potential tampering detected",
                    actor_id="system",
                    actor_type="system",
                    metadata=tampering_result,
                )
        
        except Exception as e:
            logger.error(f"Error in periodic integrity check: {e}")


# Usage examples and testing functions
async def demo_blockchain_audit():
    """Demonstration of blockchain audit logging."""
    
    await initialize_blockchain_audit()
    
    # Log some sample events
    await audit_helpers.log_agent_decision(
        agent_id="marketing_agent_001",
        decision="Increase Facebook ad budget by 20%",
        reasoning="CTR improved by 15% in last 24 hours",
        workspace_id="workspace_123",
        campaign_id="campaign_456",
        impact_amount=500.00,
    )
    
    await audit_helpers.log_budget_change(
        user_id="user_789",
        campaign_id="campaign_456",
        old_budget=2500.00,
        new_budget=3000.00,
        workspace_id="workspace_123",
    )
    
    # Generate compliance report
    report = await blockchain_audit_logger.generate_compliance_report(
        framework=ComplianceFramework.SOC2,
        workspace_id="workspace_123",
    )
    
    print("SOC2 Compliance Report:")
    print(json.dumps(report, indent=2, default=str))
    
    # Verify integrity
    integrity = await blockchain_audit_logger.verify_chain_integrity()
    print(f"Blockchain Integrity: {integrity['is_valid']}")
    
    # Export proof for an event
    events = await blockchain_audit_logger.query_events(limit=1)
    if events:
        proof = await blockchain_audit_logger.export_immutable_proof(events[0].id)
        print("Immutable Proof:")
        print(json.dumps(proof, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(demo_blockchain_audit())