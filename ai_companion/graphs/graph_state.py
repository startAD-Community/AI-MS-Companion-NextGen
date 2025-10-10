"""
LangGraph State Schema for AI Companion

Defines the state structure for the multi-agent conversation system.
"""

from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime


class GraphState(TypedDict):
    """
    State schema for the AI Companion conversation graph.
    
    This defines the structure of data passed between agents
    in the LangGraph orchestration system.
    """
    
    # User information
    user_id: str
    user_message: str
    user_profile: Optional[Dict[str, Any]]
    
    # Conversation context
    conversation_history: List[Dict[str, str]]
    session_id: str
    
    # Referenced data (from @-mentions)
    referenced_data: Optional[Dict[str, Any]]
    has_references: bool
    
    # Agent responses and routing
    agent_responses: Dict[str, Any]
    current_agent: Optional[str]
    next_agent: Optional[str]
    agent_path: List[str]
    
    # Processing flags
    synthesis_request: bool
    requires_followup: bool
    web_search_used: bool
    
    # Response generation
    final_response: Optional[str]
    response_confidence: float
    response_sources: List[Dict[str, Any]]
    
    # Metadata and tracking
    processing_start_time: datetime
    processing_end_time: Optional[datetime]
    total_processing_time: Optional[float]
    
    # Error handling
    errors: List[Dict[str, Any]]
    retry_count: int
    
    # Safety and compliance
    safety_checked: bool
    crisis_detected: bool
    content_appropriate: bool
    
    # Performance metrics
    token_usage: Dict[str, int]
    latency_metrics: Dict[str, float]


def create_initial_state(
    user_id: str,
    user_message: str,
    session_id: str,
    user_profile: Optional[Dict[str, Any]] = None,
    conversation_history: Optional[List[Dict[str, str]]] = None
) -> GraphState:
    """
    Create initial state for conversation graph.
    
    Args:
        user_id: User ID
        user_message: User's message
        session_id: Chat session ID
        user_profile: User profile data
        conversation_history: Previous conversation history
        
    Returns:
        Initial GraphState
    """
    return GraphState(
        # User information
        user_id=user_id,
        user_message=user_message,
        user_profile=user_profile or {},
        
        # Conversation context
        conversation_history=conversation_history or [],
        session_id=session_id,
        
        # Referenced data
        referenced_data=None,
        has_references=False,
        
        # Agent responses and routing
        agent_responses={},
        current_agent=None,
        next_agent=None,
        agent_path=[],
        
        # Processing flags
        synthesis_request=False,
        requires_followup=False,
        web_search_used=False,
        
        # Response generation
        final_response=None,
        response_confidence=0.0,
        response_sources=[],
        
        # Metadata and tracking
        processing_start_time=datetime.now(),
        processing_end_time=None,
        total_processing_time=None,
        
        # Error handling
        errors=[],
        retry_count=0,
        
        # Safety and compliance
        safety_checked=False,
        crisis_detected=False,
        content_appropriate=True,
        
        # Performance metrics
        token_usage={},
        latency_metrics={}
    )


def update_state_with_agent_response(
    state: GraphState,
    agent_name: str,
    response: Dict[str, Any]
) -> GraphState:
    """
    Update state with agent response.
    
    Args:
        state: Current state
        agent_name: Name of the agent
        response: Agent response data
        
    Returns:
        Updated state
    """
    # Update agent responses
    state["agent_responses"][agent_name] = response
    
    # Update agent path
    if agent_name not in state["agent_path"]:
        state["agent_path"].append(agent_name)
    
    # Update current agent
    state["current_agent"] = agent_name
    
    # Update next agent if specified
    if "next_agent" in response:
        state["next_agent"] = response["next_agent"]
    
    # Update processing flags
    if "requires_followup" in response:
        state["requires_followup"] = response["requires_followup"]
    
    if "web_search_used" in response:
        state["web_search_used"] = response["web_search_used"]
    
    # Update confidence (use highest confidence from agents)
    if "confidence" in response:
        state["response_confidence"] = max(
            state["response_confidence"],
            response["confidence"]
        )
    
    # Update sources
    if "sources" in response and response["sources"]:
        state["response_sources"].extend(response["sources"])
    
    # Update token usage
    if "token_usage" in response:
        for model, tokens in response["token_usage"].items():
            state["token_usage"][model] = state["token_usage"].get(model, 0) + tokens
    
    # Update latency metrics
    if "latency_ms" in response:
        state["latency_metrics"][agent_name] = response["latency_ms"]
    
    return state


def finalize_state(state: GraphState) -> GraphState:
    """
    Finalize state after processing is complete.
    
    Args:
        state: Current state
        
    Returns:
        Finalized state
    """
    # Set processing end time
    state["processing_end_time"] = datetime.now()
    
    # Calculate total processing time
    if state["processing_start_time"] and state["processing_end_time"]:
        state["total_processing_time"] = (
            state["processing_end_time"] - state["processing_start_time"]
        ).total_seconds()
    
    # Set final response if not already set
    if not state["final_response"] and state["agent_responses"]:
        # Use the last agent's response as final response
        last_agent = state["agent_path"][-1] if state["agent_path"] else None
        if last_agent and last_agent in state["agent_responses"]:
            last_response = state["agent_responses"][last_agent]
            if "content" in last_response:
                state["final_response"] = last_response["content"]
    
    return state


def add_error_to_state(
    state: GraphState,
    agent_name: str,
    error: Exception,
    context: str = ""
) -> GraphState:
    """
    Add error to state for tracking.
    
    Args:
        state: Current state
        agent_name: Name of the agent that encountered error
        error: Exception that occurred
        context: Additional context
        
    Returns:
        Updated state with error
    """
    error_info = {
        "agent": agent_name,
        "error_type": type(error).__name__,
        "error_message": str(error),
        "context": context,
        "timestamp": datetime.now().isoformat()
    }
    
    state["errors"].append(error_info)
    state["retry_count"] += 1
    
    return state


def is_state_valid(state: GraphState) -> bool:
    """
    Check if state contains required information.
    
    Args:
        state: State to validate
        
    Returns:
        True if valid, False otherwise
    """
    required_fields = ["user_id", "user_message", "session_id"]
    
    for field in required_fields:
        if field not in state or not state[field]:
            return False
    
    return True


def get_state_summary(state: GraphState) -> Dict[str, Any]:
    """
    Get summary of current state.
    
    Args:
        state: Current state
        
    Returns:
        State summary dictionary
    """
    return {
        "user_id": state.get("user_id"),
        "session_id": state.get("session_id"),
        "agent_count": len(state.get("agent_responses", {})),
        "agent_path": state.get("agent_path", []),
        "has_references": state.get("has_references", False),
        "web_search_used": state.get("web_search_used", False),
        "crisis_detected": state.get("crisis_detected", False),
        "response_confidence": state.get("response_confidence", 0.0),
        "sources_count": len(state.get("response_sources", [])),
        "error_count": len(state.get("errors", [])),
        "processing_time": state.get("total_processing_time"),
        "token_usage": state.get("token_usage", {}),
        "final_response_length": len(state.get("final_response", ""))
    }
