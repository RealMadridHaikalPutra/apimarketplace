from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from app.services.tiktok_client import tiktok_client
from app.storage.storage import token_storage
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic Models for Chat
class ChatMessage(BaseModel):
    message_id: str
    conversation_id: str
    sender_type: str  # "buyer" or "seller"
    message_type: str  # "text", "image", "product_card", etc.
    content: str
    timestamp: datetime
    is_read: bool = False


class Conversation(BaseModel):
    conversation_id: str
    buyer_name: str
    buyer_avatar: Optional[str] = None
    last_message: Optional[str] = None
    last_message_time: Optional[datetime] = None
    unread_count: int = 0
    status: str  # "active", "closed", etc.


class SendMessageRequest(BaseModel):
    conversation_id: str
    message_content: str
    message_type: str = "text"


class SendMessageResponse(BaseModel):
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None


@router.get("/conversations/{shop_id}", response_model=List[Conversation])
async def get_conversations(
    shop_id: str,
    page_size: int = Query(20, ge=1, le=100, description="Number of conversations per page"),
    page_token: Optional[str] = Query(None, description="Page token for pagination"),
    filter_unread: bool = Query(False, description="Filter only unread conversations")
):
    """
    Get conversation list from TikTok Shop.
    
    Args:
        shop_id: TikTok Shop ID
        page_size: Number of conversations per page
        page_token: Page token for pagination
        filter_unread: Show only conversations with unread messages
    
    Returns:
        List of conversations
    """
    try:
        # Check authentication
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Get conversations from TikTok Shop
        if filter_unread:
            response = await tiktok_client.get_unread_conversations(
                access_token=tokens["access_token"],
                shop_id=shop_id
            )
        else:
            response = await tiktok_client.get_conversations(
                access_token=tokens["access_token"],
                shop_id=shop_id,
                page_size=page_size,
                page_token=page_token
            )
        
        if response.get("code") != 0:
            logger.error(f"TikTok Chat API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok Chat API error: {response.get('message', 'Unknown error')}"
            )
        
        # Transform response
        conversations_data = response.get("data", {}).get("conversations", [])
        conversations = []
        
        for conv_data in conversations_data:
            conversation = Conversation(
                conversation_id=conv_data["conversation_id"],
                buyer_name=conv_data.get("buyer_name", "Unknown"),
                buyer_avatar=conv_data.get("buyer_avatar"),
                last_message=conv_data.get("last_message", {}).get("content"),
                last_message_time=datetime.fromtimestamp(conv_data.get("last_message_time", 0)) if conv_data.get("last_message_time") else None,
                unread_count=conv_data.get("unread_count", 0),
                status=conv_data.get("status", "active")
            )
            conversations.append(conversation)
        
        return conversations
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get conversations error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get conversations")


@router.get("/messages/{shop_id}/{conversation_id}", response_model=List[ChatMessage])
async def get_conversation_messages(
    shop_id: str,
    conversation_id: str,
    page_size: int = Query(50, ge=1, le=100, description="Number of messages per page"),
    page_token: Optional[str] = Query(None, description="Page token for pagination")
):
    """
    Get messages from a specific conversation.
    
    Args:
        shop_id: TikTok Shop ID
        conversation_id: Conversation ID
        page_size: Number of messages per page
        page_token: Page token for pagination
    
    Returns:
        List of messages in the conversation
    """
    try:
        # Check authentication
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Get messages from TikTok Shop
        response = await tiktok_client.get_conversation_messages(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            conversation_id=conversation_id,
            page_size=page_size,
            page_token=page_token
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok Chat API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok Chat API error: {response.get('message', 'Unknown error')}"
            )
        
        # Transform response
        messages_data = response.get("data", {}).get("messages", [])
        messages = []
        
        for msg_data in messages_data:
            message = ChatMessage(
                message_id=msg_data["message_id"],
                conversation_id=msg_data["conversation_id"],
                sender_type=msg_data.get("sender_type", "buyer"),
                message_type=msg_data.get("message_type", "text"),
                content=msg_data.get("content", ""),
                timestamp=datetime.fromtimestamp(msg_data.get("timestamp", 0)),
                is_read=msg_data.get("is_read", False)
            )
            messages.append(message)
        
        return messages
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get messages error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get conversation messages")


