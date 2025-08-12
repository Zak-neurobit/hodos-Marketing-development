"""
Voice Command Service
Voice-activated campaign management with natural language processing
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Tuple, Union
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
import uuid
import re
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import speech_recognition as sr
from gtts import gTTS
import whisper
import numpy as np

from core.config import settings
from core.cache import cache_service
from services.crewai_service import CrewAIService
from services.openai_service import openai_service
from services.campaign_service import campaign_service
from services.analytics_service import analytics_service


class VoiceCommandType(str, Enum):
    """Types of voice commands"""
    CREATE_CAMPAIGN = "create_campaign"
    UPDATE_CAMPAIGN = "update_campaign"
    PAUSE_CAMPAIGN = "pause_campaign"
    RESUME_CAMPAIGN = "resume_campaign"
    GET_ANALYTICS = "get_analytics"
    SET_BUDGET = "set_budget"
    CHANGE_TARGETING = "change_targeting"
    GENERATE_CONTENT = "generate_content"
    OPTIMIZE_CAMPAIGN = "optimize_campaign"
    SCHEDULE_CAMPAIGN = "schedule_campaign"
    EXPORT_REPORT = "export_report"
    LIST_CAMPAIGNS = "list_campaigns"
    HELP = "help"
    UNKNOWN = "unknown"


class VoiceEngine(str, Enum):
    """Voice recognition engines"""
    WHISPER = "whisper"
    GOOGLE = "google"
    AZURE = "azure"
    AWS_TRANSCRIBE = "aws_transcribe"


@dataclass
class VoiceCommand:
    """Represents a parsed voice command"""
    id: str
    type: VoiceCommandType
    intent: str
    entities: Dict[str, Any]
    confidence: float
    raw_text: str
    timestamp: datetime
    user_id: Optional[str] = None
    workspace_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


@dataclass
class VoiceSession:
    """Voice interaction session"""
    session_id: str
    user_id: str
    workspace_id: str
    started_at: datetime
    last_activity: datetime
    context: Dict[str, Any]
    history: List[VoiceCommand]
    preferences: Dict[str, Any]


class VoiceCommandService:
    """Service for voice-activated campaign management"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self._initialize_voice_engines()
        self._load_command_patterns()
        self.active_sessions = {}
        self.session_timeout = 300  # 5 minutes
    
    def _initialize_voice_engines(self):
        """Initialize voice recognition engines"""
        
        # Initialize Whisper
        if hasattr(settings, 'WHISPER_MODEL_PATH'):
            self.whisper_model = whisper.load_model(
                settings.WHISPER_MODEL_PATH or "base"
            )
        else:
            self.whisper_model = None
        
        # Initialize speech recognizer
        self.recognizer = sr.Recognizer()
        
        # Configure recognition settings
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
    
    def _load_command_patterns(self):
        """Load command patterns and intents"""
        
        self.command_patterns = {
            VoiceCommandType.CREATE_CAMPAIGN: [
                r"create.*campaign",
                r"launch.*campaign",
                r"start.*campaign",
                r"new campaign",
                r"set up.*campaign"
            ],
            VoiceCommandType.UPDATE_CAMPAIGN: [
                r"update.*campaign",
                r"change.*campaign",
                r"modify.*campaign",
                r"edit.*campaign"
            ],
            VoiceCommandType.PAUSE_CAMPAIGN: [
                r"pause.*campaign",
                r"stop.*campaign",
                r"suspend.*campaign",
                r"halt.*campaign"
            ],
            VoiceCommandType.RESUME_CAMPAIGN: [
                r"resume.*campaign",
                r"restart.*campaign",
                r"continue.*campaign",
                r"unpause.*campaign"
            ],
            VoiceCommandType.GET_ANALYTICS: [
                r"show.*analytics",
                r"get.*performance",
                r"how.*doing",
                r"campaign.*results",
                r"show.*metrics"
            ],
            VoiceCommandType.SET_BUDGET: [
                r"set.*budget",
                r"change.*budget",
                r"update.*budget",
                r"increase.*budget",
                r"decrease.*budget"
            ],
            VoiceCommandType.OPTIMIZE_CAMPAIGN: [
                r"optimize.*campaign",
                r"improve.*performance",
                r"enhance.*campaign",
                r"boost.*results"
            ],
            VoiceCommandType.HELP: [
                r"help",
                r"what can.*do",
                r"commands",
                r"options",
                r"assistance"
            ]
        }
        
        # Entity extraction patterns
        self.entity_patterns = {
            "campaign_name": r"(?:campaign |called |named )(['\"]?)([^'\"]+)\1",
            "budget_amount": r"(?:\$|dollars? )?(\d+(?:,\d{3})*(?:\.\d{2})?)",
            "date": r"(?:on |at |by )?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|today|tomorrow|next week)",
            "platform": r"(?:on |for |in )?(facebook|google|instagram|tiktok|linkedin)",
            "percentage": r"(\d+(?:\.\d+)?)\s*(?:percent|%)",
            "metric": r"(impressions|clicks|conversions|ctr|roas|cpc)"
        }
    
    async def process_voice_command(
        self,
        audio_data: bytes,
        user_id: str,
        workspace_id: str,
        session_id: Optional[str] = None,
        engine: VoiceEngine = VoiceEngine.WHISPER,
        language: str = "en",
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Process voice command from audio
        
        Args:
            audio_data: Audio bytes
            user_id: User ID
            workspace_id: Workspace ID
            session_id: Optional session ID for context
            engine: Voice recognition engine
            language: Language code
            db: Database session
        
        Returns:
            Command execution result
        """
        
        # Get or create session
        session = await self._get_or_create_session(
            session_id or str(uuid.uuid4()),
            user_id,
            workspace_id
        )
        
        try:
            # Transcribe audio
            transcription = await self._transcribe_audio(
                audio_data,
                engine,
                language
            )
            
            if not transcription["success"]:
                raise ValueError(f"Transcription failed: {transcription.get('error')}")
            
            # Process text command
            result = await self.process_text_command(
                text=transcription["text"],
                user_id=user_id,
                workspace_id=workspace_id,
                session=session,
                db=db
            )
            
            # Generate voice response
            if result.get("response_text"):
                result["audio_response"] = await self._generate_voice_response(
                    result["response_text"],
                    language
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Voice command processing failed: {str(e)}")
            
            error_response = f"I'm sorry, I couldn't process that command. {str(e)}"
            
            return {
                "success": False,
                "error": str(e),
                "response_text": error_response,
                "audio_response": await self._generate_voice_response(
                    error_response,
                    language
                )
            }
    
    async def process_text_command(
        self,
        text: str,
        user_id: str,
        workspace_id: str,
        session: Optional[VoiceSession] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Process text-based voice command
        
        Args:
            text: Command text
            user_id: User ID
            workspace_id: Workspace ID
            session: Optional voice session
            db: Database session
        
        Returns:
            Command execution result
        """
        
        # Parse command
        command = await self._parse_command(
            text,
            user_id,
            workspace_id,
            session
        )
        
        # Log command
        logger.info(f"Parsed voice command: {command.type.value} - {command.intent}")
        
        # Execute command
        try:
            if command.type == VoiceCommandType.CREATE_CAMPAIGN:
                result = await self._handle_create_campaign(command, db)
            elif command.type == VoiceCommandType.UPDATE_CAMPAIGN:
                result = await self._handle_update_campaign(command, db)
            elif command.type == VoiceCommandType.PAUSE_CAMPAIGN:
                result = await self._handle_pause_campaign(command, db)
            elif command.type == VoiceCommandType.RESUME_CAMPAIGN:
                result = await self._handle_resume_campaign(command, db)
            elif command.type == VoiceCommandType.GET_ANALYTICS:
                result = await self._handle_get_analytics(command, db)
            elif command.type == VoiceCommandType.SET_BUDGET:
                result = await self._handle_set_budget(command, db)
            elif command.type == VoiceCommandType.OPTIMIZE_CAMPAIGN:
                result = await self._handle_optimize_campaign(command, db)
            elif command.type == VoiceCommandType.HELP:
                result = await self._handle_help_command(command)
            else:
                # Use AI for complex commands
                result = await self._handle_complex_command(command, db)
            
            # Update session
            if session:
                session.history.append(command)
                session.last_activity = datetime.utcnow()
                await self._save_session(session)
            
            return {
                "success": True,
                "command": {
                    "type": command.type.value,
                    "intent": command.intent,
                    "confidence": command.confidence
                },
                "result": result,
                "response_text": result.get("message", "Command executed successfully")
            }
            
        except Exception as e:
            logger.error(f"Command execution failed: {str(e)}")
            
            return {
                "success": False,
                "error": str(e),
                "response_text": f"Failed to execute command: {str(e)}"
            }
    
    async def start_voice_interaction(
        self,
        user_id: str,
        workspace_id: str,
        preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Start a voice interaction session
        
        Args:
            user_id: User ID
            workspace_id: Workspace ID
            preferences: User preferences
        
        Returns:
            Session information
        """
        
        session_id = str(uuid.uuid4())
        
        session = VoiceSession(
            session_id=session_id,
            user_id=user_id,
            workspace_id=workspace_id,
            started_at=datetime.utcnow(),
            last_activity=datetime.utcnow(),
            context={},
            history=[],
            preferences=preferences or {}
        )
        
        self.active_sessions[session_id] = session
        
        # Generate welcome message
        welcome_text = "Hello! I'm your AI marketing assistant. How can I help you manage your campaigns today?"
        
        return {
            "session_id": session_id,
            "status": "active",
            "welcome_text": welcome_text,
            "audio_welcome": await self._generate_voice_response(
                welcome_text,
                preferences.get("language", "en") if preferences else "en"
            ),
            "available_commands": self._get_available_commands()
        }
    
    async def end_voice_interaction(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """End voice interaction session"""
        
        session = self.active_sessions.get(session_id)
        
        if not session:
            return {
                "success": False,
                "error": "Session not found"
            }
        
        # Save session summary
        summary = {
            "session_id": session_id,
            "duration": (datetime.utcnow() - session.started_at).total_seconds(),
            "commands_executed": len(session.history),
            "command_types": list(set(cmd.type.value for cmd in session.history))
        }
        
        await cache_service.set(
            f"voice:session:summary:{session_id}",
            summary,
            ttl=86400 * 30  # 30 days
        )
        
        # Remove active session
        del self.active_sessions[session_id]
        
        goodbye_text = "Thank you for using voice commands. Have a great day!"
        
        return {
            "success": True,
            "summary": summary,
            "goodbye_text": goodbye_text,
            "audio_goodbye": await self._generate_voice_response(goodbye_text, "en")
        }
    
    async def get_voice_shortcuts(
        self,
        user_id: str
    ) -> Dict[str, Any]:
        """Get personalized voice shortcuts"""
        
        # Get user's most used commands
        command_history = await self._get_command_history(user_id)
        
        # Generate shortcuts
        shortcuts = []
        
        # Most used campaigns
        campaign_shortcuts = await self._generate_campaign_shortcuts(user_id)
        shortcuts.extend(campaign_shortcuts)
        
        # Common actions
        action_shortcuts = [
            {
                "phrase": "Daily report",
                "action": "Show me today's campaign performance",
                "category": "analytics"
            },
            {
                "phrase": "Pause all",
                "action": "Pause all active campaigns",
                "category": "control"
            },
            {
                "phrase": "Quick optimize",
                "action": "Optimize top 3 campaigns",
                "category": "optimization"
            }
        ]
        shortcuts.extend(action_shortcuts)
        
        # Custom shortcuts from history
        custom_shortcuts = await self._generate_custom_shortcuts(command_history)
        shortcuts.extend(custom_shortcuts)
        
        return {
            "shortcuts": shortcuts,
            "total": len(shortcuts),
            "categories": list(set(s["category"] for s in shortcuts))
        }
    
    # Command handlers
    
    async def _handle_create_campaign(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle create campaign command"""
        
        # Extract campaign details
        campaign_name = command.entities.get("campaign_name", f"Voice Campaign {datetime.utcnow().strftime('%Y%m%d')}")
        budget = command.entities.get("budget_amount", 1000)
        platform = command.entities.get("platform", "google")
        
        # Use AI to fill in missing details
        campaign_details = await self._enhance_campaign_details(
            name=campaign_name,
            budget=budget,
            platform=platform,
            context=command.raw_text
        )
        
        # Create campaign
        campaign = await campaign_service.create_campaign(
            workspace_id=command.workspace_id,
            name=campaign_details["name"],
            type=campaign_details["type"],
            budget=campaign_details["budget"],
            platforms=[platform],
            settings=campaign_details["settings"],
            db=db
        )
        
        return {
            "campaign_id": campaign.id,
            "message": f"Created campaign '{campaign_name}' with a budget of ${budget} on {platform}",
            "details": campaign_details
        }
    
    async def _handle_update_campaign(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle update campaign command"""
        
        # Find campaign
        campaign_name = command.entities.get("campaign_name")
        if not campaign_name:
            # Try to get from context
            campaign_id = command.context.get("last_campaign_id")
            if not campaign_id:
                raise ValueError("Please specify which campaign to update")
        else:
            # Search for campaign by name
            campaigns = await campaign_service.search_campaigns(
                workspace_id=command.workspace_id,
                query=campaign_name,
                db=db
            )
            if not campaigns:
                raise ValueError(f"Campaign '{campaign_name}' not found")
            campaign_id = campaigns[0].id
        
        # Extract update details
        updates = {}
        if "budget_amount" in command.entities:
            updates["budget"] = command.entities["budget_amount"]
        
        # Apply updates
        updated_campaign = await campaign_service.update_campaign(
            campaign_id=campaign_id,
            updates=updates,
            db=db
        )
        
        return {
            "campaign_id": campaign_id,
            "message": f"Updated campaign successfully",
            "updates": updates
        }
    
    async def _handle_pause_campaign(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle pause campaign command"""
        
        # Get campaign
        campaign_name = command.entities.get("campaign_name")
        
        if campaign_name == "all":
            # Pause all campaigns
            campaigns = await campaign_service.get_active_campaigns(
                workspace_id=command.workspace_id,
                db=db
            )
            
            paused_count = 0
            for campaign in campaigns:
                await campaign_service.pause_campaign(campaign.id, db=db)
                paused_count += 1
            
            return {
                "message": f"Paused {paused_count} active campaigns",
                "count": paused_count
            }
        else:
            # Pause specific campaign
            campaign_id = await self._find_campaign_by_name(
                campaign_name,
                command.workspace_id,
                db
            )
            
            await campaign_service.pause_campaign(campaign_id, db=db)
            
            return {
                "campaign_id": campaign_id,
                "message": f"Paused campaign '{campaign_name}'"
            }
    
    async def _handle_resume_campaign(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle resume campaign command"""
        
        campaign_name = command.entities.get("campaign_name")
        campaign_id = await self._find_campaign_by_name(
            campaign_name,
            command.workspace_id,
            db
        )
        
        await campaign_service.resume_campaign(campaign_id, db=db)
        
        return {
            "campaign_id": campaign_id,
            "message": f"Resumed campaign '{campaign_name}'"
        }
    
    async def _handle_get_analytics(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle get analytics command"""
        
        # Extract parameters
        campaign_name = command.entities.get("campaign_name")
        metric = command.entities.get("metric", "all")
        date_range = command.entities.get("date", "today")
        
        # Parse date range
        if date_range == "today":
            start_date = datetime.utcnow().replace(hour=0, minute=0, second=0)
            end_date = datetime.utcnow()
        elif date_range == "yesterday":
            start_date = (datetime.utcnow() - timedelta(days=1)).replace(hour=0, minute=0, second=0)
            end_date = start_date + timedelta(days=1)
        else:
            # Default to last 7 days
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=7)
        
        # Get analytics
        if campaign_name:
            # Specific campaign
            campaign_id = await self._find_campaign_by_name(
                campaign_name,
                command.workspace_id,
                db
            )
            
            analytics = await analytics_service.get_campaign_analytics(
                campaign_id=campaign_id,
                start_date=start_date,
                end_date=end_date,
                db=db
            )
            
            # Format response
            message = self._format_analytics_response(
                analytics,
                campaign_name,
                metric
            )
        else:
            # All campaigns
            analytics = await analytics_service.get_workspace_analytics(
                workspace_id=command.workspace_id,
                start_date=start_date,
                end_date=end_date,
                db=db
            )
            
            message = self._format_workspace_analytics_response(
                analytics,
                metric
            )
        
        return {
            "message": message,
            "analytics": analytics,
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            }
        }
    
    async def _handle_set_budget(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle set budget command"""
        
        campaign_name = command.entities.get("campaign_name")
        budget_amount = command.entities.get("budget_amount")
        
        if not budget_amount:
            raise ValueError("Please specify the budget amount")
        
        campaign_id = await self._find_campaign_by_name(
            campaign_name,
            command.workspace_id,
            db
        )
        
        # Update budget
        await campaign_service.update_campaign(
            campaign_id=campaign_id,
            updates={"budget": budget_amount},
            db=db
        )
        
        return {
            "campaign_id": campaign_id,
            "message": f"Set budget for '{campaign_name}' to ${budget_amount}",
            "new_budget": budget_amount
        }
    
    async def _handle_optimize_campaign(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle optimize campaign command"""
        
        campaign_name = command.entities.get("campaign_name")
        
        if campaign_name:
            # Optimize specific campaign
            campaign_id = await self._find_campaign_by_name(
                campaign_name,
                command.workspace_id,
                db
            )
            
            optimization = await self.crewai.process_request(
                agent_type="campaign_optimizer",
                request={
                    "action": "optimize_campaign",
                    "campaign_id": campaign_id,
                    "optimization_goals": ["maximize_roas", "reduce_cpc"]
                }
            )
            
            message = f"Optimized '{campaign_name}'. Expected improvement: {optimization.get('expected_improvement', 'N/A')}"
        else:
            # Optimize all campaigns
            optimization = await self.crewai.process_request(
                agent_type="campaign_optimizer",
                request={
                    "action": "optimize_workspace_campaigns",
                    "workspace_id": command.workspace_id,
                    "top_n": 5
                }
            )
            
            message = f"Optimized top campaigns. Average expected improvement: {optimization.get('avg_improvement', 'N/A')}"
        
        return {
            "message": message,
            "optimization": optimization
        }
    
    async def _handle_help_command(
        self,
        command: VoiceCommand
    ) -> Dict[str, Any]:
        """Handle help command"""
        
        help_text = """Here are some things you can say:
        
        - "Create a new campaign called [name] with budget [amount]"
        - "Pause my [campaign name] campaign"
        - "Show me analytics for today"
        - "Set budget to [amount] for [campaign]"
        - "Optimize my campaigns"
        - "What's my best performing campaign?"
        - "Export last month's report"
        
        You can also ask questions like:
        - "How much did I spend yesterday?"
        - "What's my average cost per click?"
        - "Which campaign has the best ROI?"
        """
        
        return {
            "message": help_text,
            "commands": self._get_available_commands()
        }
    
    async def _handle_complex_command(
        self,
        command: VoiceCommand,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Handle complex commands using AI"""
        
        # Use AI to understand and execute complex commands
        ai_response = await self.crewai.process_request(
            agent_type="campaign_manager",
            request={
                "action": "interpret_voice_command",
                "command_text": command.raw_text,
                "workspace_id": command.workspace_id,
                "context": command.context
            }
        )
        
        if ai_response.get("success"):
            # Execute the interpreted action
            action = ai_response.get("action")
            params = ai_response.get("parameters", {})
            
            # Route to appropriate handler
            if action == "create_campaign":
                return await self._handle_create_campaign(
                    VoiceCommand(
                        id=command.id,
                        type=VoiceCommandType.CREATE_CAMPAIGN,
                        intent=action,
                        entities=params,
                        confidence=0.8,
                        raw_text=command.raw_text,
                        timestamp=command.timestamp,
                        user_id=command.user_id,
                        workspace_id=command.workspace_id
                    ),
                    db
                )
            # Add more action routing as needed
            
            return {
                "message": ai_response.get("response", "Command executed"),
                "action": action,
                "result": ai_response.get("result")
            }
        else:
            return {
                "message": "I couldn't understand that command. Could you please rephrase?",
                "suggestion": self._suggest_similar_command(command.raw_text)
            }
    
    # Helper methods
    
    async def _transcribe_audio(
        self,
        audio_data: bytes,
        engine: VoiceEngine,
        language: str
    ) -> Dict[str, Any]:
        """Transcribe audio to text"""
        
        try:
            if engine == VoiceEngine.WHISPER and self.whisper_model:
                # Use Whisper
                # Convert audio bytes to numpy array
                audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
                
                result = self.whisper_model.transcribe(
                    audio_array,
                    language=language
                )
                
                return {
                    "success": True,
                    "text": result["text"],
                    "language": result.get("language", language)
                }
                
            elif engine == VoiceEngine.GOOGLE:
                # Use Google Speech Recognition
                audio = sr.AudioData(audio_data, 16000, 2)
                
                text = self.recognizer.recognize_google(
                    audio,
                    language=language
                )
                
                return {
                    "success": True,
                    "text": text,
                    "language": language
                }
            else:
                raise ValueError(f"Unsupported engine: {engine}")
                
        except Exception as e:
            logger.error(f"Transcription error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _generate_voice_response(
        self,
        text: str,
        language: str
    ) -> Optional[bytes]:
        """Generate voice response from text"""
        
        try:
            # Use gTTS for simple TTS
            tts = gTTS(text=text, lang=language[:2])  # Use language code
            
            # Save to bytes
            import io
            audio_buffer = io.BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_buffer.seek(0)
            
            return audio_buffer.read()
            
        except Exception as e:
            logger.error(f"Voice generation error: {str(e)}")
            return None
    
    async def _parse_command(
        self,
        text: str,
        user_id: str,
        workspace_id: str,
        session: Optional[VoiceSession]
    ) -> VoiceCommand:
        """Parse voice command from text"""
        
        text_lower = text.lower()
        
        # Detect command type
        command_type = VoiceCommandType.UNKNOWN
        confidence = 0.0
        
        for cmd_type, patterns in self.command_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    command_type = cmd_type
                    confidence = 0.8
                    break
            if command_type != VoiceCommandType.UNKNOWN:
                break
        
        # Extract entities
        entities = {}
        for entity_type, pattern in self.entity_patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if entity_type == "budget_amount":
                    # Parse budget
                    amount_str = match.group(1).replace(",", "")
                    entities[entity_type] = float(amount_str)
                elif entity_type == "percentage":
                    entities[entity_type] = float(match.group(1))
                else:
                    entities[entity_type] = match.group(2) if match.lastindex >= 2 else match.group(1)
        
        # Use AI for better parsing if confidence is low
        if confidence < 0.6:
            ai_parse = await self._ai_parse_command(text)
            if ai_parse["success"]:
                command_type = VoiceCommandType(ai_parse.get("type", "unknown"))
                entities.update(ai_parse.get("entities", {}))
                confidence = ai_parse.get("confidence", 0.5)
        
        return VoiceCommand(
            id=str(uuid.uuid4()),
            type=command_type,
            intent=text,
            entities=entities,
            confidence=confidence,
            raw_text=text,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            workspace_id=workspace_id,
            context=session.context if session else {}
        )
    
    async def _ai_parse_command(self, text: str) -> Dict[str, Any]:
        """Use AI to parse complex commands"""
        
        try:
            response = await openai_service.generate_completion(
                prompt=f"""Parse this voice command for marketing campaign management:
                
                Command: "{text}"
                
                Extract:
                1. Command type (create_campaign, update_campaign, pause_campaign, get_analytics, etc.)
                2. Entities (campaign names, budgets, dates, metrics, etc.)
                3. Intent and context
                
                Return as JSON with: type, entities, confidence (0-1)
                """,
                max_tokens=200
            )
            
            # Parse JSON response
            parsed = json.loads(response)
            
            return {
                "success": True,
                **parsed
            }
            
        except Exception as e:
            logger.error(f"AI parsing error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _get_or_create_session(
        self,
        session_id: str,
        user_id: str,
        workspace_id: str
    ) -> VoiceSession:
        """Get or create voice session"""
        
        # Check active sessions
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            
            # Check timeout
            if (datetime.utcnow() - session.last_activity).total_seconds() > self.session_timeout:
                # Session expired, create new
                del self.active_sessions[session_id]
            else:
                return session
        
        # Check cached session
        cached = await cache_service.get(f"voice:session:{session_id}")
        if cached:
            session = VoiceSession(**cached)
            self.active_sessions[session_id] = session
            return session
        
        # Create new session
        session = VoiceSession(
            session_id=session_id,
            user_id=user_id,
            workspace_id=workspace_id,
            started_at=datetime.utcnow(),
            last_activity=datetime.utcnow(),
            context={},
            history=[],
            preferences={}
        )
        
        self.active_sessions[session_id] = session
        return session
    
    async def _save_session(self, session: VoiceSession):
        """Save session to cache"""
        
        session_data = {
            "session_id": session.session_id,
            "user_id": session.user_id,
            "workspace_id": session.workspace_id,
            "started_at": session.started_at.isoformat(),
            "last_activity": session.last_activity.isoformat(),
            "context": session.context,
            "history": [
                {
                    "id": cmd.id,
                    "type": cmd.type.value,
                    "intent": cmd.intent,
                    "entities": cmd.entities,
                    "confidence": cmd.confidence,
                    "raw_text": cmd.raw_text,
                    "timestamp": cmd.timestamp.isoformat()
                }
                for cmd in session.history
            ],
            "preferences": session.preferences
        }
        
        await cache_service.set(
            f"voice:session:{session.session_id}",
            session_data,
            ttl=self.session_timeout
        )
    
    def _get_available_commands(self) -> List[Dict[str, Any]]:
        """Get list of available commands"""
        
        commands = []
        
        for cmd_type in VoiceCommandType:
            if cmd_type == VoiceCommandType.UNKNOWN:
                continue
                
            commands.append({
                "type": cmd_type.value,
                "description": cmd_type.value.replace("_", " ").title(),
                "examples": self._get_command_examples(cmd_type)
            })
        
        return commands
    
    def _get_command_examples(self, command_type: VoiceCommandType) -> List[str]:
        """Get example phrases for command type"""
        
        examples = {
            VoiceCommandType.CREATE_CAMPAIGN: [
                "Create a new Facebook campaign with $500 budget",
                "Launch a Google Ads campaign called Summer Sale"
            ],
            VoiceCommandType.PAUSE_CAMPAIGN: [
                "Pause my Black Friday campaign",
                "Stop all active campaigns"
            ],
            VoiceCommandType.GET_ANALYTICS: [
                "Show me today's performance",
                "What's my ROI for this week?"
            ],
            VoiceCommandType.SET_BUDGET: [
                "Set budget to $1000 for Holiday campaign",
                "Increase budget by 20%"
            ],
            VoiceCommandType.OPTIMIZE_CAMPAIGN: [
                "Optimize my top campaigns",
                "Improve performance for Summer Sale"
            ]
        }
        
        return examples.get(command_type, [])
    
    async def _find_campaign_by_name(
        self,
        name: str,
        workspace_id: str,
        db: AsyncSession
    ) -> str:
        """Find campaign ID by name"""
        
        # This would search campaigns in the database
        # For now, return mock ID
        return f"campaign_{uuid.uuid4()}"
    
    async def _enhance_campaign_details(
        self,
        name: str,
        budget: float,
        platform: str,
        context: str
    ) -> Dict[str, Any]:
        """Use AI to enhance campaign details"""
        
        enhanced = await self.crewai.process_request(
            agent_type="campaign_creator",
            request={
                "action": "enhance_campaign",
                "name": name,
                "budget": budget,
                "platform": platform,
                "context": context
            }
        )
        
        return enhanced.get("campaign_details", {
            "name": name,
            "type": "awareness",
            "budget": budget,
            "settings": {}
        })
    
    def _format_analytics_response(
        self,
        analytics: Dict[str, Any],
        campaign_name: str,
        metric: str
    ) -> str:
        """Format analytics data for voice response"""
        
        if metric == "all":
            return f"""Analytics for {campaign_name}:
            Impressions: {analytics.get('impressions', 0):,}
            Clicks: {analytics.get('clicks', 0):,}
            CTR: {analytics.get('ctr', 0):.2f}%
            Spend: ${analytics.get('spend', 0):,.2f}
            Conversions: {analytics.get('conversions', 0)}
            ROAS: {analytics.get('roas', 0):.2f}x"""
        else:
            value = analytics.get(metric, 0)
            if metric in ['ctr']:
                return f"The {metric.upper()} for {campaign_name} is {value:.2f}%"
            elif metric in ['spend', 'cpc']:
                return f"The {metric} for {campaign_name} is ${value:,.2f}"
            elif metric == 'roas':
                return f"The ROAS for {campaign_name} is {value:.2f}x"
            else:
                return f"The {metric} for {campaign_name} is {value:,}"
    
    def _format_workspace_analytics_response(
        self,
        analytics: Dict[str, Any],
        metric: str
    ) -> str:
        """Format workspace analytics for voice response"""
        
        if metric == "all":
            return f"""Overall performance:
            Total spend: ${analytics.get('total_spend', 0):,.2f}
            Total impressions: {analytics.get('total_impressions', 0):,}
            Total clicks: {analytics.get('total_clicks', 0):,}
            Average CTR: {analytics.get('avg_ctr', 0):.2f}%
            Total conversions: {analytics.get('total_conversions', 0)}
            Overall ROAS: {analytics.get('overall_roas', 0):.2f}x"""
        else:
            value = analytics.get(f"total_{metric}", analytics.get(metric, 0))
            return f"Your total {metric} is {value:,}"
    
    async def _get_command_history(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user's command history"""
        
        # Get from cache
        history = await cache_service.lrange(
            f"voice:history:{user_id}",
            0,
            100
        )
        
        return history or []
    
    async def _generate_campaign_shortcuts(
        self,
        user_id: str
    ) -> List[Dict[str, Any]]:
        """Generate campaign-specific shortcuts"""
        
        # This would get user's campaigns and create shortcuts
        # For now, return examples
        
        return [
            {
                "phrase": "Summer sale status",
                "action": "Show analytics for Summer Sale campaign",
                "category": "campaigns"
            },
            {
                "phrase": "Pause holiday",
                "action": "Pause Holiday Campaign",
                "category": "campaigns"
            }
        ]
    
    async def _generate_custom_shortcuts(
        self,
        command_history: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate custom shortcuts from history"""
        
        # Analyze command patterns
        shortcuts = []
        
        # This would use ML to identify patterns
        # For now, return empty
        
        return shortcuts
    
    def _suggest_similar_command(self, text: str) -> Optional[str]:
        """Suggest similar valid command"""
        
        # Simple suggestion based on keywords
        if "campaign" in text.lower():
            return "Try saying: 'Create a new campaign' or 'Show campaign analytics'"
        elif "budget" in text.lower():
            return "Try saying: 'Set budget to $1000 for [campaign name]'"
        elif "analytics" in text.lower() or "performance" in text.lower():
            return "Try saying: 'Show me today's analytics' or 'What's my campaign performance?'"
        
        return "Try saying 'Help' to see available commands"


# Global instance
voice_command_service = VoiceCommandService()