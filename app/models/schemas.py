from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


# OAuth Models
class OAuthTokenRequest(BaseModel):
    auth_code: str
    state: Optional[str] = None


class OAuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    shop_id: str
    seller_name: str


class AuthorizeUrlResponse(BaseModel):
    authorize_url: str
    state: str


# Product Models
class ProductCategory(BaseModel):
    category_id: str
    category_name: str
    parent_category_id: Optional[str] = None
    level: int


class Product(BaseModel):
    product_id: str
    product_name: str
    description: Optional[str] = None
    category_id: str
    price: float
    stock_quantity: int
    status: str
    created_time: Optional[datetime] = None
    updated_time: Optional[datetime] = None


class ProductListResponse(BaseModel):
    products: List[Product]
    total_count: int
    has_more: bool


# Order Models  
class OrderItem(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    price: float
    total_amount: float


class Order(BaseModel):
    order_id: str
    order_status: str
    total_amount: float
    currency: str
    buyer_name: Optional[str] = None
    buyer_email: Optional[str] = None
    shipping_address: Optional[Dict[str, Any]] = None
    items: List[OrderItem]
    created_time: datetime
    updated_time: Optional[datetime] = None


class OrderListResponse(BaseModel):
    orders: List[Order]
    total_count: int
    has_more: bool


# Webhook Models
class WebhookEvent(BaseModel):
    event_type: str
    shop_id: str
    timestamp: datetime
    data: Dict[str, Any]


class WebhookOrderEvent(BaseModel):
    order_id: str
    order_status: str
    shop_id: str
    event_type: str
    timestamp: datetime
    order_data: Dict[str, Any]


# Chatbot Models
class ChatbotQuery(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None


class ChatbotResponse(BaseModel):
    message: str
    session_id: str
    intent: Optional[str] = None
    confidence: Optional[float] = None
    suggestions: Optional[List[str]] = None


# Error Models
class ErrorResponse(BaseModel):
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


# TikTok Shop API Response Models
class TikTokAPIResponse(BaseModel):
    code: int
    message: str
    data: Optional[Dict[str, Any]] = None
    request_id: str