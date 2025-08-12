"""
Voice Commands API endpoints
Voice-activated campaign management
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import json
import base64
import uuid

from core.database import get_db
from core.auth import get_current_user, get_current_workspace
from core.rate_limiter import rate_limit
from models import User, Workspace
from services.voice_command_service import (
    voice_command_service,
    VoiceCommandType,
    VoiceEngine
)
from services.usage_billing_service import usage_billing_service, UsageType


router = APIRouter(prefix="/api/v1/voice")


@router.post("/process")
@rate_limit(tier="premium")
async def process_voice_command(
    audio: UploadFile = File(..., description="Audio file containing voice command"),
    session_id: Optional[str] = Query(None, description="Session ID for context"),
    engine: VoiceEngine = Query(VoiceEngine.WHISPER, description="Voice recognition engine"),
    language: str = Query("en", description="Language code"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Process voice command from audio file
    
    Upload audio file with your voice command to manage campaigns
    """
    
    # Validate audio file
    if not audio.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="Invalid audio file")
    
    # Read audio data
    audio_data = await audio.read()
    
    # Check file size (max 10MB)
    if len(audio_data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Audio file too large (max 10MB)")
    
    try:
        # Process voice command
        result = await voice_command_service.process_voice_command(
            audio_data=audio_data,
            user_id=str(current_user.id),
            workspace_id=str(workspace.id),
            session_id=session_id,
            engine=engine,
            language=language,
            db=db
        )
        
        # Track usage
        await usage_billing_service.record_usage(
            workspace_id=str(workspace.id),
            usage_type=UsageType.AI_VOICE_SYNTHESIS,
            quantity=1,
            metadata={
                "command_type": result.get("command", {}).get("type"),
                "duration_seconds": len(audio_data) / 16000  # Estimate
            },
            db=db
        )
        
        return {
            "status": "success",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"Voice command processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process voice command")


@router.post("/process/text")
@rate_limit(tier="premium")
async def process_text_command(
    text: str = Query(..., description="Text command to process"),
    session_id: Optional[str] = Query(None, description="Session ID for context"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Process text-based voice command
    
    Send text commands as if they were spoken
    """
    
    try:
        # Get or create session
        session = None
        if session_id:
            session = voice_command_service.active_sessions.get(session_id)
        
        # Process text command
        result = await voice_command_service.process_text_command(
            text=text,
            user_id=str(current_user.id),
            workspace_id=str(workspace.id),
            session=session,
            db=db
        )
        
        return {
            "status": "success",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"Text command processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process command")


@router.post("/session/start")
@rate_limit(tier="standard")
async def start_voice_session(
    preferences: Optional[Dict[str, Any]] = None,
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Start a voice interaction session
    
    Initialize a session for continuous voice interaction
    """
    
    try:
        session_data = await voice_command_service.start_voice_interaction(
            user_id=str(current_user.id),
            workspace_id=str(workspace.id),
            preferences=preferences
        )
        
        return {
            "status": "success",
            "data": session_data
        }
    
    except Exception as e:
        logger.error(f"Failed to start voice session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to start session")


@router.post("/session/{session_id}/end")
@rate_limit(tier="standard")
async def end_voice_session(
    session_id: str,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    End a voice interaction session
    
    Close the session and get summary
    """
    
    try:
        result = await voice_command_service.end_voice_interaction(
            session_id=session_id
        )
        
        if not result["success"]:
            raise HTTPException(status_code=404, detail=result.get("error"))
        
        return {
            "status": "success",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"Failed to end voice session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to end session")


@router.get("/shortcuts")
@rate_limit(tier="standard")
async def get_voice_shortcuts(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get personalized voice shortcuts
    
    View your custom voice command shortcuts
    """
    
    try:
        shortcuts = await voice_command_service.get_voice_shortcuts(
            user_id=str(current_user.id)
        )
        
        return {
            "status": "success",
            "data": shortcuts
        }
    
    except Exception as e:
        logger.error(f"Failed to get shortcuts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get shortcuts")


@router.get("/commands")
@rate_limit(tier="standard")
async def get_available_commands() -> Dict[str, Any]:
    """
    Get list of available voice commands
    
    View all supported voice commands and examples
    """
    
    commands = voice_command_service._get_available_commands()
    
    return {
        "status": "success",
        "data": {
            "commands": commands,
            "total": len(commands),
            "languages": ["en", "es", "fr", "de", "it", "pt", "ja", "ko", "zh"],
            "engines": [e.value for e in VoiceEngine]
        }
    }


@router.websocket("/stream/{session_id}")
async def voice_stream_websocket(
    websocket: WebSocket,
    session_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    WebSocket endpoint for real-time voice streaming
    
    Stream audio for continuous voice interaction
    """
    
    await websocket.accept()
    logger.info(f"Voice stream WebSocket connected for session {session_id}")
    
    try:
        # Get session
        session = voice_command_service.active_sessions.get(session_id)
        if not session:
            await websocket.send_json({
                "error": "Session not found"
            })
            await websocket.close()
            return
        
        # Audio buffer for streaming
        audio_buffer = bytearray()
        
        while True:
            # Receive audio chunk
            data = await websocket.receive_bytes()
            
            # Add to buffer
            audio_buffer.extend(data)
            
            # Process when we have enough audio (e.g., 2 seconds)
            if len(audio_buffer) >= 32000:  # 2 seconds at 16kHz
                # Process buffered audio
                try:
                    result = await voice_command_service.process_voice_command(
                        audio_data=bytes(audio_buffer),
                        user_id=session.user_id,
                        workspace_id=session.workspace_id,
                        session_id=session_id,
                        engine=VoiceEngine.WHISPER,
                        language="en"
                    )
                    
                    # Send result
                    await websocket.send_json({
                        "type": "command_result",
                        "data": result
                    })
                    
                    # Send audio response if available
                    if result.get("audio_response"):
                        await websocket.send_json({
                            "type": "audio_response",
                            "data": {
                                "audio": base64.b64encode(result["audio_response"]).decode()
                            }
                        })
                    
                except Exception as e:
                    logger.error(f"Stream processing error: {str(e)}")
                    await websocket.send_json({
                        "type": "error",
                        "error": str(e)
                    })
                
                # Clear buffer
                audio_buffer.clear()
    
    except WebSocketDisconnect:
        logger.info(f"Voice stream disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        await websocket.close()


@router.get("/history")
@rate_limit(tier="standard")
async def get_command_history(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get voice command history
    
    View your recent voice commands
    """
    
    from core.cache import cache_service
    
    # Get command history
    history = await cache_service.lrange(
        f"voice:history:{current_user.id}",
        offset,
        offset + limit - 1
    )
    
    # Parse history items
    commands = []
    for item in history:
        if isinstance(item, str):
            try:
                commands.append(json.loads(item))
            except:
                continue
        else:
            commands.append(item)
    
    return {
        "status": "success",
        "data": {
            "commands": commands,
            "total": len(commands),
            "offset": offset,
            "limit": limit
        }
    }


@router.post("/feedback/{command_id}")
@rate_limit(tier="standard")
async def submit_command_feedback(
    command_id: str,
    success: bool = Query(..., description="Was the command successful?"),
    feedback: Optional[str] = Query(None, description="Additional feedback"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit feedback for a voice command
    
    Help improve voice recognition accuracy
    """
    
    from core.cache import cache_service
    
    feedback_data = {
        "command_id": command_id,
        "user_id": str(current_user.id),
        "success": success,
        "feedback": feedback,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Store feedback
    await cache_service.lpush(
        "voice:feedback",
        feedback_data
    )
    
    # Update command success rate
    if success:
        await cache_service.hincrby(
            f"voice:stats:{datetime.utcnow().date()}",
            "successful_commands",
            1
        )
    else:
        await cache_service.hincrby(
            f"voice:stats:{datetime.utcnow().date()}",
            "failed_commands",
            1
        )
    
    return {
        "status": "success",
        "message": "Thank you for your feedback!"
    }


@router.get("/stats")
@rate_limit(tier="premium")
async def get_voice_stats(
    period: str = Query("week", regex="^(day|week|month)$"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(get_current_workspace)
) -> Dict[str, Any]:
    """
    Get voice command statistics
    
    View usage statistics for voice commands
    """
    
    from core.cache import cache_service
    from datetime import timedelta
    
    # Calculate date range
    end_date = datetime.utcnow()
    if period == "day":
        start_date = end_date - timedelta(days=1)
    elif period == "week":
        start_date = end_date - timedelta(days=7)
    else:  # month
        start_date = end_date - timedelta(days=30)
    
    # Aggregate stats
    total_commands = 0
    successful_commands = 0
    command_types = {}
    daily_usage = {}
    
    current = start_date
    while current <= end_date:
        day_key = f"voice:stats:{current.date()}"
        day_stats = await cache_service.hgetall(day_key)
        
        if day_stats:
            day_total = int(day_stats.get("successful_commands", 0)) + int(day_stats.get("failed_commands", 0))
            total_commands += day_total
            successful_commands += int(day_stats.get("successful_commands", 0))
            
            daily_usage[current.date().isoformat()] = day_total
            
            # Aggregate command types
            for key, value in day_stats.items():
                if key.startswith("command_type_"):
                    cmd_type = key.replace("command_type_", "")
                    command_types[cmd_type] = command_types.get(cmd_type, 0) + int(value)
        
        current += timedelta(days=1)
    
    # Calculate metrics
    success_rate = (successful_commands / total_commands * 100) if total_commands > 0 else 0
    
    # Get most used commands
    most_used = sorted(
        command_types.items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]
    
    return {
        "status": "success",
        "data": {
            "period": period,
            "total_commands": total_commands,
            "successful_commands": successful_commands,
            "success_rate": f"{success_rate:.1f}%",
            "command_types": command_types,
            "most_used_commands": most_used,
            "daily_usage": daily_usage,
            "average_daily": total_commands / max(len(daily_usage), 1)
        }
    }


@router.post("/train")
@rate_limit(tier="enterprise")
async def train_voice_model(
    command_type: VoiceCommandType,
    audio_samples: List[UploadFile] = File(..., description="Audio samples for training"),
    transcriptions: List[str] = Query(..., description="Transcriptions for each audio sample"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Train voice recognition for custom commands
    
    Improve recognition accuracy with your voice samples (Enterprise only)
    """
    
    if len(audio_samples) != len(transcriptions):
        raise HTTPException(
            status_code=400,
            detail="Number of audio samples must match transcriptions"
        )
    
    from core.cache import cache_service
    
    training_data = []
    
    for i, (audio, transcription) in enumerate(zip(audio_samples, transcriptions)):
        # Validate audio
        if not audio.content_type.startswith("audio/"):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid audio file at index {i}"
            )
        
        # Read audio data
        audio_data = await audio.read()
        
        training_data.append({
            "command_type": command_type.value,
            "transcription": transcription,
            "audio_size": len(audio_data),
            "user_id": str(current_user.id)
        })
    
    # Store training data for batch processing
    training_batch = {
        "batch_id": str(uuid.uuid4()),
        "user_id": str(current_user.id),
        "command_type": command_type.value,
        "samples": training_data,
        "created_at": datetime.utcnow().isoformat(),
        "status": "pending"
    }
    
    await cache_service.lpush(
        "voice:training:queue",
        training_batch
    )
    
    return {
        "status": "success",
        "data": {
            "batch_id": training_batch["batch_id"],
            "samples_submitted": len(training_data),
            "estimated_completion": "24-48 hours",
            "message": "Training data submitted. Model will be updated within 24-48 hours."
        }
    }


@router.get("/languages")
@rate_limit(tier="standard")
async def get_supported_languages() -> Dict[str, Any]:
    """
    Get supported languages for voice commands
    
    View all languages available for voice recognition
    """
    
    languages = [
        {
            "code": "en",
            "name": "English",
            "variants": ["en-US", "en-GB", "en-AU", "en-CA"],
            "accuracy": "high"
        },
        {
            "code": "es",
            "name": "Spanish",
            "variants": ["es-ES", "es-MX", "es-AR"],
            "accuracy": "high"
        },
        {
            "code": "fr",
            "name": "French",
            "variants": ["fr-FR", "fr-CA"],
            "accuracy": "high"
        },
        {
            "code": "de",
            "name": "German",
            "variants": ["de-DE", "de-AT", "de-CH"],
            "accuracy": "high"
        },
        {
            "code": "it",
            "name": "Italian",
            "variants": ["it-IT"],
            "accuracy": "medium"
        },
        {
            "code": "pt",
            "name": "Portuguese",
            "variants": ["pt-PT", "pt-BR"],
            "accuracy": "medium"
        },
        {
            "code": "ja",
            "name": "Japanese",
            "variants": ["ja-JP"],
            "accuracy": "medium"
        },
        {
            "code": "ko",
            "name": "Korean",
            "variants": ["ko-KR"],
            "accuracy": "medium"
        },
        {
            "code": "zh",
            "name": "Chinese",
            "variants": ["zh-CN", "zh-TW"],
            "accuracy": "medium"
        }
    ]
    
    return {
        "status": "success",
        "data": {
            "languages": languages,
            "default": "en",
            "total": len(languages)
        }
    }