from fastapi import APIRouter, HTTPException, Request, Header
from typing import Optional, List
from app.models.schemas import WebhookEvent, WebhookOrderEvent, ErrorResponse
from app.utils.tiktok_helpers import validate_webhook_signature
from app.storage.storage import event_storage
from app.settings import settings
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/tiktok/order")
async def receive_order_webhook(
    request: Request,
    x_tts_signature: str = Header(..., description="TikTok Shop webhook signature")
):
    """
    Receive order webhook events from TikTok Shop.
    
    This endpoint receives webhook notifications for order events such as:
    - Order placed
    - Order confirmed  
    - Order shipped
    - Order delivered
    - Order cancelled
    
    Args:
        request: FastAPI request object
        x_tts_signature: TikTok Shop webhook signature header
    
    Returns:
        Acknowledgment of webhook receipt
    """
    try:
        # Get raw body
        body = await request.body()
        payload = body.decode('utf-8')
        
        # Verify webhook signature
        if not validate_webhook_signature(
            payload=payload,
            signature=x_tts_signature,
            webhook_secret=settings.webhook_secret
        ):
            logger.error("Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid webhook signature")
        
        # Parse JSON payload
        try:
            webhook_data = json.loads(payload)
        except json.JSONDecodeError:
            logger.error("Invalid JSON in webhook payload")
            raise HTTPException(status_code=400, detail="Invalid JSON payload")
        
        # Extract event information
        event_type = webhook_data.get("type", "unknown")
        timestamp = webhook_data.get("timestamp", int(datetime.now().timestamp()))
        data = webhook_data.get("data", {})
        
        # Extract shop and order information
        shop_id = data.get("shop_id")
        order_id = data.get("order_id")
        
        logger.info(f"Received webhook: type={event_type}, shop_id={shop_id}, order_id={order_id}")
        
        # Save event to storage
        await event_storage.save_event(
            event_type=event_type,
            payload=webhook_data,
            shop_id=shop_id,
            order_id=order_id
        )
        
        # Process specific order events
        if event_type in ["ORDER_PLACE", "ORDER_CONFIRM", "ORDER_SHIP", "ORDER_DELIVER", "ORDER_CANCEL"]:
            await process_order_event(webhook_data)
        
        # Return success response
        return {
            "status": "success",
            "message": "Webhook received and processed",
            "event_type": event_type,
            "timestamp": timestamp
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process webhook")


@router.post("/tiktok/chat")
async def receive_chat_webhook(
    request: Request,
    x_tts_signature: str = Header(..., description="TikTok Shop webhook signature")
):
    """
    Receive chat webhook events from TikTok Shop.
    
    This endpoint receives chat-related notifications such as:
    - New messages from buyers
    - Message read receipts
    - Conversation status changes
    
    Args:
        request: FastAPI request object
        x_tts_signature: TikTok Shop webhook signature header
    """
    try:
        # Get raw body
        body = await request.body()
        payload = body.decode('utf-8')
        
        # Verify webhook signature
        if not validate_webhook_signature(
            payload=payload,
            signature=x_tts_signature,
            webhook_secret=settings.webhook_secret
        ):
            logger.error("Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid webhook signature")
        
        # Parse JSON payload
        try:
            webhook_data = json.loads(payload)
        except json.JSONDecodeError:
            logger.error("Invalid JSON in webhook payload")
            raise HTTPException(status_code=400, detail="Invalid JSON payload")
        
        # Extract event information
        event_type = webhook_data.get("type", "unknown")
        timestamp = webhook_data.get("timestamp", int(datetime.now().timestamp()))
        data = webhook_data.get("data", {})
        shop_id = data.get("shop_id")
        conversation_id = data.get("conversation_id")
        
        logger.info(f"Received chat webhook: type={event_type}, shop_id={shop_id}, conversation_id={conversation_id}")
        
        # Save event to storage
        await event_storage.save_event(
            event_type=event_type,
            payload=webhook_data,
            shop_id=shop_id
        )
        
        # Process chat events
        await process_chat_event(webhook_data)
        
        return {
            "status": "success",
            "message": "Chat webhook received and processed",
            "event_type": event_type,
            "timestamp": timestamp
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat webhook processing error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process chat webhook")


@router.post("/tiktok/general")
async def receive_general_webhook(
    request: Request,
    x_tts_signature: str = Header(..., description="TikTok Shop webhook signature")
):
    """
    Receive general webhook events from TikTok Shop.
    
    This endpoint receives various non-order webhook notifications such as:
    - Product updates
    - Shop information changes
    - Authorization events
    
    Args:
        request: FastAPI request object
        x_tts_signature: TikTok Shop webhook signature header
    """
    try:
        # Get raw body
        body = await request.body()
        payload = body.decode('utf-8')
        
        # Verify webhook signature
        if not validate_webhook_signature(
            payload=payload,
            signature=x_tts_signature,
            webhook_secret=settings.webhook_secret
        ):
            logger.error("Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid webhook signature")
        
        # Parse JSON payload
        try:
            webhook_data = json.loads(payload)
        except json.JSONDecodeError:
            logger.error("Invalid JSON in webhook payload")
            raise HTTPException(status_code=400, detail="Invalid JSON payload")
        
        # Extract event information
        event_type = webhook_data.get("type", "unknown")
        timestamp = webhook_data.get("timestamp", int(datetime.now().timestamp()))
        data = webhook_data.get("data", {})
        shop_id = data.get("shop_id")
        
        logger.info(f"Received general webhook: type={event_type}, shop_id={shop_id}")
        
        # Save event to storage
        await event_storage.save_event(
            event_type=event_type,
            payload=webhook_data,
            shop_id=shop_id
        )
        
        # Process specific event types
        await process_general_event(webhook_data)
        
        return {
            "status": "success",
            "message": "Webhook received and processed",
            "event_type": event_type,
            "timestamp": timestamp
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"General webhook processing error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process webhook")


async def process_order_event(webhook_data: dict):
    """
    Process order-specific webhook events.
    
    Args:
        webhook_data: Webhook payload data
    """
    try:
        event_type = webhook_data.get("type")
        data = webhook_data.get("data", {})
        order_id = data.get("order_id")
        shop_id = data.get("shop_id")
        
        logger.info(f"Processing order event: {event_type} for order {order_id}")
        
        # Handle different order event types
        if event_type == "ORDER_PLACE":
            await handle_order_placed(data)
        elif event_type == "ORDER_CONFIRM":
            await handle_order_confirmed(data)
        elif event_type == "ORDER_SHIP":
            await handle_order_shipped(data)
        elif event_type == "ORDER_DELIVER":
            await handle_order_delivered(data)
        elif event_type == "ORDER_CANCEL":
            await handle_order_cancelled(data)
        else:
            logger.info(f"Unhandled order event type: {event_type}")
            
    except Exception as e:
        logger.error(f"Error processing order event: {str(e)}")
        raise


async def process_general_event(webhook_data: dict):
    """
    Process general webhook events.
    
    Args:
        webhook_data: Webhook payload data
    """
    try:
        event_type = webhook_data.get("type")
        data = webhook_data.get("data", {})
        
        logger.info(f"Processing general event: {event_type}")
        
        # Handle different general event types
        if event_type == "PRODUCT_UPDATE":
            await handle_product_update(data)
        elif event_type == "SHOP_UPDATE":
            await handle_shop_update(data)
        elif event_type == "AUTH_REVOKE":
            await handle_auth_revoke(data)
        else:
            logger.info(f"Unhandled general event type: {event_type}")
            
    except Exception as e:
        logger.error(f"Error processing general event: {str(e)}")
        raise


# Event handlers
async def handle_order_placed(data: dict):
    """Handle order placed event."""
    order_id = data.get("order_id")
    logger.info(f"New order placed: {order_id}")
    # Add custom logic here (send notifications, update inventory, etc.)


async def handle_order_confirmed(data: dict):
    """Handle order confirmed event."""
    order_id = data.get("order_id")
    logger.info(f"Order confirmed: {order_id}")
    # Add custom logic here


async def handle_order_shipped(data: dict):
    """Handle order shipped event."""
    order_id = data.get("order_id")
    tracking_number = data.get("tracking_number")
    logger.info(f"Order shipped: {order_id}, tracking: {tracking_number}")
    # Add custom logic here (send shipping notifications, etc.)


async def handle_order_delivered(data: dict):
    """Handle order delivered event."""
    order_id = data.get("order_id")
    logger.info(f"Order delivered: {order_id}")
    # Add custom logic here


async def handle_order_cancelled(data: dict):
    """Handle order cancelled event."""
    order_id = data.get("order_id")
    reason = data.get("cancel_reason")
    logger.info(f"Order cancelled: {order_id}, reason: {reason}")
    # Add custom logic here (refund processing, inventory adjustment, etc.)


async def handle_product_update(data: dict):
    """Handle product update event."""
    product_id = data.get("product_id")
    logger.info(f"Product updated: {product_id}")
    # Add custom logic here


async def handle_shop_update(data: dict):
    """Handle shop update event."""
    shop_id = data.get("shop_id")
    logger.info(f"Shop updated: {shop_id}")
    # Add custom logic here


async def handle_auth_revoke(data: dict):
    """Handle authorization revocation event."""
    shop_id = data.get("shop_id")
    logger.info(f"Authorization revoked for shop: {shop_id}")
    # Clean up stored tokens
    from app.storage.storage import token_storage
    await token_storage.delete_tokens(shop_id)


async def process_chat_event(webhook_data: dict):
    """
    Process chat-specific webhook events.
    
    Args:
        webhook_data: Webhook payload data
    """
    try:
        event_type = webhook_data.get("type")
        data = webhook_data.get("data", {})
        shop_id = data.get("shop_id")
        conversation_id = data.get("conversation_id")
        
        logger.info(f"Processing chat event: {event_type} for conversation {conversation_id}")
        
        # Handle different chat event types
        if event_type == "MESSAGE_RECEIVED":
            await handle_message_received(data)
        elif event_type == "MESSAGE_READ":
            await handle_message_read(data)
        elif event_type == "CONVERSATION_STATUS_CHANGE":
            await handle_conversation_status_change(data)
        else:
            logger.info(f"Unhandled chat event type: {event_type}")
            
    except Exception as e:
        logger.error(f"Error processing chat event: {str(e)}")
        raise


async def handle_message_received(data: dict):
    """Handle new message received event with unified chat system."""
    try:
        shop_id = data.get("shop_id")
        conversation_id = data.get("conversation_id")
        message = data.get("message", {})
        sender_type = message.get("sender_type")
        
        logger.info(f"New message in conversation {conversation_id} from {sender_type}")
        
        # Only process buyer messages for auto-reply
        if sender_type == "buyer":
            from app.services.chat_manager import chat_manager
            
            # Process message with unified system (TikTok Shop + Chatbot Engine)
            result = await chat_manager.process_incoming_message(shop_id, conversation_id, message)
            logger.info(f"Message processing result: {result}")
            
            # Save processing result to event storage for tracking
            await event_storage.save_event(
                event_type="AUTO_REPLY_PROCESSED",
                payload={
                    "shop_id": shop_id,
                    "conversation_id": conversation_id,
                    "original_message": message,
                    "processing_result": result
                },
                shop_id=shop_id
            )
            
    except Exception as e:
        logger.error(f"Error handling message received: {str(e)}")


async def handle_message_read(data: dict):
    """Handle message read event."""
    message_id = data.get("message_id")
    conversation_id = data.get("conversation_id")
    logger.info(f"Message {message_id} read in conversation {conversation_id}")


async def handle_conversation_status_change(data: dict):
    """Handle conversation status change event."""
    conversation_id = data.get("conversation_id")
    new_status = data.get("status")
    logger.info(f"Conversation {conversation_id} status changed to {new_status}")


# Management endpoints
@router.get("/events", response_model=List[dict])
async def get_webhook_events(
    limit: int = 100,
    processed: Optional[bool] = None,
    event_type: Optional[str] = None
):
    """
    Get stored webhook events.
    
    Args:
        limit: Maximum number of events to return
        processed: Filter by processed status
        event_type: Filter by event type
    
    Returns:
        List of webhook events
    """
    try:
        events = await event_storage.get_events(limit=limit, processed=processed)
        
        # Filter by event type if specified
        if event_type:
            events = [event for event in events if event.get("event_type") == event_type]
        
        return events
        
    except Exception as e:
        logger.error(f"Get webhook events error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get webhook events")


@router.post("/events/{event_id}/process")
async def mark_event_processed(event_id: int):
    """
    Mark a webhook event as processed.
    
    Args:
        event_id: Event ID to mark as processed
    """
    try:
        await event_storage.mark_processed(event_id)
        
        return {
            "status": "success",
            "message": f"Event {event_id} marked as processed"
        }
        
    except Exception as e:
        logger.error(f"Mark event processed error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to mark event as processed")


@router.get("/health")
async def webhook_health():
    """
    Webhook endpoint health check.
    """
    return {
        "status": "healthy",
        "webhook_secret_configured": bool(settings.webhook_secret),
        "timestamp": datetime.now().isoformat()
    }