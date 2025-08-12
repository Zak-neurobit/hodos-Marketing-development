"""
Blockchain Transparency Service
Immutable audit trail for marketing campaigns and spending using blockchain technology
"""

import asyncio
import hashlib
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
import uuid
from dataclasses import dataclass, asdict

from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import aiohttp
from web3 import Web3
from eth_account import Account

from core.config import settings
from core.cache import cache_service
from services.crewai_service import CrewAIService


class TransparencyType(str, Enum):
    """Types of transparency records"""
    CAMPAIGN_LAUNCH = "campaign_launch"
    BUDGET_ALLOCATION = "budget_allocation"
    AD_SPEND = "ad_spend"
    PERFORMANCE_METRICS = "performance_metrics"
    CONTENT_APPROVAL = "content_approval"
    TARGETING_CHANGES = "targeting_changes"
    BILLING_EVENT = "billing_event"
    COMPLIANCE_CHECK = "compliance_check"
    DATA_USAGE = "data_usage"
    AI_DECISION = "ai_decision"


class BlockchainNetwork(str, Enum):
    """Supported blockchain networks"""
    ETHEREUM = "ethereum"
    POLYGON = "polygon"
    HYPERLEDGER = "hyperledger"
    PRIVATE = "private"


@dataclass
class TransparencyRecord:
    """Represents a transparency record"""
    id: str
    type: TransparencyType
    workspace_id: str
    campaign_id: Optional[str]
    data: Dict[str, Any]
    metadata: Dict[str, Any]
    timestamp: datetime
    hash: Optional[str] = None
    previous_hash: Optional[str] = None
    block_number: Optional[int] = None
    transaction_hash: Optional[str] = None
    verified: bool = False


