import httpx
from typing import Dict, Any, Optional
from app.settings import settings
from app.utils.tiktok_helpers import generate_hmac_signature, prepare_tiktok_params
from app.storage.storage import token_storage
import json


class TikTokShopClient:
    """
    Asynchronous TikTok Shop API client with automatic HMAC-SHA256 signing.
    """
    
    def __init__(self):
        self.base_url = settings.tiktok_shop_base_url
        self.app_key = settings.tiktok_shop_app_key
        self.app_secret = settings.tiktok_shop_app_secret
        self.api_version = settings.tiktok_shop_api_version
        
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        access_token: str = None,
        shop_id: str = None
    ) -> Dict[str, Any]:
        """
        Make authenticated request to TikTok Shop API.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            params: Query parameters
            data: Request body data
            access_token: OAuth access token
            shop_id: Shop ID
            
        Returns:
            API response data
            
        Raises:
            httpx.HTTPError: If request fails
        """
        # Prepare common parameters
        request_params = prepare_tiktok_params(
            self.app_key, 
            access_token, 
            shop_id
        )
        
        # Add custom parameters
        if params:
            request_params.update(params)
        
        # Prepare request body
        body = ""
        if data:
            body = json.dumps(data, separators=(',', ':'))
        
        # Generate path for signature
        path = f"/api/{self.api_version}{endpoint}"
        
        # Generate signature
        signature = generate_hmac_signature(
            self.app_secret,
            path,
            request_params,
            body
        )
        
        # Add signature to parameters
        request_params["sign"] = signature
        
        # Build full URL
        url = f"{self.base_url}{path}"
        
        # Make request
        async with httpx.AsyncClient() as client:
            if method.upper() == "GET":
                response = await client.get(url, params=request_params)
            elif method.upper() == "POST":
                response = await client.post(
                    url,
                    params=request_params,
                    content=body,
                    headers={"Content-Type": "application/json"} if body else {}
                )
            elif method.upper() == "PUT":
                response = await client.put(
                    url,
                    params=request_params,
                    content=body,
                    headers={"Content-Type": "application/json"} if body else {}
                )
            elif method.upper() == "DELETE":
                response = await client.delete(url, params=request_params)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        
        response.raise_for_status()
        return response.json()
    
    # OAuth Methods
    async def get_access_token(self, auth_code: str) -> Dict[str, Any]:
        """Exchange auth code for access token."""
        data = {
            "auth_code": auth_code,
            "grant_type": "authorized_code"
        }
        
        return await self._make_request("POST", "/authorization/token/get", data=data)
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token."""
        data = {
            "refresh_token": refresh_token,
            "grant_type": "refresh_token"
        }
        
        return await self._make_request("POST", "/authorization/token/refresh", data=data)
    
    # Product Methods
    async def get_categories(self, access_token: str, shop_id: str, locale: str = "en-US") -> Dict[str, Any]:
        """Get product categories."""
        params = {"locale": locale}
        return await self._make_request(
            "GET", 
            "/product/categories", 
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    async def get_products(
        self,
        access_token: str,
        shop_id: str,
        page_size: int = 20,
        page_token: str = None,
        search_status: str = None
    ) -> Dict[str, Any]:
        """Get product list."""
        params = {"page_size": page_size}
        
        if page_token:
            params["page_token"] = page_token
        if search_status:
            params["search_status"] = search_status
            
        return await self._make_request(
            "GET",
            "/products/search",
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    async def get_product_detail(self, access_token: str, shop_id: str, product_id: str) -> Dict[str, Any]:
        """Get product details."""
        params = {"product_id": product_id}
        return await self._make_request(
            "GET",
            "/product/detail/query",
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    # Order Methods
    async def get_orders(
        self,
        access_token: str,
        shop_id: str,
        page_size: int = 20,
        page_token: str = None,
        order_status: str = None,
        create_time_from: int = None,
        create_time_to: int = None
    ) -> Dict[str, Any]:
        """Get order list."""
        params = {"page_size": page_size}
        
        if page_token:
            params["page_token"] = page_token
        if order_status:
            params["order_status"] = order_status
        if create_time_from:
            params["create_time_from"] = create_time_from
        if create_time_to:
            params["create_time_to"] = create_time_to
            
        return await self._make_request(
            "GET",
            "/orders/search",
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    async def get_order_detail(self, access_token: str, shop_id: str, order_id: str) -> Dict[str, Any]:
        """Get order details."""
        params = {"order_id": order_id}
        return await self._make_request(
            "GET",
            "/order/detail/query",
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    # Shop Methods
    async def get_shop_info(self, access_token: str, shop_id: str) -> Dict[str, Any]:
        """Get shop information."""
        return await self._make_request(
            "GET",
            "/shop/get",
            access_token=access_token,
            shop_id=shop_id
        )
    
    # Chat Methods
    async def get_conversations(self, access_token: str, shop_id: str, page_size: int = 20, page_token: str = None) -> Dict[str, Any]:
        """Get conversation list from TikTok Shop."""
        params = {"page_size": page_size}
        if page_token:
            params["page_token"] = page_token
            
        return await self._make_request(
            "GET",
            "/chat/conversations",
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    async def get_conversation_messages(self, access_token: str, shop_id: str, conversation_id: str, page_size: int = 50, page_token: str = None) -> Dict[str, Any]:
        """Get messages from a specific conversation."""
        params = {
            "conversation_id": conversation_id,
            "page_size": page_size
        }
        if page_token:
            params["page_token"] = page_token
            
        return await self._make_request(
            "GET",
            "/chat/messages",
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    async def send_message(self, access_token: str, shop_id: str, conversation_id: str, message_content: str, message_type: str = "text") -> Dict[str, Any]:
        """Send a message to TikTok Shop conversation."""
        data = {
            "conversation_id": conversation_id,
            "message_type": message_type,
            "content": message_content
        }
        
        return await self._make_request(
            "POST",
            "/chat/message/send",
            data=data,
            access_token=access_token,
            shop_id=shop_id
        )
    
    async def mark_message_read(self, access_token: str, shop_id: str, conversation_id: str, message_id: str) -> Dict[str, Any]:
        """Mark a message as read."""
        data = {
            "conversation_id": conversation_id,
            "message_id": message_id
        }
        
        return await self._make_request(
            "POST",
            "/chat/message/read",
            data=data,
            access_token=access_token,
            shop_id=shop_id
        )
    
    async def get_unread_conversations(self, access_token: str, shop_id: str) -> Dict[str, Any]:
        """Get conversations with unread messages."""
        params = {"filter": "unread"}
        
        return await self._make_request(
            "GET",
            "/chat/conversations",
            params=params,
            access_token=access_token,
            shop_id=shop_id
        )
    
    # Automatic token refresh wrapper
    async def _request_with_token_refresh(self, shop_id: str, request_func, *args, **kwargs):
        """
        Make request with automatic token refresh if needed.
        """
        # Check if token exists and is valid
        if await token_storage.is_token_expired(shop_id):
            tokens = await token_storage.get_tokens(shop_id)
            if tokens and tokens.get("refresh_token"):
                # Refresh token
                try:
                    response = await self.refresh_access_token(tokens["refresh_token"])
                    if response.get("code") == 0:
                        data = response["data"]
                        await token_storage.save_tokens(
                            shop_id,
                            data["access_token"],
                            data["refresh_token"],
                            data["expires_in"]
                        )
                except Exception as e:
                    raise Exception(f"Failed to refresh token: {str(e)}")
        
        # Get fresh token
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise Exception("No valid tokens found for shop")
        
        # Make request with fresh token
        kwargs["access_token"] = tokens["access_token"]
        kwargs["shop_id"] = shop_id
        
        return await request_func(*args, **kwargs)


# Global client instance
tiktok_client = TikTokShopClient()