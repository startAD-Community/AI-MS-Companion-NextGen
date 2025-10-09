"""
LangGraph Chat Orchestration for AI Companion

Main orchestration system for multi-agent MS Companion chat.
Handles agent routing, conditional edges, and memory persistence.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .graph_state import GraphState, create_initial_state, update_state_with_agent_response, finalize_state
from ai_companion.agents.safety_agent import SafetyAgent
from ai_companion.agents.conversation_agent import ConversationAgent
from ai_companion.agents.knowledge_agent import KnowledgeAgent
from ai_companion.agents.journal_summarizer_agent import JournalSummarizerAgent
from ai_companion.agents.motivator_agent import MotivatorAgent
from ai_companion.agents.routine_planner_agent import RoutinePlannerAgent
from ai_companion.agents.web_search_agent import WebSearchAgent
from ai_companion.services.reference_parser import reference_parser

logger = logging.getLogger(__name__)


class ChatGraph:
    """
    LangGraph orchestration for AI Companion chat system.
    
    This class manages the multi-agent conversation flow:
    1. Safety Agent (always first) - Crisis detection
    2. Conversation Agent - Intent classification and routing
    3. Specialized Agents - Knowledge, Journal, Motivator, etc.
    4. Response Synthesis - Final response generation
    """
    
    def __init__(self):
        """Initialize the chat graph with agents and routing logic."""
        self.agents = {
            'safety': SafetyAgent(),
            'conversation': ConversationAgent(),
            'knowledge': KnowledgeAgent(),
            'journal_summarizer': JournalSummarizerAgent(),
            'motivator': MotivatorAgent(),
            'routine_planner': RoutinePlannerAgent(),
            'web_search': WebSearchAgent(),
        }
        
        # Initialize memory for conversation persistence
        self.memory = MemorySaver()
        
        # Build the graph
        self.graph = self._build_graph()
        
        logger.info("Chat graph initialized with agents: %s", list(self.agents.keys()))
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph state graph with agents and routing.
        
        Returns:
            Configured StateGraph
        """
        # Create the graph
        workflow = StateGraph(GraphState)
        
        # Add nodes (agents)
        workflow.add_node("safety", self._safety_node)
        workflow.add_node("conversation", self._conversation_node)
        workflow.add_node("knowledge", self._knowledge_node)
        workflow.add_node("journal_summarizer", self._journal_summarizer_node)
        workflow.add_node("motivator", self._motivator_node)
        workflow.add_node("routine_planner", self._routine_planner_node)
        workflow.add_node("web_search", self._web_search_node)
        workflow.add_node("synthesis", self._synthesis_node)
        
        # Set entry point
        workflow.set_entry_point("safety")
        
        # Add edges
        workflow.add_edge("safety", "conversation")
        workflow.add_conditional_edges(
            "conversation",
            self._route_from_conversation,
            {
                "knowledge": "knowledge",
                "journal_summarizer": "journal_summarizer",
                "motivator": "motivator",
                "routine_planner": "routine_planner",
                "web_search": "web_search",
                "synthesis": "synthesis",
                "end": END
            }
        )
        workflow.add_conditional_edges(
            "knowledge",
            self._route_from_knowledge,
            {
                "web_search": "web_search",
                "synthesis": "synthesis",
                "end": END
            }
        )
        workflow.add_conditional_edges(
            "journal_summarizer",
            self._route_from_specialized,
            {
                "synthesis": "synthesis",
                "end": END
            }
        )
        workflow.add_conditional_edges(
            "motivator",
            self._route_from_specialized,
            {
                "synthesis": "synthesis",
                "end": END
            }
        )
        workflow.add_conditional_edges(
            "routine_planner",
            self._route_from_specialized,
            {
                "synthesis": "synthesis",
                "end": END
            }
        )
        workflow.add_conditional_edges(
            "web_search",
            self._route_from_specialized,
            {
                "synthesis": "synthesis",
                "end": END
            }
        )
        workflow.add_edge("synthesis", END)
        
        # Compile the graph
        return workflow.compile(checkpointer=self.memory)
    
    def _safety_node(self, state: GraphState) -> GraphState:
        """
        Safety agent node - always runs first.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state
        """
        try:
            logger.info("Running safety agent for user %s", state.get("user_id"))
            
            # Run safety agent
            safety_response = self.agents['safety'].process(state)
            
            # Update state with safety response
            state = update_state_with_agent_response(
                state, 
                "safety", 
                {
                    "content": safety_response.content,
                    "confidence": safety_response.confidence,
                    "metadata": safety_response.metadata,
                    "requires_followup": safety_response.requires_followup,
                    "next_agent": safety_response.next_agent
                }
            )
            
            # Update safety flags
            state["safety_checked"] = True
            state["crisis_detected"] = safety_response.metadata.get("crisis_detected", False)
            state["content_appropriate"] = safety_response.metadata.get("content_appropriate", True)
            
            # If crisis detected, don't continue to other agents
            if state["crisis_detected"]:
                state["final_response"] = safety_response.content
                state["requires_followup"] = False
                state["next_agent"] = None
            
            logger.info("Safety agent completed. Crisis detected: %s", state["crisis_detected"])
            return state
            
        except Exception as e:
            logger.error("Error in safety node: %s", e)
            state["errors"].append({
                "agent": "safety",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return state
    
    def _conversation_node(self, state: GraphState) -> GraphState:
        """
        Conversation agent node - intent classification and routing.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state
        """
        try:
            logger.info("Running conversation agent for user %s", state.get("user_id"))
            
            # Run conversation agent
            conversation_response = self.agents['conversation'].process(state)
            
            # Update state with conversation response
            state = update_state_with_agent_response(
                state,
                "conversation",
                {
                    "content": conversation_response.content,
                    "confidence": conversation_response.confidence,
                    "metadata": conversation_response.metadata,
                    "requires_followup": conversation_response.requires_followup,
                    "next_agent": conversation_response.next_agent
                }
            )
            
            logger.info("Conversation agent completed. Next agent: %s", state.get("next_agent"))
            return state
            
        except Exception as e:
            logger.error("Error in conversation node: %s", e)
            state["errors"].append({
                "agent": "conversation",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return state
    
    def _knowledge_node(self, state: GraphState) -> GraphState:
        """
        Knowledge agent node - RAG-based information retrieval.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state
        """
        try:
            logger.info("Running knowledge agent for user %s", state.get("user_id"))
            
            # Run knowledge agent
            knowledge_response = self.agents['knowledge'].process(state)
            
            # Update state with knowledge response
            state = update_state_with_agent_response(
                state,
                "knowledge",
                {
                    "content": knowledge_response.content,
                    "confidence": knowledge_response.confidence,
                    "metadata": knowledge_response.metadata,
                    "sources": knowledge_response.sources,
                    "requires_followup": knowledge_response.requires_followup,
                    "next_agent": knowledge_response.next_agent
                }
            )
            
            logger.info("Knowledge agent completed. Sources: %d", len(knowledge_response.sources or []))
            return state
            
        except Exception as e:
            logger.error("Error in knowledge node: %s", e)
            state["errors"].append({
                "agent": "knowledge",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return state
    
    def _synthesis_node(self, state: GraphState) -> GraphState:
        """
        Synthesis node - combine agent responses into final response.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with final response
        """
        try:
            logger.info("Running synthesis for user %s", state.get("user_id"))
            
            # Set synthesis request flag
            state["synthesis_request"] = True
            
            # Run conversation agent for synthesis
            synthesis_response = self.agents['conversation'].process(state)
            
            # Update state with synthesis response
            state = update_state_with_agent_response(
                state,
                "synthesis",
                {
                    "content": synthesis_response.content,
                    "confidence": synthesis_response.confidence,
                    "metadata": synthesis_response.metadata,
                    "sources": synthesis_response.sources,
                    "requires_followup": False,
                    "next_agent": None
                }
            )
            
            # Set final response
            state["final_response"] = synthesis_response.content
            state["response_sources"] = synthesis_response.sources or []
            
            logger.info("Synthesis completed. Final response length: %d", len(synthesis_response.content))
            return state
            
        except Exception as e:
            logger.error("Error in synthesis node: %s", e)
            state["errors"].append({
                "agent": "synthesis",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            
            # Fallback response
            state["final_response"] = "I apologize, but I'm experiencing technical difficulties. Please try again."
            return state
    
    def _journal_summarizer_node(self, state: GraphState) -> GraphState:
        """Journal summarizer agent node."""
        try:
            logger.info("Running journal summarizer agent for user %s", state.get("user_id"))
            
            journal_response = self.agents['journal_summarizer'].process(state)
            
            state = update_state_with_agent_response(
                state,
                "journal_summarizer",
                {
                    "content": journal_response.content,
                    "confidence": journal_response.confidence,
                    "metadata": journal_response.metadata,
                    "sources": journal_response.sources,
                    "requires_followup": journal_response.requires_followup,
                    "next_agent": journal_response.next_agent
                }
            )
            
            logger.info("Journal summarizer agent completed")
            return state
            
        except Exception as e:
            logger.error("Error in journal summarizer node: %s", e)
            state["errors"].append({
                "agent": "journal_summarizer",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return state
    
    def _motivator_node(self, state: GraphState) -> GraphState:
        """Motivator agent node."""
        try:
            logger.info("Running motivator agent for user %s", state.get("user_id"))
            
            motivator_response = self.agents['motivator'].process(state)
            
            state = update_state_with_agent_response(
                state,
                "motivator",
                {
                    "content": motivator_response.content,
                    "confidence": motivator_response.confidence,
                    "metadata": motivator_response.metadata,
                    "sources": motivator_response.sources,
                    "requires_followup": motivator_response.requires_followup,
                    "next_agent": motivator_response.next_agent
                }
            )
            
            logger.info("Motivator agent completed")
            return state
            
        except Exception as e:
            logger.error("Error in motivator node: %s", e)
            state["errors"].append({
                "agent": "motivator",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return state
    
    def _routine_planner_node(self, state: GraphState) -> GraphState:
        """Routine planner agent node."""
        try:
            logger.info("Running routine planner agent for user %s", state.get("user_id"))
            
            routine_response = self.agents['routine_planner'].process(state)
            
            state = update_state_with_agent_response(
                state,
                "routine_planner",
                {
                    "content": routine_response.content,
                    "confidence": routine_response.confidence,
                    "metadata": routine_response.metadata,
                    "sources": routine_response.sources,
                    "requires_followup": routine_response.requires_followup,
                    "next_agent": routine_response.next_agent
                }
            )
            
            logger.info("Routine planner agent completed")
            return state
            
        except Exception as e:
            logger.error("Error in routine planner node: %s", e)
            state["errors"].append({
                "agent": "routine_planner",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return state
    
    def _web_search_node(self, state: GraphState) -> GraphState:
        """Web search agent node."""
        try:
            logger.info("Running web search agent for user %s", state.get("user_id"))
            
            web_search_response = self.agents['web_search'].process(state)
            
            state = update_state_with_agent_response(
                state,
                "web_search",
                {
                    "content": web_search_response.content,
                    "confidence": web_search_response.confidence,
                    "metadata": web_search_response.metadata,
                    "sources": web_search_response.sources,
                    "requires_followup": web_search_response.requires_followup,
                    "next_agent": web_search_response.next_agent
                }
            )
            
            # Mark that web search was used
            state["web_search_used"] = True
            
            logger.info("Web search agent completed")
            return state
            
        except Exception as e:
            logger.error("Error in web search node: %s", e)
            state["errors"].append({
                "agent": "web_search",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return state
    
    def _route_from_conversation(self, state: GraphState) -> str:
        """
        Route from conversation agent to next agent.
        
        Args:
            state: Current conversation state
            
        Returns:
            Next node name
        """
        # If crisis detected, end conversation
        if state.get("crisis_detected", False):
            return "end"
        
        # If no followup needed, go to synthesis
        if not state.get("requires_followup", True):
            return "synthesis"
        
        # Route based on next agent
        next_agent = state.get("next_agent")
        
        if next_agent == "knowledge":
            return "knowledge"
        elif next_agent == "journal_summarizer":
            return "journal_summarizer"
        elif next_agent == "motivator":
            return "motivator"
        elif next_agent == "routine_planner":
            return "routine_planner"
        elif next_agent == "web_search":
            return "web_search"
        elif next_agent == "synthesis":
            return "synthesis"
        else:
            # Default to synthesis
            return "synthesis"
    
    def _route_from_knowledge(self, state: GraphState) -> str:
        """
        Route from knowledge agent to next agent.
        
        Args:
            state: Current conversation state
            
        Returns:
            Next node name
        """
        # If followup needed, continue to other agents
        if state.get("requires_followup", False):
            # For now, go to synthesis after knowledge
            # This can be expanded to route to other agents
            return "synthesis"
        
        # Otherwise, go to synthesis
        return "synthesis"
    
    def _route_from_specialized(self, state: GraphState) -> str:
        """
        Route from specialized agents to next agent.
        
        Args:
            state: Current conversation state
            
        Returns:
            Next node name
        """
        # Specialized agents typically go to synthesis
        return "synthesis"
    
    def process_message(
        self,
        user_id: str,
        user_message: str,
        session_id: str,
        user_profile: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        referenced_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a user message through the chat graph.
        
        Args:
            user_id: User ID
            user_message: User's message
            session_id: Chat session ID
            user_profile: User profile data
            conversation_history: Previous conversation history
            referenced_data: Data referenced via @-mentions
            
        Returns:
            Processing result with final response and metadata
        """
        try:
            # Parse @-mentions if present
            if referenced_data is None:
                parsed_result = reference_parser.parse_message(user_message, user_id)
                referenced_data = parsed_result.get('referenced_data', {})
            
            # Create initial state
            state = create_initial_state(
                user_id=user_id,
                user_message=user_message,
                session_id=session_id,
                user_profile=user_profile,
                conversation_history=conversation_history
            )
            
            # Add referenced data
            state["referenced_data"] = referenced_data
            state["has_references"] = bool(referenced_data)
            
            # Process through graph
            config = {"configurable": {"thread_id": session_id}}
            final_state = self.graph.invoke(state, config=config)
            
            # Finalize state
            final_state = finalize_state(final_state)
            
            # Return result
            return {
                "success": True,
                "response": final_state.get("final_response", "I apologize, but I couldn't process your message."),
                "sources": final_state.get("response_sources", []),
                "confidence": final_state.get("response_confidence", 0.0),
                "agent_path": final_state.get("agent_path", []),
                "web_search_used": final_state.get("web_search_used", False),
                "crisis_detected": final_state.get("crisis_detected", False),
                "processing_time": final_state.get("total_processing_time", 0.0),
                "token_usage": final_state.get("token_usage", {}),
                "errors": final_state.get("errors", []),
                "metadata": {
                    "session_id": session_id,
                    "user_id": user_id,
                    "has_references": state["has_references"],
                    "agent_count": len(final_state.get("agent_responses", {})),
                    "processing_timestamp": datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            logger.error("Error processing message: %s", e)
            return {
                "success": False,
                "response": "I apologize, but I'm experiencing technical difficulties. Please try again.",
                "error": str(e),
                "metadata": {
                    "session_id": session_id,
                    "user_id": user_id,
                    "error_timestamp": datetime.now().isoformat()
                }
            }
    
    def get_conversation_history(self, session_id: str) -> List[Dict[str, str]]:
        """
        Get conversation history for a session.
        
        Args:
            session_id: Chat session ID
            
        Returns:
            List of conversation messages
        """
        try:
            config = {"configurable": {"thread_id": session_id}}
            state = self.graph.get_state(config)
            
            if state and state.values:
                return state.values.get("conversation_history", [])
            
            return []
            
        except Exception as e:
            logger.error("Error getting conversation history: %s", e)
            return []
    
    def clear_conversation(self, session_id: str) -> bool:
        """
        Clear conversation history for a session.
        
        Args:
            session_id: Chat session ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            config = {"configurable": {"thread_id": session_id}}
            self.graph.update_state(config, {"conversation_history": []})
            return True
            
        except Exception as e:
            logger.error("Error clearing conversation: %s", e)
            return False
    
    def get_agent_info(self) -> Dict[str, Any]:
        """
        Get information about available agents.
        
        Returns:
            Dictionary with agent information
        """
        return {
            agent_name: agent.get_agent_info()
            for agent_name, agent in self.agents.items()
        }


# Global instance
chat_graph = ChatGraph()
