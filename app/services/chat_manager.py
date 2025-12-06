from typing import Dict, Any, List, Optional
from app.services.tiktok_client import tiktok_client
from app.services.chatbot_engine import chatbot_engine
from app.models.schemas import ChatbotQuery
from app.storage.storage import token_storage
import logging
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)


class TikTokChatManager:
    """
    Unified Manager for TikTok Shop Chat integration with intelligent chatbot responses.
    Combines TikTok Shop conversation handling with internal chatbot engine.
    """
    
    def __init__(self):
        self.auto_reply_enabled = {}  # Track which shops have auto-reply enabled
        self.response_delays = {}     # Track response delay settings per shop
        self.pending_responses = {}   # Track scheduled responses
        self.reply_templates = {
            "greeting": "Hello! Thank you for contacting us. How can I help you today?",
            "order_inquiry": "I can help you check your order status. Please provide your order ID.",
            "product_question": "I'd be happy to help with product information. What would you like to know?",
            "default": "Thank you for your message. Our team will get back to you shortly."
        }
    
    async def enable_auto_reply(
        self, 
        shop_id: str, 
        use_chatbot: bool = True, 
        min_delay_seconds: int = 30,
        max_delay_seconds: int = 180,
        manual_override: bool = True
    ):
        """Enable auto-reply for a shop with configurable response timing.
        
        Args:
            shop_id: TikTok Shop ID
            use_chatbot: Whether to use internal chatbot engine
            min_delay_seconds: Minimum delay before auto-reply (seconds)
            max_delay_seconds: Maximum delay before auto-reply (seconds)  
            manual_override: Allow manual replies to override auto-reply
        """
        self.auto_reply_enabled[shop_id] = {
            "enabled": True,
            "use_chatbot": use_chatbot,
            "manual_override": manual_override,
            "enabled_at": datetime.now().isoformat()
        }
        
        self.response_delays[shop_id] = {
            "min_delay": min_delay_seconds,
            "max_delay": max_delay_seconds,
            "randomize": True  # Randomize delay for more natural responses
        }
        
        logger.info(f"Auto-reply enabled for shop {shop_id} (chatbot: {use_chatbot}, delay: {min_delay_seconds}-{max_delay_seconds}s)")
    
    async def disable_auto_reply(self, shop_id: str):
        """Disable auto-reply for a shop."""
        self.auto_reply_enabled[shop_id] = {
            "enabled": False,
            "disabled_at": datetime.now().isoformat()
        }
        
        # Cancel pending responses
        if shop_id in self.pending_responses:
            for conversation_id in list(self.pending_responses[shop_id].keys()):
                await self.cancel_pending_response(shop_id, conversation_id)
        
        logger.info(f"Auto-reply disabled for shop {shop_id}")
    
    async def configure_response_delay(
        self, 
        shop_id: str, 
        min_delay_seconds: int = 30, 
        max_delay_seconds: int = 180,
        randomize: bool = True
    ):
        """Configure response delay settings for a shop.
        
        Args:
            shop_id: TikTok Shop ID
            min_delay_seconds: Minimum delay before auto-reply
            max_delay_seconds: Maximum delay before auto-reply
            randomize: Whether to randomize delay within range
        """
        self.response_delays[shop_id] = {
            "min_delay": min_delay_seconds,
            "max_delay": max_delay_seconds,
            "randomize": randomize,
            "updated_at": datetime.now().isoformat()
        }
        
        logger.info(f"Response delay configured for shop {shop_id}: {min_delay_seconds}-{max_delay_seconds}s")
    
    def _calculate_response_delay(self, shop_id: str) -> int:
        """Calculate response delay for a shop based on configuration."""
        import random
        
        delay_config = self.response_delays.get(shop_id, {
            "min_delay": 30,
            "max_delay": 180,
            "randomize": True
        })
        
        min_delay = delay_config["min_delay"]
        max_delay = delay_config["max_delay"]
        
        if delay_config.get("randomize", True) and min_delay < max_delay:
            return random.randint(min_delay, max_delay)
        else:
            return min_delay
    
    async def cancel_pending_response(self, shop_id: str, conversation_id: str) -> bool:
        """Cancel a pending auto-reply response."""
        try:
            if (shop_id in self.pending_responses and 
                conversation_id in self.pending_responses[shop_id]):
                
                self.pending_responses[shop_id][conversation_id]["status"] = "cancelled"
                logger.info(f"Cancelled pending response for conversation {conversation_id} in shop {shop_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error cancelling pending response: {str(e)}")
            return False
    
    async def send_manual_reply(self, shop_id: str, conversation_id: str, message: str) -> Dict[str, Any]:
        """Send manual reply and cancel any pending auto-reply."""
        try:
            # Cancel pending auto-reply
            cancelled = await self.cancel_pending_response(shop_id, conversation_id)
            
            # Send manual message
            success = await self._send_reply(shop_id, conversation_id, message)
            
            result = {
                "success": success,
                "message_sent": message,
                "auto_reply_cancelled": cancelled,
                "timestamp": datetime.now().isoformat()
            }
            
            if success:
                logger.info(f"Manual reply sent to conversation {conversation_id} in shop {shop_id}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error sending manual reply: {str(e)}")
            return {"success": False, "error": str(e)}

    async def process_incoming_message(self, shop_id: str, conversation_id: str, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process incoming message and schedule auto-reply with configurable delay.
        
        Args:
            shop_id: TikTok Shop ID
            conversation_id: Conversation ID  
            message: Message data from webhook
            
        Returns:
            Dict with processing result and schedule info
        """
        try:
            # Check if auto-reply is enabled for this shop
            auto_reply_config = self.auto_reply_enabled.get(shop_id, {})
            if not auto_reply_config.get("enabled", False):
                return {"status": "disabled", "message": "Auto-reply disabled for this shop"}
            
            # Don't auto-reply to our own messages
            if message.get("sender_type") == "seller":
                return {"status": "ignored", "message": "Ignoring seller message"}
            
            # Get message content
            message_content = message.get("content", "")
            if not message_content:
                return {"status": "ignored", "message": "Empty message content"}
            
            # Check if there's already a pending response for this conversation
            if shop_id in self.pending_responses and conversation_id in self.pending_responses[shop_id]:
                # Cancel previous pending response if manual override is enabled
                if auto_reply_config.get("manual_override", True):
                    await self.cancel_pending_response(shop_id, conversation_id)
                else:
                    return {"status": "pending", "message": "Response already scheduled for this conversation"}
            
            # Calculate delay
            delay_seconds = self._calculate_response_delay(shop_id)
            
            # Generate reply using chatbot engine
            if auto_reply_config.get("use_chatbot", True):
                reply = await self._generate_chatbot_reply(shop_id, conversation_id, message_content, message)
            else:
                reply = await self._generate_template_reply(message_content)
            
            # Schedule the response
            response_info = {
                "shop_id": shop_id,
                "conversation_id": conversation_id,
                "reply_message": reply,
                "original_message": message_content,
                "scheduled_time": datetime.now(),
                "delay_seconds": delay_seconds,
                "send_time": datetime.now().timestamp() + delay_seconds,
                "status": "scheduled"
            }
            
            # Store pending response
            if shop_id not in self.pending_responses:
                self.pending_responses[shop_id] = {}
            self.pending_responses[shop_id][conversation_id] = response_info
            
            # Schedule the actual sending
            asyncio.create_task(self._send_delayed_response(response_info))
            
            logger.info(f"Auto-reply scheduled for conversation {conversation_id} in shop {shop_id} (delay: {delay_seconds}s)")
            
            return {
                "status": "scheduled",
                "delay_seconds": delay_seconds,
                "scheduled_time": response_info["scheduled_time"].isoformat(),
                "message": f"Auto-reply scheduled with {delay_seconds}s delay"
            }
            
        except Exception as e:
            logger.error(f"Error processing incoming message: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    async def _send_delayed_response(self, response_info: Dict[str, Any]):
        """Send response after the configured delay."""
        try:
            delay_seconds = response_info["delay_seconds"]
            
            # Wait for the delay
            await asyncio.sleep(delay_seconds)
            
            shop_id = response_info["shop_id"]
            conversation_id = response_info["conversation_id"]
            
            # Check if response is still pending (not cancelled)
            if (shop_id not in self.pending_responses or 
                conversation_id not in self.pending_responses[shop_id] or
                self.pending_responses[shop_id][conversation_id]["status"] != "scheduled"):
                logger.info(f"Delayed response cancelled for conversation {conversation_id}")
                return
            
            # Send the reply
            success = await self._send_reply(
                shop_id, 
                conversation_id, 
                response_info["reply_message"]
            )
            
            # Update status
            if success:
                self.pending_responses[shop_id][conversation_id]["status"] = "sent"
                self.pending_responses[shop_id][conversation_id]["sent_time"] = datetime.now()
                logger.info(f"Delayed auto-reply sent to conversation {conversation_id} in shop {shop_id}")
            else:
                self.pending_responses[shop_id][conversation_id]["status"] = "failed"
                logger.error(f"Failed to send delayed auto-reply to conversation {conversation_id}")
            
            # Clean up after some time
            await asyncio.sleep(300)  # Keep record for 5 minutes
            if (shop_id in self.pending_responses and 
                conversation_id in self.pending_responses[shop_id]):
                del self.pending_responses[shop_id][conversation_id]
                
        except Exception as e:
            logger.error(f"Error sending delayed response: {str(e)}")

    async def _generate_chatbot_reply(self, shop_id: str, conversation_id: str, message_content: str, original_message: Dict[str, Any] = None) -> str:
        """Generate reply using internal chatbot with enhanced context."""
        try:
            query = ChatbotQuery(
                message=message_content,
                session_id=f"tiktok_chat_{conversation_id}",
                user_id=original_message.get("sender_id") if original_message else None
            )
            
            # Enhanced context with conversation and message details
            context = {
                "shop_id": shop_id,
                "source": "tiktok_chat",
                "conversation_id": conversation_id,
                "message_type": original_message.get("message_type") if original_message else "text",
                "sender_info": {
                    "sender_id": original_message.get("sender_id") if original_message else None,
                    "sender_type": original_message.get("sender_type") if original_message else "buyer"
                },
                "timestamp": datetime.now().isoformat()
            }
            
            bot_response = await chatbot_engine.process_query(query, context)
            
            # Add personalization if available
            reply = bot_response.message
            if bot_response.suggestions:
                reply += "\n\nOr you can ask about:\n" + "\n".join([f"• {suggestion}" for suggestion in bot_response.suggestions[:3]])
            
            return reply
            
        except Exception as e:
            logger.error(f"Error generating chatbot reply: {str(e)}")
            return self.reply_templates["default"]
    
    async def _generate_template_reply(self, message_content: str) -> str:
        """Generate reply using simple templates."""
        message_lower = message_content.lower()
        
        # Simple keyword matching
        if any(word in message_lower for word in ["hello", "hi", "hey", "good morning", "good afternoon"]):
            return self.reply_templates["greeting"]
        elif any(word in message_lower for word in ["order", "tracking", "shipped", "delivery"]):
            return self.reply_templates["order_inquiry"]
        elif any(word in message_lower for word in ["product", "price", "stock", "available"]):
            return self.reply_templates["product_question"]
        else:
            return self.reply_templates["default"]
    
    async def _send_reply(self, shop_id: str, conversation_id: str, message: str) -> bool:
        """Send reply message to TikTok Shop."""
        try:
            # Get tokens
            if await token_storage.is_token_expired(shop_id):
                logger.error(f"Shop {shop_id} token expired, cannot send auto-reply")
                return False
            
            tokens = await token_storage.get_tokens(shop_id)
            if not tokens:
                logger.error(f"No tokens found for shop {shop_id}")
                return False
            
            # Send message
            response = await tiktok_client.send_message(
                access_token=tokens["access_token"],
                shop_id=shop_id,
                conversation_id=conversation_id,
                message_content=message,
                message_type="text"
            )
            
            return response.get("code") == 0
            
        except Exception as e:
            logger.error(f"Error sending reply: {str(e)}")
            return False
    
    async def get_unread_and_reply(self, shop_id: str, max_conversations: int = 10) -> Dict[str, Any]:
        """
        Get unread conversations and send auto-replies.
        
        Args:
            shop_id: TikTok Shop ID
            max_conversations: Maximum conversations to process
            
        Returns:
            Summary of processed conversations
        """
        try:
            # Check if auto-reply is enabled
            auto_reply_config = self.auto_reply_enabled.get(shop_id, {})
            if not auto_reply_config.get("enabled", False):
                return {"error": "Auto-reply not enabled for this shop"}
            
            # Get tokens
            if await token_storage.is_token_expired(shop_id):
                return {"error": "Shop not authenticated or token expired"}
            
            tokens = await token_storage.get_tokens(shop_id)
            if not tokens:
                return {"error": "Shop not authenticated"}
            
            # Get unread conversations
            response = await tiktok_client.get_unread_conversations(
                access_token=tokens["access_token"],
                shop_id=shop_id
            )
            
            if response.get("code") != 0:
                return {"error": f"TikTok API error: {response.get('message')}"}
            
            conversations = response.get("data", {}).get("conversations", [])
            processed_count = 0
            replied_count = 0
            errors = []
            
            # Process each conversation (up to max_conversations)
            for conv in conversations[:max_conversations]:
                conversation_id = conv["conversation_id"]
                
                try:
                    # Get latest messages
                    msg_response = await tiktok_client.get_conversation_messages(
                        access_token=tokens["access_token"],
                        shop_id=shop_id,
                        conversation_id=conversation_id,
                        page_size=5
                    )
                    
                    if msg_response.get("code") != 0:
                        errors.append(f"Failed to get messages for {conversation_id}")
                        continue
                    
                    messages = msg_response.get("data", {}).get("messages", [])
                    
                    # Find latest buyer message
                    latest_buyer_message = None
                    for msg in messages:
                        if msg.get("sender_type") == "buyer" and not msg.get("is_read"):
                            latest_buyer_message = msg
                            break
                    
                    if latest_buyer_message:
                        # Process the message
                        replied = await self.process_incoming_message(
                            shop_id, conversation_id, latest_buyer_message
                        )
                        
                        if replied:
                            replied_count += 1
                            
                            # Mark message as read
                            await tiktok_client.mark_message_read(
                                access_token=tokens["access_token"],
                                shop_id=shop_id,
                                conversation_id=conversation_id,
                                message_id=latest_buyer_message["message_id"]
                            )
                    
                    processed_count += 1
                    
                except Exception as e:
                    errors.append(f"Error processing {conversation_id}: {str(e)}")
                    continue
            
            return {
                "success": True,
                "processed_conversations": processed_count,
                "auto_replies_sent": replied_count,
                "total_unread_conversations": len(conversations),
                "errors": errors,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in get_unread_and_reply: {str(e)}")
            return {"error": f"Failed to process unread conversations: {str(e)}"}
    
    async def schedule_auto_reply_check(self, shop_id: str, interval_minutes: int = 5):
        """
        Schedule periodic auto-reply checks (for background processing).
        
        Args:
            shop_id: TikTok Shop ID
            interval_minutes: Check interval in minutes
        """
        while self.auto_reply_enabled.get(shop_id, {}).get("enabled", False):
            try:
                result = await self.get_unread_and_reply(shop_id, max_conversations=20)
                logger.info(f"Auto-reply check for {shop_id}: {result}")
                
                # Wait for next check
                await asyncio.sleep(interval_minutes * 60)
                
            except Exception as e:
                logger.error(f"Error in scheduled auto-reply check: {str(e)}")
                await asyncio.sleep(60)  # Wait 1 minute on error


# Global instance
chat_manager = TikTokChatManager()