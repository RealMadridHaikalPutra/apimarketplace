from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # TikTok Shop API Configuration
    tiktok_shop_app_key: str
    tiktok_shop_app_secret: str
    tiktok_shop_base_url: str = "https://open-api.tiktokglobalshop.com"
    tiktok_shop_api_version: str = "202309"
    
    # OAuth Configuration
    redirect_uri: str = "http://localhost:8000/auth/tiktok/callback"
    
    # Application Configuration
    secret_key: str
    debug: bool = False
    database_url: str = "sqlite:///./tiktok_shop_mvp.db"
    
    # Webhook Configuration
    webhook_secret: str
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    
    class Config:
        env_file = ".env"


settings = Settings()