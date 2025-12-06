from pydantic_settings import BaseSettings
from typing import Optional, Dict, Any
import json


class MarketplaceConfig(BaseSettings):
    """Base configuration for marketplace clients"""
    enabled: bool = False
    app_key: Optional[str] = None
    app_secret: Optional[str] = None
    base_url: Optional[str] = None
    api_version: Optional[str] = None
    redirect_uri: Optional[str] = None
    webhook_url: Optional[str] = None
    
    class Config:
        extra = "allow"


class TikTokShopConfig(MarketplaceConfig):
    """TikTok Shop specific configuration"""
    base_url: str = "https://open-api.tiktokglobalshop.com"
    api_version: str = "202309"
    redirect_uri: str = "http://localhost:8000/auth/tiktok/callback"


class ShopeeConfig(MarketplaceConfig):
    """Shopee specific configuration"""
    base_url: str = "https://partner.shopeemobile.com"
    api_version: str = "v2"
    redirect_uri: str = "http://localhost:8000/auth/shopee/callback"


class LazadaConfig(MarketplaceConfig):
    """Lazada specific configuration"""
    base_url: str = "https://api.lazada.com/rest"
    api_version: str = "v1"
    redirect_uri: str = "http://localhost:8000/auth/lazada/callback"


class Settings(BaseSettings):
    # Application Configuration
    app_name: str = "Multi-Marketplace API"
    secret_key: str
    debug: bool = False
    database_url: str = "sqlite:///./marketplace_api.db"
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Security Configuration
    cors_origins: str = "*"
    api_key_header: str = "X-API-Key"
    
    # Logging Configuration
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 3600  # 1 hour in seconds
    
    # TikTok Shop Configuration
    tiktok_shop_enabled: bool = False
    tiktok_shop_app_key: Optional[str] = None
    tiktok_shop_app_secret: Optional[str] = None
    tiktok_shop_base_url: str = "https://open-api.tiktokglobalshop.com"
    tiktok_shop_api_version: str = "202309"
    tiktok_shop_redirect_uri: str = "http://localhost:8000/auth/tiktok/callback"
    tiktok_shop_webhook_secret: Optional[str] = None
    
    # Shopee Configuration
    shopee_enabled: bool = False
    shopee_partner_id: Optional[int] = None
    shopee_partner_key: Optional[str] = None
    shopee_base_url: str = "https://partner.shopeemobile.com"
    shopee_api_version: str = "v2"
    shopee_redirect_uri: str = "http://localhost:8000/auth/shopee/callback"
    shopee_webhook_secret: Optional[str] = None
    
    # Lazada Configuration  
    lazada_enabled: bool = False
    lazada_app_key: Optional[str] = None
    lazada_app_secret: Optional[str] = None
    lazada_base_url: str = "https://api.lazada.com/rest"
    lazada_api_version: str = "v1"
    lazada_redirect_uri: str = "http://localhost:8000/auth/lazada/callback"
    lazada_webhook_secret: Optional[str] = None
    
    # Storage Configuration
    storage_type: str = "local"  # local, s3, gcs
    storage_local_path: str = "./storage"
    storage_s3_bucket: Optional[str] = None
    storage_s3_region: Optional[str] = None
    storage_gcs_bucket: Optional[str] = None
    
    # Cache Configuration
    cache_enabled: bool = True
    cache_type: str = "memory"  # memory, redis
    cache_ttl: int = 3600  # 1 hour
    cache_redis_url: Optional[str] = None
    
    # Notification Configuration
    notifications_enabled: bool = False
    notifications_email_enabled: bool = False
    notifications_webhook_enabled: bool = False
    notifications_webhook_url: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    def get_tiktok_shop_config(self) -> TikTokShopConfig:
        """Get TikTok Shop configuration"""
        return TikTokShopConfig(
            enabled=self.tiktok_shop_enabled,
            app_key=self.tiktok_shop_app_key,
            app_secret=self.tiktok_shop_app_secret,
            base_url=self.tiktok_shop_base_url,
            api_version=self.tiktok_shop_api_version,
            redirect_uri=self.tiktok_shop_redirect_uri,
            webhook_secret=self.tiktok_shop_webhook_secret
        )
    
    def get_shopee_config(self) -> ShopeeConfig:
        """Get Shopee configuration"""
        return ShopeeConfig(
            enabled=self.shopee_enabled,
            app_key=str(self.shopee_partner_id) if self.shopee_partner_id else None,
            app_secret=self.shopee_partner_key,
            base_url=self.shopee_base_url,
            api_version=self.shopee_api_version,
            redirect_uri=self.shopee_redirect_uri,
            webhook_secret=self.shopee_webhook_secret
        )
    
    def get_lazada_config(self) -> LazadaConfig:
        """Get Lazada configuration"""
        return LazadaConfig(
            enabled=self.lazada_enabled,
            app_key=self.lazada_app_key,
            app_secret=self.lazada_app_secret,
            base_url=self.lazada_base_url,
            api_version=self.lazada_api_version,
            redirect_uri=self.lazada_redirect_uri,
            webhook_secret=self.lazada_webhook_secret
        )
    
    def get_enabled_marketplaces(self) -> Dict[str, MarketplaceConfig]:
        """Get only enabled marketplace configurations"""
        enabled_marketplaces = {}
        
        if self.tiktok_shop_enabled:
            enabled_marketplaces["tiktok_shop"] = self.get_tiktok_shop_config()
        
        if self.shopee_enabled:
            enabled_marketplaces["shopee"] = self.get_shopee_config()
        
        if self.lazada_enabled:
            enabled_marketplaces["lazada"] = self.get_lazada_config()
        
        return enabled_marketplaces
    
    def validate_marketplace_config(self) -> Dict[str, bool]:
        """Validate marketplace configurations"""
        validation_results = {}
        
        # Validate TikTok Shop
        if self.tiktok_shop_enabled:
            validation_results["tiktok_shop"] = bool(
                self.tiktok_shop_app_key and self.tiktok_shop_app_secret
            )
        
        # Validate Shopee
        if self.shopee_enabled:
            validation_results["shopee"] = bool(
                self.shopee_partner_id and self.shopee_partner_key
            )
        
        # Validate Lazada
        if self.lazada_enabled:
            validation_results["lazada"] = bool(
                self.lazada_app_key and self.lazada_app_secret
            )
        
        return validation_results


# Global settings instance
settings = Settings()


def get_marketplace_settings() -> Dict[str, Any]:
    """Get formatted marketplace settings for display"""
    return {
        "enabled_marketplaces": list(settings.get_enabled_marketplaces().keys()),
        "validation_status": settings.validate_marketplace_config(),
        "configuration": {
            "tiktok_shop": {
                "enabled": settings.tiktok_shop_enabled,
                "configured": bool(settings.tiktok_shop_app_key and settings.tiktok_shop_app_secret)
            },
            "shopee": {
                "enabled": settings.shopee_enabled,
                "configured": bool(settings.shopee_partner_id and settings.shopee_partner_key)
            },
            "lazada": {
                "enabled": settings.lazada_enabled,
                "configured": bool(settings.lazada_app_key and settings.lazada_app_secret)
            }
        }
    }