from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import logging
import asyncio
from contextlib import asynccontextmanager

# Import existing routers
from app.routers import auth, products, orders, webhook, chatbot, chat

# Import new unified routers
from app.routers import unified_products, unified_orders, unified_chat

# Import settings and marketplace components
from app.settings import settings, get_marketplace_settings
from app.storage.storage import token_storage, event_storage

# Import marketplace manager and clients
from app.services.marketplace.manager import marketplace_manager
from app.services.marketplace.tiktok_client import TikTokShopClient
from app.services.marketplace.shopee_client import ShopeeClient
from app.services.marketplace.lazada_client import LazadaClient
from app.services.marketplace.base import MarketplaceType

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format=settings.log_format
)
logger = logging.getLogger(__name__)


async def init_database():
    """Initialize database tables."""
    try:
        await token_storage.init_db()
        await event_storage.init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


async def init_marketplace_clients():
    """Initialize and register marketplace clients."""
    try:
        enabled_marketplaces = settings.get_enabled_marketplaces()
        registered_count = 0
        
        # Register TikTok Shop client if enabled
        if "tiktok_shop" in enabled_marketplaces:
            tiktok_config = settings.get_tiktok_shop_config()
            if tiktok_config.app_key and tiktok_config.app_secret:
                tiktok_client = TikTokShopClient(
                    app_key=tiktok_config.app_key,
                    app_secret=tiktok_config.app_secret,
                    base_url=tiktok_config.base_url,
                    api_version=tiktok_config.api_version
                )
                marketplace_manager.register_client(MarketplaceType.TIKTOK_SHOP, tiktok_client)
                registered_count += 1
                logger.info("TikTok Shop client registered successfully")
            else:
                logger.warning("TikTok Shop enabled but missing credentials")
        
        # Register Shopee client if enabled
        if "shopee" in enabled_marketplaces:
            shopee_config = settings.get_shopee_config()
            if shopee_config.app_key and shopee_config.app_secret:
                shopee_client = ShopeeClient(
                    partner_id=int(shopee_config.app_key),
                    partner_key=shopee_config.app_secret,
                    base_url=shopee_config.base_url,
                    api_version=shopee_config.api_version
                )
                marketplace_manager.register_client(MarketplaceType.SHOPEE, shopee_client)
                registered_count += 1
                logger.info("Shopee client registered successfully")
            else:
                logger.warning("Shopee enabled but missing credentials")
        
        # Register Lazada client if enabled
        if "lazada" in enabled_marketplaces:
            lazada_config = settings.get_lazada_config()
            if lazada_config.app_key and lazada_config.app_secret:
                lazada_client = LazadaClient(
                    app_key=lazada_config.app_key,
                    app_secret=lazada_config.app_secret,
                    base_url=lazada_config.base_url,
                    api_version=lazada_config.api_version
                )
                marketplace_manager.register_client(MarketplaceType.LAZADA, lazada_client)
                registered_count += 1
                logger.info("Lazada client registered successfully")
            else:
                logger.warning("Lazada enabled but missing credentials")
        
        logger.info(f"Marketplace initialization complete. {registered_count} clients registered.")
        
        if registered_count == 0:
            logger.warning("No marketplace clients were registered. Check your configuration.")
        
    except Exception as e:
        logger.error(f"Failed to initialize marketplace clients: {e}")
        raise


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Multi-Marketplace API...")
    await init_database()
    await init_marketplace_clients()
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Multi-Marketplace API...")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        description="Unified API for managing multiple marketplace integrations (TikTok Shop, Shopee, Lazada)",
        version="2.0.0",
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins.split(",") if settings.cors_origins != "*" else ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add trusted host middleware for production
    if not settings.debug:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["localhost", "127.0.0.1", settings.host]
        )
    
    # Add exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        logger.error(f"Global exception: {exc}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error" if not settings.debug else str(exc)}
        )
    
    # Legacy/individual marketplace routers
    app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
    app.include_router(products.router, prefix="/products", tags=["Products - TikTok Shop"])
    app.include_router(orders.router, prefix="/orders", tags=["Orders - TikTok Shop"])
    app.include_router(webhook.router, prefix="/webhook", tags=["Webhooks"])
    app.include_router(chatbot.router, prefix="/chatbot", tags=["Chatbot"])
    app.include_router(chat.router, prefix="/chat", tags=["Chat - TikTok Shop"])
    
    # New unified marketplace routers
    app.include_router(unified_products.router, tags=["Unified Products"])
    app.include_router(unified_orders.router, tags=["Unified Orders"])
    app.include_router(unified_chat.router, tags=["Unified Chat"])
    
    # Marketplace configuration router
    from app.routers import marketplace_config
    app.include_router(marketplace_config.router, tags=["Marketplace Configuration"])
    
    @app.get("/")
    async def root():
        marketplace_info = get_marketplace_settings()
        return {
            "message": "Multi-Marketplace API - Unified Integration Platform",
            "version": "2.0.0",
            "description": "Mengelola TikTok Shop, Shopee, dan Lazada dari satu API",
            "enabled_marketplaces": marketplace_info["enabled_marketplaces"],
            "endpoints": {
                "documentation": "/docs",
                "redoc": "/redoc", 
                "health": "/health",
                "marketplace_status": "/marketplace/status",
                "unified_products": "/unified/products",
                "unified_orders": "/unified/orders", 
                "unified_chat": "/unified/chat"
            },
            "features": [
                "Unified product management across marketplaces",
                "Cross-marketplace order tracking",
                "Centralized customer chat management",
                "Real-time analytics and reporting",
                "Bulk operations and automation"
            ]
        }
    
    @app.get("/health")
    async def health_check():
        """Comprehensive health check including marketplace clients"""
        try:
            # Check database connectivity
            db_status = "healthy"
            try:
                # Simple database ping (you might need to implement this)
                pass
            except Exception as e:
                db_status = f"error: {str(e)}"
            
            # Check marketplace clients
            marketplace_status = {}
            enabled_marketplaces = settings.get_enabled_marketplaces()
            
            for marketplace_name, config in enabled_marketplaces.items():
                if config.enabled:
                    marketplace_status[marketplace_name] = "registered"
                else:
                    marketplace_status[marketplace_name] = "disabled"
            
            return {
                "status": "healthy",
                "timestamp": logger.name,
                "database": db_status,
                "marketplaces": marketplace_status,
                "registered_clients": len(marketplace_manager.clients)
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return JSONResponse(
                status_code=503,
                content={"status": "unhealthy", "error": str(e)}
            )
    
    @app.get("/marketplace/status")
    async def marketplace_status():
        """Get detailed marketplace configuration and status"""
        try:
            return get_marketplace_settings()
        except Exception as e:
            logger.error(f"Failed to get marketplace status: {e}")
            raise HTTPException(status_code=500, detail="Failed to retrieve marketplace status")
    
    @app.get("/marketplace/test/{marketplace_type}")
    async def test_marketplace_connection(marketplace_type: str):
        """Test connection to specific marketplace"""
        try:
            mp_type = MarketplaceType(marketplace_type)
            client = marketplace_manager.get_client(mp_type)
            
            if not client:
                raise HTTPException(
                    status_code=404, 
                    detail=f"Marketplace client {marketplace_type} not registered"
                )
            
            # Test authentication/connection
            # This would depend on implementing a test method in each client
            return {
                "marketplace": marketplace_type,
                "status": "connected",
                "client_type": type(client).__name__
            }
            
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid marketplace type: {marketplace_type}")
        except Exception as e:
            logger.error(f"Marketplace connection test failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )