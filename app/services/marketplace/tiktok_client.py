"""
TikTok Shop Client yang mengimplementasi MarketplaceClientBase
"""
import httpx
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import logging

from app.settings import settings
from app.utils.tiktok_helpers import generate_hmac_signature, prepare_tiktok_params
from app.storage.storage import token_storage
from .marketplace.base import (
    MarketplaceClientBase, MarketplaceType, UnifiedProduct, 
    UnifiedOrder, UnifiedChatMessage, MarketplaceException,
    AuthenticationError, RateLimitError, ProductNotFoundError, OrderNotFoundError
)

logger = logging.getLogger(__name__)


class TikTokShopClient(MarketplaceClientBase):
    """
    TikTok Shop API client yang mengimplementasi MarketplaceClientBase
    """
    
    def __init__(self, marketplace_type: MarketplaceType = MarketplaceType.TIKTOK_SHOP, config: Optional[Dict[str, Any]] = None):
        super().__init__(marketplace_type, config or {})
        
        self.base_url = config.get("base_url") or settings.tiktok_shop_base_url
        self.app_key = config.get("app_key") or settings.tiktok_shop_app_key
        self.app_secret = config.get("app_secret") or settings.tiktok_shop_app_secret
        self.api_version = config.get("api_version") or settings.tiktok_shop_api_version
        
        # Check if we have valid credentials
        if self.app_key and self.app_secret:
            self._authenticated = True
    
    async def authenticate(self, credentials: Dict[str, Any]) -> bool:
        """Authenticate dengan TikTok Shop API"""
        try:
            # TikTok Shop menggunakan OAuth flow, jadi ini adalah placeholder
            # Kredensial seharusnya sudah ada di settings
            self.app_key = credentials.get("app_key", self.app_key)
            self.app_secret = credentials.get("app_secret", self.app_secret)
            
            if self.app_key and self.app_secret:
                self._authenticated = True
                return True
            return False
        except Exception as e:
            logger.error(f"TikTok authentication failed: {e}")
            raise AuthenticationError(f"Authentication failed: {e}", self.marketplace_type)
    
    async def refresh_token(self, shop_id: str) -> bool:
        """Refresh access token untuk shop"""
        try:
            # Implementasi refresh token logic
            stored_token = await token_storage.get_token(shop_id)
            if not stored_token or not stored_token.get("refresh_token"):
                return False
            
            refresh_token = stored_token["refresh_token"]
            
            # Call TikTok refresh token API
            endpoint = "/api/v2/token/refresh"
            params = {
                "app_key": self.app_key,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token
            }
            
            response = await self._make_request("POST", endpoint, params=params)
            
            if response and "access_token" in response:
                # Update stored token
                new_token_data = {
                    "access_token": response["access_token"],
                    "refresh_token": response.get("refresh_token", refresh_token),
                    "expires_at": response.get("expires_in"),
                    "shop_id": shop_id
                }
                await token_storage.store_token(shop_id, new_token_data)
                return True
            
            return False
        except Exception as e:
            logger.error(f"Token refresh failed for shop {shop_id}: {e}")
            return False
    
    async def get_products(
        self, 
        shop_id: str, 
        page: int = 1, 
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedProduct]:
        """Get products list dari TikTok Shop"""
        try:
            endpoint = "/api/products/search"
            
            params = {
                "page_size": min(page_size, 100),  # TikTok max 100
                "page_number": page
            }
            
            # Add filters if provided
            if filters:
                params.update(filters)
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            products = []
            if response and "data" in response and "products" in response["data"]:
                for product_data in response["data"]["products"]:
                    unified_product = self._convert_to_unified_product(product_data, shop_id)
                    products.append(unified_product)
            
            return products
        except Exception as e:
            logger.error(f"Error getting TikTok products for shop {shop_id}: {e}")
            raise MarketplaceException(f"Failed to get products: {e}", self.marketplace_type)
    
    async def get_product(self, shop_id: str, product_id: str) -> Optional[UnifiedProduct]:
        """Get single product details"""
        try:
            endpoint = "/api/products/details"
            params = {"product_id": product_id}
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "data" in response:
                return self._convert_to_unified_product(response["data"], shop_id)
            
            return None
        except Exception as e:
            logger.error(f"Error getting TikTok product {product_id}: {e}")
            raise ProductNotFoundError(f"Product {product_id} not found: {e}", self.marketplace_type)
    
    async def search_products(
        self, 
        shop_id: str, 
        query: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedProduct]:
        """Search products di TikTok Shop"""
        try:
            endpoint = "/api/products/search"
            
            params = {
                "search_term": query,
                "page_size": min(page_size, 100),
                "page_number": page
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            products = []
            if response and "data" in response and "products" in response["data"]:
                for product_data in response["data"]["products"]:
                    unified_product = self._convert_to_unified_product(product_data, shop_id)
                    products.append(unified_product)
            
            return products
        except Exception as e:
            logger.error(f"Error searching TikTok products: {e}")
            raise MarketplaceException(f"Failed to search products: {e}", self.marketplace_type)
    
    async def get_product_categories(self, shop_id: str) -> List[Dict[str, Any]]:
        """Get product categories dari TikTok Shop"""
        try:
            endpoint = "/api/products/categories"
            
            response = await self._make_request("GET", endpoint, shop_id=shop_id)
            
            if response and "data" in response:
                return response["data"]["categories"]
            
            return []
        except Exception as e:
            logger.error(f"Error getting TikTok categories: {e}")
            return []
    
    async def get_orders(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedOrder]:
        """Get orders list dari TikTok Shop"""
        try:
            endpoint = "/api/orders/search"
            
            params = {
                "page_size": min(page_size, 100),
                "page_number": page
            }
            
            # Add filters if provided
            if filters:
                params.update(filters)
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            orders = []
            if response and "data" in response and "orders" in response["data"]:
                for order_data in response["data"]["orders"]:
                    unified_order = self._convert_to_unified_order(order_data, shop_id)
                    orders.append(unified_order)
            
            return orders
        except Exception as e:
            logger.error(f"Error getting TikTok orders for shop {shop_id}: {e}")
            raise MarketplaceException(f"Failed to get orders: {e}", self.marketplace_type)
    
    async def get_order(self, shop_id: str, order_id: str) -> Optional[UnifiedOrder]:
        """Get single order details"""
        try:
            endpoint = "/api/orders/detail"
            params = {"order_id": order_id}
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "data" in response:
                return self._convert_to_unified_order(response["data"], shop_id)
            
            return None
        except Exception as e:
            logger.error(f"Error getting TikTok order {order_id}: {e}")
            raise OrderNotFoundError(f"Order {order_id} not found: {e}", self.marketplace_type)
    
    async def update_order_status(self, shop_id: str, order_id: str, status: str) -> bool:
        """Update order status"""
        try:
            endpoint = "/api/orders/status/update"
            
            data = {
                "order_id": order_id,
                "status": status
            }
            
            response = await self._make_request("POST", endpoint, data=data, shop_id=shop_id)
            
            return response and response.get("code") == 0
        except Exception as e:
            logger.error(f"Error updating TikTok order status: {e}")
            return False
    
    # Chat methods - TikTok Shop mendukung chat
    async def get_conversations(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[Dict[str, Any]]:
        """Get conversations list dari TikTok Shop"""
        try:
            endpoint = "/api/chat/conversations"
            
            params = {
                "page_size": min(page_size, 100),
                "page_number": page
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "data" in response:
                return response["data"]["conversations"]
            
            return []
        except Exception as e:
            logger.error(f"Error getting TikTok conversations: {e}")
            return []
    
    async def get_messages(
        self,
        shop_id: str,
        conversation_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedChatMessage]:
        """Get messages from conversation"""
        try:
            endpoint = "/api/chat/messages"
            
            params = {
                "conversation_id": conversation_id,
                "page_size": min(page_size, 100),
                "page_number": page
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            messages = []
            if response and "data" in response and "messages" in response["data"]:
                for message_data in response["data"]["messages"]:
                    unified_message = self._convert_to_unified_message(message_data, shop_id)
                    messages.append(unified_message)
            
            return messages
        except Exception as e:
            logger.error(f"Error getting TikTok messages: {e}")
            return []
    
    async def send_message(
        self,
        shop_id: str,
        conversation_id: str,
        content: str,
        message_type: str = "text"
    ) -> bool:
        """Send message to conversation"""
        try:
            endpoint = "/api/chat/send_message"
            
            data = {
                "conversation_id": conversation_id,
                "content": content,
                "message_type": message_type
            }
            
            response = await self._make_request("POST", endpoint, data=data, shop_id=shop_id)
            
            return response and response.get("code") == 0
        except Exception as e:
            logger.error(f"Error sending TikTok message: {e}")
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """Check TikTok Shop API health"""
        try:
            endpoint = "/api/seller_info"
            response = await self._make_request("GET", endpoint)
            
            return {
                "status": "healthy" if response else "unhealthy",
                "marketplace": "TikTok Shop",
                "api_version": self.api_version,
                "authenticated": self._authenticated,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "marketplace": "TikTok Shop",
                "error": str(e),
                "authenticated": self._authenticated,
                "timestamp": datetime.now().isoformat()
            }
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        shop_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Make authenticated request to TikTok Shop API"""
        try:
            # Get access token for shop
            access_token = None
            if shop_id:
                token_data = await token_storage.get_token(shop_id)
                if token_data:
                    access_token = token_data.get("access_token")
            
            # Prepare common parameters
            request_params = prepare_tiktok_params(
                self.app_key, 
                access_token, 
                shop_id
            )
            
            if params:
                request_params.update(params)
            
            # Generate HMAC signature
            signature = generate_hmac_signature(
                self.app_secret, 
                endpoint, 
                request_params, 
                method,
                data
            )
            request_params["sign"] = signature
            
            # Construct full URL
            url = f"{self.base_url}{endpoint}"
            
            # Make request
            async with httpx.AsyncClient(timeout=30.0) as client:
                if method.upper() == "GET":
                    response = await client.get(url, params=request_params)
                elif method.upper() == "POST":
                    response = await client.post(
                        url, 
                        params=request_params, 
                        json=data if data else {}
                    )
                else:
                    raise MarketplaceException(f"Unsupported method: {method}", self.marketplace_type)
                
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise AuthenticationError(f"Authentication failed: {e}", self.marketplace_type)
            elif e.response.status_code == 429:
                raise RateLimitError(f"Rate limit exceeded: {e}", self.marketplace_type)
            else:
                raise MarketplaceException(f"HTTP error: {e}", self.marketplace_type)
        except Exception as e:
            logger.error(f"TikTok API request failed: {e}")
            raise MarketplaceException(f"Request failed: {e}", self.marketplace_type)
    
    def _convert_to_unified_product(self, product_data: Dict[str, Any], shop_id: str) -> UnifiedProduct:
        """Convert TikTok product data ke UnifiedProduct"""
        return UnifiedProduct(
            marketplace_type=self.marketplace_type,
            marketplace_product_id=product_data.get("product_id", ""),
            shop_id=shop_id,
            name=product_data.get("product_name", ""),
            description=product_data.get("description", ""),
            category_id=product_data.get("category_id", ""),
            category_name=product_data.get("category_name", ""),
            price=self.normalize_price(product_data.get("price", 0)),
            original_price=self.normalize_price(product_data.get("original_price")),
            currency=product_data.get("currency", "IDR"),
            discount_percentage=product_data.get("discount_percentage"),
            stock_quantity=product_data.get("stock_quantity", 0),
            sku=product_data.get("sku", ""),
            status=product_data.get("status", ""),
            is_available=product_data.get("is_available", True),
            main_image_url=product_data.get("main_image", ""),
            image_urls=product_data.get("images", []),
            created_at=self.normalize_datetime(product_data.get("created_time")),
            updated_at=self.normalize_datetime(product_data.get("updated_time")),
            attributes=product_data.get("attributes", {}),
            raw_data=product_data
        )
    
    def _convert_to_unified_order(self, order_data: Dict[str, Any], shop_id: str) -> UnifiedOrder:
        """Convert TikTok order data ke UnifiedOrder"""
        return UnifiedOrder(
            marketplace_type=self.marketplace_type,
            marketplace_order_id=order_data.get("order_id", ""),
            shop_id=shop_id,
            order_status=order_data.get("order_status", ""),
            total_amount=self.normalize_price(order_data.get("total_amount", 0)),
            currency=order_data.get("currency", "IDR"),
            buyer_name=order_data.get("buyer_name", ""),
            buyer_email=order_data.get("buyer_email", ""),
            buyer_phone=order_data.get("buyer_phone", ""),
            shipping_address=order_data.get("shipping_address", {}),
            tracking_number=order_data.get("tracking_number", ""),
            courier=order_data.get("courier", ""),
            items=order_data.get("items", []),
            created_at=self.normalize_datetime(order_data.get("created_time")),
            updated_at=self.normalize_datetime(order_data.get("updated_time")),
            shipped_at=self.normalize_datetime(order_data.get("shipped_time")),
            delivered_at=self.normalize_datetime(order_data.get("delivered_time")),
            raw_data=order_data
        )
    
    def _convert_to_unified_message(self, message_data: Dict[str, Any], shop_id: str) -> UnifiedChatMessage:
        """Convert TikTok message data ke UnifiedChatMessage"""
        return UnifiedChatMessage(
            marketplace_type=self.marketplace_type,
            conversation_id=message_data.get("conversation_id", ""),
            message_id=message_data.get("message_id", ""),
            shop_id=shop_id,
            content=message_data.get("content", ""),
            message_type=message_data.get("message_type", "text"),
            sender_type=message_data.get("sender_type", "customer"),
            sender_id=message_data.get("sender_id", ""),
            sender_name=message_data.get("sender_name", ""),
            is_read=message_data.get("is_read", False),
            is_from_customer=message_data.get("sender_type") == "customer",
            created_at=self.normalize_datetime(message_data.get("created_time")),
            read_at=self.normalize_datetime(message_data.get("read_time")),
            attachments=message_data.get("attachments", []),
            raw_data=message_data
        )