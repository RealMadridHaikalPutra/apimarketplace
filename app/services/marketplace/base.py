"""
Abstract base classes untuk marketplace integration
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

class MarketplaceType(Enum):
    """Enum untuk jenis marketplace"""
    TIKTOK_SHOP = "tiktok_shop"
    SHOPEE = "shopee"
    LAZADA = "lazada"
    TOKOPEDIA = "tokopedia"
    BLIBLI = "blibli"


@dataclass
class UnifiedProduct:
    """Unified product model untuk semua marketplace"""
    # Core identifiers
    marketplace_type: MarketplaceType
    marketplace_product_id: str
    shop_id: str
    
    # Basic info
    name: str
    description: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    
    # Pricing
    price: float
    original_price: Optional[float] = None
    currency: str = "IDR"
    discount_percentage: Optional[float] = None
    
    # Inventory
    stock_quantity: int
    sku: Optional[str] = None
    
    # Status
    status: str  # active, inactive, draft, etc
    is_available: bool = True
    
    # Media
    main_image_url: Optional[str] = None
    image_urls: List[str] = None
    
    # Metadata
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    attributes: Dict[str, Any] = None
    
    # Marketplace specific data
    raw_data: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.image_urls is None:
            self.image_urls = []
        if self.attributes is None:
            self.attributes = {}
        if self.raw_data is None:
            self.raw_data = {}


@dataclass
class UnifiedOrder:
    """Unified order model untuk semua marketplace"""
    # Core identifiers
    marketplace_type: MarketplaceType
    marketplace_order_id: str
    shop_id: str
    
    # Order info
    order_status: str
    total_amount: float
    currency: str = "IDR"
    
    # Customer info
    buyer_name: Optional[str] = None
    buyer_email: Optional[str] = None
    buyer_phone: Optional[str] = None
    
    # Shipping info
    shipping_address: Optional[Dict[str, Any]] = None
    tracking_number: Optional[str] = None
    courier: Optional[str] = None
    
    # Items
    items: List[Dict[str, Any]] = None
    
    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    shipped_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    
    # Marketplace specific data
    raw_data: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.items is None:
            self.items = []
        if self.shipping_address is None:
            self.shipping_address = {}
        if self.raw_data is None:
            self.raw_data = {}


@dataclass
class UnifiedChatMessage:
    """Unified chat message model untuk semua marketplace"""
    # Core identifiers
    marketplace_type: MarketplaceType
    conversation_id: str
    message_id: str
    shop_id: str
    
    # Message content
    content: str
    message_type: str = "text"  # text, image, file, etc
    
    # Sender info
    sender_type: str  # customer, shop, system
    sender_id: Optional[str] = None
    sender_name: Optional[str] = None
    
    # Status
    is_read: bool = False
    is_from_customer: bool = True
    
    # Timestamps
    created_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    
    # Attachments
    attachments: List[Dict[str, Any]] = None
    
    # Marketplace specific data
    raw_data: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.attachments is None:
            self.attachments = []
        if self.raw_data is None:
            self.raw_data = {}


class MarketplaceClientBase(ABC):
    """Abstract base class untuk semua marketplace clients"""
    
    def __init__(self, marketplace_type: MarketplaceType, config: Dict[str, Any]):
        self.marketplace_type = marketplace_type
        self.config = config
        self._authenticated = False
    
    @property
    def is_authenticated(self) -> bool:
        return self._authenticated
    
    # Authentication methods
    @abstractmethod
    async def authenticate(self, credentials: Dict[str, Any]) -> bool:
        """Authenticate dengan marketplace API"""
        pass
    
    @abstractmethod
    async def refresh_token(self, shop_id: str) -> bool:
        """Refresh authentication token"""
        pass
    
    # Product methods
    @abstractmethod
    async def get_products(
        self, 
        shop_id: str, 
        page: int = 1, 
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedProduct]:
        """Get products list"""
        pass
    
    @abstractmethod
    async def get_product(self, shop_id: str, product_id: str) -> Optional[UnifiedProduct]:
        """Get single product details"""
        pass
    
    @abstractmethod
    async def search_products(
        self, 
        shop_id: str, 
        query: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedProduct]:
        """Search products"""
        pass
    
    @abstractmethod
    async def get_product_categories(self, shop_id: str) -> List[Dict[str, Any]]:
        """Get product categories"""
        pass
    
    # Order methods
    @abstractmethod
    async def get_orders(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedOrder]:
        """Get orders list"""
        pass
    
    @abstractmethod
    async def get_order(self, shop_id: str, order_id: str) -> Optional[UnifiedOrder]:
        """Get single order details"""
        pass
    
    @abstractmethod
    async def update_order_status(self, shop_id: str, order_id: str, status: str) -> bool:
        """Update order status"""
        pass
    
    # Chat methods (optional, not all marketplace support)
    async def get_conversations(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[Dict[str, Any]]:
        """Get conversations list - default implementation returns empty"""
        return []
    
    async def get_messages(
        self,
        shop_id: str,
        conversation_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[UnifiedChatMessage]:
        """Get messages from conversation - default implementation returns empty"""
        return []
    
    async def send_message(
        self,
        shop_id: str,
        conversation_id: str,
        content: str,
        message_type: str = "text"
    ) -> bool:
        """Send message - default implementation returns False"""
        return False
    
    # Health check
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Check API health status"""
        pass
    
    # Helper methods
    def get_marketplace_name(self) -> str:
        """Get human-readable marketplace name"""
        names = {
            MarketplaceType.TIKTOK_SHOP: "TikTok Shop",
            MarketplaceType.SHOPEE: "Shopee",
            MarketplaceType.LAZADA: "Lazada",
            MarketplaceType.TOKOPEDIA: "Tokopedia",
            MarketplaceType.BLIBLI: "Blibli"
        }
        return names.get(self.marketplace_type, str(self.marketplace_type.value))
    
    def normalize_price(self, price: Union[str, int, float], currency: str = "IDR") -> float:
        """Normalize price to float"""
        if isinstance(price, str):
            # Remove currency symbols and convert
            price = price.replace("Rp", "").replace(",", "").replace(".", "").strip()
            return float(price)
        return float(price)
    
    def normalize_datetime(self, dt_str: Optional[str]) -> Optional[datetime]:
        """Normalize datetime string to datetime object"""
        if not dt_str:
            return None
        
        # Common datetime formats
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%d/%m/%Y %H:%M:%S",
            "%d-%m-%Y %H:%M:%S"
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(dt_str, fmt)
            except ValueError:
                continue
        
        return None


class MarketplaceException(Exception):
    """Base exception untuk marketplace operations"""
    
    def __init__(self, message: str, marketplace_type: MarketplaceType, error_code: Optional[str] = None):
        self.message = message
        self.marketplace_type = marketplace_type
        self.error_code = error_code
        super().__init__(message)


class AuthenticationError(MarketplaceException):
    """Authentication failed"""
    pass


class RateLimitError(MarketplaceException):
    """Rate limit exceeded"""
    pass


class ProductNotFoundError(MarketplaceException):
    """Product not found"""
    pass


class OrderNotFoundError(MarketplaceException):
    """Order not found"""
    pass