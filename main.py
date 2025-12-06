from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, products, orders, webhook, chatbot, chat
from app.settings import settings
from app.storage.storage import token_storage, event_storage
import asyncio


async def init_database():
    """Initialize database tables."""
    await token_storage.init_db()
    await event_storage.init_db()


def create_app() -> FastAPI:
    app = FastAPI(
        title="TikTok Shop API Integration MVP",
        description="FastAPI application with TikTok Shop integration and chatbot",
        version="1.0.0",
        debug=settings.debug
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure properly for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
    app.include_router(products.router, prefix="/products", tags=["Products"])
    app.include_router(orders.router, prefix="/orders", tags=["Orders"])
    app.include_router(webhook.router, prefix="/webhook", tags=["Webhooks"])
    app.include_router(chatbot.router, prefix="/chatbot", tags=["Chatbot"])
    app.include_router(chat.router, prefix="/chat", tags=["TikTok Shop Chat"])
    
    @app.get("/")
    async def root():
        return {
            "message": "TikTok Shop API Integration MVP",
            "version": "1.0.0",
            "docs": "/docs"
        }
    
    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    @app.on_event("startup")
    async def startup_event():
        """Initialize database on startup."""
        await init_database()
    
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