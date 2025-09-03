#!/usr/bin/env python3
"""
AI Agents UI - Gradio Interface for HODOS Marketing Platform
Provides web interface for agent management, testing, and monitoring
"""

import os
import sys
import logging
import traceback
from typing import Dict, List, Any, Optional, Tuple
import json
import asyncio
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Gradio import with fallback
try:
    import gradio as gr
    GRADIO_AVAILABLE = True
    logger.info("✅ Gradio loaded successfully")
except ImportError:
    GRADIO_AVAILABLE = False
    logger.error("❌ Gradio not available - running in fallback mode")

# Core dependencies with fallbacks
try:
    from agents.agent_registry import agent_registry, AgentRegistry, AgentCategory, AgentCapability
    REGISTRY_AVAILABLE = True
    logger.info("✅ Agent registry loaded successfully")
except ImportError as e:
    REGISTRY_AVAILABLE = False
    logger.error(f"❌ Agent registry not available: {e}")
    
    # Create fallback registry
    class FallbackRegistry:
        def __init__(self):
            self.agents = {
                "demo_agent": {
                    "name": "Demo Agent",
                    "description": "Fallback demo agent",
                    "category": "demo",
                    "priority": 1,
                    "capabilities": []
                }
            }
        
        def get_all_agents(self):
            return self.agents
        
        def get_agent(self, agent_id):
            return self.agents.get(agent_id)
        
        def get_agent_stats(self):
            return {"total_agents": len(self.agents), "status": "fallback_mode"}
        
        def count_agents(self):
            return len(self.agents)
    
    agent_registry = FallbackRegistry()

# Database dependencies with fallbacks
try:
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import sessionmaker
    DATABASE_AVAILABLE = True
    logger.info("✅ Database dependencies loaded")
except ImportError:
    DATABASE_AVAILABLE = False
    logger.error("❌ Database dependencies not available")
    
    # Fallback session
    class FallbackSession:
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, *args):
            pass
    
    AsyncSession = FallbackSession

# LangGraph dependencies with fallbacks
try:
    from core.langgraph_base import BaseAgent
    LANGGRAPH_AVAILABLE = True
    logger.info("✅ LangGraph base loaded")
except ImportError:
    LANGGRAPH_AVAILABLE = False
    logger.error("❌ LangGraph base not available")
    
    class BaseAgent:
        def __init__(self, *args, **kwargs):
            pass


