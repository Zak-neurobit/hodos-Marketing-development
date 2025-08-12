"""
AI Chatbot API endpoints
Intelligent customer support and assistance
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import json
import asyncio
import io
import csv

from core.database import get_db
from core.auth import get_current_user
from core.rate_limiter import rate_limit
from models import User
from services.chatbot_service import (
    chatbot_service,
    IntentType,
    ConversationState
)
from services.localization_service import Language


router = APIRouter(prefix="/api/v1/chatbot")


@router.post("/message")
@rate_limit(tier="standard")
async def send_message(
    message: str,
    session_id: Optional[str] = None,
    language: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
    current_user: Optional[User] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Send a message to the chatbot
    Returns bot response with suggestions and metadata
    """
    
    # Generate session ID if not provided
    if not session_id:
        import uuid
        session_id = str(uuid.uuid4())
    
    # Determine language
    if not language:
        if current_user and hasattr(current_user, 'language_preference'):
            language = current_user.language_preference
        else:
            language = Language.EN.value
    
    try:
        lang_enum = Language(language.lower())
    except ValueError:
        lang_enum = Language.EN
    
    # Process message
    try:
        response = await chatbot_service.process_message(
            message=message,
            session_id=session_id,
            user_id=str(current_user.id) if current_user else None,
            language=lang_enum,
            context=context,
            db=db
        )
        
        return {
            "status": "success",
            "data": response
        }
    
    except Exception as e:
        logger.error(f"Chatbot error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process message")


