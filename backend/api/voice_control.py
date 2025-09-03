"""Voice Control API
Enhanced voice control with Hey HODOS wake word detection and real-time streaming.
"""

import base64
import json
from datetime import UTC, datetime
from typing import Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user
from api.workspaces import get_current_workspace
from core.database import get_db
from core.consolidated_rate_limiter import rate_limit
from core.voice_control import voice_control_system, VoiceResponse
from core.cache import cache_service
from models import User, Workspace
from services.usage_billing_service import UsageType, usage_billing_service

router = APIRouter(prefix="/api/v1/voice-control")


@router.post("/process-audio")
@rate_limit(tier="premium")
async def process_voice_audio(
    audio: UploadFile = File(..., description="Audio file with voice command"),
    language: str = Query("en", description="Language code (en, es, fr, de, etc.)"),
    session_id: Optional[str] = Query(None, description="Session ID for context"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Process voice command from uploaded audio file.
    
    Supports both wake word detection and direct command processing.
    """
    # Validate audio file
    if not audio.content_type or not audio.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="Invalid audio file format")
    
    # Read audio data
    audio_data = await audio.read()
    
    # Validate file size (max 25MB for longer recordings)
    max_size = 25 * 1024 * 1024
    if len(audio_data) > max_size:
        raise HTTPException(
            status_code=400, 
            detail=f"Audio file too large. Maximum size is {max_size // (1024*1024)}MB"
        )
    
    try:
        # Process voice command
        response = await voice_control_system.process_voice_command(
            audio_data=audio_data,
            session_id=session_id,
            language=language,
            user_id=str(current_user.id),
            workspace_id=str(workspace.id)
        )
        
        # Track usage for billing
        await usage_billing_service.record_usage(
            workspace_id=str(workspace.id),
            usage_type=UsageType.AI_VOICE_SYNTHESIS,
            quantity=1,
            metadata={
                "audio_duration_seconds": len(audio_data) / (16000 * 2),  # Estimate
                "language": language,
                "command_type": response.data.get("command_type") if response.data else None,
                "success": response.success
            },
            db=db,
        )
        
        # Convert response to API format
        result = {
            "success": response.success,
            "message": response.message,
            "session_id": session_id,
            "language": language,
            "timestamp": datetime.now().isoformat()
        }
        
        if response.data:
            result["data"] = response.data
            
        if response.audio_response:
            result["audio_response"] = base64.b64encode(response.audio_response).decode()
            
        if response.suggestions:
            result["suggestions"] = response.suggestions
            
        if response.error:
            result["error"] = response.error
            
        return result
        
    except Exception as e:
        logger.error(f"Voice processing error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process voice command: {str(e)}")


@router.post("/process-text")
@rate_limit(tier="standard")
async def process_voice_text(
    text: str = Query(..., description="Text command to process"),
    language: str = Query("en", description="Language code"),
    session_id: Optional[str] = Query(None, description="Session ID for context"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
) -> Dict[str, Any]:
    """Process text-based voice command (for testing/accessibility)."""
    try:
        # Create mock audio data for text input
        command = await voice_control_system._parse_voice_command(
            text=text,
            language=language,
            user_id=str(current_user.id),
            workspace_id=str(workspace.id),
            session_id=session_id
        )
        
        # Execute command
        response = await voice_control_system._execute_command(command)
        
        # Generate audio response
        if response.success and response.message:
            audio_response = await voice_control_system._generate_voice_response(
                response.message, language
            )
            response.audio_response = audio_response
            
        # Convert to API response
        result = {
            "success": response.success,
            "message": response.message,
            "command_type": command.type.value,
            "confidence": command.confidence,
            "entities": command.entities,
            "session_id": session_id,
            "language": language
        }
        
        if response.data:
            result["data"] = response.data
            
        if response.audio_response:
            result["audio_response"] = base64.b64encode(response.audio_response).decode()
            
        return result
        
    except Exception as e:
        logger.error(f"Text command processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/stream/{session_id}")
async def voice_stream_websocket(
    websocket: WebSocket,
    session_id: str,
):
    """WebSocket endpoint for real-time voice streaming with Hey HODOS detection."""
    await websocket.accept()
    logger.info(f"Voice control WebSocket connected: {session_id}")
    
    try:
        # Send initial status
        await websocket.send_json({
            "type": "status",
            "message": "Connected. Say 'Hey HODOS' to start.",
            "session_id": session_id,
            "state": "listening"
        })
        
        while True:
            # Receive audio chunk
            try:
                message = await websocket.receive()
                
                if message["type"] == "websocket.disconnect":
                    break
                    
                # Handle different message types
                if message["type"] == "bytes":
                    # Audio chunk received
                    audio_chunk = message["bytes"]
                    
                    # Process the audio stream
                    response = await voice_control_system.process_voice_stream(
                        session_id=session_id,
                        audio_chunk=audio_chunk
                    )
                    
                    if response:
                        # Send response back
                        response_data = {
                            "type": "voice_response",
                            "success": response.success,
                            "message": response.message,
                            "timestamp": datetime.now().isoformat()
                        }
                        
                        if response.data:
                            response_data["data"] = response.data
                            
                        if response.audio_response:
                            response_data["audio_response"] = base64.b64encode(
                                response.audio_response
                            ).decode()
                            
                        await websocket.send_json(response_data)
                        
                elif message["type"] == "text":
                    # Handle text messages (commands, settings, etc.)
                    try:
                        msg_data = json.loads(message["text"])
                        
                        if msg_data.get("action") == "reset_session":
                            voice_control_system._reset_session(session_id)
                            await websocket.send_json({
                                "type": "status",
                                "message": "Session reset. Say 'Hey HODOS' to start.",
                                "state": "listening"
                            })
                            
                        elif msg_data.get("action") == "get_status":
                            status = voice_control_system.get_system_status()
                            await websocket.send_json({
                                "type": "system_status",
                                "data": status
                            })
                            
                    except json.JSONDecodeError:
                        await websocket.send_json({
                            "type": "error",
                            "message": "Invalid message format"
                        })
                        
            except Exception as e:
                logger.error(f"WebSocket message processing error: {e}")
                await websocket.send_json({
                    "type": "error", 
                    "message": f"Error processing message: {str(e)}"
                })
                
    except WebSocketDisconnect:
        logger.info(f"Voice control WebSocket disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        # Clean up session
        voice_control_system._reset_session(session_id)
        if session_id in voice_control_system.active_sessions:
            del voice_control_system.active_sessions[session_id]


@router.get("/status")
@rate_limit(tier="standard")
async def get_voice_system_status() -> Dict[str, Any]:
    """Get voice control system status and capabilities."""
    status = voice_control_system.get_system_status()
    languages = voice_control_system.get_supported_languages()
    
    return {
        "status": "operational",
        "system": status,
        "supported_languages": languages,
        "capabilities": {
            "wake_word_detection": True,
            "real_time_streaming": True,
            "multi_language": True,
            "voice_feedback": True,
            "intent_recognition": True,
            "command_execution": True
        },
        "wake_words": ["Hey HODOS", "Hi HODOS"],
        "sample_commands": [
            "Hey HODOS, launch campaign for summer sale",
            "Hey HODOS, optimize all running campaigns", 
            "Hey HODOS, what's my ROI today?",
            "Hey HODOS, pause Facebook ads",
            "Hey HODOS, generate report for last week"
        ]
    }


@router.get("/commands")
@rate_limit(tier="standard") 
async def get_available_commands() -> Dict[str, Any]:
    """Get list of all available voice commands with examples."""
    from core.voice_control import CommandType
    
    commands = []
    
    for cmd_type in CommandType:
        if cmd_type == CommandType.UNKNOWN:
            continue
            
        command_info = {
            "type": cmd_type.value,
            "name": cmd_type.value.replace("_", " ").title(),
            "examples": _get_command_examples(cmd_type),
            "description": _get_command_description(cmd_type)
        }
        commands.append(command_info)
    
    return {
        "commands": commands,
        "total": len(commands),
        "wake_word": "Hey HODOS",
        "usage_tip": "Start any command with 'Hey HODOS' followed by your request"
    }


@router.post("/session/start")
@rate_limit(tier="standard")
async def start_voice_session(
    language: str = Query("en", description="Session language"),
    preferences: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
) -> Dict[str, Any]:
    """Start a new voice control session."""
    import uuid
    from datetime import datetime, UTC
    
    session_id = str(uuid.uuid4())
    
    # Initialize session in voice control system
    voice_control_system.active_sessions[session_id] = {
        "created_at": datetime.now(UTC),
        "state": "listening",
        "audio_buffer": bytearray(),
        "wake_word_time": None,
        "language": language,
        "user_id": str(current_user.id),
        "workspace_id": str(workspace.id),
        "preferences": preferences or {}
    }
    
    welcome_message = f"Hello {current_user.email}! Voice control session started. Say 'Hey HODOS' followed by your command."
    
    # Generate welcome audio
    audio_welcome = await voice_control_system._generate_voice_response(
        welcome_message, language
    )
    
    return {
        "session_id": session_id,
        "status": "active", 
        "language": language,
        "welcome_message": welcome_message,
        "audio_welcome": base64.b64encode(audio_welcome).decode() if audio_welcome else None,
        "websocket_url": f"/api/v1/voice-control/stream/{session_id}",
        "capabilities": voice_control_system.get_system_status()
    }


@router.post("/session/{session_id}/end")
@rate_limit(tier="standard")
async def end_voice_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """End voice control session."""
    if session_id not in voice_control_system.active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = voice_control_system.active_sessions[session_id]
    
    # Calculate session summary
    from datetime import datetime, UTC
    duration = (datetime.now(UTC) - session["created_at"]).total_seconds()
    
    # Clean up session
    voice_control_system._reset_session(session_id)
    del voice_control_system.active_sessions[session_id]
    
    goodbye_message = "Voice control session ended. Thank you for using HODOS AI!"
    
    return {
        "session_id": session_id,
        "status": "ended",
        "duration_seconds": duration,
        "goodbye_message": goodbye_message,
        "summary": {
            "session_duration": f"{duration:.1f}s",
            "language": session.get("language", "en")
        }
    }


@router.get("/languages")
@rate_limit(tier="standard")
async def get_supported_languages() -> Dict[str, Any]:
    """Get supported languages for voice commands."""
    languages = voice_control_system.get_supported_languages()
    
    return {
        "languages": languages,
        "default": "en",
        "total": len(languages),
        "note": "All languages support both speech recognition and text-to-speech"
    }


@router.post("/test-wake-word")
@rate_limit(tier="standard")
async def test_wake_word_detection(
    audio: UploadFile = File(..., description="Audio file to test wake word detection"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Test wake word detection with uploaded audio."""
    if not audio.content_type or not audio.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="Invalid audio file format")
    
    audio_data = await audio.read()
    
    # Check for wake word
    wake_word_detected = await voice_control_system.detect_wake_word(audio_data)
    
    return {
        "wake_word_detected": wake_word_detected,
        "audio_size_bytes": len(audio_data),
        "message": "Wake word detected!" if wake_word_detected else "No wake word detected",
        "tip": "Try saying 'Hey HODOS' clearly at the beginning of your audio"
    }


@router.get("/analytics")
@rate_limit(tier="premium")
async def get_voice_usage_analytics(
    period: str = Query("week", pattern="^(day|week|month)$"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
) -> Dict[str, Any]:
    """Get voice command usage analytics."""
    from datetime import timedelta
    
    # Calculate date range
    end_date = datetime.now(UTC)
    if period == "day":
        start_date = end_date - timedelta(days=1)
    elif period == "week":
        start_date = end_date - timedelta(days=7)
    else:  # month
        start_date = end_date - timedelta(days=30)
    
    # Get analytics from cache
    analytics_key = f"voice:analytics:{workspace.id}:{period}"
    analytics_data = await cache_service.get(analytics_key)
    
    if not analytics_data:
        # Generate mock analytics - replace with actual data
        analytics_data = {
            "total_commands": 45,
            "successful_commands": 42,
            "failed_commands": 3,
            "success_rate": 93.3,
            "most_used_commands": [
                {"type": "get_analytics", "count": 15},
                {"type": "optimize_campaigns", "count": 12},
                {"type": "get_roi", "count": 8}
            ],
            "languages_used": [
                {"language": "en", "count": 40},
                {"language": "es", "count": 5}
            ],
            "average_response_time": 1.2,
            "wake_word_accuracy": 95.6
        }
        
        # Cache for 1 hour
        await cache_service.set(analytics_key, analytics_data, ttl=3600)
    
    return {
        "period": period,
        "date_range": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat()
        },
        "analytics": analytics_data
    }


def _get_command_examples(command_type) -> List[str]:
    """Get example phrases for command type."""
    from core.voice_control import CommandType
    
    examples = {
        CommandType.LAUNCH_CAMPAIGN: [
            "Hey HODOS, launch campaign for summer collection",
            "Hey HODOS, start marketing campaign for new product"
        ],
        CommandType.OPTIMIZE_CAMPAIGNS: [
            "Hey HODOS, optimize all running campaigns",
            "Hey HODOS, improve campaign performance"
        ],
        CommandType.GET_ROI: [
            "Hey HODOS, what's my ROI today?",
            "Hey HODOS, show me return on investment"
        ],
        CommandType.PAUSE_ADS: [
            "Hey HODOS, pause Facebook ads",
            "Hey HODOS, stop Google advertising"
        ],
        CommandType.GENERATE_REPORT: [
            "Hey HODOS, generate report for last week",
            "Hey HODOS, create monthly performance report"
        ],
        CommandType.GET_ANALYTICS: [
            "Hey HODOS, show me campaign analytics",
            "Hey HODOS, what's my performance today?"
        ],
        CommandType.SET_BUDGET: [
            "Hey HODOS, set budget to $5000 for Google campaign",
            "Hey HODOS, increase Facebook budget by $1000"
        ],
        CommandType.HELP: [
            "Hey HODOS, help",
            "Hey HODOS, what can you do?"
        ]
    }
    
    return examples.get(command_type, [])


def _get_command_description(command_type) -> str:
    """Get description for command type."""
    from core.voice_control import CommandType
    
    descriptions = {
        CommandType.LAUNCH_CAMPAIGN: "Start a new marketing campaign for a product or service",
        CommandType.OPTIMIZE_CAMPAIGNS: "Automatically optimize all running campaigns for better performance",
        CommandType.GET_ROI: "Get return on investment metrics for specified time period",
        CommandType.PAUSE_ADS: "Pause advertising on specific platforms",
        CommandType.GENERATE_REPORT: "Generate and export performance reports",
        CommandType.GET_ANALYTICS: "View campaign performance metrics and analytics",
        CommandType.SET_BUDGET: "Update budget allocation for campaigns",
        CommandType.HELP: "Get help and see available voice commands"
    }
    
    return descriptions.get(command_type, "Execute voice command")