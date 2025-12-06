"""
Shopee Client yang mengimplementasi MarketplaceClientBase
"""
import httpx
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import logging
import hmac
import hashlib
import time

from .base import (
    MarketplaceClientBase, MarketplaceType, UnifiedProduct, 
    UnifiedOrder, UnifiedChatMessage, MarketplaceException,
    AuthenticationError, RateLimitError, ProductNotFoundError, OrderNotFoundError
)

logger = logging.getLogger(__name__)


class ShopeeClient(MarketplaceClientBase):
    """
    Shopee API client yang mengimplementasi MarketplaceClientBase
    """
    
    def __init__(self, marketplace_type: MarketplaceType = MarketplaceType.SHOPEE, config: Optional[Dict[str, Any]] = None):
        super().__init__(marketplace_type, config or {})
        
        self.base_url = config.get("base_url", "https://partner.shopeemobile.com")
        self.partner_id = config.get("partner_id")
        self.partner_key = config.get("partner_key") 
        self.access_token = config.get("access_token")
        self.refresh_token = config.get("refresh_token")
        
        # Check if we have valid credentials
        if self.partner_id and self.partner_key:
            self._authenticated = True
    
    async def authenticate(self, credentials: Dict[str, Any]) -> bool:
        """Authenticate dengan Shopee API"""
        try:
            self.partner_id = credentials.get("partner_id", self.partner_id)
            self.partner_key = credentials.get("partner_key", self.partner_key)
            self.access_token = credentials.get("access_token", self.access_token)
            
            if self.partner_id and self.partner_key:
                self._authenticated = True
                return True
            return False
        except Exception as e:
            logger.error(f"Shopee authentication failed: {e}")
            raise AuthenticationError(f"Authentication failed: {e}", self.marketplace_type)
    
    async def refresh_token(self, shop_id: str) -> bool:
        """Refresh access token untuk shop"""
        try:
            if not self.refresh_token:
                return False
            
            endpoint = "/api/v2/auth/access_token/get"
            
            # Shopee refresh token call
            params = {
                "partner_id": self.partner_id,
                "refresh_token": self.refresh_token,
                "shop_id": shop_id
            }
            
            response = await self._make_request("POST", endpoint, params=params)
            
            if response and "access_token" in response:
                self.access_token = response["access_token"]
                self.refresh_token = response.get("refresh_token", self.refresh_token)
                return True
            
            return False
        except Exception as e:
            logger.error(f"Shopee token refresh failed for shop {shop_id}: {e}")
            return False
    
    async def get_products(
        self, 
        shop_id: str, 
        page: int = 1, 
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedProduct]:
        """Get products list dari Shopee"""
        try:
            endpoint = "/api/v2/product/get_item_list"
            
            params = {
                "partner_id": self.partner_id,
                "shop_id": shop_id,
                "page_size": min(page_size, 100),  # Shopee max 100
                "offset": (page - 1) * page_size
            }
            
            # Add filters if provided
            if filters:
                item_status = filters.get("status")
                if item_status:
                    params["item_status"] = item_status
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            products = []
            if response and "response" in response and "item" in response["response"]:
                # Get detailed info for each product
                for item in response["response"]["item"]:
                    item_id = item.get("item_id")
                    if item_id:
                        product_detail = await self.get_product(shop_id, str(item_id))
                        if product_detail:
                            products.append(product_detail)
            
            return products
        except Exception as e:
            logger.error(f"Error getting Shopee products for shop {shop_id}: {e}")
            raise MarketplaceException(f"Failed to get products: {e}", self.marketplace_type)
    
    async def get_product(self, shop_id: str, product_id: str) -> Optional[UnifiedProduct]:
        """Get single product details"""
        try:
            endpoint = "/api/v2/product/get_item_base_info"
            
            params = {
                "partner_id": self.partner_id,
                "shop_id": shop_id,
                "item_id_list": product_id
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "response" in response and "item_list" in response["response"]:
                item_list = response["response"]["item_list"]
                if item_list:
                    product_data = item_list[0]
                    return self._convert_to_unified_product(product_data, shop_id)
            
            return None
        except Exception as e:
            logger.error(f"Error getting Shopee product {product_id}: {e}")
            raise ProductNotFoundError(f"Product {product_id} not found: {e}", self.marketplace_type)
    
    async def search_products(
        self, 
        shop_id: str, 
        query: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedProduct]:
        """Search products di Shopee - menggunakan get_products dengan filter nama"""
        try:
            # Shopee tidak punya direct search API, jadi kita filter dari semua products
            all_products = await self.get_products(shop_id, page, page_size)
            
            # Filter berdasarkan query
            filtered_products = [
                product for product in all_products
                if query.lower() in product.name.lower()
            ]
            
            return filtered_products
        except Exception as e:
            logger.error(f"Error searching Shopee products: {e}")
            raise MarketplaceException(f"Failed to search products: {e}", self.marketplace_type)
    
    async def get_product_categories(self, shop_id: str) -> List[Dict[str, Any]]:
        """Get product categories dari Shopee"""
        try:
            endpoint = "/api/v2/product/get_category"
            
            params = {
                "partner_id": self.partner_id,
                "language": "id"  # Indonesian
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "response" in response:
                return response["response"]["category_list"]
            
            return []
        except Exception as e:
            logger.error(f"Error getting Shopee categories: {e}")
            return []
    
    async def get_orders(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedOrder]:
        """Get orders list dari Shopee"""
        try:
            endpoint = "/api/v2/order/get_order_list"
            
            # Shopee menggunakan time range untuk order list
            time_to = int(time.time())
            time_from = time_to - (7 * 24 * 60 * 60)  # 7 days ago
            
            params = {
                "partner_id": self.partner_id,
                "shop_id": shop_id,
                "time_range_field": "create_time",
                "time_from": time_from,
                "time_to": time_to,
                "page_size": min(page_size, 100),
                "cursor": ""  # Shopee uses cursor-based pagination
            }
            
            # Add filters if provided
            if filters:
                order_status = filters.get("status")
                if order_status:
                    params["order_status"] = order_status
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            orders = []
            if response and "response" in response and "order_list" in response["response"]:
                # Get detailed info for each order
                for order_info in response["response"]["order_list"]:
                    order_sn = order_info.get("order_sn")
                    if order_sn:
                        order_detail = await self.get_order(shop_id, order_sn)
                        if order_detail:
                            orders.append(order_detail)
            
            return orders
        except Exception as e:
            logger.error(f"Error getting Shopee orders for shop {shop_id}: {e}")
            raise MarketplaceException(f"Failed to get orders: {e}", self.marketplace_type)
    
    async def get_order(self, shop_id: str, order_id: str) -> Optional[UnifiedOrder]:
        """Get single order details"""
        try:
            endpoint = "/api/v2/order/get_order_detail"
            
            params = {
                "partner_id": self.partner_id,
                "shop_id": shop_id,
                "order_sn_list": order_id,
                "response_optional_fields": "buyer_user_id,buyer_username,estimated_shipping_fee,recipient_address,actual_shipping_fee,goods_to_declare,note,note_update_time,item_list,pay_time,dropshipper,dropshipper_phone,split_up,buyer_cancel_reason,cancel_by,cancel_reason,actual_shipping_fee_confirmed,buyer_cpf_id,fulfillment_flag,pickup_done_time,package_list,shipping_carrier,payment_method,total_amount,buyer_username,invoice_data,checkout_shipping_carrier,reverse_shipping_fee"
            }
            
            response = await self._make_request("GET", endpoint, params=params, shop_id=shop_id)
            
            if response and "response" in response and "order_list" in response["response"]:
                order_list = response["response"]["order_list"]
                if order_list:
                    order_data = order_list[0]
                    return self._convert_to_unified_order(order_data, shop_id)
            
            return None
        except Exception as e:
            logger.error(f"Error getting Shopee order {order_id}: {e}")
            raise OrderNotFoundError(f"Order {order_id} not found: {e}", self.marketplace_type)
    
    async def update_order_status(self, shop_id: str, order_id: str, status: str) -> bool:
        """Update order status - Shopee memiliki API terpisah untuk berbagai status"""
        try:
            # Shopee menggunakan berbagai endpoint untuk update status
            # Contoh: ship order, cancel order, dll
            # Ini simplified version
            
            logger.info(f"Shopee order status update not fully implemented for order {order_id}")
            return False
        except Exception as e:
            logger.error(f"Error updating Shopee order status: {e}")
            return False
    
    # Chat methods - Shopee tidak mendukung chat API
    async def get_conversations(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[Dict[str, Any]]:
        """Shopee tidak mendukung chat API"""
        return []
    
    async def get_messages(
        self,
        shop_id: str,
        conversation_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedChatMessage]:
        """Shopee tidak mendukung chat API"""
        return []
    
    async def send_message(
        self,
        shop_id: str,
        conversation_id: str,
        content: str,
        message_type: str = "text"
    ) -> bool:
        """Shopee tidak mendukung chat API"""
        return False
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Shopee API health"""
        try:
            endpoint = "/api/v2/shop/get_shop_info"
            params = {
                "partner_id": self.partner_id,
                "shop_id": "0"  # Dummy shop_id untuk test
            }
            
            response = await self._make_request("GET", endpoint, params=params)
            
            return {
                "status": "healthy" if response else "unhealthy",
                "marketplace": "Shopee",
                "authenticated": self._authenticated,
                "has_access_token": bool(self.access_token),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "marketplace": "Shopee",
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
        """Make authenticated request to Shopee API"""
        try:
            # Prepare parameters
            request_params = params or {}
            
            # Add timestamp
            timestamp = int(time.time())
            request_params["timestamp"] = timestamp
            
            # Add access token if available and shop_id provided
            if self.access_token and shop_id:
                request_params["access_token"] = self.access_token
            
            # Generate signature for Shopee
            sign = self._generate_signature(endpoint, timestamp, request_params)
            request_params["sign"] = sign
            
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
                result = response.json()
                
                # Check Shopee API response
                if "error" in result:
                    error_msg = result["error"]
                    if "access_token" in error_msg.lower():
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
            logger.error(f"Shopee API request failed: {e}")
            raise MarketplaceException(f"Request failed: {e}", self.marketplace_type)
    
    def _generate_signature(self, endpoint: str, timestamp: int, params: Dict[str, Any]) -> str:
        """Generate signature untuk Shopee API"""
        try:
            # Shopee signature format: HMAC-SHA256 of partner_id + endpoint + timestamp + access_token + shop_id
            base_string = f"{self.partner_id}{endpoint}{timestamp}"
            
            if self.access_token:
                base_string += self.access_token
            
            shop_id = params.get("shop_id")
            if shop_id:
                base_string += shop_id
            
            # Generate HMAC-SHA256
            signature = hmac.new(
                self.partner_key.encode('utf-8'),
                base_string.encode('utf-8'),
                hashlib.sha256
            ).hexdigest().upper()
            
            return signature
        except Exception as e:
            logger.error(f"Error generating Shopee signature: {e}")
            raise MarketplaceException(f"Signature generation failed: {e}", self.marketplace_type)
    
    def _convert_to_unified_product(self, product_data: Dict[str, Any], shop_id: str) -> UnifiedProduct:
        """Convert Shopee product data ke UnifiedProduct"""
        # Shopee price is in the smallest currency unit (cents)
        price = product_data.get("price_info", [{}])[0].get("current_price", 0) / 100000 if product_data.get("price_info") else 0
        original_price = product_data.get("price_info", [{}])[0].get("original_price", 0) / 100000 if product_data.get("price_info") else None
        
        return UnifiedProduct(
            marketplace_type=self.marketplace_type,
            marketplace_product_id=str(product_data.get("item_id", "")),
            shop_id=shop_id,
            name=product_data.get("item_name", ""),
            description=product_data.get("description", ""),
            category_id=str(product_data.get("category_id", "")),
            price=price,
            original_price=original_price,
            currency="IDR",
            stock_quantity=sum(model.get("stock_info", [{}])[0].get("current_stock", 0) for model in product_data.get("model", [])),
            sku=product_data.get("item_sku", ""),
            status=product_data.get("item_status", ""),
            is_available=product_data.get("item_status", "").upper() == "NORMAL",
            main_image_url=product_data.get("image", {}).get("image_url_list", [""])[0] if product_data.get("image") else "",
            image_urls=product_data.get("image", {}).get("image_url_list", []) if product_data.get("image") else [],
            created_at=self.normalize_datetime(None),  # Shopee tidak provide created_time
            updated_at=self.normalize_datetime(None),
            attributes=product_data.get("attribute_list", {}),
            raw_data=product_data
        )
    
    def _convert_to_unified_order(self, order_data: Dict[str, Any], shop_id: str) -> UnifiedOrder:
        """Convert Shopee order data ke UnifiedOrder"""
        # Shopee amount is in the smallest currency unit (cents)
        total_amount = order_data.get("total_amount", 0) / 100000
        
        return UnifiedOrder(
            marketplace_type=self.marketplace_type,
            marketplace_order_id=order_data.get("order_sn", ""),
            shop_id=shop_id,
            order_status=order_data.get("order_status", ""),
            total_amount=total_amount,
            currency="IDR",
            buyer_name=order_data.get("buyer_username", ""),
            shipping_address=order_data.get("recipient_address", {}),
            tracking_number=order_data.get("tracking_number", ""),
            items=order_data.get("item_list", []),
            created_at=self.normalize_datetime(None),  # Convert dari timestamp
            updated_at=self.normalize_datetime(None),
            raw_data=order_data
        )