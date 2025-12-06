"""
Lazada Client yang mengimplementasi MarketplaceClientBase
"""
import httpx
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import logging
import hmac
import hashlib
import time
from urllib.parse import quote

from .base import (
    MarketplaceClientBase, MarketplaceType, UnifiedProduct, 
    UnifiedOrder, UnifiedChatMessage, MarketplaceException,
    AuthenticationError, RateLimitError, ProductNotFoundError, OrderNotFoundError
)

logger = logging.getLogger(__name__)


class LazadaClient(MarketplaceClientBase):
    """
    Lazada API client yang mengimplementasi MarketplaceClientBase
    """
    
    def __init__(self, marketplace_type: MarketplaceType = MarketplaceType.LAZADA, config: Optional[Dict[str, Any]] = None):
        super().__init__(marketplace_type, config or {})
        
        self.base_url = config.get("base_url", "https://api.lazada.co.id/rest")
        self.app_key = config.get("app_key")
        self.app_secret = config.get("app_secret") 
        self.access_token = config.get("access_token")
        self.refresh_token = config.get("refresh_token")
        
        # Check if we have valid credentials
        if self.app_key and self.app_secret:
            self._authenticated = True
    
    async def authenticate(self, credentials: Dict[str, Any]) -> bool:
        """Authenticate dengan Lazada API"""
        try:
            self.app_key = credentials.get("app_key", self.app_key)
            self.app_secret = credentials.get("app_secret", self.app_secret)
            self.access_token = credentials.get("access_token", self.access_token)
            
            if self.app_key and self.app_secret:
                self._authenticated = True
                return True
            return False
        except Exception as e:
            logger.error(f"Lazada authentication failed: {e}")
            raise AuthenticationError(f"Authentication failed: {e}", self.marketplace_type)
    
    async def refresh_token(self, shop_id: str) -> bool:
        """Refresh access token untuk shop"""
        try:
            if not self.refresh_token:
                return False
            
            endpoint = "/auth/token/refresh"
            
            params = {
                "app_key": self.app_key,
                "refresh_token": self.refresh_token
            }
            
            response = await self._make_request("POST", endpoint, params=params)
            
            if response and "access_token" in response:
                self.access_token = response["access_token"]
                self.refresh_token = response.get("refresh_token", self.refresh_token)
                return True
            
            return False
        except Exception as e:
            logger.error(f"Lazada token refresh failed for shop {shop_id}: {e}")
            return False
    
    async def get_products(
        self, 
        shop_id: str, 
        page: int = 1, 
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedProduct]:
        """Get products list dari Lazada"""
        try:
            endpoint = "/products/get"
            
            params = {
                "app_key": self.app_key,
                "access_token": self.access_token,
                "limit": min(page_size, 100),  # Lazada max 100
                "offset": (page - 1) * page_size
            }
            
            # Add filters if provided
            if filters:
                filter_value = filters.get("filter")
                if filter_value:
                    params["filter"] = filter_value
                
                search = filters.get("search")
                if search:
                    params["search"] = search
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            products = []
            if response and "data" in response and "products" in response["data"]:
                for product_data in response["data"]["products"]:
                    unified_product = self._convert_to_unified_product(product_data, shop_id)
                    products.append(unified_product)
            
            return products
        except Exception as e:
            logger.error(f"Error getting Lazada products for shop {shop_id}: {e}")
            raise MarketplaceException(f"Failed to get products: {e}", self.marketplace_type)
    
    async def get_product(self, shop_id: str, product_id: str) -> Optional[UnifiedProduct]:
        """Get single product details"""
        try:
            endpoint = "/product/item/get"
            
            params = {
                "app_key": self.app_key,
                "access_token": self.access_token,
                "item_id": product_id
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "data" in response:
                return self._convert_to_unified_product(response["data"], shop_id)
            
            return None
        except Exception as e:
            logger.error(f"Error getting Lazada product {product_id}: {e}")
            raise ProductNotFoundError(f"Product {product_id} not found: {e}", self.marketplace_type)
    
    async def search_products(
        self, 
        shop_id: str, 
        query: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedProduct]:
        """Search products di Lazada"""
        try:
            filters = {"search": query}
            return await self.get_products(shop_id, page, page_size, filters)
        except Exception as e:
            logger.error(f"Error searching Lazada products: {e}")
            raise MarketplaceException(f"Failed to search products: {e}", self.marketplace_type)
    
    async def get_product_categories(self, shop_id: str) -> List[Dict[str, Any]]:
        """Get product categories dari Lazada"""
        try:
            endpoint = "/category/tree/get"
            
            params = {
                "app_key": self.app_key,
                "language_code": "id_ID"  # Indonesian
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "data" in response:
                return response["data"]
            
            return []
        except Exception as e:
            logger.error(f"Error getting Lazada categories: {e}")
            return []
    
    async def get_orders(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedOrder]:
        """Get orders list dari Lazada"""
        try:
            endpoint = "/orders/get"
            
            # Default time range - last 7 days
            created_after = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            created_after = created_after.replace(day=created_after.day - 7)
            
            params = {
                "app_key": self.app_key,
                "access_token": self.access_token,
                "limit": min(page_size, 100),
                "offset": (page - 1) * page_size,
                "created_after": created_after.isoformat()
            }
            
            # Add filters if provided
            if filters:
                status = filters.get("status")
                if status:
                    params["status"] = status
                
                created_after_filter = filters.get("created_after")
                if created_after_filter:
                    params["created_after"] = created_after_filter
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            orders = []
            if response and "data" in response and "orders" in response["data"]:
                for order_data in response["data"]["orders"]:
                    unified_order = self._convert_to_unified_order(order_data, shop_id)
                    orders.append(unified_order)
            
            return orders
        except Exception as e:
            logger.error(f"Error getting Lazada orders for shop {shop_id}: {e}")
            raise MarketplaceException(f"Failed to get orders: {e}", self.marketplace_type)
    
    async def get_order(self, shop_id: str, order_id: str) -> Optional[UnifiedOrder]:
        """Get single order details"""
        try:
            endpoint = "/order/get"
            
            params = {
                "app_key": self.app_key,
                "access_token": self.access_token,
                "order_id": order_id
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "data" in response:
                return self._convert_to_unified_order(response["data"], shop_id)
            
            return None
        except Exception as e:
            logger.error(f"Error getting Lazada order {order_id}: {e}")
            raise OrderNotFoundError(f"Order {order_id} not found: {e}", self.marketplace_type)
    
    async def update_order_status(self, shop_id: str, order_id: str, status: str) -> bool:
        """Update order status di Lazada"""
        try:
            endpoint = "/order/fulfillment/ship"
            
            # Lazada memiliki specific endpoint untuk berbagai status
            # Ini contoh untuk ship order
            data = {
                "order_item_ids": [order_id],
                "delivery_type": "dropship",
                "shipping_provider": "LEX"
            }
            
            response = await self._make_request("POST", endpoint, data=data, shop_id=shop_id)
            
            return response and "data" in response
        except Exception as e:
            logger.error(f"Error updating Lazada order status: {e}")
            return False
    
    # Chat methods - Lazada tidak mendukung chat API
    async def get_conversations(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[Dict[str, Any]]:
        """Lazada tidak mendukung chat API"""
        return []
    
    async def get_messages(
        self,
        shop_id: str,
        conversation_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedChatMessage]:
        """Lazada tidak mendukung chat API"""
        return []
    
    async def send_message(
        self,
        shop_id: str,
        conversation_id: str,
        content: str,
        message_type: str = "text"
    ) -> bool:
        """Lazada tidak mendukung chat API"""
        return False
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Lazada API health"""
        try:
            endpoint = "/seller/get"
            
            params = {
                "app_key": self.app_key
            }
            
            if self.access_token:
                params["access_token"] = self.access_token
            
            response = await self._make_request("GET", endpoint, params=params)
            
            return {
                "status": "healthy" if response else "unhealthy",
                "marketplace": "Lazada",
                "authenticated": self._authenticated,
                "has_access_token": bool(self.access_token),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "marketplace": "Lazada",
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
        """Make authenticated request to Lazada API"""
        try:
            # Prepare parameters
            request_params = params or {}
            
            # Add timestamp
            timestamp = str(int(time.time() * 1000))  # Lazada uses milliseconds
            request_params["timestamp"] = timestamp
            request_params["sign_method"] = "sha256"
            
            # Generate signature for Lazada
            sign = self._generate_signature(endpoint, request_params, method)
            request_params["sign"] = sign
            
            # Construct full URL
            url = f"{self.base_url}{endpoint}"
            
            # Make request
            async with httpx.AsyncClient(timeout=30.0) as client:
                if method.upper() == "GET":
                    response = await client.get(url, params=request_params)
                elif method.upper() == "POST":
                    if data:
                        # For POST with JSON body
                        response = await client.post(url, params=request_params, json=data)
                    else:
                        # For POST with form data
                        response = await client.post(url, params=request_params)
                else:
                    raise MarketplaceException(f"Unsupported method: {method}", self.marketplace_type)
                
                response.raise_for_status()
                result = response.json()
                
                # Check Lazada API response
                if "code" in result and result["code"] != "0":
                    error_msg = result.get("message", "Unknown error")
                    if "access" in error_msg.lower() or "token" in error_msg.lower():
                        raise AuthenticationError(f"Authentication failed: {error_msg}", self.marketplace_type)
                    else:
                        raise MarketplaceException(f"API error: {error_msg}", self.marketplace_type)
                
                return result
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise AuthenticationError(f"Authentication failed: {e}", self.marketplace_type)
            elif e.response.status_code == 429:
                raise RateLimitError(f"Rate limit exceeded: {e}", self.marketplace_type)
            else:
                raise MarketplaceException(f"HTTP error: {e}", self.marketplace_type)
        except Exception as e:
            logger.error(f"Lazada API request failed: {e}")
            raise MarketplaceException(f"Request failed: {e}", self.marketplace_type)
    
    def _generate_signature(self, endpoint: str, params: Dict[str, Any], method: str = "GET") -> str:
        """Generate signature untuk Lazada API"""
        try:
            # Sort parameters
            sorted_params = sorted(params.items())
            
            # Create query string
            query_string = ""
            for key, value in sorted_params:
                if query_string:
                    query_string += "&"
                query_string += f"{key}={quote(str(value), safe='')}"
            
            # Create string to sign
            string_to_sign = f"{endpoint}{query_string}"
            
            # Generate HMAC-SHA256
            signature = hmac.new(
                self.app_secret.encode('utf-8'),
                string_to_sign.encode('utf-8'),
                hashlib.sha256
            ).hexdigest().upper()
            
            return signature
        except Exception as e:
            logger.error(f"Error generating Lazada signature: {e}")
            raise MarketplaceException(f"Signature generation failed: {e}", self.marketplace_type)
    
    def _convert_to_unified_product(self, product_data: Dict[str, Any], shop_id: str) -> UnifiedProduct:
        """Convert Lazada product data ke UnifiedProduct"""
        # Get first SKU data for main product info
        skus = product_data.get("skus", [])
        main_sku = skus[0] if skus else {}
        
        return UnifiedProduct(
            marketplace_type=self.marketplace_type,
            marketplace_product_id=str(product_data.get("item_id", "")),
            shop_id=shop_id,
            name=product_data.get("attributes", {}).get("name", ""),
            description=product_data.get("attributes", {}).get("description", ""),
            category_id=str(product_data.get("primary_category", "")),
            price=float(main_sku.get("price", 0)),
            original_price=float(main_sku.get("special_price", 0)) if main_sku.get("special_price") else None,
            currency="IDR",
            stock_quantity=int(main_sku.get("quantity", 0)),
            sku=main_sku.get("SellerSku", ""),
            status=product_data.get("status", ""),
            is_available=product_data.get("status", "").lower() == "active",
            main_image_url=product_data.get("images", [""])[0] if product_data.get("images") else "",
            image_urls=product_data.get("images", []),
            created_at=self.normalize_datetime(product_data.get("created_time")),
            updated_at=self.normalize_datetime(product_data.get("updated_time")),
            attributes=product_data.get("attributes", {}),
            raw_data=product_data
        )
    
    def _convert_to_unified_order(self, order_data: Dict[str, Any], shop_id: str) -> UnifiedOrder:
        """Convert Lazada order data ke UnifiedOrder"""
        # Calculate total from order items
        items = order_data.get("order_items", [])
        total_amount = sum(float(item.get("item_price", 0)) * int(item.get("paid_price", 1)) for item in items)
        
        return UnifiedOrder(
            marketplace_type=self.marketplace_type,
            marketplace_order_id=str(order_data.get("order_id", "")),
            shop_id=shop_id,
            order_status=order_data.get("statuses", [""])[0] if order_data.get("statuses") else "",
            total_amount=total_amount,
            currency="IDR",
            buyer_name=order_data.get("customer_first_name", "") + " " + order_data.get("customer_last_name", ""),
            buyer_email=order_data.get("customer_email", ""),
            shipping_address={
                "address": order_data.get("shipping_address", {}).get("address1", ""),
                "city": order_data.get("shipping_address", {}).get("city", ""),
                "country": order_data.get("shipping_address", {}).get("country", ""),
                "post_code": order_data.get("shipping_address", {}).get("post_code", "")
            },
            tracking_number=order_data.get("tracking_code", ""),
            items=[{
                "item_id": item.get("order_item_id", ""),
                "name": item.get("name", ""),
                "sku": item.get("sku", ""),
                "quantity": int(item.get("quantity", 0)),
                "price": float(item.get("item_price", 0))
            } for item in items],
            created_at=self.normalize_datetime(order_data.get("created_at")),
            updated_at=self.normalize_datetime(order_data.get("updated_at")),
            raw_data=order_data
        )