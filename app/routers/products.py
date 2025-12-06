from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from app.models.schemas import ProductCategory, Product, ProductListResponse, ErrorResponse
from app.services.tiktok_client import tiktok_client
from app.storage.storage import token_storage
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/categories/{shop_id}", response_model=List[ProductCategory])
async def get_product_categories(
    shop_id: str,
    locale: str = Query("en-US", description="Language locale for category names")
):
    """
    Get product categories for a shop.
    
    Args:
        shop_id: TikTok Shop ID
        locale: Language locale (default: en-US)
    
    Returns:
        List of product categories
    """
    try:
        # Check if shop has valid tokens
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        # Get tokens
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Get categories from TikTok Shop API
        response = await tiktok_client.get_categories(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            locale=locale
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Transform response to our model
        categories_data = response.get("data", {}).get("categories", [])
        categories = []
        
        for cat_data in categories_data:
            category = ProductCategory(
                category_id=cat_data["category_id"],
                category_name=cat_data["category_name"],
                parent_category_id=cat_data.get("parent_category_id"),
                level=cat_data.get("level", 0)
            )
            categories.append(category)
        
        return categories
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get categories error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get product categories")


@router.get("/list/{shop_id}", response_model=ProductListResponse)
async def get_products(
    shop_id: str,
    page_size: int = Query(20, ge=1, le=100, description="Number of products per page"),
    page_token: Optional[str] = Query(None, description="Page token for pagination"),
    search_status: Optional[str] = Query(None, description="Product status filter")
):
    """
    Get product list for a shop.
    
    Args:
        shop_id: TikTok Shop ID
        page_size: Number of products per page (1-100)
        page_token: Page token for pagination
        search_status: Product status filter
    
    Returns:
        Paginated list of products
    """
    try:
        # Check if shop has valid tokens
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        # Get tokens
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Get products from TikTok Shop API
        response = await tiktok_client.get_products(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            page_size=page_size,
            page_token=page_token,
            search_status=search_status
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Transform response to our model
        data = response.get("data", {})
        products_data = data.get("products", [])
        products = []
        
        for prod_data in products_data:
            product = Product(
                product_id=prod_data["product_id"],
                product_name=prod_data["product_name"],
                description=prod_data.get("description"),
                category_id=prod_data.get("category_id", ""),
                price=float(prod_data.get("price", 0)),
                stock_quantity=int(prod_data.get("stock_quantity", 0)),
                status=prod_data.get("status", "unknown"),
                created_time=prod_data.get("created_time"),
                updated_time=prod_data.get("updated_time")
            )
            products.append(product)
        
        return ProductListResponse(
            products=products,
            total_count=data.get("total_count", 0),
            has_more=data.get("has_more", False)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get products error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get products")


@router.get("/{shop_id}/{product_id}", response_model=Product)
async def get_product_detail(shop_id: str, product_id: str):
    """
    Get detailed information for a specific product.
    
    Args:
        shop_id: TikTok Shop ID
        product_id: Product ID
    
    Returns:
        Product details
    """
    try:
        # Check if shop has valid tokens
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        # Get tokens
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Get product details from TikTok Shop API
        response = await tiktok_client.get_product_detail(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            product_id=product_id
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Transform response to our model
        prod_data = response.get("data", {})
        
        if not prod_data:
            raise HTTPException(status_code=404, detail="Product not found")
        
        product = Product(
            product_id=prod_data["product_id"],
            product_name=prod_data["product_name"],
            description=prod_data.get("description"),
            category_id=prod_data.get("category_id", ""),
            price=float(prod_data.get("price", 0)),
            stock_quantity=int(prod_data.get("stock_quantity", 0)),
            status=prod_data.get("status", "unknown"),
            created_time=prod_data.get("created_time"),
            updated_time=prod_data.get("updated_time")
        )
        
        return product
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get product detail error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get product details")


@router.get("/search/{shop_id}")
async def search_products(
    shop_id: str,
    query: str = Query(..., description="Search query"),
    page_size: int = Query(20, ge=1, le=100, description="Number of products per page"),
    page_token: Optional[str] = Query(None, description="Page token for pagination")
):
    """
    Search products by name or description.
    
    Note: This is a simplified search. In production, you might want to use
    TikTok Shop's dedicated search endpoints or implement local search.
    """
    try:
        # For now, get all products and filter locally
        # In production, use TikTok Shop's search API if available
        response = await get_products(
            shop_id=shop_id,
            page_size=page_size,
            page_token=page_token
        )
        
        # Filter products by query
        filtered_products = [
            product for product in response.products
            if query.lower() in product.product_name.lower() or
               (product.description and query.lower() in product.description.lower())
        ]
        
        return ProductListResponse(
            products=filtered_products,
            total_count=len(filtered_products),
            has_more=False  # Since we're filtering locally
        )
        
    except Exception as e:
        logger.error(f"Search products error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to search products")