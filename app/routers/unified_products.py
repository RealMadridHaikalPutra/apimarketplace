"""
Unified Products Router - Mengelola produk dari multiple marketplace
"""
from fastapi import APIRouter, HTTPException, Query, Path
from typing import Dict, List, Optional, Any
import logging

from app.services.marketplace.manager import marketplace_manager
from app.services.marketplace.base import MarketplaceType, MarketplaceException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/unified/products", tags=["Unified Products"])


class ProductResponse(BaseModel):
    """Response model untuk unified products"""
    success: bool
    data: Dict[str, Any]
    total_count: int
    marketplaces: List[str]
    summary: Optional[Dict[str, Any]] = None


class ProductSearchRequest(BaseModel):
    """Request model untuk product search"""
    query: str
    marketplace_filter: Optional[List[str]] = None
    page: int = 1
    page_size: int = 20


@router.get("/all/{shop_id}", response_model=ProductResponse)
async def get_all_products(
    shop_id: str = Path(..., description="Shop ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Products per page"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types"),
    status_filter: Optional[str] = Query(None, description="Product status filter"),
    category_filter: Optional[str] = Query(None, description="Category filter")
):
    """
    Get products dari semua enabled marketplace untuk shop
    
    **Marketplace Filter Options:**
    - tiktok_shop
    - shopee  
    - lazada
    - tokopedia
    - blibli
    
    **Contoh Usage:**
    ```bash
    # Semua marketplace
    GET /unified/products/all/SHOP123
    
    # Hanya TikTok Shop dan Shopee
    GET /unified/products/all/SHOP123?marketplace_filter=tiktok_shop,shopee
    
    # Dengan filter status dan kategori
    GET /unified/products/all/SHOP123?status_filter=active&category_filter=electronics
    ```
    """
    try:
        # Parse marketplace filter
        marketplace_types = None
        if marketplace_filter:
            marketplace_names = [name.strip() for name in marketplace_filter.split(",")]
            marketplace_types = []
            for name in marketplace_names:
                try:
                    marketplace_type = MarketplaceType(name)
                    marketplace_types.append(marketplace_type)
                except ValueError:
                    logger.warning(f"Unknown marketplace type: {name}")
        
        # Prepare filters
        filters = {}
        if status_filter:
            filters["status"] = status_filter
        if category_filter:
            filters["category"] = category_filter
        
        # Get products from all marketplaces
        products_by_marketplace = await marketplace_manager.get_all_products(
            shop_id=shop_id,
            page=page,
            page_size=page_size,
            marketplace_filter=marketplace_types,
            filters=filters if filters else None
        )
        
        # Generate summary statistics
        summary = marketplace_manager.get_unified_product_summary(products_by_marketplace)
        
        return ProductResponse(
            success=True,
            data=products_by_marketplace,
            total_count=summary["total_products"],
            marketplaces=list(products_by_marketplace.keys()),
            summary=summary
        )
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error getting products: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting all products: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/search/{shop_id}", response_model=ProductResponse)
async def search_all_products(
    shop_id: str = Path(..., description="Shop ID"),
    request: ProductSearchRequest = ...
):
    """
    Search products di semua enabled marketplace
    
    **Request Body Example:**
    ```json
    {
        "query": "iPhone 15",
        "marketplace_filter": ["tiktok_shop", "shopee"],
        "page": 1,
        "page_size": 20
    }
    ```
    
    **Response Example:**
    ```json
    {
        "success": true,
        "data": {
            "tiktok_shop": [...],
            "shopee": [...]
        },
        "total_count": 25,
        "marketplaces": ["tiktok_shop", "shopee"],
        "summary": {
            "total_products": 25,
            "by_marketplace": {
                "tiktok_shop": {"count": 15, "available_count": 12},
                "shopee": {"count": 10, "available_count": 8}
            },
            "price_range": {"min": 10000000, "max": 18000000, "avg": 14500000}
        }
    }
    ```
    """
    try:
        # Parse marketplace filter
        marketplace_types = None
        if request.marketplace_filter:
            marketplace_types = []
            for name in request.marketplace_filter:
                try:
                    marketplace_type = MarketplaceType(name)
                    marketplace_types.append(marketplace_type)
                except ValueError:
                    logger.warning(f"Unknown marketplace type: {name}")
        
        # Search products from all marketplaces
        products_by_marketplace = await marketplace_manager.search_all_products(
            shop_id=shop_id,
            query=request.query,
            page=request.page,
            page_size=request.page_size,
            marketplace_filter=marketplace_types
        )
        
        # Generate summary statistics
        summary = marketplace_manager.get_unified_product_summary(products_by_marketplace)
        
        return ProductResponse(
            success=True,
            data=products_by_marketplace,
            total_count=summary["total_products"],
            marketplaces=list(products_by_marketplace.keys()),
            summary=summary
        )
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error searching products: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error searching products: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{shop_id}/{marketplace_type}/{product_id}")
async def get_product_from_marketplace(
    shop_id: str = Path(..., description="Shop ID"),
    marketplace_type: str = Path(..., description="Marketplace type"),
    product_id: str = Path(..., description="Product ID")
):
    """
    Get specific product dari marketplace tertentu
    
    **Contoh Usage:**
    ```bash
    GET /unified/products/SHOP123/tiktok_shop/PROD456789
    GET /unified/products/SHOP123/shopee/12345678
    GET /unified/products/SHOP123/lazada/987654321
    ```
    """
    try:
        # Validate marketplace type
        try:
            mp_type = MarketplaceType(marketplace_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid marketplace type: {marketplace_type}")
        
        # Get product from specific marketplace
        product = await marketplace_manager.get_product_from_marketplace(
            shop_id=shop_id,
            product_id=product_id,
            marketplace_type=mp_type
        )
        
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        return {
            "success": True,
            "data": product,
            "marketplace": marketplace_type
        }
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error getting product: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting product: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/categories/all/{shop_id}")
async def get_all_categories(
    shop_id: str = Path(..., description="Shop ID"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types")
):
    """
    Get product categories dari semua enabled marketplace
    
    **Contoh Usage:**
    ```bash
    GET /unified/products/categories/all/SHOP123
    GET /unified/products/categories/all/SHOP123?marketplace_filter=tiktok_shop,shopee
    ```
    """
    try:
        # Parse marketplace filter
        marketplace_types = None
        if marketplace_filter:
            marketplace_names = [name.strip() for name in marketplace_filter.split(",")]
            marketplace_types = []
            for name in marketplace_names:
                try:
                    marketplace_type = MarketplaceType(name)
                    marketplace_types.append(marketplace_type)
                except ValueError:
                    logger.warning(f"Unknown marketplace type: {name}")
        
        # Get enabled marketplaces for shop
        enabled_marketplaces = marketplace_manager.get_enabled_marketplaces(shop_id)
        
        if marketplace_types:
            enabled_marketplaces = [mp for mp in enabled_marketplaces if mp in marketplace_types]
        
        # Get categories from all enabled marketplaces
        categories_by_marketplace = {}
        
        for marketplace_type in enabled_marketplaces:
            client = marketplace_manager.get_client(marketplace_type)
            if client:
                try:
                    categories = await client.get_product_categories(shop_id)
                    categories_by_marketplace[marketplace_type.value] = categories
                except Exception as e:
                    logger.error(f"Error getting categories from {marketplace_type.value}: {e}")
                    categories_by_marketplace[marketplace_type.value] = []
        
        return {
            "success": True,
            "data": categories_by_marketplace,
            "marketplaces": list(categories_by_marketplace.keys())
        }
        
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/compare/{shop_id}")
async def compare_product_across_marketplaces(
    shop_id: str = Path(..., description="Shop ID"),
    sku: Optional[str] = Query(None, description="SKU to compare"),
    name: Optional[str] = Query(None, description="Product name to compare")
):
    """
    Compare product yang sama di berbagai marketplace berdasarkan SKU atau nama
    
    **Contoh Usage:**
    ```bash
    GET /unified/products/compare/SHOP123?sku=IPH15-128GB
    GET /unified/products/compare/SHOP123?name=iPhone%2015%20128GB
    ```
    
    **Response akan menunjukkan produk yang sama di berbagai marketplace dengan perbandingan:**
    - Harga
    - Stock
    - Status
    - Rating/Review (jika ada)
    """
    try:
        if not sku and not name:
            raise HTTPException(status_code=400, detail="Either SKU or product name must be provided")
        
        # Get all products from all marketplaces
        products_by_marketplace = await marketplace_manager.get_all_products(
            shop_id=shop_id,
            page=1,
            page_size=1000  # Get more products for comparison
        )
        
        # Find matching products
        matching_products = {}
        
        for marketplace, products in products_by_marketplace.items():
            for product in products:
                is_match = False
                
                if sku and product.sku and sku.lower() in product.sku.lower():
                    is_match = True
                elif name and product.name and name.lower() in product.name.lower():
                    is_match = True
                
                if is_match:
                    if marketplace not in matching_products:
                        matching_products[marketplace] = []
                    matching_products[marketplace].append(product)
        
        # Generate comparison summary
        comparison_summary = {
            "search_criteria": {"sku": sku, "name": name},
            "found_in_marketplaces": list(matching_products.keys()),
            "total_variants": sum(len(products) for products in matching_products.values())
        }
        
        if matching_products:
            all_prices = [p.price for products in matching_products.values() for p in products]
            comparison_summary["price_comparison"] = {
                "lowest": min(all_prices),
                "highest": max(all_prices),
                "average": sum(all_prices) / len(all_prices)
            }
        
        return {
            "success": True,
            "data": matching_products,
            "summary": comparison_summary
        }
        
    except Exception as e:
        logger.error(f"Error comparing products: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/stats/{shop_id}")
async def get_product_statistics(
    shop_id: str = Path(..., description="Shop ID")
):
    """
    Get statistik lengkap produk dari semua marketplace
    
    **Response Example:**
    ```json
    {
        "success": true,
        "data": {
            "total_products": 150,
            "by_marketplace": {
                "tiktok_shop": {"total": 75, "active": 70, "inactive": 5},
                "shopee": {"total": 50, "active": 45, "inactive": 5},
                "lazada": {"total": 25, "active": 20, "inactive": 5}
            },
            "price_statistics": {
                "overall": {"min": 10000, "max": 5000000, "avg": 250000},
                "by_marketplace": {...}
            },
            "category_distribution": {
                "Electronics": 50,
                "Fashion": 30,
                "Home & Garden": 20
            }
        }
    }
    ```
    """
    try:
        # Get all products
        products_by_marketplace = await marketplace_manager.get_all_products(
            shop_id=shop_id,
            page=1,
            page_size=1000  # Get all products for statistics
        )
        
        # Generate comprehensive statistics
        stats = {
            "total_products": 0,
            "by_marketplace": {},
            "price_statistics": {"overall": {}, "by_marketplace": {}},
            "category_distribution": {},
            "status_distribution": {},
            "currency_distribution": {}
        }
        
        all_prices = []
        category_counts = {}
        status_counts = {}
        currency_counts = {}
        
        for marketplace, products in products_by_marketplace.items():
            marketplace_stats = {
                "total": len(products),
                "active": len([p for p in products if p.is_available]),
                "inactive": len([p for p in products if not p.is_available])
            }
            
            marketplace_prices = [p.price for p in products if p.price > 0]
            if marketplace_prices:
                marketplace_stats["price_stats"] = {
                    "min": min(marketplace_prices),
                    "max": max(marketplace_prices),
                    "avg": sum(marketplace_prices) / len(marketplace_prices)
                }
                all_prices.extend(marketplace_prices)
            
            stats["by_marketplace"][marketplace] = marketplace_stats
            stats["total_products"] += len(products)
            
            # Count categories, statuses, currencies
            for product in products:
                if product.category_name:
                    category_counts[product.category_name] = category_counts.get(product.category_name, 0) + 1
                
                status_counts[product.status] = status_counts.get(product.status, 0) + 1
                currency_counts[product.currency] = currency_counts.get(product.currency, 0) + 1
        
        # Overall price statistics
        if all_prices:
            stats["price_statistics"]["overall"] = {
                "min": min(all_prices),
                "max": max(all_prices),
                "avg": sum(all_prices) / len(all_prices)
            }
        
        stats["category_distribution"] = category_counts
        stats["status_distribution"] = status_counts
        stats["currency_distribution"] = currency_counts
        
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting product statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")