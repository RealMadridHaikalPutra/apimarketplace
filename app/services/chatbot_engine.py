from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from app.models.schemas import ChatbotQuery, ChatbotResponse
from app.routers.orders import get_order_detail, get_order_status, search_orders
from app.routers.products import get_product_detail, search_products
import re
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseChatbotEngine(ABC):
    """
    Abstract base class for chatbot engines.
    This allows easy switching between rule-based and LLM-based implementations.
    """
    
    @abstractmethod
    async def process_query(self, query: ChatbotQuery, context: Dict[str, Any] = None) -> ChatbotResponse:
        """Process a user query and return a response."""
        pass
    
    @abstractmethod
    def get_intent(self, message: str) -> Tuple[str, float]:
        """Determine the intent and confidence from a message."""
        pass


class RuleBasedChatbot(BaseChatbotEngine):
    """
    Rule-based chatbot implementation for marketplace queries.
    
    This chatbot can handle:
    - Order status inquiries
    - Product availability questions  
    - General marketplace information
    - Basic customer service queries
    
    The structure is designed to be easily replaceable with an LLM-based implementation.
    """
    
    def __init__(self):
        self.intent_patterns = {
            "order_status": [
                r"(?i).*order\s+(status|track|where|shipped|deliver)",
                r"(?i).*status.*order.*(\w+)",
                r"(?i).*(track|shipping|delivery).*order",
                r"(?i).*order.*(\w{8,})",  # Order ID pattern
            ],
            "product_inquiry": [
                r"(?i).*(product|item).*available",
                r"(?i).*stock.*(\w+)",
                r"(?i).*(find|search).*product",
                r"(?i).*price.*(\w+)",
            ],
            "greeting": [
                r"(?i)^(hi|hello|hey|good morning|good afternoon)",
                r"(?i).*help.*",
            ],
            "order_cancel": [
                r"(?i).*(cancel|refund).*order",
                r"(?i).*order.*cancel",
            ],
            "product_search": [
                r"(?i).*(show|list|find).*product",
                r"(?i).*what.*sell",
                r"(?i).*catalog|inventory",
            ]
        }
        
        self.responses = {
            "greeting": [
                "Hello! I'm your marketplace assistant. How can I help you today?",
                "Hi there! I can help you with order status, product information, and general questions.",
                "Welcome! Ask me about your orders, products, or anything else you need help with."
            ],
            "default": [
                "I'm not sure I understand. Could you please rephrase your question?",
                "I can help you with order status, product information, and general marketplace questions. Could you be more specific?",
                "Sorry, I didn't catch that. Try asking about an order status or product availability."
            ],
            "no_shop_id": [
                "To help you with order and product information, I'll need your shop ID. Could you please provide it?"
            ],
            "error": [
                "I'm sorry, I'm having trouble processing your request right now. Please try again later."
            ]
        }
    
    def get_intent(self, message: str) -> Tuple[str, float]:
        """
        Determine the intent and confidence from a message using pattern matching.
        
        Args:
            message: User message
            
        Returns:
            Tuple of (intent, confidence_score)
        """
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message):
                    # Simple confidence scoring based on pattern match
                    confidence = 0.8 if len(pattern) > 20 else 0.6
                    return intent, confidence
        
        return "unknown", 0.1
    
    async def process_query(self, query: ChatbotQuery, context: Dict[str, Any] = None) -> ChatbotResponse:
        """
        Process a user query and return an appropriate response.
        
        Args:
            query: User query object
            context: Additional context (shop_id, user_info, etc.)
            
        Returns:
            ChatbotResponse with message and metadata
        """
        try:
            message = query.message.strip()
            session_id = query.session_id or f"session_{int(datetime.now().timestamp())}"
            
            # Get intent and confidence
            intent, confidence = self.get_intent(message)
            
            # Extract shop_id from context
            shop_id = context.get("shop_id") if context else None
            
            # Process based on intent
            if intent == "greeting":
                response_message = self._get_random_response("greeting")
                suggestions = [
                    "Check order status",
                    "Search products", 
                    "Get product info",
                    "Cancel order"
                ]
                
            elif intent == "order_status":
                response_message, suggestions = await self._handle_order_status(message, shop_id)
                
            elif intent == "product_inquiry":
                response_message, suggestions = await self._handle_product_inquiry(message, shop_id)
                
            elif intent == "product_search":
                response_message, suggestions = await self._handle_product_search(message, shop_id)
                
            elif intent == "order_cancel":
                response_message, suggestions = await self._handle_order_cancel(message, shop_id)
                
            else:
                response_message = self._get_random_response("default")
                suggestions = [
                    "Ask about order status: 'What's the status of order 12345?'",
                    "Search products: 'Show me available products'",
                    "Get help: 'I need help'"
                ]
            
            return ChatbotResponse(
                message=response_message,
                session_id=session_id,
                intent=intent,
                confidence=confidence,
                suggestions=suggestions
            )
            
        except Exception as e:
            logger.error(f"Chatbot processing error: {str(e)}")
            return ChatbotResponse(
                message=self._get_random_response("error"),
                session_id=query.session_id or "error_session",
                intent="error",
                confidence=0.0
            )
    
    def _get_random_response(self, response_type: str) -> str:
        """Get a random response from the response templates."""
        import random
        responses = self.responses.get(response_type, self.responses["default"])
        return random.choice(responses)
    
    async def _handle_order_status(self, message: str, shop_id: str) -> Tuple[str, List[str]]:
        """Handle order status inquiries."""
        if not shop_id:
            return self._get_random_response("no_shop_id"), []
        
        # Extract order ID from message
        order_id_match = re.search(r'\b([A-Z0-9]{8,})\b', message.upper())
        
        if order_id_match:
            order_id = order_id_match.group(1)
            try:
                # Get order status
                order_status = await get_order_status(shop_id, order_id)
                
                response = f"Order {order_id} status: {order_status['order_status']}\n"
                response += f"Total: {order_status['total_amount']} {order_status['currency']}\n"
                response += f"Created: {order_status['created_time']}"
                
                suggestions = [
                    f"Get full order details for {order_id}",
                    "Track another order",
                    "Search recent orders"
                ]
                
                return response, suggestions
                
            except Exception as e:
                logger.error(f"Error getting order status: {str(e)}")
                return f"I couldn't find order {order_id}. Please check the order ID and try again.", []
        
        else:
            # No order ID found, suggest search
            return (
                "I can help you check order status. Please provide your order ID, "
                "or I can show you recent orders if you'd like.",
                ["Show recent orders", "I have an order ID"]
            )
    
    async def _handle_product_inquiry(self, message: str, shop_id: str) -> Tuple[str, List[str]]:
        """Handle product availability and information inquiries."""
        if not shop_id:
            return self._get_random_response("no_shop_id"), []
        
        # Extract product name or ID from message
        # This is a simple implementation - could be enhanced with NLP
        product_keywords = re.findall(r'\b[a-zA-Z]+\b', message.lower())
        product_keywords = [word for word in product_keywords if len(word) > 3 and 
                          word not in ['product', 'item', 'available', 'stock', 'price']]
        
        if product_keywords:
            try:
                # Search for products matching keywords
                search_query = " ".join(product_keywords[:2])  # Use first 2 keywords
                products = await search_products(shop_id, search_query, page_size=5)
                
                if products.products:
                    response = f"I found {len(products.products)} products matching '{search_query}':\n\n"
                    
                    for product in products.products[:3]:  # Show top 3
                        response += f"• {product.product_name}\n"
                        response += f"  Price: ${product.price:.2f}\n"
                        response += f"  Stock: {product.stock_quantity}\n"
                        response += f"  Status: {product.status}\n\n"
                    
                    suggestions = [
                        f"Get details for {products.products[0].product_name}",
                        "Search for other products",
                        "Check product availability"
                    ]
                else:
                    response = f"I couldn't find any products matching '{search_query}'. Would you like to search for something else?"
                    suggestions = ["Show all products", "Search different keywords"]
                
                return response, suggestions
                
            except Exception as e:
                logger.error(f"Error searching products: {str(e)}")
                return "I'm having trouble searching products right now. Please try again later.", []
        
        else:
            return (
                "I can help you find product information. What specific product are you looking for?",
                ["Show all products", "Search by category", "Check stock levels"]
            )
    
    async def _handle_product_search(self, message: str, shop_id: str) -> Tuple[str, List[str]]:
        """Handle general product search requests."""
        if not shop_id:
            return self._get_random_response("no_shop_id"), []
        
        try:
            # Get recent products
            from app.routers.products import get_products
            products_response = await get_products(shop_id, page_size=10)
            
            if products_response.products:
                response = f"Here are some of our available products ({len(products_response.products)} shown):\n\n"
                
                for product in products_response.products[:5]:  # Show top 5
                    response += f"• {product.product_name} - ${product.price:.2f}\n"
                    response += f"  Stock: {product.stock_quantity} | Status: {product.status}\n\n"
                
                if products_response.has_more:
                    response += "There are more products available. Use search to find specific items."
                
                suggestions = [
                    "Search for specific product",
                    "Show product categories",
                    "Filter by price range"
                ]
            else:
                response = "No products are currently available."
                suggestions = ["Contact support", "Check back later"]
            
            return response, suggestions
            
        except Exception as e:
            logger.error(f"Error listing products: {str(e)}")
            return "I'm having trouble getting the product list right now. Please try again later.", []
    
    async def _handle_order_cancel(self, message: str, shop_id: str) -> Tuple[str, List[str]]:
        """Handle order cancellation requests."""
        if not shop_id:
            return self._get_random_response("no_shop_id"), []
        
        # Extract order ID from message
        order_id_match = re.search(r'\b([A-Z0-9]{8,})\b', message.upper())
        
        if order_id_match:
            order_id = order_id_match.group(1)
            
            # Note: In a real implementation, you'd check if the order can be cancelled
            # and potentially make an API call to cancel it
            response = f"I understand you want to cancel order {order_id}. "
            response += "Order cancellation depends on the current status. "
            response += "Please contact customer support for assistance with cancellations."
            
            suggestions = [
                f"Check status of order {order_id}",
                "Contact customer support",
                "View cancellation policy"
            ]
            
            return response, suggestions
        
        else:
            return (
                "I can help with order cancellations. Please provide your order ID.",
                ["I have an order ID", "Show recent orders", "Contact support"]
            )