class AgentsUIManager:
    """Manages the Gradio interface for AI agents"""
    
    def __init__(self):
        self.registry = agent_registry
        self.active_agents = {}
        self.chat_history = []
        self.system_status = self._check_system_status()
        logger.info(f"🚀 AgentsUIManager initialized - {self.system_status['status']}")
    
    def _check_system_status(self) -> Dict[str, Any]:
        """Check system component availability"""
        return {
            "status": "operational" if all([GRADIO_AVAILABLE, REGISTRY_AVAILABLE]) else "limited",
            "components": {
                "gradio": GRADIO_AVAILABLE,
                "agent_registry": REGISTRY_AVAILABLE,
                "database": DATABASE_AVAILABLE,
                "langgraph": LANGGRAPH_AVAILABLE
            },
            "timestamp": datetime.now().isoformat()
        }
    
    def get_agent_list(self) -> List[Tuple[str, str, str, int]]:
        """Get formatted list of all agents"""
        try:
            agents = self.registry.get_all_agents()
            return [
                (
                    agent_id,
                    agent_data.get("name", "Unknown"),
                    agent_data.get("description", "No description"),
                    agent_data.get("priority", 5)
                )
                for agent_id, agent_data in agents.items()
            ]
        except Exception as e:
            logger.error(f"Error getting agent list: {e}")
            return [("error", "Failed to load agents", str(e), 5)]
    
    def get_agent_details(self, agent_id: str) -> str:
        """Get detailed information about a specific agent"""
        try:
            if not agent_id:
                return "Please select an agent"
            
            agent = self.registry.get_agent(agent_id)
            if not agent:
                return f"Agent '{agent_id}' not found"
            
            details = f"""
# {agent.get('name', 'Unknown Agent')}

**Agent ID:** {agent_id}
**Category:** {agent.get('category', 'Unknown')}
**Priority:** {agent.get('priority', 'Unknown')}
**Description:** {agent.get('description', 'No description available')}

## Capabilities
{', '.join(cap.value if hasattr(cap, 'value') else str(cap) for cap in agent.get('capabilities', []))}

## Technical Details
- **Module:** {agent.get('module', 'Unknown')}
- **Class:** {agent.get('class', 'Unknown')}
- **Status:** {"🟢 Available" if LANGGRAPH_AVAILABLE else "🟡 Limited (Dependencies missing)"}
            """
            return details.strip()
        except Exception as e:
            logger.error(f"Error getting agent details for {agent_id}: {e}")
            return f"Error loading agent details: {e}"
    
    def test_agent_capability(self, agent_id: str, test_input: str) -> str:
        """Test an agent's capability with given input"""
        try:
            if not agent_id:
                return "Please select an agent to test"
            
            if not test_input.strip():
                return "Please provide test input"
            
            agent_data = self.registry.get_agent(agent_id)
            if not agent_data:
                return f"Agent '{agent_id}' not found"
            
            if not LANGGRAPH_AVAILABLE:
                return f"""
🟡 **Limited Testing Mode**

Agent: {agent_data.get('name')}
Input: {test_input}

**Simulated Response:** This would be processed by the {agent_data.get('name')} agent.
The agent would analyze your input and provide specialized marketing insights.

*Note: Full agent execution requires LangGraph dependencies.*
                """
            
            # In a full implementation, this would actually invoke the agent
            return f"""
🟢 **Agent Test Result**

Agent: {agent_data.get('name')}
Input: {test_input}
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

**Response:** [Agent processing would happen here with full dependencies]

*Note: This is a mock response. Full agent execution requires proper initialization.*
            """
        
        except Exception as e:
            logger.error(f"Error testing agent {agent_id}: {e}")
            return f"Error testing agent: {e}"
    
    def get_system_health(self) -> str:
        """Get system health status"""
        try:
            stats = self.registry.get_agent_stats()
            status = self._check_system_status()
            
            health_report = f"""
# System Health Report

## Overall Status
**Status:** {"🟢 Operational" if status['status'] == 'operational' else "🟡 Limited"}
**Last Updated:** {status['timestamp']}

## Component Status
- **Gradio UI:** {"🟢 Available" if status['components']['gradio'] else "❌ Missing"}
- **Agent Registry:** {"🟢 Available" if status['components']['agent_registry'] else "❌ Missing"}
- **Database:** {"🟢 Available" if status['components']['database'] else "🟡 Limited"}
- **LangGraph:** {"🟢 Available" if status['components']['langgraph'] else "🟡 Limited"}

## Agent Statistics
- **Total Agents:** {stats.get('total_agents', 0)}
- **Registry Mode:** {"Production" if REGISTRY_AVAILABLE else "Fallback"}

## Recent Activity
- **Chat Messages:** {len(self.chat_history)}
- **Active Agents:** {len(self.active_agents)}
            """
            return health_report.strip()
        
        except Exception as e:
            logger.error(f"Error getting system health: {e}")
            return f"Error getting system health: {e}"
    
    def chat_with_agent(self, agent_id: str, message: str, history: List) -> Tuple[str, List]:
        """Chat interface with selected agent"""
        try:
            if not agent_id:
                return "", history + [{"role": "user", "content": "Please select an agent first"}, {"role": "assistant", "content": "No agent selected"}]
            
            if not message.strip():
                return "", history
            
            agent_data = self.registry.get_agent(agent_id)
            if not agent_data:
                return "", history + [{"role": "user", "content": message}, {"role": "assistant", "content": f"Agent '{agent_id}' not found"}]
            
            # Add user message to history
            updated_history = history + [{"role": "user", "content": message}]
            
            # Generate response (mock for now)
            if LANGGRAPH_AVAILABLE:
                response = f"🤖 **{agent_data.get('name')}**: I understand you're asking about '{message}'. As a {agent_data.get('description', 'marketing agent')}, I would analyze this request and provide specialized insights. (Note: This is a demo response - full agent execution requires proper initialization.)"
            else:
                response = f"🟡 **{agent_data.get('name')} (Limited Mode)**: I received your message '{message}'. In full mode, I would process this using my {agent_data.get('description', 'marketing')} capabilities."
            
            updated_history.append({"role": "assistant", "content": response})
            
            # Store in chat history
            self.chat_history.append({
                "timestamp": datetime.now().isoformat(),
                "agent": agent_id,
                "user_message": message,
                "agent_response": response
            })
            
            return "", updated_history
        
        except Exception as e:
            logger.error(f"Error in chat with {agent_id}: {e}")
            error_msg = f"Error: {e}"
            return "", history + [{"role": "user", "content": message}, {"role": "assistant", "content": error_msg}]
    
    def create_interface(self):
        """Create the Gradio interface"""
        if not GRADIO_AVAILABLE:
            logger.error("Cannot create interface - Gradio not available")
            return None
        
        try:
            with gr.Blocks(title="HODOS Marketing AI Agents", theme=gr.themes.Soft()) as interface:
                gr.HTML("<h1>🚀 HODOS Marketing AI Agents Interface</h1>")
                gr.HTML("<p>Manage, test, and interact with 48+ specialized marketing AI agents</p>")
                
                with gr.Tabs():
                    # Agent Explorer Tab
                    with gr.TabItem("🔍 Agent Explorer"):
                        with gr.Row():
                            with gr.Column(scale=1):
                                agent_dropdown = gr.Dropdown(
                                    choices=[(f"{name} ({agent_id})", agent_id) for agent_id, name, _, _ in self.get_agent_list()],
                                    label="Select Agent",
                                    value=None
                                )
                                refresh_btn = gr.Button("🔄 Refresh Agents", variant="secondary")
                            
                            with gr.Column(scale=2):
                                agent_details = gr.Markdown("Select an agent to view details")
                        
                        # Update details when agent is selected
                        agent_dropdown.change(
                            fn=self.get_agent_details,
                            inputs=[agent_dropdown],
                            outputs=[agent_details]
                        )
                        
                        # Refresh agent list
                        def refresh_agents():
                            return gr.Dropdown.update(
                                choices=[(f"{name} ({agent_id})", agent_id) for agent_id, name, _, _ in self.get_agent_list()]
                            )
                        
                        refresh_btn.click(fn=refresh_agents, outputs=[agent_dropdown])
                    
                    # Agent Testing Tab
                    with gr.TabItem("🧪 Agent Testing"):
                        with gr.Row():
                            with gr.Column():
                                test_agent = gr.Dropdown(
                                    choices=[(f"{name} ({agent_id})", agent_id) for agent_id, name, _, _ in self.get_agent_list()],
                                    label="Agent to Test"
                                )
                                test_input = gr.Textbox(
                                    label="Test Input",
                                    placeholder="Enter test query or scenario...",
                                    lines=3
                                )
                                test_btn = gr.Button("🚀 Test Agent", variant="primary")
                            
                            with gr.Column():
                                test_output = gr.Markdown("Test results will appear here")
                        
                        test_btn.click(
                            fn=self.test_agent_capability,
                            inputs=[test_agent, test_input],
                            outputs=[test_output]
                        )
                    
                    # Chat Interface Tab
                    with gr.TabItem("💬 Chat Interface"):
                        with gr.Row():
                            with gr.Column(scale=1):
                                chat_agent = gr.Dropdown(
                                    choices=[(f"{name} ({agent_id})", agent_id) for agent_id, name, _, _ in self.get_agent_list()],
                                    label="Chat with Agent"
                                )
                            
                            with gr.Column(scale=3):
                                chatbot = gr.Chatbot(height=400, label="Agent Conversation", type="messages")
                                chat_input = gr.Textbox(label="Message", placeholder="Type your message...")
                                
                                with gr.Row():
                                    send_btn = gr.Button("📤 Send", variant="primary")
                                    clear_btn = gr.Button("🗑️ Clear Chat", variant="secondary")
                        
                        # Chat functionality
                        def send_message(agent_id, message, history):
                            return self.chat_with_agent(agent_id, message, history)
                        
                        send_btn.click(
                            fn=send_message,
                            inputs=[chat_agent, chat_input, chatbot],
                            outputs=[chat_input, chatbot]
                        )
                        
                        chat_input.submit(
                            fn=send_message,
                            inputs=[chat_agent, chat_input, chatbot],
                            outputs=[chat_input, chatbot]
                        )
                        
                        clear_btn.click(fn=lambda: [], outputs=[chatbot])
                    
                    # System Health Tab
                    with gr.TabItem("🏥 System Health"):
                        with gr.Row():
                            with gr.Column():
                                health_btn = gr.Button("🔄 Refresh Health Status", variant="primary")
                            
                        health_status = gr.Markdown(self.get_system_health())
                        
                        health_btn.click(
                            fn=self.get_system_health,
                            outputs=[health_status]
                        )
                
                # Footer
                gr.HTML("""
                <div style="text-align: center; margin-top: 20px; padding: 10px; border-top: 1px solid #ddd;">
                    <p><strong>HODOS Marketing Platform</strong> | AI Agent Management Interface</p>
                    <p>🚀 Powered by LangGraph & Gradio | Version 1.0</p>
                </div>
                """)
            
            return interface
        
        except Exception as e:
            logger.error(f"Error creating interface: {e}")
            traceback.print_exc()
            return None


