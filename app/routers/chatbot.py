from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, Dict, Any
from app.models.schemas import ChatbotQuery, ChatbotResponse, ErrorResponse
from app.services.chatbot_engine import chatbot_engine
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()

# Session storage (use Redis in production)
chat_sessions: Dict[str, Dict[str, Any]] = {}


@router.post("/query", response_model=ChatbotResponse)
async def chat_query(
    query: ChatbotQuery,
    shop_id: Optional[str] = Query(None, description="Shop ID for order/product queries")
):
    """
    Process a chatbot query and return a response.
    
    The chatbot can handle various types of queries:
    - Order status inquiries
    - Product availability questions
    - General marketplace information
    - Customer service queries
    
    Args:
        query: User query with message and optional session info
        shop_id: Shop ID for accessing order and product data
    
    Returns:
        ChatbotResponse with message, intent, and suggestions
    """
    try:
        # Prepare context
        context = {
            "shop_id": shop_id,
            "timestamp": datetime.now().isoformat()
        }
        
        # Add session context if available
        if query.session_id and query.session_id in chat_sessions:
            context.update(chat_sessions[query.session_id])
        
        # Process the query
        response = await chatbot_engine.process_query(query, context)
        
        # Update session storage
        if response.session_id:
            if response.session_id not in chat_sessions:
                chat_sessions[response.session_id] = {
                    "created_at": datetime.now().isoformat(),
                    "message_count": 0,
                    "shop_id": shop_id
                }
            
            # Update session info
            session = chat_sessions[response.session_id]
            session["last_activity"] = datetime.now().isoformat()
            session["message_count"] += 1
            session["last_intent"] = response.intent
            
            # Keep only last few messages for context (limit memory usage)
            if "messages" not in session:
                session["messages"] = []
            
            session["messages"].append({
                "user_message": query.message,
                "bot_response": response.message,
                "intent": response.intent,
                "timestamp": datetime.now().isoformat()
            })
            
            # Keep only last 10 messages
            session["messages"] = session["messages"][-10:]
        
        return response
        
    except Exception as e:
        logger.error(f"Chatbot query error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process chatbot query")


@router.get("/session/{session_id}")
async def get_chat_session(session_id: str):
    """
    Get chat session information and history.
    
    Args:
        session_id: Chat session ID
        
    Returns:
        Session information and message history
    """
    try:
        if session_id not in chat_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = chat_sessions[session_id]
        
        return {
            "session_id": session_id,
            "created_at": session.get("created_at"),
            "last_activity": session.get("last_activity"),
            "message_count": session.get("message_count", 0),
            "shop_id": session.get("shop_id"),
            "last_intent": session.get("last_intent"),
            "messages": session.get("messages", [])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get session error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get session")


@router.delete("/session/{session_id}")
async def clear_chat_session(session_id: str):
    """
    Clear a chat session and its history.
    
    Args:
        session_id: Chat session ID to clear
    """
    try:
        if session_id in chat_sessions:
            del chat_sessions[session_id]
            return {"message": f"Session {session_id} cleared successfully"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Clear session error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clear session")


@router.get("/sessions")
async def list_chat_sessions(
    limit: int = Query(50, ge=1, le=100, description="Maximum sessions to return"),
    shop_id: Optional[str] = Query(None, description="Filter by shop ID")
):
    """
    List active chat sessions.
    
    Args:
        limit: Maximum number of sessions to return
        shop_id: Filter sessions by shop ID
        
    Returns:
        List of active sessions with basic info
    """
    try:
        sessions = []
        
        for sid, session in chat_sessions.items():
            # Filter by shop_id if provided
            if shop_id and session.get("shop_id") != shop_id:
                continue
                
            sessions.append({
                "session_id": sid,
                "created_at": session.get("created_at"),
                "last_activity": session.get("last_activity"),
                "message_count": session.get("message_count", 0),
                "shop_id": session.get("shop_id"),
                "last_intent": session.get("last_intent")
            })
        
        # Sort by last activity (most recent first)
        sessions.sort(key=lambda x: x.get("last_activity", ""), reverse=True)
        
        return {
            "sessions": sessions[:limit],
            "total_count": len(sessions)
        }
        
    except Exception as e:
        logger.error(f"List sessions error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list sessions")


@router.get("/intents")
async def get_supported_intents():
    """
    Get list of supported intents and example queries.
    
    Returns:
        List of supported intents with examples
    """
    return {
        "supported_intents": [
            {
                "intent": "order_status",
                "description": "Check order status and tracking information",
                "examples": [
                    "What's the status of order 12345?",
                    "Track my order ABC123DEF",
                    "Where is my order?"
                ]
            },
            {
                "intent": "product_inquiry", 
                "description": "Get product information and availability",
                "examples": [
                    "Is iPhone available?",
                    "What's the price of laptop?",
                    "Do you have headphones in stock?"
                ]
            },
            {
                "intent": "product_search",
                "description": "Search and browse products",
                "examples": [
                    "Show me available products",
                    "List all items",
                    "What do you sell?"
                ]
            },
            {
                "intent": "order_cancel",
                "description": "Request order cancellation",
                "examples": [
                    "Cancel order 12345",
                    "I want to cancel my order",
                    "Refund my order ABC123"
                ]
            },
            {
                "intent": "greeting",
                "description": "General greetings and help requests",
                "examples": [
                    "Hello",
                    "Hi, I need help",
                    "Good morning"
                ]
            }
        ],
        "notes": [
            "For order-related queries, providing a shop_id parameter enables full functionality",
            "The chatbot uses rule-based matching and can be extended with LLM capabilities",
            "Session management allows for context-aware conversations"
        ]
    }


@router.get("/health")
async def chatbot_health():
    """
    Chatbot service health check.
    
    Returns:
        Health status and basic statistics
    """
    try:
        active_sessions = len(chat_sessions)
        
        # Calculate total messages
        total_messages = sum(
            session.get("message_count", 0) 
            for session in chat_sessions.values()
        )
        
        return {
            "status": "healthy",
            "engine_type": "rule_based",  # This could be dynamic
            "active_sessions": active_sessions,
            "total_messages_processed": total_messages,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Chatbot health check error: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@router.post("/feedback")
async def submit_feedback(
    session_id: str,
    message_index: int,
    rating: int = Query(..., ge=1, le=5, description="Rating from 1-5"),
    feedback: Optional[str] = Query(None, description="Optional feedback text")
):
    """
    Submit feedback for chatbot responses.
    
    Args:
        session_id: Chat session ID
        message_index: Index of the message being rated
        rating: Rating from 1-5
        feedback: Optional feedback text
    """
    try:
        if session_id not in chat_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = chat_sessions[session_id]
        messages = session.get("messages", [])
        
        if message_index >= len(messages):
            raise HTTPException(status_code=404, detail="Message not found")
        
        # Add feedback to message
        if "feedback" not in messages[message_index]:
            messages[message_index]["feedback"] = []
        
        messages[message_index]["feedback"].append({
            "rating": rating,
            "feedback_text": feedback,
            "timestamp": datetime.now().isoformat()
        })
        
        return {
            "message": "Feedback submitted successfully",
            "session_id": session_id,
            "message_index": message_index,
            "rating": rating
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Submit feedback error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")