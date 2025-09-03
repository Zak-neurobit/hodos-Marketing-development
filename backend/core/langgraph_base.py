"""
LangGraph Base Architecture for HODOS Marketing Platform
Replaces CrewAI with production-grade agent orchestration
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated
from langgraph.graph import StateGraph, END
# Handle different LangGraph versions for tool execution
try:
    from langgraph.prebuilt import ToolExecutor, ToolInvocation
except ImportError:
    # For newer LangGraph versions, ToolExecutor might be in different location
    try:
        from langgraph.prebuilt import ToolNode as ToolExecutor
        from langchain_core.messages import ToolMessage as ToolInvocation
    except ImportError:
        raise ImportError(
            "LangGraph ToolExecutor/ToolInvocation not found. "
            "Please install the correct version of langgraph: pip install langgraph"
        )

from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_openai import ChatOpenAI
import os
from pydantic import BaseModel, Field
import operator
import logging

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    """Base state for all agents"""
    messages: Annotated[List[BaseMessage], operator.add]
    context: Dict[str, Any]
    results: Dict[str, Any]
    error: Optional[str]
    next_action: Optional[str]


class BaseAgent:
    """Base class for all LangGraph agents"""
    
    def __init__(
        self,
        name: str,
        model: Optional[ChatOpenAI] = None,
        tools: Optional[List] = None,
        temperature: float = 0.7,
        openai_api_key: Optional[str] = None
    ):
        self.name = name
        if model:
            self.model = model
        else:
            # Require OpenAI API key for production
            api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError(
                    f"OpenAI API key is required for agent '{name}'. "
                    "Set OPENAI_API_KEY environment variable or pass openai_api_key parameter."
                )
            
            try:
                self.model = ChatOpenAI(
                    temperature=temperature,
                    openai_api_key=api_key
                )
                # Test the connection
                self.model.invoke([HumanMessage(content="test")])
            except Exception as e:
                raise RuntimeError(
                    f"Failed to initialize ChatOpenAI for agent '{name}': {e}. "
                    "Please check your API key and internet connection."
                )
        
        self.tools = tools or []
        self.tool_executor = ToolExecutor(self.tools) if tools else None
        self.graph = None
        self._build_graph()
    
    
    def _build_graph(self):
        """Build the state graph for the agent"""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("process", self.process_node)
        workflow.add_node("execute_tools", self.execute_tools_node)
        workflow.add_node("synthesize", self.synthesize_node)
        
        # Add edges
        workflow.set_entry_point("process")
        workflow.add_conditional_edges(
            "process",
            self.should_execute_tools,
            {
                "tools": "execute_tools",
                "synthesize": "synthesize"
            }
        )
        workflow.add_edge("execute_tools", "synthesize")
        workflow.add_edge("synthesize", END)
        
        # Compile with memory
        memory = MemorySaver()
        self.graph = workflow.compile(checkpointer=memory)
    
    def process_node(self, state: AgentState) -> AgentState:
        """Process incoming messages and determine next action"""
        try:
            messages = state["messages"]
            response = self.model.invoke(messages)
            
            return {
                **state,
                "messages": [response],
                "next_action": self._determine_action(response)
            }
        except Exception as e:
            logger.error(f"Error in {self.name} process_node: {e}")
            return {**state, "error": str(e)}
    
    def execute_tools_node(self, state: AgentState) -> AgentState:
        """Execute tools if needed"""
        if not self.tool_executor:
            return state
        
        try:
            last_message = state["messages"][-1]
            tool_calls = self._extract_tool_calls(last_message)
            
            results = []
            for tool_call in tool_calls:
                result = self.tool_executor.invoke(tool_call)
                results.append(result)
            
            return {
                **state,
                "results": {"tool_results": results}
            }
        except Exception as e:
            logger.error(f"Error executing tools in {self.name}: {e}")
            return {**state, "error": str(e)}
    
    def synthesize_node(self, state: AgentState) -> AgentState:
        """Synthesize final response"""
        try:
            # Combine all information for final output
            context = state.get("context", {})
            results = state.get("results", {})
            
            final_message = self._create_final_response(context, results)
            
            return {
                **state,
                "messages": state["messages"] + [final_message],
                "results": results
            }
        except Exception as e:
            logger.error(f"Error in {self.name} synthesize_node: {e}")
            return {**state, "error": str(e)}
    
    def should_execute_tools(self, state: AgentState) -> str:
        """Determine if tools should be executed"""
        next_action = state.get("next_action", "synthesize")
        return "tools" if next_action == "tools" and self.tools else "synthesize"
    
    def _determine_action(self, response: AIMessage) -> str:
        """Determine next action based on response"""
        # Override in subclasses for specific logic
        if hasattr(response, "tool_calls") and response.tool_calls:
            return "tools"
        return "synthesize"
    
    def _extract_tool_calls(self, message: AIMessage) -> List[ToolInvocation]:
        """Extract tool calls from message"""
        # Override in subclasses
        tool_calls = []
        if hasattr(message, "tool_calls"):
            for tool_call in message.tool_calls:
                tool_calls.append(
                    ToolInvocation(
                        tool=tool_call["name"],
                        tool_input=tool_call["args"]
                    )
                )
        return tool_calls
    
    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create final response message"""
        # Override in subclasses for custom formatting
        content = f"Task completed by {self.name}"
        if results:
            content += f"\nResults: {results}"
        return AIMessage(content=content)
    
    async def run(self, input_message: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Run the agent with input"""
        initial_state = {
            "messages": [HumanMessage(content=input_message)],
            "context": context or {},
            "results": {},
            "error": None,
            "next_action": None
        }
        
        result = await self.graph.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": f"{self.name}_thread"}}
        )
        
        return result


class AgentOrchestrator:
    """Orchestrates multiple agents (replaces CrewAI Crew)"""
    
    def __init__(self, agents: List[BaseAgent], parallel: bool = False):
        self.agents = agents
        self.parallel = parallel
        self.workflow = self._build_orchestration_graph()
    
    def _build_orchestration_graph(self):
        """Build the orchestration graph"""
        workflow = StateGraph(AgentState)
        
        # Add agent nodes
        for agent in self.agents:
            workflow.add_node(agent.name, agent.run)
        
        # Set up flow
        workflow.set_entry_point(self.agents[0].name)
        
        if self.parallel:
            # Parallel execution
            for i, agent in enumerate(self.agents[:-1]):
                workflow.add_edge(agent.name, self.agents[i+1].name)
        else:
            # Sequential execution
            for i in range(len(self.agents) - 1):
                workflow.add_edge(self.agents[i].name, self.agents[i+1].name)
        
        workflow.add_edge(self.agents[-1].name, END)
        
        memory = MemorySaver()
        return workflow.compile(checkpointer=memory)
    
    async def run(self, task: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Run the orchestrated agents"""
        initial_state = {
            "messages": [HumanMessage(content=task)],
            "context": context or {},
            "results": {},
            "error": None,
            "next_action": None
        }
        
        result = await self.workflow.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": "orchestrator_thread"}}
        )
        
        return result


class MarketingAgent(BaseAgent):
    """Specialized marketing agent template"""
    
    def __init__(self, name: str, specialty: str, **kwargs):
        self.specialty = specialty
        super().__init__(name, **kwargs)
    
    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create marketing-specific response"""
        content = f"{self.name} ({self.specialty}) Analysis:\n"
        
        if "campaign_metrics" in results:
            content += f"Campaign Performance: {results['campaign_metrics']}\n"
        
        if "recommendations" in results:
            content += f"Recommendations: {results['recommendations']}\n"
        
        return AIMessage(content=content)


def create_agent(
    name: str,
    role: str,
    goal: str,
    tools: Optional[List] = None,
    **kwargs
) -> BaseAgent:
    """Factory function to create agents (CrewAI compatibility layer)"""
    
    # Map CrewAI-style parameters to LangGraph
    agent_class = MarketingAgent if "marketing" in role.lower() else BaseAgent
    
    return agent_class(
        name=name,
        specialty=role,
        tools=tools,
        **kwargs
    )


def create_crew(agents: List[BaseAgent], tasks: Optional[List] = None) -> AgentOrchestrator:
    """Create an orchestrator (CrewAI Crew replacement)"""
    return AgentOrchestrator(agents, parallel=False)