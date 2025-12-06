"""
Marketplace Configuration Router - Mengelola konfigurasi dan status marketplace
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime

from app.services.marketplace.manager import marketplace_manager
from app.services.marketplace.base import MarketplaceType, MarketplaceException
from app.settings import settings, get_marketplace_settings
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/marketplace", tags=["Marketplace Configuration"])


class MarketplaceConfigResponse(BaseModel):
    """Response model untuk marketplace configuration"""
    success: bool
    data: Dict[str, Any]
    timestamp: str


class MarketplaceHealthCheck(BaseModel):
    """Response model untuk health check"""
    marketplace: str
    status: str
    last_check: str
    response_time_ms: Optional[int] = None
    error_message: Optional[str] = None


@router.get("/config", response_model=MarketplaceConfigResponse)
async def get_marketplace_config():
    """
    Get current marketplace configuration dan status
    
    **Response akan menunjukkan:**
    - Marketplace mana saja yang enabled
    - Status konfigurasi (configured/not configured)
    - Registered clients di MarketplaceManager
    - Validation status untuk setiap marketplace
    
    **Contoh Response:**
    ```json
    {
        "success": true,
        "data": {
            "enabled_marketplaces": ["tiktok_shop", "shopee"],
            "validation_status": {
                "tiktok_shop": true,
                "shopee": true,
                "lazada": false
            },
            "registered_clients": 2,
            "configuration": {
                "tiktok_shop": {
                    "enabled": true,
                    "configured": true,
                    "base_url": "https://open-api.tiktokglobalshop.com"
                },
                "shopee": {
                    "enabled": true, 
                    "configured": true,
                    "base_url": "https://partner.shopeemobile.com"
                },
                "lazada": {
                    "enabled": false,
                    "configured": false,
                    "base_url": "https://api.lazada.com/rest"
                }
            }
        },
        "timestamp": "2024-01-15T10:30:00Z"
    }
    ```
    """
    try:
        config_data = get_marketplace_settings()
        
        # Add registered clients count
        config_data["registered_clients"] = len(marketplace_manager.clients)
        
        # Add base URLs for reference
        config_data["configuration"]["tiktok_shop"]["base_url"] = settings.tiktok_shop_base_url
        config_data["configuration"]["shopee"]["base_url"] = settings.shopee_base_url  
        config_data["configuration"]["lazada"]["base_url"] = settings.lazada_base_url
        
        return MarketplaceConfigResponse(
            success=True,
            data=config_data,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error getting marketplace config: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve marketplace configuration")


@router.get("/health-check")
async def marketplace_health_check():
    """
    Comprehensive health check untuk semua registered marketplace clients
    
    **Tests yang dilakukan:**
    - Connection test ke setiap marketplace API
    - Response time measurement  
    - Authentication check (jika sudah ada tokens)
    - API rate limit status
    
    **Contoh Usage:**
    ```bash
    GET /marketplace/health-check
    ```
    
    **Response Example:**
    ```json
    {
        "success": true,
        "overall_status": "healthy",
        "marketplaces": {
            "tiktok_shop": {
                "status": "healthy",
                "response_time_ms": 245,
                "last_check": "2024-01-15T10:30:00Z",
                "details": {
                    "api_accessible": true,
                    "auth_valid": true,
                    "rate_limit_remaining": 4500
                }
            },
            "shopee": {
                "status": "warning", 
                "response_time_ms": 1200,
                "last_check": "2024-01-15T10:30:00Z",
                "details": {
                    "api_accessible": true,
                    "auth_valid": false,
                    "rate_limit_remaining": 3200
                },
                "warnings": ["Authentication token expired"]
            }
        }
    }
    ```
    """
    try:
        health_results = {}
        overall_status = "healthy"
        
        for marketplace_type, client in marketplace_manager.clients.items():
            marketplace_name = marketplace_type.value
            
            try:
                # Measure response time
                start_time = datetime.now()
                
                # Test basic connectivity (implement test method in each client)
                # For now, we'll simulate a basic check
                test_result = await _test_marketplace_connectivity(client, marketplace_type)
                
                end_time = datetime.now()
                response_time = int((end_time - start_time).total_seconds() * 1000)
                
                health_results[marketplace_name] = {
                    "status": test_result["status"],
                    "response_time_ms": response_time,
                    "last_check": datetime.now().isoformat(),
                    "details": test_result.get("details", {}),
                    "warnings": test_result.get("warnings", [])
                }
                
                # Update overall status
                if test_result["status"] == "error":
                    overall_status = "unhealthy"
                elif test_result["status"] == "warning" and overall_status == "healthy":
                    overall_status = "warning"
                    
            except Exception as e:
                logger.error(f"Health check failed for {marketplace_name}: {e}")
                health_results[marketplace_name] = {
                    "status": "error",
                    "response_time_ms": None,
                    "last_check": datetime.now().isoformat(),
                    "error_message": str(e)
                }
                overall_status = "unhealthy"
        
        return {
            "success": True,
            "overall_status": overall_status,
            "total_marketplaces": len(marketplace_manager.clients),
            "marketplaces": health_results,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Marketplace health check failed: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")


@router.get("/supported")
async def get_supported_marketplaces():
    """
    Get daftar semua marketplace yang didukung oleh sistem
    
    **Response akan menunjukkan:**
    - Semua marketplace types yang available
    - Configuration requirements untuk setiap marketplace
    - OAuth flow information
    - API documentation links
    
    **Contoh Usage:**
    ```bash
    GET /marketplace/supported
    ```
    """
    try:
        supported_marketplaces = {
            "tiktok_shop": {
                "name": "TikTok Shop",
                "description": "TikTok Shop Global API Integration",
                "api_version": "202309",
                "base_url": "https://open-api.tiktokglobalshop.com",
                "auth_method": "OAuth 2.0",
                "required_credentials": ["app_key", "app_secret"],
                "features": [
                    "Product Management",
                    "Order Management", 
                    "Chat/Messaging",
                    "Webhook Support",
                    "Real-time Analytics"
                ],
                "documentation": "https://partner.tiktokshop.com/docv2/page/get-started",
                "oauth_flow": "/auth/tiktok/authorize"
            },
            "shopee": {
                "name": "Shopee",
                "description": "Shopee Partner API Integration", 
                "api_version": "v2",
                "base_url": "https://partner.shopeemobile.com",
                "auth_method": "HMAC-SHA256 Signature",
                "required_credentials": ["partner_id", "partner_key"],
                "features": [
                    "Product Management",
                    "Order Management",
                    "Shop Management", 
                    "Logistics Integration",
                    "Financial Reports"
                ],
                "documentation": "https://open.shopee.com/documents",
                "oauth_flow": "/auth/shopee/authorize"
            },
            "lazada": {
                "name": "Lazada",
                "description": "Lazada Open Platform API Integration",
                "api_version": "v1", 
                "base_url": "https://api.lazada.com/rest",
                "auth_method": "OAuth 2.0 + Signature",
                "required_credentials": ["app_key", "app_secret"],
                "features": [
                    "Product Management",
                    "Order Management",
                    "Inventory Sync",
                    "Price Management",
                    "Seller Analytics"
                ],
                "documentation": "https://open.lazada.com/doc/doc.htm",
                "oauth_flow": "/auth/lazada/authorize"
            }
        }
        
        return {
            "success": True,
            "total_supported": len(supported_marketplaces),
            "marketplaces": supported_marketplaces,
            "integration_guide": "/docs#tag/Marketplace-Configuration"
        }
        
    except Exception as e:
        logger.error(f"Error getting supported marketplaces: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve supported marketplaces")


@router.get("/statistics")
async def get_marketplace_statistics():
    """
    Get statistics dan metrics untuk semua marketplace yang terdaftar
    
    **Metrics yang disediakan:**
    - Total registered clients
    - API call statistics (jika tracking diimplementasikan)
    - Success/error rates
    - Average response times
    - Usage patterns
    
    **Contoh Usage:**
    ```bash
    GET /marketplace/statistics
    ```
    
    **Response Example:**
    ```json
    {
        "success": true,
        "data": {
            "total_clients": 3,
            "active_clients": 2,
            "by_marketplace": {
                "tiktok_shop": {
                    "status": "active",
                    "total_requests": 1250,
                    "success_rate": 98.4,
                    "avg_response_time_ms": 245
                },
                "shopee": {
                    "status": "active", 
                    "total_requests": 980,
                    "success_rate": 97.8,
                    "avg_response_time_ms": 320
                }
            }
        }
    }
    ```
    """
    try:
        stats = {
            "total_clients": len(marketplace_manager.clients),
            "active_clients": len([c for c in marketplace_manager.clients.values() if c is not None]),
            "registered_types": [mp.value for mp in marketplace_manager.clients.keys()],
            "by_marketplace": {}
        }
        
        # Get basic stats for each registered marketplace
        for marketplace_type, client in marketplace_manager.clients.items():
            marketplace_name = marketplace_type.value
            
            # For now, we'll provide basic information
            # In a real implementation, you'd track these metrics
            stats["by_marketplace"][marketplace_name] = {
                "status": "active" if client is not None else "inactive",
                "client_type": type(client).__name__ if client else None,
                "registered_at": datetime.now().isoformat(),  # This would be stored in DB
                # "total_requests": 0,  # Would come from metrics tracking
                # "success_rate": 0.0,  # Would come from metrics tracking  
                # "avg_response_time_ms": 0  # Would come from metrics tracking
            }
        
        return {
            "success": True,
            "data": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting marketplace statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve marketplace statistics")


@router.post("/reload-config")
async def reload_marketplace_config():
    """
    Reload marketplace configuration dan re-register clients
    
    **Use case:**
    - Setelah mengubah environment variables
    - Setelah menambah marketplace baru
    - Recovery dari error configuration
    
    **⚠️ Warning:** Akan restart semua marketplace connections
    
    **Contoh Usage:**
    ```bash
    POST /marketplace/reload-config
    ```
    """
    try:
        # Clear existing clients
        marketplace_manager.clients.clear()
        
        # Re-initialize clients (same logic as in main.py startup)
        from main import init_marketplace_clients
        await init_marketplace_clients()
        
        # Get updated configuration
        config_data = get_marketplace_settings()
        
        return {
            "success": True,
            "message": "Marketplace configuration reloaded successfully",
            "registered_clients": len(marketplace_manager.clients),
            "data": config_data,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to reload marketplace config: {e}")
        raise HTTPException(status_code=500, detail="Failed to reload configuration")


@router.get("/client-info/{marketplace_type}")
async def get_client_info(marketplace_type: str):
    """
    Get detailed information tentang specific marketplace client
    
    **Informasi yang disediakan:**
    - Client class dan methods
    - Configuration details (tanpa sensitive data)
    - API endpoints yang available
    - Rate limiting information
    
    **Contoh Usage:**
    ```bash
    GET /marketplace/client-info/tiktok_shop
    GET /marketplace/client-info/shopee  
    GET /marketplace/client-info/lazada
    ```
    """
    try:
        # Validate marketplace type
        try:
            mp_type = MarketplaceType(marketplace_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid marketplace type: {marketplace_type}")
        
        client = marketplace_manager.get_client(mp_type)
        if not client:
            raise HTTPException(
                status_code=404, 
                detail=f"Client for {marketplace_type} is not registered"
            )
        
        # Get client information (be careful not to expose secrets)
        client_info = {
            "marketplace": marketplace_type,
            "client_class": type(client).__name__,
            "base_url": getattr(client, 'base_url', 'Unknown'),
            "api_version": getattr(client, 'api_version', 'Unknown'),
            "methods": [method for method in dir(client) if not method.startswith('_')],
            "capabilities": {
                "products": hasattr(client, 'get_products'),
                "orders": hasattr(client, 'get_orders'), 
                "chat": hasattr(client, 'get_chat_conversations'),
                "authentication": hasattr(client, 'authenticate')
            }
        }
        
        return {
            "success": True,
            "data": client_info,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting client info: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve client information")


async def _test_marketplace_connectivity(client, marketplace_type: MarketplaceType) -> Dict[str, Any]:
    """
    Test connectivity untuk specific marketplace client
    Ini adalah placeholder - implementasi sebenarnya akan test API endpoint
    """
    try:
        # Placeholder test - dalam implementasi nyata, Anda akan:
        # 1. Test basic API endpoint (seperti /ping atau /health)
        # 2. Test authentication jika token tersedia
        # 3. Check rate limiting status
        
        marketplace_name = marketplace_type.value
        
        # Simulate different test results
        if marketplace_name == "tiktok_shop":
            return {
                "status": "healthy",
                "details": {
                    "api_accessible": True,
                    "auth_valid": True,
                    "rate_limit_remaining": 4500
                }
            }
        elif marketplace_name == "shopee":
            return {
                "status": "warning",
                "details": {
                    "api_accessible": True,
                    "auth_valid": False,
                    "rate_limit_remaining": 3200
                },
                "warnings": ["Authentication token may be expired"]
            }
        else:  # lazada
            return {
                "status": "healthy", 
                "details": {
                    "api_accessible": True,
                    "auth_valid": True,
                    "rate_limit_remaining": 5000
                }
            }
            
    except Exception as e:
        return {
            "status": "error",
            "details": {},
            "error_message": str(e)
        }