class LLMChatbot(BaseChatbotEngine):
    """
    Placeholder for future LLM-based chatbot implementation.
    
    This class shows how easy it would be to swap in an LLM-based solution
    while maintaining the same interface.
    """
    
    def __init__(self, model_name: str = "gpt-3.5-turbo", api_key: str = None):
        self.model_name = model_name
        self.api_key = api_key
        # Initialize LLM client here
        
    async def process_query(self, query: ChatbotQuery, context: Dict[str, Any] = None) -> ChatbotResponse:
        """Process query using LLM."""
        # Implement LLM-based processing here
        # This would include prompt engineering, context management, etc.
        raise NotImplementedError("LLM chatbot not yet implemented")
    
    def get_intent(self, message: str) -> Tuple[str, float]:
        """Use LLM to determine intent."""
        # Implement LLM-based intent detection
        raise NotImplementedError("LLM intent detection not yet implemented")


# Factory function for easy switching
def create_chatbot(engine_type: str = "rule_based", **kwargs) -> BaseChatbotEngine:
    """
    Factory function to create chatbot instances.
    
    Args:
        engine_type: Type of chatbot engine ("rule_based" or "llm")
        **kwargs: Additional arguments for the chatbot constructor
        
    Returns:
        Chatbot engine instance
    """
    if engine_type == "rule_based":
        return RuleBasedChatbot()
    elif engine_type == "llm":
        return LLMChatbot(**kwargs)
    else:
        raise ValueError(f"Unknown engine type: {engine_type}")


# Global chatbot instance
chatbot_engine = create_chatbot("rule_based")