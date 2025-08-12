"""
Google Local Services Ads (LSA) Management Service
Automated setup, monitoring, and refund management for law firms
"""

import asyncio
import json
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import httpx
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.ads.googleads.client import GoogleAdsClient
import speech_recognition as sr
from pydub import AudioSegment
import whisper
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from models import Campaign, PlatformAccount, User
from models.lsa import (
    LSAAccount, LSAPracticeArea, LSACallRecording, 
    LSARefundRequest, LSACallQuality, LSABudget
)
from services.ai_content_service import AIContentService
from services.notification_service import NotificationService
from agents.legal_compliance_agent import LegalComplianceAgent
from core.config import settings


class PracticeAreaType(str, Enum):
    """Legal practice areas for LSA"""
    PERSONAL_INJURY = "personal_injury"
    CRIMINAL_DEFENSE = "criminal_defense"
    FAMILY_LAW = "family_law"
    ESTATE_PLANNING = "estate_planning"
    BANKRUPTCY = "bankruptcy"
    IMMIGRATION = "immigration"
    BUSINESS_LAW = "business_law"
    REAL_ESTATE = "real_estate"
    WORKERS_COMP = "workers_compensation"
    SOCIAL_SECURITY = "social_security_disability"
    TAX_LAW = "tax_law"
    INTELLECTUAL_PROPERTY = "intellectual_property"


class CallQualityIssue(str, Enum):
    """Types of call quality issues"""
    WRONG_PRACTICE_AREA = "wrong_practice_area"
    NOT_POTENTIAL_CLIENT = "not_potential_client"
    SPAM_CALL = "spam_call"
    WRONG_LOCATION = "wrong_location"
    DUPLICATE_LEAD = "duplicate_lead"
    TECHNICAL_ISSUE = "technical_issue"
    SOLICITATION = "solicitation"
    EXISTING_CLIENT = "existing_client"