def main():
    """Main entry point for the AI Agents UI"""
    logger.info("🚀 Starting HODOS Marketing AI Agents Interface...")
    
    # Initialize UI Manager
    try:
        ui_manager = AgentsUIManager()
        logger.info(f"✅ UI Manager initialized with {ui_manager.registry.count_agents()} agents")
    except Exception as e:
        logger.error(f"❌ Failed to initialize UI Manager: {e}")
        return 1
    
    # Create and launch interface
    if not GRADIO_AVAILABLE:
        logger.error("❌ Cannot start interface - Gradio not available")
        logger.info("💡 To fix: pip install gradio==5.9.1")
        return 1
    
    try:
        interface = ui_manager.create_interface()
        if interface is None:
            logger.error("❌ Failed to create interface")
            return 1
        
        # Launch settings
        port = int(os.getenv("AGENTS_UI_PORT", 7860))
        host = os.getenv("AGENTS_UI_HOST", "0.0.0.0")
        
        logger.info(f"🌐 Launching interface on http://{host}:{port}")
        
        interface.launch(
            server_name=host,
            server_port=port,
            share=False,
            debug=True,
            show_error=True,
            quiet=False
        )
        
    except KeyboardInterrupt:
        logger.info("👋 Interface stopped by user")
        return 0
    except Exception as e:
        logger.error(f"❌ Error running interface: {e}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())