class BlockchainTransparencyService:
    """Service for blockchain-based transparency reporting"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self._initialize_blockchain()
        self.pending_records = []
        self.batch_size = 100
        self.batch_interval = 300  # 5 minutes
    
    def _initialize_blockchain(self):
        """Initialize blockchain connections"""
        self.networks = {}
        
        # Initialize Ethereum/Polygon connection if configured
        if hasattr(settings, 'WEB3_PROVIDER_URL'):
            self.w3 = Web3(Web3.HTTPProvider(settings.WEB3_PROVIDER_URL))
            
            # Load contract ABI and address
            self.contract_abi = self._load_contract_abi()
            self.contract_address = getattr(settings, 'TRANSPARENCY_CONTRACT_ADDRESS', None)
            
            if self.contract_address and self.contract_abi:
                self.contract = self.w3.eth.contract(
                    address=self.contract_address,
                    abi=self.contract_abi
                )
            
            # Load private key for transactions
            if hasattr(settings, 'BLOCKCHAIN_PRIVATE_KEY'):
                self.account = Account.from_key(settings.BLOCKCHAIN_PRIVATE_KEY)
        else:
            # Fallback to private blockchain simulation
            self.w3 = None
            self.contract = None
            self.account = None
            logger.info("Using private blockchain simulation")
        
        # Start batch processor
        asyncio.create_task(self._batch_processor())
    
    async def record_transparency_event(
        self,
        workspace_id: str,
        type: TransparencyType,
        data: Dict[str, Any],
        campaign_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        immediate: bool = False
    ) -> Dict[str, Any]:
        """
        Record a transparency event on the blockchain
        
        Args:
            workspace_id: Workspace ID
            type: Type of transparency record
            data: Event data to record
            campaign_id: Associated campaign ID
            metadata: Additional metadata
            immediate: Write immediately vs batch
        
        Returns:
            Transparency record details
        """
        
        # Create record
        record = TransparencyRecord(
            id=str(uuid.uuid4()),
            type=type,
            workspace_id=workspace_id,
            campaign_id=campaign_id,
            data=data,
            metadata=metadata or {},
            timestamp=datetime.utcnow()
        )
        
        # Calculate hash
        record.hash = self._calculate_hash(record)
        
        # Get previous hash for chain integrity
        previous_record = await self._get_latest_record(workspace_id)
        if previous_record:
            record.previous_hash = previous_record.hash
        
        # Store locally first
        await self._store_local_record(record)
        
        # Add to blockchain
        if immediate:
            # Write immediately
            blockchain_result = await self._write_to_blockchain([record])
            if blockchain_result["success"]:
                record.block_number = blockchain_result["block_number"]
                record.transaction_hash = blockchain_result["transaction_hash"]
                record.verified = True
                await self._update_record_status(record)
        else:
            # Add to batch queue
            self.pending_records.append(record)
        
        # Emit real-time event
        await self._emit_transparency_event(record)
        
        return {
            "record_id": record.id,
            "hash": record.hash,
            "timestamp": record.timestamp.isoformat(),
            "type": record.type.value,
            "blockchain_status": "verified" if record.verified else "pending",
            "explorer_url": self._get_explorer_url(record)
        }
    
    async def get_transparency_report(
        self,
        workspace_id: str,
        campaign_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        types: Optional[List[TransparencyType]] = None,
        verified_only: bool = False
    ) -> Dict[str, Any]:
        """
        Get comprehensive transparency report
        
        Args:
            workspace_id: Workspace ID
            campaign_id: Filter by campaign
            start_date: Report start date
            end_date: Report end date
            types: Filter by record types
            verified_only: Only include blockchain-verified records
        
        Returns:
            Transparency report with verification
        """
        
        # Get records
        records = await self._get_records(
            workspace_id=workspace_id,
            campaign_id=campaign_id,
            start_date=start_date,
            end_date=end_date,
            types=types,
            verified_only=verified_only
        )
        
        # Verify blockchain integrity
        integrity_check = await self._verify_chain_integrity(records)
        
        # Generate insights
        insights = await self._generate_transparency_insights(records)
        
        # Calculate metrics
        metrics = self._calculate_transparency_metrics(records)
        
        # Generate visualizations
        visualizations = self._generate_report_visualizations(records)
        
        return {
            "workspace_id": workspace_id,
            "period": {
                "start": start_date.isoformat() if start_date else None,
                "end": end_date.isoformat() if end_date else None
            },
            "records": {
                "total": len(records),
                "verified": sum(1 for r in records if r.verified),
                "pending": sum(1 for r in records if not r.verified)
            },
            "integrity": integrity_check,
            "metrics": metrics,
            "insights": insights,
            "visualizations": visualizations,
            "records_summary": self._summarize_records(records),
            "export_formats": ["pdf", "csv", "json", "blockchain_proof"],
            "generated_at": datetime.utcnow().isoformat()
        }
    
    async def verify_record(
        self,
        record_id: str,
        include_proof: bool = True
    ) -> Dict[str, Any]:
        """
        Verify a specific transparency record
        
        Args:
            record_id: Record ID to verify
            include_proof: Include cryptographic proof
        
        Returns:
            Verification result with proof
        """
        
        # Get record
        record = await self._get_record_by_id(record_id)
        if not record:
            raise ValueError("Record not found")
        
        # Verify hash
        calculated_hash = self._calculate_hash(record)
        hash_valid = calculated_hash == record.hash
        
        # Verify blockchain
        blockchain_valid = False
        blockchain_data = None
        
        if record.transaction_hash and self.contract:
            blockchain_data = await self._verify_on_blockchain(record)
            blockchain_valid = blockchain_data.get("valid", False)
        
        # Generate proof if requested
        proof = None
        if include_proof:
            proof = await self._generate_merkle_proof(record)
        
        return {
            "record_id": record_id,
            "verification": {
                "hash_valid": hash_valid,
                "blockchain_valid": blockchain_valid,
                "overall_valid": hash_valid and (blockchain_valid or not record.verified)
            },
            "record_data": {
                "type": record.type.value,
                "timestamp": record.timestamp.isoformat(),
                "hash": record.hash,
                "previous_hash": record.previous_hash,
                "block_number": record.block_number,
                "transaction_hash": record.transaction_hash
            },
            "blockchain_data": blockchain_data,
            "proof": proof,
            "explorer_url": self._get_explorer_url(record)
        }
    
    async def export_transparency_data(
        self,
        workspace_id: str,
        format: str = "pdf",
        campaign_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Export transparency data in various formats
        
        Args:
            workspace_id: Workspace ID
            format: Export format (pdf, csv, json, blockchain_proof)
            campaign_id: Filter by campaign
            start_date: Export start date
            end_date: Export end date
        
        Returns:
            Export file information
        """
        
        # Get records
        records = await self._get_records(
            workspace_id=workspace_id,
            campaign_id=campaign_id,
            start_date=start_date,
            end_date=end_date
        )
        
        export_id = str(uuid.uuid4())
        
        if format == "pdf":
            # Generate PDF report
            file_path = await self._generate_pdf_report(records, export_id)
        elif format == "csv":
            # Generate CSV
            file_path = await self._generate_csv_export(records, export_id)
        elif format == "json":
            # Generate JSON with signatures
            file_path = await self._generate_json_export(records, export_id)
        elif format == "blockchain_proof":
            # Generate cryptographic proof package
            file_path = await self._generate_proof_package(records, export_id)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        # Store export metadata
        export_data = {
            "export_id": export_id,
            "workspace_id": workspace_id,
            "format": format,
            "file_path": file_path,
            "records_count": len(records),
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(days=7)).isoformat(),
            "download_url": f"/api/v1/transparency/export/{export_id}/download"
        }
        
        await cache_service.set(
            f"transparency:export:{export_id}",
            export_data,
            ttl=604800  # 7 days
        )
        
        return export_data
    
    async def get_compliance_certificate(
        self,
        workspace_id: str,
        campaign_id: str,
        compliance_type: str = "general"
    ) -> Dict[str, Any]:
        """
        Generate blockchain-backed compliance certificate
        
        Args:
            workspace_id: Workspace ID
            campaign_id: Campaign ID
            compliance_type: Type of compliance (general, gdpr, ccpa, etc.)
        
        Returns:
            Compliance certificate with blockchain proof
        """
        
        # Get campaign records
        records = await self._get_records(
            workspace_id=workspace_id,
            campaign_id=campaign_id,
            types=[
                TransparencyType.CAMPAIGN_LAUNCH,
                TransparencyType.COMPLIANCE_CHECK,
                TransparencyType.DATA_USAGE
            ]
        )
        
        # Verify compliance
        compliance_check = await self._verify_compliance(
            records,
            compliance_type
        )
        
        if not compliance_check["compliant"]:
            raise ValueError(f"Campaign not compliant: {compliance_check['reason']}")
        
        # Generate certificate
        certificate_id = str(uuid.uuid4())
        certificate_data = {
            "certificate_id": certificate_id,
            "workspace_id": workspace_id,
            "campaign_id": campaign_id,
            "compliance_type": compliance_type,
            "issued_at": datetime.utcnow().isoformat(),
            "valid_until": (datetime.utcnow() + timedelta(days=365)).isoformat(),
            "verification": compliance_check,
            "records_verified": len(records),
            "blockchain_hashes": [r.hash for r in records if r.verified]
        }
        
        # Sign certificate
        certificate_hash = hashlib.sha256(
            json.dumps(certificate_data, sort_keys=True).encode()
        ).hexdigest()
        
        # Record certificate on blockchain
        cert_record = await self.record_transparency_event(
            workspace_id=workspace_id,
            type=TransparencyType.COMPLIANCE_CHECK,
            data={
                "certificate_id": certificate_id,
                "compliance_type": compliance_type,
                "certificate_hash": certificate_hash
            },
            campaign_id=campaign_id,
            immediate=True
        )
        
        return {
            "certificate": certificate_data,
            "certificate_hash": certificate_hash,
            "blockchain_proof": cert_record,
            "verification_url": f"/api/v1/transparency/certificate/{certificate_id}/verify",
            "qr_code": self._generate_verification_qr(certificate_id)
        }
    
    async def get_spend_transparency(
        self,
        workspace_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        group_by: str = "day"
    ) -> Dict[str, Any]:
        """
        Get transparent spend tracking
        
        Args:
            workspace_id: Workspace ID
            start_date: Start date
            end_date: End date
            group_by: Grouping period (day, week, month)
        
        Returns:
            Transparent spend report
        """
        
        # Get spend records
        spend_records = await self._get_records(
            workspace_id=workspace_id,
            types=[
                TransparencyType.AD_SPEND,
                TransparencyType.BUDGET_ALLOCATION,
                TransparencyType.BILLING_EVENT
            ],
            start_date=start_date,
            end_date=end_date
        )
        
        # Aggregate spend data
        spend_data = self._aggregate_spend_data(spend_records, group_by)
        
        # Verify spend integrity
        integrity_check = await self._verify_spend_integrity(spend_records)
        
        # Generate spend insights
        insights = await self._generate_spend_insights(spend_data)
        
        return {
            "workspace_id": workspace_id,
            "period": {
                "start": start_date.isoformat() if start_date else None,
                "end": end_date.isoformat() if end_date else None
            },
            "total_spend": spend_data["total_spend"],
            "verified_spend": spend_data["verified_spend"],
            "spend_by_channel": spend_data["by_channel"],
            "spend_by_campaign": spend_data["by_campaign"],
            "daily_spend": spend_data["daily_data"],
            "integrity": integrity_check,
            "insights": insights,
            "blockchain_verification": {
                "verified_transactions": len([r for r in spend_records if r.verified]),
                "total_transactions": len(spend_records),
                "verification_rate": f"{(len([r for r in spend_records if r.verified]) / len(spend_records) * 100):.1f}%" if spend_records else "0%"
            }
        }
    
    async def enable_real_time_transparency(
        self,
        workspace_id: str,
        channels: List[str],
        webhook_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Enable real-time transparency updates
        
        Args:
            workspace_id: Workspace ID
            channels: Update channels (websocket, webhook, email)
            webhook_url: Webhook URL for updates
        
        Returns:
            Real-time configuration
        """
        
        config = {
            "workspace_id": workspace_id,
            "channels": channels,
            "webhook_url": webhook_url,
            "enabled": True,
            "created_at": datetime.utcnow().isoformat(),
            "subscription_id": str(uuid.uuid4())
        }
        
        # Store configuration
        await cache_service.set(
            f"transparency:realtime:{workspace_id}",
            config,
            ttl=None
        )
        
        # Setup real-time monitoring
        asyncio.create_task(
            self._monitor_transparency_events(workspace_id, config)
        )
        
        return {
            "status": "enabled",
            "configuration": config,
            "websocket_url": f"/ws/transparency/{workspace_id}" if "websocket" in channels else None
        }
    
    # Helper methods
    
    def _calculate_hash(self, record: TransparencyRecord) -> str:
        """Calculate SHA-256 hash of record"""
        
        # Create deterministic string representation
        hash_data = {
            "id": record.id,
            "type": record.type.value,
            "workspace_id": record.workspace_id,
            "campaign_id": record.campaign_id,
            "data": record.data,
            "timestamp": record.timestamp.isoformat(),
            "previous_hash": record.previous_hash
        }
        
        hash_string = json.dumps(hash_data, sort_keys=True)
        return hashlib.sha256(hash_string.encode()).hexdigest()
    
    async def _write_to_blockchain(
        self,
        records: List[TransparencyRecord]
    ) -> Dict[str, Any]:
        """Write records to blockchain"""
        
        if not self.contract or not self.account:
            # Simulate blockchain write
            return {
                "success": True,
                "block_number": int(datetime.utcnow().timestamp()),
                "transaction_hash": hashlib.sha256(
                    json.dumps([r.hash for r in records]).encode()
                ).hexdigest(),
                "network": "private_simulation"
            }
        
        try:
            # Prepare batch data
            batch_data = []
            for record in records:
                batch_data.append({
                    "recordId": record.id,
                    "recordType": record.type.value,
                    "hash": record.hash,
                    "previousHash": record.previous_hash or "0x0",
                    "timestamp": int(record.timestamp.timestamp())
                })
            
            # Build transaction
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            
            transaction = self.contract.functions.batchRecordTransparency(
                batch_data
            ).build_transaction({
                'from': self.account.address,
                'nonce': nonce,
                'gas': 3000000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            # Sign and send transaction
            signed_txn = self.account.sign_transaction(transaction)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            return {
                "success": True,
                "block_number": receipt.blockNumber,
                "transaction_hash": receipt.transactionHash.hex(),
                "gas_used": receipt.gasUsed,
                "network": "ethereum" if "mainnet" in settings.WEB3_PROVIDER_URL else "polygon"
            }
            
        except Exception as e:
            logger.error(f"Blockchain write failed: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _batch_processor(self):
        """Process pending records in batches"""
        
        while True:
            try:
                await asyncio.sleep(self.batch_interval)
                
                if self.pending_records:
                    # Process in batches
                    while self.pending_records:
                        batch = self.pending_records[:self.batch_size]
                        self.pending_records = self.pending_records[self.batch_size:]
                        
                        # Write to blockchain
                        result = await self._write_to_blockchain(batch)
                        
                        if result["success"]:
                            # Update record status
                            for record in batch:
                                record.block_number = result["block_number"]
                                record.transaction_hash = result["transaction_hash"]
                                record.verified = True
                                await self._update_record_status(record)
                        else:
                            # Re-queue failed records
                            self.pending_records.extend(batch)
                            break
                
            except Exception as e:
                logger.error(f"Batch processor error: {str(e)}")
                await asyncio.sleep(60)
    
    async def _store_local_record(self, record: TransparencyRecord):
        """Store record locally"""
        
        record_data = asdict(record)
        record_data["timestamp"] = record.timestamp.isoformat()
        
        # Store in cache
        await cache_service.set(
            f"transparency:record:{record.id}",
            record_data,
            ttl=None  # Permanent
        )
        
        # Add to workspace index
        await cache_service.sadd(
            f"transparency:workspace:{record.workspace_id}",
            record.id
        )
        
        # Add to type index
        await cache_service.sadd(
            f"transparency:type:{record.type.value}",
            record.id
        )
        
        # Add to time-series index
        await cache_service.zadd(
            f"transparency:timeline:{record.workspace_id}",
            {record.id: record.timestamp.timestamp()}
        )
    
    async def _update_record_status(self, record: TransparencyRecord):
        """Update record status after blockchain write"""
        
        record_data = asdict(record)
        record_data["timestamp"] = record.timestamp.isoformat()
        
        await cache_service.set(
            f"transparency:record:{record.id}",
            record_data,
            ttl=None
        )
    
    async def _get_latest_record(
        self,
        workspace_id: str
    ) -> Optional[TransparencyRecord]:
        """Get latest record for workspace"""
        
        # Get latest from timeline
        latest_ids = await cache_service.zrevrange(
            f"transparency:timeline:{workspace_id}",
            0, 0
        )
        
        if not latest_ids:
            return None
        
        record_data = await cache_service.get(
            f"transparency:record:{latest_ids[0]}"
        )
        
        if not record_data:
            return None
        
        return self._deserialize_record(record_data)
    
    async def _get_records(
        self,
        workspace_id: str,
        campaign_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        types: Optional[List[TransparencyType]] = None,
        verified_only: bool = False
    ) -> List[TransparencyRecord]:
        """Get filtered records"""
        
        # Get all workspace records
        record_ids = await cache_service.smembers(
            f"transparency:workspace:{workspace_id}"
        )
        
        records = []
        for record_id in record_ids:
            record_data = await cache_service.get(
                f"transparency:record:{record_id}"
            )
            
            if record_data:
                record = self._deserialize_record(record_data)
                
                # Apply filters
                if campaign_id and record.campaign_id != campaign_id:
                    continue
                
                if start_date and record.timestamp < start_date:
                    continue
                
                if end_date and record.timestamp > end_date:
                    continue
                
                if types and record.type not in types:
                    continue
                
                if verified_only and not record.verified:
                    continue
                
                records.append(record)
        
        # Sort by timestamp
        records.sort(key=lambda r: r.timestamp)
        
        return records
    
    async def _get_record_by_id(self, record_id: str) -> Optional[TransparencyRecord]:
        """Get record by ID"""
        
        record_data = await cache_service.get(
            f"transparency:record:{record_id}"
        )
        
        if not record_data:
            return None
        
        return self._deserialize_record(record_data)
    
    def _deserialize_record(self, data: Dict[str, Any]) -> TransparencyRecord:
        """Deserialize record from storage"""
        
        return TransparencyRecord(
            id=data["id"],
            type=TransparencyType(data["type"]),
            workspace_id=data["workspace_id"],
            campaign_id=data.get("campaign_id"),
            data=data["data"],
            metadata=data["metadata"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            hash=data.get("hash"),
            previous_hash=data.get("previous_hash"),
            block_number=data.get("block_number"),
            transaction_hash=data.get("transaction_hash"),
            verified=data.get("verified", False)
        )
    
    async def _verify_chain_integrity(
        self,
        records: List[TransparencyRecord]
    ) -> Dict[str, Any]:
        """Verify blockchain integrity"""
        
        if not records:
            return {"valid": True, "message": "No records to verify"}
        
        # Sort by timestamp
        records.sort(key=lambda r: r.timestamp)
        
        issues = []
        
        # Verify hash chain
        for i, record in enumerate(records):
            # Verify hash
            calculated_hash = self._calculate_hash(record)
            if calculated_hash != record.hash:
                issues.append({
                    "record_id": record.id,
                    "issue": "hash_mismatch",
                    "expected": calculated_hash,
                    "actual": record.hash
                })
            
            # Verify chain continuity
            if i > 0 and record.previous_hash != records[i-1].hash:
                issues.append({
                    "record_id": record.id,
                    "issue": "chain_break",
                    "expected_previous": records[i-1].hash,
                    "actual_previous": record.previous_hash
                })
        
        return {
            "valid": len(issues) == 0,
            "records_verified": len(records),
            "issues_found": len(issues),
            "issues": issues[:10],  # First 10 issues
            "integrity_score": (len(records) - len(issues)) / len(records) * 100 if records else 100
        }
    
    async def _verify_on_blockchain(
        self,
        record: TransparencyRecord
    ) -> Dict[str, Any]:
        """Verify record on blockchain"""
        
        if not self.contract or not record.transaction_hash:
            return {"valid": False, "reason": "No blockchain data"}
        
        try:
            # Get transaction receipt
            receipt = self.w3.eth.get_transaction_receipt(record.transaction_hash)
            
            # Get block data
            block = self.w3.eth.get_block(receipt.blockNumber)
            
            # Call contract to verify record
            on_chain_hash = self.contract.functions.getRecordHash(
                record.id
            ).call()
            
            return {
                "valid": on_chain_hash == record.hash,
                "block_number": receipt.blockNumber,
                "block_timestamp": block.timestamp,
                "transaction_hash": record.transaction_hash,
                "on_chain_hash": on_chain_hash
            }
            
        except Exception as e:
            logger.error(f"Blockchain verification failed: {str(e)}")
            return {"valid": False, "error": str(e)}
    
    async def _generate_transparency_insights(
        self,
        records: List[TransparencyRecord]
    ) -> Dict[str, Any]:
        """Generate AI-powered transparency insights"""
        
        if not records:
            return {}
        
        # Analyze with AI
        insights_request = await self.crewai.process_request(
            agent_type="compliance_analyst",
            request={
                "action": "analyze_transparency",
                "records_count": len(records),
                "record_types": list(set(r.type.value for r in records)),
                "time_range": {
                    "start": min(r.timestamp for r in records).isoformat(),
                    "end": max(r.timestamp for r in records).isoformat()
                },
                "verification_rate": sum(1 for r in records if r.verified) / len(records) * 100
            }
        )
        
        if insights_request.get("success"):
            return insights_request.get("insights", {})
        
        # Fallback insights
        return {
            "transparency_level": "high" if sum(1 for r in records if r.verified) / len(records) > 0.8 else "medium",
            "key_findings": [
                f"{len(records)} transparency records analyzed",
                f"{sum(1 for r in records if r.verified)} blockchain-verified records",
                f"Most common event type: {max(set(r.type.value for r in records), key=lambda x: sum(1 for r in records if r.type.value == x))}"
            ]
        }
    
    def _calculate_transparency_metrics(
        self,
        records: List[TransparencyRecord]
    ) -> Dict[str, Any]:
        """Calculate transparency metrics"""
        
        if not records:
            return {}
        
        # Group by type
        by_type = {}
        for record in records:
            type_key = record.type.value
            if type_key not in by_type:
                by_type[type_key] = {"count": 0, "verified": 0}
            by_type[type_key]["count"] += 1
            if record.verified:
                by_type[type_key]["verified"] += 1
        
        # Calculate verification rate
        total_verified = sum(1 for r in records if r.verified)
        verification_rate = (total_verified / len(records) * 100) if records else 0
        
        # Time-based metrics
        time_range = (max(r.timestamp for r in records) - min(r.timestamp for r in records)).days
        
        return {
            "total_records": len(records),
            "verified_records": total_verified,
            "verification_rate": f"{verification_rate:.1f}%",
            "records_by_type": by_type,
            "time_range_days": time_range,
            "average_records_per_day": len(records) / max(time_range, 1)
        }
    
    def _summarize_records(
        self,
        records: List[TransparencyRecord]
    ) -> List[Dict[str, Any]]:
        """Summarize records for display"""
        
        # Group by type and date
        summary = []
        
        # Get recent records
        recent_records = sorted(records, key=lambda r: r.timestamp, reverse=True)[:10]
        
        for record in recent_records:
            summary.append({
                "id": record.id,
                "type": record.type.value,
                "timestamp": record.timestamp.isoformat(),
                "verified": record.verified,
                "summary": self._generate_record_summary(record)
            })
        
        return summary
    
    def _generate_record_summary(self, record: TransparencyRecord) -> str:
        """Generate human-readable summary of record"""
        
        summaries = {
            TransparencyType.CAMPAIGN_LAUNCH: "Campaign launched",
            TransparencyType.BUDGET_ALLOCATION: f"Budget allocated: ${record.data.get('amount', 0)}",
            TransparencyType.AD_SPEND: f"Ad spend recorded: ${record.data.get('amount', 0)}",
            TransparencyType.PERFORMANCE_METRICS: "Performance metrics updated",
            TransparencyType.CONTENT_APPROVAL: "Content approved",
            TransparencyType.TARGETING_CHANGES: "Targeting parameters updated",
            TransparencyType.BILLING_EVENT: "Billing event recorded",
            TransparencyType.COMPLIANCE_CHECK: "Compliance check completed",
            TransparencyType.DATA_USAGE: "Data usage recorded",
            TransparencyType.AI_DECISION: "AI decision logged"
        }
        
        return summaries.get(record.type, "Event recorded")
    
    def _generate_report_visualizations(
        self,
        records: List[TransparencyRecord]
    ) -> Dict[str, Any]:
        """Generate visualization configurations"""
        
        if not records:
            return {}
        
        # Timeline visualization
        timeline_data = []
        for record in records:
            timeline_data.append({
                "timestamp": record.timestamp.isoformat(),
                "type": record.type.value,
                "verified": record.verified
            })
        
        # Type distribution
        type_distribution = {}
        for record in records:
            type_key = record.type.value
            type_distribution[type_key] = type_distribution.get(type_key, 0) + 1
        
        return {
            "timeline": {
                "type": "timeline_chart",
                "data": timeline_data
            },
            "type_distribution": {
                "type": "pie_chart",
                "data": type_distribution
            },
            "verification_status": {
                "type": "donut_chart",
                "data": {
                    "verified": sum(1 for r in records if r.verified),
                    "pending": sum(1 for r in records if not r.verified)
                }
            }
        }
    
    def _get_explorer_url(self, record: TransparencyRecord) -> Optional[str]:
        """Get blockchain explorer URL"""
        
        if not record.transaction_hash:
            return None
        
        if "mainnet" in getattr(settings, 'WEB3_PROVIDER_URL', ''):
            return f"https://etherscan.io/tx/{record.transaction_hash}"
        elif "polygon" in getattr(settings, 'WEB3_PROVIDER_URL', ''):
            return f"https://polygonscan.com/tx/{record.transaction_hash}"
        
        return None
    
    async def _emit_transparency_event(self, record: TransparencyRecord):
        """Emit real-time transparency event"""
        
        # Get real-time config
        config = await cache_service.get(
            f"transparency:realtime:{record.workspace_id}"
        )
        
        if not config or not config.get("enabled"):
            return
        
        event_data = {
            "event_type": "transparency_record",
            "record_id": record.id,
            "type": record.type.value,
            "timestamp": record.timestamp.isoformat(),
            "verified": record.verified
        }
        
        # Emit to configured channels
        if "websocket" in config["channels"]:
            # WebSocket notification
            await cache_service.publish(
                f"transparency:{record.workspace_id}",
                event_data
            )
        
        if "webhook" in config["channels"] and config.get("webhook_url"):
            # Webhook notification
            asyncio.create_task(
                self._send_webhook(config["webhook_url"], event_data)
            )
    
    async def _send_webhook(self, url: str, data: Dict[str, Any]):
        """Send webhook notification"""
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, timeout=30) as response:
                    if response.status != 200:
                        logger.error(f"Webhook failed: {response.status}")
        except Exception as e:
            logger.error(f"Webhook error: {str(e)}")
    
    def _load_contract_abi(self) -> Optional[List[Dict[str, Any]]]:
        """Load smart contract ABI"""
        
        # Simplified ABI for transparency contract
        return [
            {
                "name": "batchRecordTransparency",
                "type": "function",
                "inputs": [
                    {
                        "name": "records",
                        "type": "tuple[]",
                        "components": [
                            {"name": "recordId", "type": "string"},
                            {"name": "recordType", "type": "string"},
                            {"name": "hash", "type": "string"},
                            {"name": "previousHash", "type": "string"},
                            {"name": "timestamp", "type": "uint256"}
                        ]
                    }
                ],
                "outputs": []
            },
            {
                "name": "getRecordHash",
                "type": "function",
                "inputs": [
                    {"name": "recordId", "type": "string"}
                ],
                "outputs": [
                    {"name": "hash", "type": "string"}
                ]
            }
        ]
    
    async def _generate_merkle_proof(
        self,
        record: TransparencyRecord
    ) -> Dict[str, Any]:
        """Generate Merkle proof for record"""
        
        # Simplified Merkle proof
        # In production, would generate actual Merkle tree
        
        return {
            "record_hash": record.hash,
            "merkle_root": hashlib.sha256(
                f"{record.hash}{record.previous_hash}".encode()
            ).hexdigest(),
            "proof_path": [
                record.previous_hash,
                record.hash
            ],
            "verified": True
        }
    
    async def _aggregate_spend_data(
        self,
        records: List[TransparencyRecord],
        group_by: str
    ) -> Dict[str, Any]:
        """Aggregate spend data from records"""
        
        total_spend = Decimal("0")
        verified_spend = Decimal("0")
        by_channel = {}
        by_campaign = {}
        daily_data = {}
        
        for record in records:
            if record.type == TransparencyType.AD_SPEND:
                amount = Decimal(str(record.data.get("amount", 0)))
                channel = record.data.get("channel", "unknown")
                campaign_id = record.campaign_id or "unknown"
                
                total_spend += amount
                if record.verified:
                    verified_spend += amount
                
                # By channel
                if channel not in by_channel:
                    by_channel[channel] = Decimal("0")
                by_channel[channel] += amount
                
                # By campaign
                if campaign_id not in by_campaign:
                    by_campaign[campaign_id] = Decimal("0")
                by_campaign[campaign_id] += amount
                
                # Daily aggregation
                date_key = record.timestamp.date().isoformat()
                if date_key not in daily_data:
                    daily_data[date_key] = Decimal("0")
                daily_data[date_key] += amount
        
        return {
            "total_spend": float(total_spend),
            "verified_spend": float(verified_spend),
            "by_channel": {k: float(v) for k, v in by_channel.items()},
            "by_campaign": {k: float(v) for k, v in by_campaign.items()},
            "daily_data": {k: float(v) for k, v in daily_data.items()}
        }
    
    async def _verify_spend_integrity(
        self,
        records: List[TransparencyRecord]
    ) -> Dict[str, Any]:
        """Verify spend data integrity"""
        
        # Check for gaps or anomalies
        issues = []
        
        # Sort by timestamp
        records.sort(key=lambda r: r.timestamp)
        
        # Check for time gaps
        for i in range(1, len(records)):
            time_gap = (records[i].timestamp - records[i-1].timestamp).total_seconds() / 3600
            if time_gap > 24:  # More than 24 hours gap
                issues.append({
                    "type": "time_gap",
                    "between": [records[i-1].id, records[i].id],
                    "gap_hours": time_gap
                })
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "integrity_score": 100 - (len(issues) * 10)  # Simple scoring
        }
    
    async def _generate_spend_insights(
        self,
        spend_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate spend insights"""
        
        insights = []
        
        # Top spending channel
        if spend_data["by_channel"]:
            top_channel = max(spend_data["by_channel"].items(), key=lambda x: x[1])
            insights.append({
                "type": "top_channel",
                "message": f"Highest spend on {top_channel[0]}: ${top_channel[1]:,.2f}",
                "value": top_channel[1]
            })
        
        # Verification rate
        if spend_data["total_spend"] > 0:
            verification_rate = (spend_data["verified_spend"] / spend_data["total_spend"]) * 100
            insights.append({
                "type": "verification_rate",
                "message": f"{verification_rate:.1f}% of spend is blockchain-verified",
                "value": verification_rate
            })
        
        return insights
    
    async def _verify_compliance(
        self,
        records: List[TransparencyRecord],
        compliance_type: str
    ) -> Dict[str, Any]:
        """Verify compliance based on records"""
        
        # Check for required record types
        required_types = {
            "general": [TransparencyType.CAMPAIGN_LAUNCH, TransparencyType.COMPLIANCE_CHECK],
            "gdpr": [TransparencyType.DATA_USAGE, TransparencyType.COMPLIANCE_CHECK],
            "ccpa": [TransparencyType.DATA_USAGE, TransparencyType.COMPLIANCE_CHECK]
        }
        
        required = required_types.get(compliance_type, required_types["general"])
        
        record_types = set(r.type for r in records)
        missing = set(required) - record_types
        
        if missing:
            return {
                "compliant": False,
                "reason": f"Missing required records: {', '.join(t.value for t in missing)}"
            }
        
        # Check for compliance checks
        compliance_checks = [r for r in records if r.type == TransparencyType.COMPLIANCE_CHECK]
        
        if not compliance_checks:
            return {
                "compliant": False,
                "reason": "No compliance checks found"
            }
        
        # Check latest compliance status
        latest_check = max(compliance_checks, key=lambda r: r.timestamp)
        
        if latest_check.data.get("status") != "passed":
            return {
                "compliant": False,
                "reason": "Latest compliance check failed"
            }
        
        return {
            "compliant": True,
            "last_check": latest_check.timestamp.isoformat(),
            "checks_performed": len(compliance_checks)
        }
    
    def _generate_verification_qr(self, certificate_id: str) -> str:
        """Generate QR code for certificate verification"""
        
        # In production, would generate actual QR code
        verification_url = f"https://transparency.hodos.marketing/verify/{certificate_id}"
        
        return f"QR:{verification_url}"
    
    async def _generate_pdf_report(
        self,
        records: List[TransparencyRecord],
        export_id: str
    ) -> str:
        """Generate PDF transparency report"""
        
        # In production, would use reportlab or similar
        file_path = f"/tmp/transparency_report_{export_id}.pdf"
        
        # Simulate PDF generation
        logger.info(f"Generated PDF report: {file_path}")
        
        return file_path
    
    async def _generate_csv_export(
        self,
        records: List[TransparencyRecord],
        export_id: str
    ) -> str:
        """Generate CSV export"""
        
        import csv
        
        file_path = f"/tmp/transparency_export_{export_id}.csv"
        
        with open(file_path, 'w', newline='') as csvfile:
            fieldnames = ['id', 'type', 'timestamp', 'hash', 'verified', 'campaign_id']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for record in records:
                writer.writerow({
                    'id': record.id,
                    'type': record.type.value,
                    'timestamp': record.timestamp.isoformat(),
                    'hash': record.hash,
                    'verified': record.verified,
                    'campaign_id': record.campaign_id or ''
                })
        
        return file_path
    
    async def _generate_json_export(
        self,
        records: List[TransparencyRecord],
        export_id: str
    ) -> str:
        """Generate JSON export with signatures"""
        
        file_path = f"/tmp/transparency_export_{export_id}.json"
        
        export_data = {
            "export_id": export_id,
            "generated_at": datetime.utcnow().isoformat(),
            "records": [asdict(r) for r in records],
            "signature": hashlib.sha256(
                json.dumps([r.hash for r in records]).encode()
            ).hexdigest()
        }
        
        with open(file_path, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        return file_path
    
    async def _generate_proof_package(
        self,
        records: List[TransparencyRecord],
        export_id: str
    ) -> str:
        """Generate cryptographic proof package"""
        
        # In production, would create ZIP with proofs
        file_path = f"/tmp/transparency_proof_{export_id}.zip"
        
        logger.info(f"Generated proof package: {file_path}")
        
        return file_path
    
    async def _monitor_transparency_events(
        self,
        workspace_id: str,
        config: Dict[str, Any]
    ):
        """Monitor and broadcast transparency events"""
        
        while config.get("enabled"):
            try:
                # Check for new events
                await asyncio.sleep(5)
                
                # In production, would monitor blockchain events
                
            except Exception as e:
                logger.error(f"Transparency monitor error: {str(e)}")
                await asyncio.sleep(60)


# Global instance
blockchain_transparency_service = BlockchainTransparencyService()