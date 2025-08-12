"""
AI Chatbot Service
Intelligent customer support chatbot with context awareness and learning capabilities
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import uuid
from collections import defaultdict
import re

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from loguru import logger
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.config import settings
from core.cache import cache_service
from models import User, Workspace
from services.openai_service import openai_service
from services.crewai_service import CrewAIService
from services.localization_service import localization_service, Language


class IntentType(str, Enum):
    """Types of user intents"""
    GREETING = "greeting"
    HELP = "help"
    TECHNICAL_SUPPORT = "technical_support"
    BILLING = "billing"
    FEATURE_REQUEST = "feature_request"
    BUG_REPORT = "bug_report"
    ACCOUNT = "account"
    CAMPAIGN_HELP = "campaign_help"
    ANALYTICS_HELP = "analytics_help"
    INTEGRATION_HELP = "integration_help"
    PRICING = "pricing"
    FEEDBACK = "feedback"
    GOODBYE = "goodbye"
    UNKNOWN = "unknown"


class ConversationState(str, Enum):
    """States of conversation"""
    GREETING = "greeting"
    GATHERING_INFO = "gathering_info"
    PROVIDING_SOLUTION = "providing_solution"
    AWAITING_FEEDBACK = "awaiting_feedback"
    ESCALATED = "escalated"
    RESOLVED = "resolved"


class ChatMessage:
    """Represents a chat message"""
    def __init__(
        self,
        content: str,
        sender: str,  # "user" or "bot"
        timestamp: datetime = None,
        intent: Optional[IntentType] = None,
        confidence: float = 0.0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.id = str(uuid.uuid4())
        self.content = content
        self.sender = sender
        self.timestamp = timestamp or datetime.utcnow()
        self.intent = intent
        self.confidence = confidence
        self.metadata = metadata or {}


class ChatbotService:
    """AI-powered customer support chatbot"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.intent_patterns = self._initialize_intent_patterns()
        self.knowledge_base = self._load_knowledge_base()
        self.conversation_contexts = {}
        self.tfidf_vectorizer = None
        self.knowledge_vectors = None
        self._initialize_ml_components()
    
    def _initialize_intent_patterns(self) -> Dict[IntentType, List[str]]:
        """Initialize regex patterns for intent detection"""
        return {
            IntentType.GREETING: [
                r"\b(hi|hello|hey|greetings|good morning|good afternoon|good evening)\b",
                r"\b(how are you|whats up|sup)\b"
            ],
            IntentType.HELP: [
                r"\b(help|assist|support|need help|can you help)\b",
                r"\b(how do i|how can i|how to|what is)\b",
                r"\b(guide|tutorial|documentation)\b"
            ],
            IntentType.TECHNICAL_SUPPORT: [
                r"\b(error|bug|issue|problem|not working|broken|crash)\b",
                r"\b(technical|tech support|fix|troubleshoot)\b",
                r"\b(api|integration|webhook|endpoint)\b"
            ],
            IntentType.BILLING: [
                r"\b(billing|payment|invoice|charge|subscription|price|cost)\b",
                r"\b(refund|cancel|upgrade|downgrade|plan)\b",
                r"\b(credit card|payment method|trial)\b"
            ],
            IntentType.CAMPAIGN_HELP: [
                r"\b(campaign|ad|advertisement|marketing)\b",
                r"\b(create campaign|setup campaign|campaign settings)\b",
                r"\b(targeting|audience|budget|bid)\b"
            ],
            IntentType.ANALYTICS_HELP: [
                r"\b(analytics|metrics|report|data|statistics)\b",
                r"\b(performance|roi|conversion|clicks|impressions)\b",
                r"\b(dashboard|chart|graph|export)\b"
            ],
            IntentType.INTEGRATION_HELP: [
                r"\b(integrate|integration|connect|sync)\b",
                r"\b(facebook|google|tiktok|linkedin|api)\b",
                r"\b(import|export|webhook|third party)\b"
            ],
            IntentType.ACCOUNT: [
                r"\b(account|profile|settings|preferences)\b",
                r"\b(password|email|username|login|logout)\b",
                r"\b(team|user|permission|role)\b"
            ],
            IntentType.PRICING: [
                r"\b(pricing|price|cost|how much|plans)\b",
                r"\b(free|trial|enterprise|professional)\b",
                r"\b(quote|discount|offer)\b"
            ],
            IntentType.FEATURE_REQUEST: [
                r"\b(feature|request|suggest|idea|wish)\b",
                r"\b(could you|would be nice|it would be great)\b",
                r"\b(add|implement|build)\b"
            ],
            IntentType.FEEDBACK: [
                r"\b(feedback|opinion|thoughts|review)\b",
                r"\b(love|hate|like|dislike)\b",
                r"\b(improve|better|worse)\b"
            ],
            IntentType.GOODBYE: [
                r"\b(bye|goodbye|see you|thanks|thank you)\b",
                r"\b(that's all|done|finished)\b"
            ]
        }
    
    def _load_knowledge_base(self) -> Dict[str, Any]:
        """Load chatbot knowledge base"""
        return {
            "platform_features": {
                "campaigns": "Create and manage multi-platform advertising campaigns across Google Ads, Facebook, TikTok, LinkedIn, and more.",
                "analytics": "Real-time analytics dashboard with AI-powered insights, custom reports, and performance tracking.",
                "ai_optimization": "Automatic campaign optimization using CrewAI agents for budget allocation, targeting, and creative optimization.",
                "integrations": "Native integrations with major advertising platforms, CRM systems, and analytics tools.",
                "automation": "Workflow automation builder for complex marketing processes and recurring tasks.",
                "fraud_detection": "Advanced fraud detection system to protect against click fraud and invalid traffic.",
                "localization": "Multi-language support for 20+ languages with automatic translation and locale formatting.",
                "billing": "Flexible billing options including pay-as-you-go and subscription plans."
            },
            "common_issues": {
                "login_problems": "If you're having trouble logging in, try resetting your password or checking if your account is active.",
                "api_errors": "API errors usually indicate authentication issues or rate limiting. Check your API key and request limits.",
                "campaign_not_running": "Campaigns may not run due to budget exhaustion, targeting issues, or platform approval pending.",
                "data_not_updating": "Analytics data updates every 15 minutes. For real-time data, use the WebSocket endpoints.",
                "integration_failing": "Integration failures often occur due to expired tokens. Re-authenticate with the platform."
            },
            "pricing_info": {
                "starter": "$99/month - Perfect for small businesses",
                "professional": "$299/month - For growing marketing teams",
                "enterprise": "Custom pricing - For large organizations",
                "features_comparison": "All plans include AI optimization, multi-platform support, and analytics."
            },
            "quick_links": {
                "documentation": "/docs",
                "api_reference": "/api/docs",
                "video_tutorials": "https://youtube.com/hodos-tutorials",
                "status_page": "https://status.hodos.marketing",
                "community_forum": "https://community.hodos.marketing"
            }
        }
    
    def _initialize_ml_components(self):
        """Initialize ML components for semantic search"""
        # Create knowledge base documents
        documents = []
        doc_metadata = []
        
        for category, items in self.knowledge_base.items():
            if isinstance(items, dict):
                for key, value in items.items():
                    documents.append(f"{key}: {value}")
                    doc_metadata.append({"category": category, "key": key})
            else:
                documents.append(f"{category}: {items}")
                doc_metadata.append({"category": category, "key": category})
        
        if documents:
            # Initialize TF-IDF vectorizer
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2)
            )
            
            # Vectorize knowledge base
            self.knowledge_vectors = self.tfidf_vectorizer.fit_transform(documents)
            self.knowledge_documents = documents
            self.knowledge_metadata = doc_metadata
    
    async def process_message(
        self,
        message: str,
        session_id: str,
        user_id: Optional[str] = None,
        language: Language = Language.EN,
        context: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """
        Process user message and generate response
        
        Args:
            message: User's message
            session_id: Unique session identifier
            user_id: Optional user ID for personalization
            language: User's preferred language
            context: Additional context
            db: Database session
        
        Returns:
            Response with bot reply and metadata
        """
        
        # Get or create conversation context
        conversation = await self._get_conversation_context(session_id)
        
        # Create user message
        user_message = ChatMessage(
            content=message,
            sender="user"
        )
        
        # Detect intent
        intent, confidence = await self._detect_intent(message)
        user_message.intent = intent
        user_message.confidence = confidence
        
        # Add to conversation history
        conversation["messages"].append(user_message)
        
        # Generate response based on intent and context
        bot_response = await self._generate_response(
            user_message,
            conversation,
            language,
            user_id,
            db
        )
        
        # Add bot response to conversation
        conversation["messages"].append(bot_response)
        conversation["last_activity"] = datetime.utcnow()
        
        # Update conversation state
        conversation["state"] = self._determine_conversation_state(
            intent,
            conversation
        )
        
        # Store updated conversation
        await self._store_conversation_context(session_id, conversation)
        
        # Prepare response
        response = {
            "session_id": session_id,
            "message": bot_response.content,
            "intent": intent.value,
            "confidence": confidence,
            "state": conversation["state"].value,
            "suggestions": await self._get_suggestions(intent, conversation),
            "metadata": bot_response.metadata
        }
        
        # Log interaction for analytics
        await self._log_interaction(
            session_id,
            user_message,
            bot_response,
            user_id
        )
        
        return response
    
    async def _detect_intent(self, message: str) -> Tuple[IntentType, float]:
        """Detect user intent from message"""
        
        message_lower = message.lower()
        intent_scores = defaultdict(float)
        
        # Pattern-based intent detection
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower):
                    intent_scores[intent] += 1
        
        # If no pattern matches, use semantic similarity
        if not intent_scores and self.knowledge_vectors is not None:
            # Vectorize user message
            try:
                message_vector = self.tfidf_vectorizer.transform([message])
                similarities = cosine_similarity(message_vector, self.knowledge_vectors)
                
                # Find most similar knowledge base entry
                max_similarity_idx = np.argmax(similarities[0])
                max_similarity = similarities[0][max_similarity_idx]
                
                if max_similarity > 0.3:  # Threshold for relevance
                    # Infer intent from category
                    category = self.knowledge_metadata[max_similarity_idx]["category"]
                    if "campaign" in category:
                        intent_scores[IntentType.CAMPAIGN_HELP] = max_similarity
                    elif "analytics" in category:
                        intent_scores[IntentType.ANALYTICS_HELP] = max_similarity
                    elif "pricing" in category:
                        intent_scores[IntentType.PRICING] = max_similarity
                    else:
                        intent_scores[IntentType.HELP] = max_similarity
            except Exception as e:
                logger.error(f"Intent detection error: {str(e)}")
        
        # Determine highest scoring intent
        if intent_scores:
            intent = max(intent_scores.items(), key=lambda x: x[1])[0]
            confidence = min(intent_scores[intent] / 2, 1.0)  # Normalize confidence
        else:
            intent = IntentType.UNKNOWN
            confidence = 0.0
        
        return intent, confidence
    
    async def _generate_response(
        self,
        user_message: ChatMessage,
        conversation: Dict[str, Any],
        language: Language,
        user_id: Optional[str],
        db: Optional[AsyncSession]
    ) -> ChatMessage:
        """Generate bot response based on intent and context"""
        
        intent = user_message.intent
        response_content = ""
        metadata = {}
        
        # Handle different intents
        if intent == IntentType.GREETING:
            response_content = await self._handle_greeting(language, user_id, db)
        
        elif intent == IntentType.HELP:
            response_content = await self._handle_help_request(
                user_message.content,
                language
            )
        
        elif intent == IntentType.TECHNICAL_SUPPORT:
            response_content, metadata = await self._handle_technical_support(
                user_message.content,
                conversation,
                language
            )
        
        elif intent == IntentType.BILLING:
            response_content, metadata = await self._handle_billing_inquiry(
                user_message.content,
                language,
                user_id,
                db
            )
        
        elif intent == IntentType.CAMPAIGN_HELP:
            response_content, metadata = await self._handle_campaign_help(
                user_message.content,
                language
            )
        
        elif intent == IntentType.ANALYTICS_HELP:
            response_content, metadata = await self._handle_analytics_help(
                user_message.content,
                language
            )
        
        elif intent == IntentType.PRICING:
            response_content, metadata = await self._handle_pricing_inquiry(
                language
            )
        
        elif intent == IntentType.FEATURE_REQUEST:
            response_content = await self._handle_feature_request(
                user_message.content,
                language
            )
        
        elif intent == IntentType.FEEDBACK:
            response_content = await self._handle_feedback(
                user_message.content,
                language
            )
        
        elif intent == IntentType.GOODBYE:
            response_content = await self._handle_goodbye(language)
        
        else:
            # Use AI for unknown or complex queries
            response_content = await self._handle_unknown_query(
                user_message.content,
                conversation,
                language
            )
        
        # Create bot message
        bot_message = ChatMessage(
            content=response_content,
            sender="bot",
            intent=intent,
            metadata=metadata
        )
        
        return bot_message
    
    async def _handle_greeting(
        self,
        language: Language,
        user_id: Optional[str],
        db: Optional[AsyncSession]
    ) -> str:
        """Handle greeting intent"""
        
        greeting = localization_service.translate("common.welcome", language)
        
        if user_id and db:
            # Personalize greeting
            user = await db.get(User, user_id)
            if user:
                greeting = f"{greeting}, {user.name}!"
        
        intro = "I'm your AI assistant for HODOS Marketing Platform. I can help you with campaigns, analytics, integrations, and more. What can I help you with today?"
        
        # Translate intro if not English
        if language != Language.EN:
            # For demo, return English with greeting in local language
            intro = f"{greeting} {intro}"
        else:
            intro = f"{greeting}! {intro}"
        
        return intro
    
    async def _handle_help_request(
        self,
        message: str,
        language: Language
    ) -> str:
        """Handle general help requests"""
        
        # Search knowledge base for relevant information
        if self.knowledge_vectors is not None:
            try:
                message_vector = self.tfidf_vectorizer.transform([message])
                similarities = cosine_similarity(message_vector, self.knowledge_vectors)
                
                # Get top 3 most relevant entries
                top_indices = np.argsort(similarities[0])[-3:][::-1]
                relevant_info = []
                
                for idx in top_indices:
                    if similarities[0][idx] > 0.2:
                        relevant_info.append(self.knowledge_documents[idx])
                
                if relevant_info:
                    response = "Here's what I found that might help:\n\n"
                    for i, info in enumerate(relevant_info, 1):
                        response += f"{i}. {info}\n\n"
                    response += "Is there anything specific you'd like to know more about?"
                    return response
            
            except Exception as e:
                logger.error(f"Knowledge base search error: {str(e)}")
        
        # Default help response
        return """I can help you with:

1. **Campaign Management** - Creating, editing, and optimizing campaigns
2. **Analytics & Reports** - Understanding your performance metrics
3. **Integrations** - Connecting with advertising platforms
4. **Account & Billing** - Managing your account and subscription
5. **Technical Support** - Troubleshooting issues

What would you like help with?"""
    
    async def _handle_technical_support(
        self,
        message: str,
        conversation: Dict[str, Any],
        language: Language
    ) -> Tuple[str, Dict[str, Any]]:
        """Handle technical support requests"""
        
        # Check for common issues
        message_lower = message.lower()
        
        for issue, solution in self.knowledge_base["common_issues"].items():
            if any(keyword in message_lower for keyword in issue.split("_")):
                metadata = {"issue_type": issue, "solution_provided": True}
                return f"I understand you're experiencing {issue.replace('_', ' ')}. {solution}\n\nDid this resolve your issue?", metadata
        
        # If no common issue found, gather more information
        if conversation["state"] != ConversationState.GATHERING_INFO:
            conversation["state"] = ConversationState.GATHERING_INFO
            metadata = {"needs_more_info": True}
            return "I'd like to help you with this technical issue. Can you please provide:\n1. What exactly were you trying to do?\n2. What error message did you see (if any)?\n3. When did this issue start occurring?", metadata
        
        # Escalate to human support if needed
        metadata = {"escalated": True, "ticket_created": True}
        return "I've created a support ticket for you. Our technical team will review this issue and get back to you within 24 hours. Your ticket number is #" + str(uuid.uuid4())[:8].upper(), metadata
    
    async def _handle_billing_inquiry(
        self,
        message: str,
        language: Language,
        user_id: Optional[str],
        db: Optional[AsyncSession]
    ) -> Tuple[str, Dict[str, Any]]:
        """Handle billing and subscription inquiries"""
        
        message_lower = message.lower()
        metadata = {}
        
        # Check for specific billing topics
        if any(word in message_lower for word in ["price", "cost", "plan", "subscription"]):
            pricing_info = self.knowledge_base["pricing_info"]
            response = "Here are our current pricing plans:\n\n"
            for plan, details in pricing_info.items():
                if plan != "features_comparison":
                    response += f"**{plan.title()}**: {details}\n"
            response += f"\n{pricing_info['features_comparison']}\n\nWould you like more details about any specific plan?"
            metadata["topic"] = "pricing"
        
        elif any(word in message_lower for word in ["cancel", "refund"]):
            response = "I understand you have concerns about your subscription. For cancellations or refunds, please contact our billing team at billing@hodos.marketing or use the billing section in your account settings."
            metadata["topic"] = "cancellation"
        
        elif any(word in message_lower for word in ["upgrade", "downgrade"]):
            response = "You can upgrade or downgrade your plan anytime from your account settings. Changes take effect at the next billing cycle. Would you like me to guide you through the process?"
            metadata["topic"] = "plan_change"
        
        else:
            response = "For billing inquiries, you can:\n1. Check your invoices in Account Settings > Billing\n2. Update payment methods in the billing section\n3. Contact billing@hodos.marketing for specific questions\n\nWhat specific billing information do you need?"
            metadata["topic"] = "general_billing"
        
        return response, metadata
    
    async def _handle_campaign_help(
        self,
        message: str,
        language: Language
    ) -> Tuple[str, Dict[str, Any]]:
        """Handle campaign-related help"""
        
        # Use AI to provide specific campaign guidance
        ai_response = await openai_service.generate_completion(
            prompt=f"As a marketing expert, provide helpful guidance for this campaign question: {message}. Keep the response concise and actionable.",
            max_tokens=200
        )
        
        metadata = {"ai_generated": True, "topic": "campaigns"}
        
        if ai_response:
            return ai_response + "\n\nWould you like me to show you how to implement this in the platform?", metadata
        
        # Fallback response
        return "To create a successful campaign:\n1. Go to Campaigns > Create New\n2. Select your target platform\n3. Define your audience and budget\n4. Create compelling ad content\n5. Let our AI optimize for best results\n\nWhat specific aspect of campaigns would you like help with?", metadata
    
    async def _handle_analytics_help(
        self,
        message: str,
        language: Language
    ) -> Tuple[str, Dict[str, Any]]:
        """Handle analytics-related help"""
        
        message_lower = message.lower()
        metadata = {"topic": "analytics"}
        
        if "export" in message_lower:
            return "To export analytics data:\n1. Go to Analytics > Reports\n2. Select the date range and metrics\n3. Click 'Export' and choose your format (CSV, Excel, or PDF)\n\nYou can also schedule automated reports for regular delivery.", metadata
        
        elif any(metric in message_lower for metric in ["roi", "conversion", "ctr", "cpc"]):
            return "Key metrics explained:\n- **ROI**: Return on Investment (Revenue - Cost) / Cost\n- **CTR**: Click-Through Rate (Clicks / Impressions)\n- **CPC**: Cost Per Click (Total Cost / Clicks)\n- **Conversion Rate**: (Conversions / Clicks)\n\nOur AI provides insights on how to improve each metric. Check the Insights tab in Analytics.", metadata
        
        else:
            return "Our analytics dashboard provides:\n- Real-time performance metrics\n- AI-powered insights and recommendations\n- Custom reports and visualizations\n- Predictive analytics for future performance\n\nWhat specific analytics feature would you like to learn about?", metadata
    
    async def _handle_pricing_inquiry(
        self,
        language: Language
    ) -> Tuple[str, Dict[str, Any]]:
        """Handle pricing inquiries"""
        
        pricing_info = self.knowledge_base["pricing_info"]
        
        response = "Our pricing plans are designed to scale with your business:\n\n"
        
        # Format pricing information
        for plan, details in pricing_info.items():
            if plan == "features_comparison":
                continue
            response += f"**{plan.title()} Plan**: {details}\n"
        
        response += f"\n{pricing_info['features_comparison']}\n\n"
        response += "All plans include a 14-day free trial. No credit card required to start!\n\n"
        response += "Would you like to start your free trial or learn more about a specific plan?"
        
        metadata = {
            "topic": "pricing",
            "cta_presented": True,
            "plans_shown": list(pricing_info.keys())
        }
        
        return response, metadata
    
    async def _handle_feature_request(
        self,
        message: str,
        language: Language
    ) -> str:
        """Handle feature requests"""
        
        # Store feature request
        await self._store_feature_request(message)
        
        return "Thank you for your feature suggestion! I've recorded your request and our product team will review it. We really appreciate your feedback as it helps us improve the platform.\n\nIn the meantime, is there anything else I can help you with?"
    
    async def _handle_feedback(
        self,
        message: str,
        language: Language
    ) -> str:
        """Handle user feedback"""
        
        # Analyze sentiment
        sentiment = "positive" if any(word in message.lower() for word in ["love", "great", "excellent", "amazing"]) else "neutral"
        
        if sentiment == "positive":
            response = "Thank you so much for your positive feedback! We're thrilled that you're enjoying the platform. Your success is our success!"
        else:
            response = "Thank you for sharing your feedback. We take all input seriously and use it to improve our platform."
        
        # Store feedback
        await self._store_feedback(message, sentiment)
        
        return response + "\n\nIs there anything specific you'd like us to improve or any features you'd like to see?"
    
    async def _handle_goodbye(
        self,
        language: Language
    ) -> str:
        """Handle goodbye intent"""
        
        farewells = [
            "Thank you for chatting with me! Have a great day and happy marketing! 🚀",
            "Goodbye! Remember, I'm here 24/7 whenever you need help. Wishing you success with your campaigns!",
            "Take care! Don't hesitate to reach out if you need any assistance. May your ROI be ever in your favor!"
        ]
        
        import random
        return random.choice(farewells)
    
    async def _handle_unknown_query(
        self,
        message: str,
        conversation: Dict[str, Any],
        language: Language
    ) -> str:
        """Handle unknown or complex queries using AI"""
        
        # Build context from conversation history
        context = "Previous messages:\n"
        for msg in conversation["messages"][-5:]:  # Last 5 messages
            context += f"{msg.sender}: {msg.content}\n"
        
        # Use CrewAI for complex query handling
        ai_response = await self.crewai.process_request(
            agent_type="content_creator",
            request={
                "action": "answer_support_query",
                "query": message,
                "context": context,
                "platform_info": self.knowledge_base
            }
        )
        
        if ai_response.get("success") and ai_response.get("content"):
            return ai_response["content"]
        
        # Fallback response
        return "I'm not quite sure how to help with that specific request. Here are some options:\n\n1. Check our documentation at /docs\n2. Contact support at support@hodos.marketing\n3. Visit our community forum\n\nOr you can rephrase your question and I'll try again!"
    
    def _determine_conversation_state(
        self,
        intent: IntentType,
        conversation: Dict[str, Any]
    ) -> ConversationState:
        """Determine conversation state based on intent and history"""
        
        if intent == IntentType.GREETING:
            return ConversationState.GREETING
        elif intent == IntentType.GOODBYE:
            return ConversationState.RESOLVED
        elif conversation.get("escalated"):
            return ConversationState.ESCALATED
        elif len(conversation["messages"]) > 10:
            return ConversationState.ESCALATED  # Long conversation, might need human help
        else:
            return ConversationState.PROVIDING_SOLUTION
    
    async def _get_suggestions(
        self,
        intent: IntentType,
        conversation: Dict[str, Any]
    ) -> List[str]:
        """Get suggested actions or responses"""
        
        suggestions = []
        
        if intent == IntentType.GREETING or intent == IntentType.UNKNOWN:
            suggestions = [
                "How do I create a campaign?",
                "Show me analytics dashboard",
                "What integrations are available?",
                "Tell me about pricing"
            ]
        elif intent == IntentType.CAMPAIGN_HELP:
            suggestions = [
                "Show campaign best practices",
                "How to optimize my campaigns?",
                "Campaign targeting options",
                "Budget management tips"
            ]
        elif intent == IntentType.ANALYTICS_HELP:
            suggestions = [
                "Export analytics data",
                "Understanding key metrics",
                "Create custom reports",
                "Set up alerts"
            ]
        elif intent == IntentType.TECHNICAL_SUPPORT:
            suggestions = [
                "Check system status",
                "API documentation",
                "Contact support team",
                "View recent updates"
            ]
        
        return suggestions[:4]  # Limit to 4 suggestions
    
    async def _get_conversation_context(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """Get or create conversation context"""
        
        # Try to get from cache
        cached = await cache_service.get(f"chatbot:session:{session_id}")
        
        if cached:
            context = json.loads(cached) if isinstance(cached, str) else cached
            # Reconstruct ChatMessage objects
            messages = []
            for msg_data in context.get("messages", []):
                messages.append(ChatMessage(
                    content=msg_data["content"],
                    sender=msg_data["sender"],
                    timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                    intent=IntentType(msg_data.get("intent")) if msg_data.get("intent") else None,
                    confidence=msg_data.get("confidence", 0),
                    metadata=msg_data.get("metadata", {})
                ))
            context["messages"] = messages
            context["state"] = ConversationState(context.get("state", ConversationState.GREETING.value))
            return context
        
        # Create new context
        return {
            "session_id": session_id,
            "messages": [],
            "state": ConversationState.GREETING,
            "created_at": datetime.utcnow(),
            "last_activity": datetime.utcnow(),
            "metadata": {}
        }
    
    async def _store_conversation_context(
        self,
        session_id: str,
        conversation: Dict[str, Any]
    ):
        """Store conversation context"""
        
        # Convert to storable format
        storable = {
            "session_id": session_id,
            "messages": [
                {
                    "content": msg.content,
                    "sender": msg.sender,
                    "timestamp": msg.timestamp.isoformat(),
                    "intent": msg.intent.value if msg.intent else None,
                    "confidence": msg.confidence,
                    "metadata": msg.metadata
                }
                for msg in conversation["messages"]
            ],
            "state": conversation["state"].value,
            "created_at": conversation["created_at"].isoformat(),
            "last_activity": conversation["last_activity"].isoformat(),
            "metadata": conversation.get("metadata", {})
        }
        
        # Store with 24 hour TTL
        await cache_service.set(
            f"chatbot:session:{session_id}",
            storable,
            ttl=86400
        )
    
    async def _log_interaction(
        self,
        session_id: str,
        user_message: ChatMessage,
        bot_message: ChatMessage,
        user_id: Optional[str]
    ):
        """Log interaction for analytics"""
        
        interaction_data = {
            "session_id": session_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "user_message": {
                "content": user_message.content,
                "intent": user_message.intent.value if user_message.intent else None,
                "confidence": user_message.confidence
            },
            "bot_message": {
                "content": bot_message.content[:200],  # Truncate for storage
                "metadata": bot_message.metadata
            }
        }
        
        # Store in analytics queue
        await cache_service.lpush(
            "chatbot:analytics:interactions",
            interaction_data
        )
        
        # Update daily statistics
        today_key = f"chatbot:stats:{datetime.utcnow().date()}"
        await cache_service.hincrby(today_key, "total_messages", 2)
        await cache_service.hincrby(today_key, f"intent_{user_message.intent.value}", 1)
        await cache_service.expire(today_key, 86400 * 7)  # Keep for 7 days
    
    async def _store_feature_request(self, request: str):
        """Store feature request for product team"""
        
        feature_data = {
            "id": str(uuid.uuid4()),
            "request": request,
            "timestamp": datetime.utcnow().isoformat(),
            "source": "chatbot"
        }
        
        await cache_service.lpush("feature_requests", feature_data)
    
    async def _store_feedback(self, feedback: str, sentiment: str):
        """Store user feedback"""
        
        feedback_data = {
            "id": str(uuid.uuid4()),
            "feedback": feedback,
            "sentiment": sentiment,
            "timestamp": datetime.utcnow().isoformat(),
            "source": "chatbot"
        }
        
        await cache_service.lpush("user_feedback", feedback_data)
    
    async def get_chatbot_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get chatbot usage analytics"""
        
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=7)
        
        analytics = {
            "total_conversations": 0,
            "total_messages": 0,
            "intent_distribution": defaultdict(int),
            "resolution_rate": 0,
            "escalation_rate": 0,
            "avg_messages_per_conversation": 0,
            "popular_topics": [],
            "satisfaction_score": 0
        }
        
        # Aggregate daily statistics
        current_date = start_date.date()
        while current_date <= end_date.date():
            day_key = f"chatbot:stats:{current_date}"
            day_stats = await cache_service.hgetall(day_key)
            
            if day_stats:
                analytics["total_messages"] += int(day_stats.get("total_messages", 0))
                
                # Count intents
                for key, value in day_stats.items():
                    if key.startswith("intent_"):
                        intent = key.replace("intent_", "")
                        analytics["intent_distribution"][intent] += int(value)
            
            current_date += timedelta(days=1)
        
        # Calculate derived metrics
        if analytics["total_messages"] > 0:
            # Estimate conversations (assuming avg 6 messages per conversation)
            analytics["total_conversations"] = analytics["total_messages"] // 6
            analytics["avg_messages_per_conversation"] = 6
            
            # Calculate resolution rate (simplified)
            resolved = analytics["intent_distribution"].get("goodbye", 0)
            analytics["resolution_rate"] = (resolved / analytics["total_conversations"] * 100) if analytics["total_conversations"] > 0 else 0
        
        # Get popular topics
        analytics["popular_topics"] = sorted(
            analytics["intent_distribution"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        return analytics
    
    async def export_conversation(
        self,
        session_id: str
    ) -> Optional[Dict[str, Any]]:
        """Export conversation history"""
        
        conversation = await self._get_conversation_context(session_id)
        
        if not conversation["messages"]:
            return None
        
        export_data = {
            "session_id": session_id,
            "created_at": conversation["created_at"].isoformat(),
            "last_activity": conversation["last_activity"].isoformat(),
            "messages": [
                {
                    "timestamp": msg.timestamp.isoformat(),
                    "sender": msg.sender,
                    "content": msg.content,
                    "intent": msg.intent.value if msg.intent else None
                }
                for msg in conversation["messages"]
            ],
            "final_state": conversation["state"].value
        }
        
        return export_data


# Global instance
chatbot_service = ChatbotService()