class GoogleLSAService:
    """Comprehensive Google LSA management with AI-powered monitoring."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.ai_service = AIContentService()
        self.notification_service = NotificationService()
        self.legal_agent = LegalComplianceAgent(db)
        
        # Initialize Whisper for call transcription
        self.whisper_model = whisper.load_model("base")
        
        # LSA-specific endpoints
        self.lsa_api_base = "https://localservices.googleapis.com/v1"
        
        # Practice area keywords for validation
        self.practice_area_keywords = {
            PracticeAreaType.PERSONAL_INJURY: [
                "injury", "accident", "car accident", "slip and fall", 
                "medical malpractice", "wrongful death", "hurt", "injured",
                "pain", "suffering", "compensation", "damages"
            ],
            PracticeAreaType.CRIMINAL_DEFENSE: [
                "arrested", "charged", "criminal", "DUI", "DWI", "felony",
                "misdemeanor", "defense", "jail", "prison", "probation"
            ],
            PracticeAreaType.FAMILY_LAW: [
                "divorce", "custody", "child support", "alimony", "separation",
                "adoption", "paternity", "visitation", "marriage"
            ],
            PracticeAreaType.BANKRUPTCY: [
                "bankruptcy", "chapter 7", "chapter 13", "debt", "foreclosure",
                "creditor", "discharge", "liquidation", "reorganization"
            ],
            # Add more practice areas...
        }
        
        # Refund reason templates
        self.refund_templates = {
            CallQualityIssue.WRONG_PRACTICE_AREA: (
                "Call recording analysis shows this lead was seeking {detected_area} "
                "services, not {expected_area} as configured in our LSA profile. "
                "Transcript excerpt: '{evidence}'"
            ),
            CallQualityIssue.NOT_POTENTIAL_CLIENT: (
                "Call analysis indicates this was not a potential new client. "
                "Reason: {reason}. Transcript excerpt: '{evidence}'"
            ),
            CallQualityIssue.SPAM_CALL: (
                "Call identified as spam/solicitation based on pattern analysis. "
                "Indicators: {indicators}. Duration: {duration}s"
            ),
            CallQualityIssue.WRONG_LOCATION: (
                "Caller explicitly stated they are located in {caller_location}, "
                "outside our service area of {service_area}. "
                "Transcript excerpt: '{evidence}'"
            )
        }
    
    async def setup_lsa_account(
        self,
        workspace_id: str,
        business_info: Dict[str, Any],
        practice_areas: List[PracticeAreaType],
        service_areas: List[Dict[str, Any]],
        budget: float
    ) -> Dict[str, Any]:
        """Set up and configure LSA account for a law firm."""
        
        try:
            # Get platform account
            platform_account = await self._get_platform_account(workspace_id)
            if not platform_account:
                raise ValueError("Google Ads account not connected")
            
            # Initialize LSA client
            lsa_client = await self._init_lsa_client(platform_account)
            
            # Create or update LSA account
            lsa_account = await self._create_lsa_account(
                workspace_id,
                business_info,
                platform_account.id
            )
            
            # Configure practice areas
            configured_areas = []
            for practice_area in practice_areas:
                area_config = await self._configure_practice_area(
                    lsa_account.id,
                    practice_area,
                    service_areas
                )
                configured_areas.append(area_config)
            
            # Set up budget and bidding
            budget_config = await self._configure_lsa_budget(
                lsa_account.id,
                budget,
                practice_areas
            )
            
            # Enable call recording and tracking
            call_config = await self._setup_call_tracking(
                lsa_account.id,
                business_info
            )
            
            # Set up automated monitoring
            monitoring_config = await self._setup_automated_monitoring(
                lsa_account.id,
                practice_areas
            )
            
            # Create CrewAI agents for LSA management
            agents_config = await self._create_lsa_agents(
                workspace_id,
                lsa_account.id
            )
            
            return {
                "success": True,
                "lsa_account_id": str(lsa_account.id),
                "status": "active",
                "practice_areas": configured_areas,
                "service_areas": service_areas,
                "budget": budget_config,
                "call_tracking": call_config,
                "monitoring": monitoring_config,
                "agents": agents_config,
                "message": "LSA account successfully configured with automated monitoring"
            }
            
        except Exception as e:
            logger.error(f"Failed to setup LSA account: {str(e)}")
            raise
    
    async def monitor_call_recording(
        self,
        lsa_account_id: str,
        call_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Monitor and analyze LSA call recordings for quality and compliance."""
        
        try:
            # Get LSA account configuration
            lsa_account = await self._get_lsa_account(lsa_account_id)
            if not lsa_account:
                raise ValueError("LSA account not found")
            
            # Download call recording
            audio_data = await self._download_call_recording(
                call_data["recording_url"],
                call_data.get("auth_token")
            )
            
            # Transcribe call using Whisper
            transcript = await self._transcribe_call(audio_data)
            
            # Analyze call quality and relevance
            analysis = await self._analyze_call_quality(
                transcript,
                lsa_account,
                call_data
            )
            
            # Store call recording data
            call_recording = await self._store_call_recording(
                lsa_account_id,
                call_data,
                transcript,
                analysis
            )
            
            # Check if refund is warranted
            if analysis["quality_score"] < 0.5 or analysis["issues"]:
                refund_request = await self._create_refund_request(
                    call_recording,
                    analysis
                )
                
                # Auto-submit refund if confidence is high
                if analysis["refund_confidence"] > 0.8:
                    refund_result = await self._submit_refund_request(
                        refund_request
                    )
                    analysis["refund_submitted"] = True
                    analysis["refund_id"] = refund_result["refund_id"]
            
            # Update LSA performance metrics
            await self._update_lsa_metrics(lsa_account_id, analysis)
            
            # Notify if issues detected
            if analysis["issues"]:
                await self._send_quality_alert(
                    lsa_account,
                    call_recording,
                    analysis
                )
            
            return {
                "success": True,
                "call_id": str(call_recording.id),
                "quality_score": analysis["quality_score"],
                "practice_area_match": analysis["practice_area_match"],
                "issues": analysis["issues"],
                "refund_warranted": analysis.get("refund_warranted", False),
                "refund_submitted": analysis.get("refund_submitted", False),
                "transcript_preview": transcript[:500] + "..." if len(transcript) > 500 else transcript
            }
            
        except Exception as e:
            logger.error(f"Failed to monitor call recording: {str(e)}")
            raise
    
    async def request_lsa_refund(
        self,
        call_recording_id: str,
        manual_reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """Request refund for an LSA call that doesn't meet quality standards."""
        
        try:
            # Get call recording
            call_recording = await self._get_call_recording(call_recording_id)
            if not call_recording:
                raise ValueError("Call recording not found")
            
            # Re-analyze if manual reason provided
            if manual_reason:
                analysis = {
                    "issues": [{"type": "manual", "description": manual_reason}],
                    "refund_confidence": 1.0,
                    "evidence": call_recording.analysis_results.get("evidence", [])
                }
            else:
                analysis = call_recording.analysis_results
            
            # Create refund request
            refund_request = await self._create_refund_request(
                call_recording,
                analysis,
                is_manual=bool(manual_reason)
            )
            
            # Submit to Google
            refund_result = await self._submit_refund_request(refund_request)
            
            # Track refund status
            await self._track_refund_status(refund_request.id)
            
            return {
                "success": True,
                "refund_id": str(refund_request.id),
                "google_refund_id": refund_result["refund_id"],
                "status": refund_result["status"],
                "amount": refund_request.refund_amount,
                "reason": refund_request.reason,
                "evidence_provided": len(refund_request.evidence) > 0,
                "estimated_resolution": refund_result.get("estimated_resolution_date")
            }
            
        except Exception as e:
            logger.error(f"Failed to request LSA refund: {str(e)}")
            raise
    
    async def optimize_lsa_campaigns(
        self,
        workspace_id: str,
        optimization_window_days: int = 30
    ) -> Dict[str, Any]:
        """Optimize LSA campaigns based on performance data."""
        
        try:
            # Get all LSA accounts for workspace
            lsa_accounts = await self._get_workspace_lsa_accounts(workspace_id)
            
            optimizations = []
            
            for account in lsa_accounts:
                # Analyze performance
                performance = await self._analyze_lsa_performance(
                    account.id,
                    optimization_window_days
                )
                
                # Generate optimization recommendations
                recommendations = await self._generate_lsa_optimizations(
                    account,
                    performance
                )
                
                # Apply automatic optimizations
                applied = []
                for rec in recommendations:
                    if rec["auto_apply"] and rec["confidence"] > 0.8:
                        result = await self._apply_lsa_optimization(
                            account.id,
                            rec
                        )
                        applied.append(result)
                
                optimizations.append({
                    "account_id": str(account.id),
                    "business_name": account.business_name,
                    "performance_summary": performance["summary"],
                    "recommendations": recommendations,
                    "applied_optimizations": applied
                })
            
            return {
                "success": True,
                "accounts_optimized": len(optimizations),
                "total_recommendations": sum(
                    len(opt["recommendations"]) for opt in optimizations
                ),
                "auto_applied": sum(
                    len(opt["applied_optimizations"]) for opt in optimizations
                ),
                "optimizations": optimizations
            }
            
        except Exception as e:
            logger.error(f"Failed to optimize LSA campaigns: {str(e)}")
            raise
    
    async def _create_lsa_account(
        self,
        workspace_id: str,
        business_info: Dict[str, Any],
        platform_account_id: str
    ) -> LSAAccount:
        """Create or update LSA account in database."""
        
        # Check if account exists
        query = select(LSAAccount).where(
            and_(
                LSAAccount.workspace_id == workspace_id,
                LSAAccount.platform_account_id == platform_account_id
            )
        )
        result = await self.db.execute(query)
        lsa_account = result.scalar_one_or_none()
        
        if not lsa_account:
            lsa_account = LSAAccount(
                workspace_id=workspace_id,
                platform_account_id=platform_account_id,
                business_name=business_info["name"],
                business_phone=business_info["phone"],
                business_address=business_info["address"],
                license_info=business_info.get("license_info", {}),
                status="pending_verification",
                settings={
                    "auto_refund_enabled": True,
                    "quality_threshold": 0.7,
                    "recording_enabled": True,
                    "ai_monitoring": True
                }
            )
            self.db.add(lsa_account)
        else:
            # Update existing account
            lsa_account.business_name = business_info["name"]
            lsa_account.business_phone = business_info["phone"]
            lsa_account.business_address = business_info["address"]
            lsa_account.license_info = business_info.get("license_info", {})
        
        await self.db.commit()
        return lsa_account
    
    async def _configure_practice_area(
        self,
        lsa_account_id: str,
        practice_area: PracticeAreaType,
        service_areas: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Configure a practice area for LSA account."""
        
        practice_area_config = LSAPracticeArea(
            lsa_account_id=lsa_account_id,
            practice_type=practice_area,
            is_primary=True,  # First one is primary, logic can be enhanced
            service_areas=service_areas,
            keywords=self.practice_area_keywords.get(practice_area, []),
            bid_modifier=1.0,  # Can be adjusted based on competition
            status="active"
        )
        
        self.db.add(practice_area_config)
        await self.db.commit()
        
        return {
            "practice_area": practice_area.value,
            "service_areas": len(service_areas),
            "keywords": len(practice_area_config.keywords),
            "status": "configured"
        }
    
    async def _configure_lsa_budget(
        self,
        lsa_account_id: str,
        monthly_budget: float,
        practice_areas: List[PracticeAreaType]
    ) -> Dict[str, Any]:
        """Configure LSA budget with smart allocation."""
        
        # Distribute budget across practice areas
        budget_per_area = monthly_budget / len(practice_areas)
        
        budget_config = LSABudget(
            lsa_account_id=lsa_account_id,
            monthly_budget=monthly_budget,
            daily_budget=monthly_budget / 30,
            practice_area_budgets={
                area.value: budget_per_area for area in practice_areas
            },
            auto_adjust_enabled=True,
            min_cost_per_lead=25.0,  # Minimum acceptable cost
            max_cost_per_lead=500.0,  # Maximum acceptable cost
            performance_targets={
                "target_leads_per_month": int(monthly_budget / 150),  # Assuming $150 avg
                "target_conversion_rate": 0.3,
                "target_quality_score": 0.8
            }
        )
        
        self.db.add(budget_config)
        await self.db.commit()
        
        return {
            "monthly_budget": monthly_budget,
            "daily_budget": budget_config.daily_budget,
            "practice_area_allocation": budget_config.practice_area_budgets,
            "auto_optimization": True
        }
    
    async def _transcribe_call(self, audio_data: bytes) -> str:
        """Transcribe call recording using Whisper."""
        
        # Save temporary audio file
        temp_path = f"/tmp/lsa_call_{datetime.utcnow().timestamp()}.wav"
        
        try:
            # Convert audio to WAV format if needed
            audio = AudioSegment.from_file(
                io.BytesIO(audio_data),
                format="mp3"  # Adjust based on actual format
            )
            audio.export(temp_path, format="wav")
            
            # Transcribe with Whisper
            result = self.whisper_model.transcribe(
                temp_path,
                language="en",
                task="transcribe"
            )
            
            return result["text"]
            
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    async def _analyze_call_quality(
        self,
        transcript: str,
        lsa_account: LSAAccount,
        call_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze call quality using AI and rule-based checks."""
        
        # Get configured practice areas
        practice_areas = await self._get_account_practice_areas(lsa_account.id)
        
        # Initialize analysis results
        analysis = {
            "quality_score": 1.0,
            "practice_area_match": False,
            "detected_practice_area": None,
            "issues": [],
            "evidence": [],
            "refund_confidence": 0.0,
            "ai_insights": {}
        }
        
        # Check practice area relevance
        for practice_area in practice_areas:
            keywords = self.practice_area_keywords.get(
                practice_area.practice_type,
                []
            )
            
            # Count keyword matches
            matches = sum(
                1 for keyword in keywords
                if keyword.lower() in transcript.lower()
            )
            
            if matches >= 2:  # Threshold for match
                analysis["practice_area_match"] = True
                analysis["detected_practice_area"] = practice_area.practice_type
                break
        
        # If no practice area match, check what they're actually looking for
        if not analysis["practice_area_match"]:
            detected_area = await self._detect_practice_area_ai(transcript)
            
            if detected_area and detected_area not in [
                pa.practice_type for pa in practice_areas
            ]:
                analysis["issues"].append({
                    "type": CallQualityIssue.WRONG_PRACTICE_AREA,
                    "severity": "high",
                    "detected": detected_area,
                    "expected": [pa.practice_type for pa in practice_areas]
                })
                analysis["quality_score"] *= 0.2
                analysis["refund_confidence"] = 0.9
        
        # Check if caller is a potential new client
        pnc_check = await self._check_potential_new_client(transcript)
        if not pnc_check["is_pnc"]:
            analysis["issues"].append({
                "type": CallQualityIssue.NOT_POTENTIAL_CLIENT,
                "severity": "high",
                "reason": pnc_check["reason"]
            })
            analysis["quality_score"] *= 0.3
            analysis["refund_confidence"] = max(
                analysis["refund_confidence"],
                0.8
            )
        
        # Check for spam indicators
        spam_check = await self._check_spam_indicators(
            transcript,
            call_data.get("duration", 0)
        )
        if spam_check["is_spam"]:
            analysis["issues"].append({
                "type": CallQualityIssue.SPAM_CALL,
                "severity": "high",
                "indicators": spam_check["indicators"]
            })
            analysis["quality_score"] = 0.0
            analysis["refund_confidence"] = 1.0
        
        # Extract evidence from transcript
        if analysis["issues"]:
            analysis["evidence"] = await self._extract_evidence(
                transcript,
                analysis["issues"]
            )
        
        # Get AI insights
        analysis["ai_insights"] = await self._get_ai_call_insights(
            transcript,
            analysis
        )
        
        return analysis
    
    async def _detect_practice_area_ai(self, transcript: str) -> Optional[str]:
        """Use AI to detect what legal service the caller needs."""
        
        prompt = f"""
        Analyze this phone call transcript and determine what type of legal service 
        the caller is seeking. Return ONLY one of these practice areas:
        - personal_injury
        - criminal_defense
        - family_law
        - estate_planning
        - bankruptcy
        - immigration
        - business_law
        - real_estate
        - workers_compensation
        - social_security_disability
        - tax_law
        - intellectual_property
        - other (if none of the above)
        
        Transcript: {transcript[:1000]}
        
        Practice area:
        """
        
        response = await self.ai_service.generate_content(
            prompt=prompt,
            content_type="analysis"
        )
        
        detected = response.get("content", "").strip().lower()
        
        # Validate response
        valid_areas = [area.value for area in PracticeAreaType]
        if detected in valid_areas:
            return detected
        
        return None
    
    async def _check_potential_new_client(
        self,
        transcript: str
    ) -> Dict[str, Any]:
        """Check if caller is a potential new client."""
        
        # Indicators of NOT being a PNC
        not_pnc_indicators = [
            # Existing client
            (r"existing client|current client|already your client|work with you before",
             "Existing client"),
            
            # Solicitation
            (r"calling to offer|sell you|marketing services|SEO services|web design",
             "Solicitation call"),
            
            # Wrong number
            (r"wrong number|didn't mean to call|sorry",
             "Wrong number"),
            
            # Information only
            (r"just wanted to know|just checking|general question|how much do you charge",
             "Information seeking only"),
            
            # Already has attorney
            (r"already have an attorney|my lawyer|current attorney",
             "Already represented")
        ]
        
        for pattern, reason in not_pnc_indicators:
            if re.search(pattern, transcript, re.IGNORECASE):
                return {"is_pnc": False, "reason": reason}
        
        # Positive indicators of PNC
        pnc_indicators = [
            r"need an attorney",
            r"looking for a lawyer",
            r"need legal help",
            r"want to hire",
            r"need representation",
            r"free consultation",
            r"case evaluation"
        ]
        
        for pattern in pnc_indicators:
            if re.search(pattern, transcript, re.IGNORECASE):
                return {"is_pnc": True, "reason": "Actively seeking legal representation"}
        
        # Default to PNC if no strong indicators either way
        return {"is_pnc": True, "reason": "No disqualifying factors found"}
    
    async def _create_refund_request(
        self,
        call_recording: LSACallRecording,
        analysis: Dict[str, Any],
        is_manual: bool = False
    ) -> LSARefundRequest:
        """Create a refund request based on call analysis."""
        
        # Determine primary issue
        primary_issue = None
        if analysis["issues"]:
            primary_issue = max(
                analysis["issues"],
                key=lambda x: {"high": 3, "medium": 2, "low": 1}.get(
                    x["severity"], 0
                )
            )
        
        # Build refund reason
        if primary_issue:
            reason_template = self.refund_templates.get(
                primary_issue["type"],
                "Call does not meet quality standards: {evidence}"
            )
            
            reason = reason_template.format(
                detected_area=primary_issue.get(
                    "detected", "unknown"
                ),
                expected_area=primary_issue.get(
                    "expected", ["unknown"]
                )[0] if primary_issue.get("expected") else "unknown",
                evidence=analysis["evidence"][0] if analysis["evidence"] else "See transcript",
                reason=primary_issue.get("reason", "Unknown"),
                indicators=", ".join(
                    primary_issue.get("indicators", [])
                ),
                duration=call_recording.duration_seconds,
                caller_location="Unknown",
                service_area="Configured service area"
            )
        else:
            reason = "Manual review determined call does not meet LSA quality standards"
        
        # Create refund request
        refund_request = LSARefundRequest(
            lsa_account_id=call_recording.lsa_account_id,
            call_recording_id=call_recording.id,
            google_call_id=call_recording.google_call_id,
            reason=reason,
            issue_type=primary_issue["type"] if primary_issue else "manual",
            evidence=analysis.get("evidence", []),
            transcript_excerpt=analysis["evidence"][0][:500] if analysis.get("evidence") else None,
            refund_amount=call_recording.charged_amount,
            status="pending",
            is_manual=is_manual,
            confidence_score=analysis.get("refund_confidence", 0.5)
        )
        
        self.db.add(refund_request)
        await self.db.commit()
        
        return refund_request
    
    async def _submit_refund_request(
        self,
        refund_request: LSARefundRequest
    ) -> Dict[str, Any]:
        """Submit refund request to Google LSA API."""
        
        # Get LSA account credentials
        lsa_account = await self._get_lsa_account(
            refund_request.lsa_account_id
        )
        platform_account = await self._get_platform_account_by_id(
            lsa_account.platform_account_id
        )
        
        # Prepare refund request payload
        payload = {
            "call_id": refund_request.google_call_id,
            "reason": refund_request.reason,
            "category": self._map_issue_to_google_category(
                refund_request.issue_type
            ),
            "evidence": {
                "transcript_excerpt": refund_request.transcript_excerpt,
                "additional_notes": refund_request.evidence
            }
        }
        
        # Submit to Google LSA API
        headers = {
            "Authorization": f"Bearer {platform_account.credentials['access_token']}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.lsa_api_base}/accounts/{lsa_account.google_account_id}/refunds",
                headers=headers,
                json=payload
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Update refund request
                refund_request.google_refund_id = result["refund_id"]
                refund_request.status = "submitted"
                refund_request.submitted_at = datetime.utcnow()
                
                await self.db.commit()
                
                return {
                    "refund_id": result["refund_id"],
                    "status": "submitted",
                    "estimated_resolution_date": result.get(
                        "estimated_resolution_date"
                    )
                }
            else:
                # Handle API error
                error_msg = f"Google LSA API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                
                refund_request.status = "failed"
                refund_request.error_message = error_msg
                await self.db.commit()
                
                raise Exception(error_msg)
    
    async def _create_lsa_agents(
        self,
        workspace_id: str,
        lsa_account_id: str
    ) -> Dict[str, Any]:
        """Create CrewAI agents for LSA management."""
        
        from agents.lsa_monitoring_agent import LSAMonitoringAgent
        from agents.refund_specialist_agent import RefundSpecialistAgent
        
        # Create monitoring agent
        monitoring_agent = LSAMonitoringAgent(
            self.db,
            lsa_account_id=lsa_account_id
        )
        
        # Create refund specialist agent
        refund_agent = RefundSpecialistAgent(
            self.db,
            lsa_account_id=lsa_account_id
        )
        
        # Set up automated tasks
        monitoring_task = await monitoring_agent.create_monitoring_task(
            frequency="real-time",
            quality_threshold=0.7
        )
        
        refund_task = await refund_agent.create_refund_task(
            auto_submit_threshold=0.8,
            review_frequency="daily"
        )
        
        return {
            "monitoring_agent": {
                "id": monitoring_agent.agent_id,
                "status": "active",
                "task_id": monitoring_task["task_id"]
            },
            "refund_agent": {
                "id": refund_agent.agent_id,
                "status": "active",
                "task_id": refund_task["task_id"]
            }
        }
    
    def _map_issue_to_google_category(self, issue_type: str) -> str:
        """Map internal issue types to Google LSA refund categories."""
        
        mapping = {
            CallQualityIssue.WRONG_PRACTICE_AREA: "wrong_business_category",
            CallQualityIssue.NOT_POTENTIAL_CLIENT: "not_potential_customer",
            CallQualityIssue.SPAM_CALL: "spam",
            CallQualityIssue.WRONG_LOCATION: "outside_service_area",
            CallQualityIssue.DUPLICATE_LEAD: "duplicate",
            CallQualityIssue.TECHNICAL_ISSUE: "technical_error",
            CallQualityIssue.EXISTING_CLIENT: "existing_customer"
        }
        
        return mapping.get(issue_type, "other")