@router.websocket("/ws/{session_id}")
async def chatbot_websocket(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for real-time chat
    Provides persistent connection for chat sessions
    """
    
    await websocket.accept()
    logger.info(f"Chatbot WebSocket connected: {session_id}")
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            message = data.get("message")
            language = data.get("language", "en")
            user_id = data.get("user_id")
            context = data.get("context", {})
            
            if not message:
                await websocket.send_json({
                    "error": "Message is required"
                })
                continue
            
            # Process message
            try:
                response = await chatbot_service.process_message(
                    message=message,
                    session_id=session_id,
                    user_id=user_id,
                    language=Language(language.lower()),
                    context=context,
                    db=db
                )
                
                # Send response
                await websocket.send_json({
                    "type": "message",
                    "data": response
                })
                
                # Send typing indicator for natural feel
                if response.get("state") == ConversationState.GATHERING_INFO.value:
                    await asyncio.sleep(0.5)
                    await websocket.send_json({
                        "type": "typing",
                        "data": {"is_typing": True}
                    })
                
            except Exception as e:
                logger.error(f"WebSocket message processing error: {str(e)}")
                await websocket.send_json({
                    "type": "error",
                    "error": "Failed to process message"
                })
    
    except WebSocketDisconnect:
        logger.info(f"Chatbot WebSocket disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        try:
            await websocket.close()
        except:
            pass


@router.get("/session/{session_id}/history")
@rate_limit(tier="standard")
async def get_conversation_history(
    session_id: str,
    current_user: Optional[User] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get conversation history for a session
    Returns all messages in the conversation
    """
    
    conversation_data = await chatbot_service.export_conversation(session_id)
    
    if not conversation_data:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {
        "status": "success",
        "data": conversation_data
    }


@router.post("/session/{session_id}/export")
@rate_limit(tier="standard")
async def export_conversation(
    session_id: str,
    format: str = Query("json", regex="^(json|csv|txt)$"),
    current_user: Optional[User] = Depends(get_current_user)
) -> StreamingResponse:
    """
    Export conversation in various formats
    Download conversation history
    """
    
    conversation_data = await chatbot_service.export_conversation(session_id)
    
    if not conversation_data:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    if format == "json":
        content = json.dumps(conversation_data, indent=2)
        media_type = "application/json"
        filename = f"conversation_{session_id}.json"
    
    elif format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["timestamp", "sender", "content", "intent"]
        )
        writer.writeheader()
        
        for msg in conversation_data["messages"]:
            writer.writerow(msg)
        
        content = output.getvalue()
        media_type = "text/csv"
        filename = f"conversation_{session_id}.csv"
    
    else:  # txt
        content = f"Conversation Export - Session: {session_id}\n"
        content += f"Created: {conversation_data['created_at']}\n"
        content += f"Last Activity: {conversation_data['last_activity']}\n"
        content += "=" * 50 + "\n\n"
        
        for msg in conversation_data["messages"]:
            content += f"[{msg['timestamp']}] {msg['sender'].upper()}: {msg['content']}\n"
            if msg.get('intent'):
                content += f"  (Intent: {msg['intent']})\n"
            content += "\n"
        
        media_type = "text/plain"
        filename = f"conversation_{session_id}.txt"
    
    return StreamingResponse(
        io.BytesIO(content.encode('utf-8')),
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


@router.get("/analytics")
@rate_limit(tier="standard")
async def get_chatbot_analytics(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get chatbot usage analytics
    View conversation metrics and insights
    """
    
    analytics = await chatbot_service.get_chatbot_analytics(
        start_date=start_date,
        end_date=end_date
    )
    
    return {
        "status": "success",
        "data": analytics
    }


@router.get("/suggestions")
@rate_limit(tier="standard")
async def get_quick_suggestions(
    context: Optional[str] = Query(None, description="Current context or page"),
    current_user: Optional[User] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get contextual quick action suggestions
    Provides relevant help topics based on context
    """
    
    suggestions = []
    
    if context == "campaigns":
        suggestions = [
            {
                "text": "How to create a campaign",
                "intent": IntentType.CAMPAIGN_HELP.value
            },
            {
                "text": "Campaign optimization tips",
                "intent": IntentType.CAMPAIGN_HELP.value
            },
            {
                "text": "Understanding campaign metrics",
                "intent": IntentType.ANALYTICS_HELP.value
            },
            {
                "text": "Troubleshoot campaign issues",
                "intent": IntentType.TECHNICAL_SUPPORT.value
            }
        ]
    elif context == "analytics":
        suggestions = [
            {
                "text": "Export analytics data",
                "intent": IntentType.ANALYTICS_HELP.value
            },
            {
                "text": "Understanding key metrics",
                "intent": IntentType.ANALYTICS_HELP.value
            },
            {
                "text": "Create custom reports",
                "intent": IntentType.ANALYTICS_HELP.value
            },
            {
                "text": "Set up performance alerts",
                "intent": IntentType.ANALYTICS_HELP.value
            }
        ]
    elif context == "billing":
        suggestions = [
            {
                "text": "View pricing plans",
                "intent": IntentType.PRICING.value
            },
            {
                "text": "Update payment method",
                "intent": IntentType.BILLING.value
            },
            {
                "text": "Download invoices",
                "intent": IntentType.BILLING.value
            },
            {
                "text": "Cancel subscription",
                "intent": IntentType.BILLING.value
            }
        ]
    else:
        # General suggestions
        suggestions = [
            {
                "text": "Getting started guide",
                "intent": IntentType.HELP.value
            },
            {
                "text": "Platform features",
                "intent": IntentType.HELP.value
            },
            {
                "text": "Contact support",
                "intent": IntentType.TECHNICAL_SUPPORT.value
            },
            {
                "text": "View pricing",
                "intent": IntentType.PRICING.value
            }
        ]
    
    return {
        "status": "success",
        "data": {
            "context": context,
            "suggestions": suggestions
        }
    }


@router.post("/feedback/{session_id}")
@rate_limit(tier="standard")
async def submit_chat_feedback(
    session_id: str,
    rating: int = Query(..., ge=1, le=5),
    feedback: Optional[str] = None,
    resolved: bool = Query(True),
    current_user: Optional[User] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Submit feedback for a chat session
    Rate the chatbot interaction
    """
    
    from core.cache import cache_service
    
    feedback_data = {
        "session_id": session_id,
        "rating": rating,
        "feedback": feedback,
        "resolved": resolved,
        "user_id": str(current_user.id) if current_user else None,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Store feedback
    await cache_service.lpush("chatbot:feedback", feedback_data)
    
    # Update satisfaction metrics
    today_key = f"chatbot:stats:{datetime.utcnow().date()}"
    await cache_service.hincrby(today_key, "total_ratings", 1)
    await cache_service.hincrby(today_key, "rating_sum", rating)
    if resolved:
        await cache_service.hincrby(today_key, "resolved_count", 1)
    
    # Thank user based on rating
    if rating >= 4:
        message = "Thank you for your positive feedback! We're glad we could help."
    elif rating >= 3:
        message = "Thank you for your feedback. We're always working to improve our service."
    else:
        message = "We're sorry your experience wasn't ideal. Your feedback helps us improve."
    
    return {
        "status": "success",
        "message": message,
        "data": {
            "feedback_id": feedback_data["session_id"],
            "rating": rating
        }
    }


@router.get("/knowledge-base")
@rate_limit(tier="standard")
async def get_knowledge_base_topics(
    category: Optional[str] = None,
    current_user: Optional[User] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get available knowledge base topics
    Browse help topics and documentation
    """
    
    knowledge_base = chatbot_service.knowledge_base
    
    if category and category in knowledge_base:
        topics = knowledge_base[category]
    else:
        topics = knowledge_base
    
    # Format for display
    formatted_topics = []
    
    for cat, items in topics.items():
        if isinstance(items, dict):
            for key, value in items.items():
                formatted_topics.append({
                    "category": cat,
                    "topic": key.replace("_", " ").title(),
                    "description": value[:100] + "..." if len(value) > 100 else value
                })
        else:
            formatted_topics.append({
                "category": cat,
                "topic": cat.replace("_", " ").title(),
                "description": str(items)[:100] + "..." if len(str(items)) > 100 else str(items)
            })
    
    return {
        "status": "success",
        "data": {
            "topics": formatted_topics,
            "total": len(formatted_topics),
            "categories": list(knowledge_base.keys())
        }
    }


@router.post("/train-intent")
@rate_limit(tier="premium")
async def train_chatbot_intent(
    intent: IntentType,
    examples: List[str],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Add training examples for intent recognition
    Improve chatbot understanding (admin only)
    """
    
    from core.audit_logger import audit_logger
    
    # In production, this would require admin privileges
    # For now, log the training data
    
    training_data = {
        "intent": intent.value,
        "examples": examples,
        "added_by": str(current_user.id),
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Store training data
    from core.cache import cache_service
    await cache_service.lpush("chatbot:training:intents", training_data)
    
    # Log audit event
    await audit_logger.log_event(
        event_type="CHATBOT_TRAINING_ADDED",
        user_id=str(current_user.id),
        resource_type="chatbot",
        resource_id=intent.value,
        details={
            "examples_count": len(examples)
        },
        db=db
    )
    
    return {
        "status": "success",
        "message": f"Added {len(examples)} training examples for {intent.value}",
        "data": {
            "intent": intent.value,
            "examples_added": len(examples)
        }
    }


@router.get("/conversation-starters")
@rate_limit(tier="standard")
async def get_conversation_starters(
    user_type: Optional[str] = Query(None, description="new_user, returning_user, or general")
) -> Dict[str, Any]:
    """
    Get conversation starter suggestions
    Help users begin their chat interaction
    """
    
    starters = {
        "new_user": [
            "I'm new here. Can you show me around?",
            "How do I create my first campaign?",
            "What makes HODOS different from other platforms?",
            "Can you explain your pricing plans?"
        ],
        "returning_user": [
            "How can I improve my campaign performance?",
            "Show me the latest platform features",
            "I need help with analytics reports",
            "Can you help optimize my budget?"
        ],
        "general": [
            "I need help with something",
            "Tell me about your AI features",
            "How do integrations work?",
            "I have a technical question"
        ]
    }
    
    selected_starters = starters.get(user_type, starters["general"])
    
    return {
        "status": "success",
        "data": {
            "starters": selected_starters,
            "user_type": user_type or "general"
        }
    }


@router.post("/escalate/{session_id}")
@rate_limit(tier="standard")
async def escalate_to_human(
    session_id: str,
    reason: str,
    priority: str = Query("normal", regex="^(low|normal|high|urgent)$"),
    current_user: Optional[User] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Escalate conversation to human support
    Create support ticket from chat session
    """
    
    from core.cache import cache_service
    import uuid
    
    # Get conversation history
    conversation_data = await chatbot_service.export_conversation(session_id)
    
    if not conversation_data:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Create support ticket
    ticket_id = str(uuid.uuid4())[:8].upper()
    
    ticket_data = {
        "ticket_id": ticket_id,
        "session_id": session_id,
        "user_id": str(current_user.id) if current_user else None,
        "reason": reason,
        "priority": priority,
        "conversation_summary": conversation_data,
        "created_at": datetime.utcnow().isoformat(),
        "status": "open"
    }
    
    # Store ticket
    await cache_service.set(
        f"support:ticket:{ticket_id}",
        ticket_data,
        ttl=86400 * 30  # 30 days
    )
    
    # Add to support queue
    await cache_service.lpush(f"support:queue:{priority}", ticket_data)
    
    # Update conversation state
    from services.chatbot_service import ConversationState
    conversation = await chatbot_service._get_conversation_context(session_id)
    conversation["state"] = ConversationState.ESCALATED
    conversation["metadata"]["ticket_id"] = ticket_id
    await chatbot_service._store_conversation_context(session_id, conversation)
    
    return {
        "status": "success",
        "message": "Your conversation has been escalated to our support team",
        "data": {
            "ticket_id": ticket_id,
            "priority": priority,
            "estimated_response": "24 hours" if priority in ["normal", "low"] else "2-4 hours"
        }
    }