@router.post("/send-message/{shop_id}", response_model=SendMessageResponse)
async def send_message(shop_id: str, request: SendMessageRequest):
    """
    Send a message to TikTok Shop conversation.
    
    Args:
        shop_id: TikTok Shop ID
        request: Message content and conversation details
    
    Returns:
        Send message result
    """
    try:
        # Check authentication
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Send message via TikTok Shop API
        response = await tiktok_client.send_message(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            conversation_id=request.conversation_id,
            message_content=request.message_content,
            message_type=request.message_type
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok Chat API error: {response}")
            return SendMessageResponse(
                success=False,
                error=f"TikTok Chat API error: {response.get('message', 'Unknown error')}"
            )
        
        # Return success result
        message_data = response.get("data", {})
        return SendMessageResponse(
            success=True,
            message_id=message_data.get("message_id")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Send message error: {str(e)}")
        return SendMessageResponse(
            success=False,
            error=f"Failed to send message: {str(e)}"
        )


@router.post("/mark-read/{shop_id}")
async def mark_message_read(
    shop_id: str,
    conversation_id: str,
    message_id: str
):
    """
    Mark a message as read.
    
    Args:
        shop_id: TikTok Shop ID
        conversation_id: Conversation ID
        message_id: Message ID to mark as read
    """
    try:
        # Check authentication
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Mark message as read
        response = await tiktok_client.mark_message_read(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            conversation_id=conversation_id,
            message_id=message_id
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok Chat API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok Chat API error: {response.get('message', 'Unknown error')}"
            )
        
        return {
            "success": True,
            "message": "Message marked as read successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Mark message read error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to mark message as read")


@router.get("/unread/{shop_id}")
async def get_unread_conversations(shop_id: str):
    """
    Get conversations with unread messages.
    
    Args:
        shop_id: TikTok Shop ID
    
    Returns:
        List of conversations with unread messages
    """
    return await get_conversations(shop_id, filter_unread=True)


@router.post("/auto-reply/{shop_id}")
async def send_auto_reply(
    shop_id: str,
    conversation_id: str,
    message_content: str,
    use_chatbot: bool = Query(True, description="Use internal chatbot to generate reply")
):
    """
    Send an auto-reply to a conversation, optionally using the internal chatbot.
    
    Args:
        shop_id: TikTok Shop ID
        conversation_id: Conversation ID
        message_content: Original message content (for chatbot processing)
        use_chatbot: Whether to use internal chatbot to generate reply
    """
    try:
        reply_message = message_content
        
        # Use internal chatbot to generate reply if requested
        if use_chatbot:
            from app.services.chatbot_engine import chatbot_engine
            from app.models.schemas import ChatbotQuery
            
            # Process message with chatbot
            query = ChatbotQuery(
                message=message_content,
                session_id=f"tiktok_chat_{conversation_id}"
            )
            
            context = {"shop_id": shop_id, "source": "tiktok_chat"}
            bot_response = await chatbot_engine.process_query(query, context)
            reply_message = bot_response.message
        
        # Send the reply
        request = SendMessageRequest(
            conversation_id=conversation_id,
            message_content=reply_message,
            message_type="text"
        )
        
        result = await send_message(shop_id, request)
        
        return {
            "success": result.success,
            "original_message": message_content,
            "reply_message": reply_message,
            "used_chatbot": use_chatbot,
            "message_id": result.message_id,
            "error": result.error
        }
        
    except Exception as e:
        logger.error(f"Auto-reply error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to send auto-reply")


@router.get("/stats/{shop_id}")
async def get_chat_statistics(shop_id: str):
    """
    Get chat statistics for a shop.
    
    Args:
        shop_id: TikTok Shop ID
    
    Returns:
        Chat statistics including total conversations, unread count, etc.
    """
    try:
        # Get all conversations
        all_conversations = await get_conversations(shop_id, page_size=100)
        
        # Get unread conversations
        unread_conversations = await get_unread_conversations(shop_id)
        
        # Calculate statistics
        total_conversations = len(all_conversations)
        total_unread = len(unread_conversations)
        total_unread_messages = sum(conv.unread_count for conv in unread_conversations)
        
        # Active conversations (with activity in last 24 hours)
        now = datetime.now()
        active_conversations = [
            conv for conv in all_conversations 
            if conv.last_message_time and (now - conv.last_message_time).days == 0
        ]
        
        return {
            "shop_id": shop_id,
            "total_conversations": total_conversations,
            "unread_conversations": total_unread,
            "total_unread_messages": total_unread_messages,
            "active_conversations_today": len(active_conversations),
            "response_rate": "Not calculated",  # Could be calculated with more data
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Get chat statistics error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get chat statistics")


@router.post("/auto-reply/enable/{shop_id}")
async def enable_auto_reply(
    shop_id: str,
    use_chatbot: bool = Query(True, description="Use internal chatbot for replies"),
    min_delay_seconds: int = Query(30, ge=5, le=3600, description="Minimum delay before auto-reply (seconds)"),
    max_delay_seconds: int = Query(180, ge=5, le=3600, description="Maximum delay before auto-reply (seconds)"),
    manual_override: bool = Query(True, description="Allow manual replies to cancel auto-replies")
):
    """
    Enable unified auto-reply system that combines TikTok Shop conversations with chatbot engine.
    
    Features:
    - Fetches conversations from TikTok Shop
    - Processes messages with internal chatbot engine
    - Configurable response delays for natural conversation flow
    - Manual override capability
    
    Args:
        shop_id: TikTok Shop ID
        use_chatbot: Whether to use internal chatbot engine for smart replies
        min_delay_seconds: Minimum delay before sending auto-reply (5-3600 seconds)
        max_delay_seconds: Maximum delay before sending auto-reply (5-3600 seconds)
        manual_override: Allow manual replies to override scheduled auto-replies
    """
    from app.services.chat_manager import chat_manager
    
    # Validate delay parameters
    if min_delay_seconds > max_delay_seconds:
        raise HTTPException(status_code=400, detail="min_delay_seconds cannot be greater than max_delay_seconds")
    
    await chat_manager.enable_auto_reply(
        shop_id=shop_id,
        use_chatbot=use_chatbot,
        min_delay_seconds=min_delay_seconds,
        max_delay_seconds=max_delay_seconds,
        manual_override=manual_override
    )
    
    return {
        "success": True,
        "message": f"Unified auto-reply enabled for shop {shop_id}",
        "config": {
            "use_chatbot": use_chatbot,
            "min_delay_seconds": min_delay_seconds,
            "max_delay_seconds": max_delay_seconds,
            "manual_override": manual_override
        }
    }


@router.post("/auto-reply/disable/{shop_id}")
async def disable_auto_reply(shop_id: str):
    """
    Disable auto-reply for a shop.
    
    Args:
        shop_id: TikTok Shop ID
    """
    from app.services.chat_manager import chat_manager
    
    await chat_manager.disable_auto_reply(shop_id)
    
    return {
        "success": True,
        "message": f"Auto-reply disabled for shop {shop_id}"
    }


@router.post("/auto-reply/process/{shop_id}")
async def process_unread_messages(
    shop_id: str,
    max_conversations: int = Query(10, ge=1, le=50, description="Maximum conversations to process")
):
    """
    Process unread messages and send auto-replies.
    
    Args:
        shop_id: TikTok Shop ID
        max_conversations: Maximum number of conversations to process
    """
    from app.services.chat_manager import chat_manager
    
    result = await chat_manager.get_unread_and_reply(shop_id, max_conversations)
    
    return result


@router.get("/auto-reply/status/{shop_id}")
async def get_auto_reply_status(shop_id: str):
    """
    Get comprehensive auto-reply status and configuration for a shop.
    
    Args:
        shop_id: TikTok Shop ID
    """
    from app.services.chat_manager import chat_manager
    
    config = chat_manager.auto_reply_enabled.get(shop_id, {})
    delay_config = chat_manager.get_response_delay_config(shop_id)
    pending_responses = chat_manager.get_pending_responses(shop_id)
    
    return {
        "shop_id": shop_id,
        "auto_reply_config": {
            "enabled": config.get("enabled", False),
            "use_chatbot": config.get("use_chatbot", True),
            "manual_override": config.get("manual_override", True),
            "enabled_at": config.get("enabled_at"),
            "disabled_at": config.get("disabled_at")
        },
        "response_delay_config": delay_config,
        "pending_responses": {
            "count": len(pending_responses),
            "conversations": list(pending_responses.keys())
        }
    }


@router.post("/send-manual-reply/{shop_id}")
async def send_manual_reply(
    shop_id: str,
    conversation_id: str,
    message: str,
    cancel_auto_reply: bool = Query(True, description="Cancel any pending auto-reply for this conversation")
):
    """
    Send a manual reply to a TikTok Shop conversation.
    This will automatically cancel any pending auto-reply if enabled.
    
    Args:
        shop_id: TikTok Shop ID
        conversation_id: Conversation ID
        message: Message to send
        cancel_auto_reply: Whether to cancel pending auto-reply
    """
    from app.services.chat_manager import chat_manager
    
    if cancel_auto_reply:
        result = await chat_manager.send_manual_reply(shop_id, conversation_id, message)
    else:
        # Just send the message without cancelling auto-reply
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        response = await tiktok_client.send_message(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            conversation_id=conversation_id,
            message_content=message,
            message_type="text"
        )
        
        result = {
            "success": response.get("code") == 0,
            "message_sent": message,
            "auto_reply_cancelled": False,
            "timestamp": datetime.now().isoformat()
        }
    
    return result


@router.post("/configure-delay/{shop_id}")
async def configure_response_delay(
    shop_id: str,
    min_delay_seconds: int = Query(30, ge=5, le=3600),
    max_delay_seconds: int = Query(180, ge=5, le=3600),
    randomize: bool = Query(True, description="Randomize delay within range for natural conversation")
):
    """
    Configure response delay settings for auto-replies.
    
    Args:
        shop_id: TikTok Shop ID
        min_delay_seconds: Minimum delay before auto-reply (5-3600 seconds)
        max_delay_seconds: Maximum delay before auto-reply (5-3600 seconds)
        randomize: Whether to randomize delay within the range
    """
    from app.services.chat_manager import chat_manager
    
    if min_delay_seconds > max_delay_seconds:
        raise HTTPException(status_code=400, detail="min_delay_seconds cannot be greater than max_delay_seconds")
    
    await chat_manager.configure_response_delay(
        shop_id=shop_id,
        min_delay_seconds=min_delay_seconds,
        max_delay_seconds=max_delay_seconds,
        randomize=randomize
    )
    
    return {
        "success": True,
        "message": f"Response delay configured for shop {shop_id}",
        "config": {
            "min_delay_seconds": min_delay_seconds,
            "max_delay_seconds": max_delay_seconds,
            "randomize": randomize
        }
    }


@router.get("/conversation-context/{shop_id}/{conversation_id}")
async def get_conversation_with_context(
    shop_id: str,
    conversation_id: str,
    include_messages: bool = Query(True, description="Include recent messages in response")
):
    """
    Get conversation details with chatbot session context and pending response info.
    
    Args:
        shop_id: TikTok Shop ID
        conversation_id: Conversation ID
        include_messages: Whether to include recent messages
    """
    from app.services.chat_manager import chat_manager
    
    result = await chat_manager.get_conversation_with_chatbot_context(
        shop_id, conversation_id, include_messages
    )
    
    return result


@router.post("/cancel-pending/{shop_id}/{conversation_id}")
async def cancel_pending_response(shop_id: str, conversation_id: str):
    """
    Cancel a pending auto-reply for a specific conversation.
    
    Args:
        shop_id: TikTok Shop ID
        conversation_id: Conversation ID
    """
    from app.services.chat_manager import chat_manager
    
    success = await chat_manager.cancel_pending_response(shop_id, conversation_id)
    
    return {
        "success": success,
        "message": f"Pending response {'cancelled' if success else 'not found'} for conversation {conversation_id}",
        "shop_id": shop_id,
        "conversation_id": conversation_id
    }


@router.get("/pending-responses/{shop_id}")
async def get_pending_responses(shop_id: str):
    """
    Get all pending auto-replies for a shop.
    
    Args:
        shop_id: TikTok Shop ID
    """
    from app.services.chat_manager import chat_manager
    
    pending = chat_manager.get_pending_responses(shop_id)
    
    # Add time remaining for each pending response
    current_time = datetime.now().timestamp()
    for conversation_id, response_info in pending.items():
        if response_info["status"] == "scheduled":
            time_remaining = response_info["send_time"] - current_time
            response_info["time_remaining_seconds"] = max(0, int(time_remaining))
    
    return {
        "shop_id": shop_id,
        "pending_count": len(pending),
        "pending_responses": pending
    }