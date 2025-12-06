"""
Unified Orders Router - Mengelola pesanan dari multiple marketplace
"""
from fastapi import APIRouter, HTTPException, Query, Path
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime, timedelta

from app.services.marketplace.manager import marketplace_manager
from app.services.marketplace.base import MarketplaceType, MarketplaceException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/unified/orders", tags=["Unified Orders"])


class OrderResponse(BaseModel):
    """Response model untuk unified orders"""
    success: bool
    data: Dict[str, Any]
    total_count: int
    marketplaces: List[str]
    summary: Optional[Dict[str, Any]] = None


class OrderSearchRequest(BaseModel):
    """Request model untuk order search"""
    status_filter: Optional[str] = None
    date_from: Optional[str] = None  # ISO format
    date_to: Optional[str] = None    # ISO format
    marketplace_filter: Optional[List[str]] = None
    page: int = 1
    page_size: int = 20


@router.get("/all/{shop_id}", response_model=OrderResponse)
async def get_all_orders(
    shop_id: str = Path(..., description="Shop ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Orders per page"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types"),
    status_filter: Optional[str] = Query(None, description="Order status filter"),
    days_back: int = Query(7, ge=1, le=30, description="Number of days to look back")
):
    """
    Get orders dari semua enabled marketplace untuk shop
    
    **Status Filter Options:**
    - pending
    - processing  
    - shipped
    - delivered
    - cancelled
    - refunded
    
    **Contoh Usage:**
    ```bash
    # Semua marketplace, 7 hari terakhir
    GET /unified/orders/all/SHOP123
    
    # Hanya TikTok Shop dan Shopee, status shipped
    GET /unified/orders/all/SHOP123?marketplace_filter=tiktok_shop,shopee&status_filter=shipped
    
    # 30 hari terakhir, semua status
    GET /unified/orders/all/SHOP123?days_back=30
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
        
        # Add date range filter
        date_to = datetime.now()
        date_from = date_to - timedelta(days=days_back)
        filters["created_after"] = date_from.isoformat()
        filters["created_before"] = date_to.isoformat()
        
        # Get orders from all marketplaces
        orders_by_marketplace = await marketplace_manager.get_all_orders(
            shop_id=shop_id,
            page=page,
            page_size=page_size,
            marketplace_filter=marketplace_types,
            filters=filters if filters else None
        )
        
        # Generate summary statistics
        summary = _generate_order_summary(orders_by_marketplace)
        
        return OrderResponse(
            success=True,
            data=orders_by_marketplace,
            total_count=summary["total_orders"],
            marketplaces=list(orders_by_marketplace.keys()),
            summary=summary
        )
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error getting orders: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting all orders: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/search/{shop_id}", response_model=OrderResponse)
async def search_orders(
    shop_id: str = Path(..., description="Shop ID"),
    request: OrderSearchRequest = ...
):
    """
    Advanced search orders dengan multiple filters
    
    **Request Body Example:**
    ```json
    {
        "status_filter": "shipped",
        "date_from": "2024-01-01T00:00:00Z",
        "date_to": "2024-01-31T23:59:59Z",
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
        "total_count": 45,
        "marketplaces": ["tiktok_shop", "shopee"],
        "summary": {
            "total_orders": 45,
            "total_amount": 25750000,
            "by_marketplace": {
                "tiktok_shop": {"count": 30, "amount": 18500000},
                "shopee": {"count": 15, "amount": 7250000}
            },
            "by_status": {
                "shipped": 45
            }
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
        
        # Prepare filters
        filters = {}
        if request.status_filter:
            filters["status"] = request.status_filter
        if request.date_from:
            filters["created_after"] = request.date_from
        if request.date_to:
            filters["created_before"] = request.date_to
        
        # Get orders from all marketplaces
        orders_by_marketplace = await marketplace_manager.get_all_orders(
            shop_id=shop_id,
            page=request.page,
            page_size=request.page_size,
            marketplace_filter=marketplace_types,
            filters=filters if filters else None
        )
        
        # Generate summary statistics
        summary = _generate_order_summary(orders_by_marketplace)
        
        return OrderResponse(
            success=True,
            data=orders_by_marketplace,
            total_count=summary["total_orders"],
            marketplaces=list(orders_by_marketplace.keys()),
            summary=summary
        )
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error searching orders: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error searching orders: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{shop_id}/{marketplace_type}/{order_id}")
async def get_order_from_marketplace(
    shop_id: str = Path(..., description="Shop ID"),
    marketplace_type: str = Path(..., description="Marketplace type"),
    order_id: str = Path(..., description="Order ID")
):
    """
    Get specific order dari marketplace tertentu
    
    **Contoh Usage:**
    ```bash
    GET /unified/orders/SHOP123/tiktok_shop/ORD456789
    GET /unified/orders/SHOP123/shopee/240115A1B2C3D4
    GET /unified/orders/SHOP123/lazada/987654321012345
    ```
    """
    try:
        # Validate marketplace type
        try:
            mp_type = MarketplaceType(marketplace_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid marketplace type: {marketplace_type}")
        
        # Get order from specific marketplace
        order = await marketplace_manager.get_order_from_marketplace(
            shop_id=shop_id,
            order_id=order_id,
            marketplace_type=mp_type
        )
        
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        
        return {
            "success": True,
            "data": order,
            "marketplace": marketplace_type
        }
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error getting order: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting order: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/analytics/{shop_id}")
async def get_order_analytics(
    shop_id: str = Path(..., description="Shop ID"),
    days_back: int = Query(30, ge=1, le=365, description="Number of days for analytics"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types")
):
    """
    Get analytics lengkap untuk orders dari semua marketplace
    
    **Analytics yang disediakan:**
    - Total orders dan revenue per marketplace
    - Trend harian/mingguan  
    - Top products yang paling laris
    - Distribution status orders
    - Average order value
    - Customer repeat rate
    
    **Contoh Usage:**
    ```bash
    # Analytics 30 hari terakhir, semua marketplace  
    GET /unified/orders/analytics/SHOP123
    
    # Analytics 90 hari terakhir, hanya TikTok Shop dan Shopee
    GET /unified/orders/analytics/SHOP123?days_back=90&marketplace_filter=tiktok_shop,shopee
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
        
        # Get orders for analytics period
        date_to = datetime.now()
        date_from = date_to - timedelta(days=days_back)
        
        filters = {
            "created_after": date_from.isoformat(),
            "created_before": date_to.isoformat()
        }
        
        # Get all orders from the period
        orders_by_marketplace = await marketplace_manager.get_all_orders(
            shop_id=shop_id,
            page=1,
            page_size=1000,  # Get more orders for analytics
            marketplace_filter=marketplace_types,
            filters=filters
        )
        
        # Generate comprehensive analytics
        analytics = _generate_order_analytics(orders_by_marketplace, days_back)
        
        return {
            "success": True,
            "data": analytics,
            "period": {
                "days_back": days_back,
                "date_from": date_from.isoformat(),
                "date_to": date_to.isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting order analytics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/reconciliation/{shop_id}")
async def order_reconciliation(
    shop_id: str = Path(..., description="Shop ID"),
    date: str = Query(..., description="Date to reconcile (YYYY-MM-DD)"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types")
):
    """
    Reconciliation orders untuk tanggal tertentu
    Berguna untuk mencocokkan data orders dengan sistem akuntansi
    
    **Contoh Usage:**
    ```bash
    GET /unified/orders/reconciliation/SHOP123?date=2024-01-15
    GET /unified/orders/reconciliation/SHOP123?date=2024-01-15&marketplace_filter=tiktok_shop,shopee
    ```
    
    **Response Example:**
    ```json
    {
        "success": true,
        "data": {
            "date": "2024-01-15",
            "summary": {
                "total_orders": 25,
                "total_amount": 12500000,
                "by_status": {
                    "completed": {"count": 20, "amount": 11000000},
                    "cancelled": {"count": 3, "amount": 1200000},
                    "refunded": {"count": 2, "amount": 300000}
                }
            },
            "by_marketplace": {...},
            "discrepancies": []
        }
    }
    ```
    """
    try:
        # Parse date
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
        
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
        
        # Set date range for the specific date
        date_from = target_date
        date_to = target_date.replace(hour=23, minute=59, second=59)
        
        filters = {
            "created_after": date_from.isoformat(),
            "created_before": date_to.isoformat()
        }
        
        # Get all orders for the date
        orders_by_marketplace = await marketplace_manager.get_all_orders(
            shop_id=shop_id,
            page=1,
            page_size=1000,  # Get all orders for reconciliation
            marketplace_filter=marketplace_types,
            filters=filters
        )
        
        # Generate reconciliation report
        reconciliation = _generate_reconciliation_report(orders_by_marketplace, date)
        
        return {
            "success": True,
            "data": reconciliation
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating reconciliation report: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/export/{shop_id}")
async def export_orders(
    shop_id: str = Path(..., description="Shop ID"),
    format: str = Query("json", regex="^(json|csv)$", description="Export format"),
    days_back: int = Query(7, ge=1, le=30, description="Number of days to export"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types")
):
    """
    Export orders data dalam format JSON atau CSV
    
    **Contoh Usage:**
    ```bash
    # Export JSON 7 hari terakhir
    GET /unified/orders/export/SHOP123?format=json
    
    # Export CSV 30 hari terakhir, hanya TikTok Shop
    GET /unified/orders/export/SHOP123?format=csv&days_back=30&marketplace_filter=tiktok_shop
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
        
        # Get orders for export period
        date_to = datetime.now()
        date_from = date_to - timedelta(days=days_back)
        
        filters = {
            "created_after": date_from.isoformat(),
            "created_before": date_to.isoformat()
        }
        
        # Get all orders
        orders_by_marketplace = await marketplace_manager.get_all_orders(
            shop_id=shop_id,
            page=1,
            page_size=2000,  # Get many orders for export
            marketplace_filter=marketplace_types,
            filters=filters
        )
        
        if format == "json":
            return {
                "success": True,
                "data": orders_by_marketplace,
                "export_info": {
                    "format": "json",
                    "period": f"{days_back} days",
                    "date_from": date_from.isoformat(),
                    "date_to": date_to.isoformat(),
                    "total_orders": sum(len(orders) for orders in orders_by_marketplace.values())
                }
            }
        elif format == "csv":
            # Convert to CSV format (simplified)
            csv_data = []
            for marketplace, orders in orders_by_marketplace.items():
                for order in orders:
                    csv_data.append({
                        "marketplace": marketplace,
                        "order_id": order.marketplace_order_id,
                        "status": order.order_status,
                        "total_amount": order.total_amount,
                        "currency": order.currency,
                        "buyer_name": order.buyer_name,
                        "created_at": order.created_at.isoformat() if order.created_at else "",
                        "items_count": len(order.items)
                    })
            
            return {
                "success": True,
                "data": csv_data,
                "export_info": {
                    "format": "csv",
                    "period": f"{days_back} days",
                    "total_orders": len(csv_data)
                }
            }
        
    except Exception as e:
        logger.error(f"Error exporting orders: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


def _generate_order_summary(orders_by_marketplace: Dict[str, List]) -> Dict[str, Any]:
    """Generate summary statistics untuk orders"""
    total_orders = sum(len(orders) for orders in orders_by_marketplace.values())
    total_amount = 0
    
    summary = {
        "total_orders": total_orders,
        "total_amount": 0,
        "by_marketplace": {},
        "by_status": {},
        "by_currency": {}
    }
    
    status_counts = {}
    currency_amounts = {}
    
    for marketplace, orders in orders_by_marketplace.items():
        marketplace_amount = sum(order.total_amount for order in orders)
        total_amount += marketplace_amount
        
        summary["by_marketplace"][marketplace] = {
            "count": len(orders),
            "amount": marketplace_amount,
            "avg_order_value": marketplace_amount / len(orders) if orders else 0
        }
        
        for order in orders:
            # Count by status
            status = order.order_status
            if status not in status_counts:
                status_counts[status] = {"count": 0, "amount": 0}
            status_counts[status]["count"] += 1
            status_counts[status]["amount"] += order.total_amount
            
            # Count by currency
            currency = order.currency
            if currency not in currency_amounts:
                currency_amounts[currency] = 0
            currency_amounts[currency] += order.total_amount
    
    summary["total_amount"] = total_amount
    summary["by_status"] = status_counts
    summary["by_currency"] = currency_amounts
    summary["avg_order_value"] = total_amount / total_orders if total_orders > 0 else 0
    
    return summary


def _generate_order_analytics(orders_by_marketplace: Dict[str, List], days_back: int) -> Dict[str, Any]:
    """Generate comprehensive analytics untuk orders"""
    summary = _generate_order_summary(orders_by_marketplace)
    
    analytics = {
        "summary": summary,
        "trends": {},
        "top_products": {},
        "performance_metrics": {}
    }
    
    # Calculate daily trends (simplified)
    daily_stats = {}
    all_orders = []
    for orders in orders_by_marketplace.values():
        all_orders.extend(orders)
    
    for order in all_orders:
        if order.created_at:
            date_key = order.created_at.strftime("%Y-%m-%d")
            if date_key not in daily_stats:
                daily_stats[date_key] = {"count": 0, "amount": 0}
            daily_stats[date_key]["count"] += 1
            daily_stats[date_key]["amount"] += order.total_amount
    
    analytics["trends"]["daily"] = daily_stats
    
    # Top products by sales
    product_stats = {}
    for orders in orders_by_marketplace.values():
        for order in orders:
            for item in order.items:
                product_name = item.get("name", "Unknown")
                if product_name not in product_stats:
                    product_stats[product_name] = {"quantity": 0, "revenue": 0}
                product_stats[product_name]["quantity"] += item.get("quantity", 0)
                product_stats[product_name]["revenue"] += item.get("price", 0) * item.get("quantity", 0)
    
    # Sort by revenue
    top_products = sorted(product_stats.items(), key=lambda x: x[1]["revenue"], reverse=True)[:10]
    analytics["top_products"] = dict(top_products)
    
    # Performance metrics
    analytics["performance_metrics"] = {
        "orders_per_day": summary["total_orders"] / days_back if days_back > 0 else 0,
        "revenue_per_day": summary["total_amount"] / days_back if days_back > 0 else 0,
        "marketplace_diversity": len(orders_by_marketplace),
        "avg_order_value": summary["avg_order_value"]
    }
    
    return analytics


def _generate_reconciliation_report(orders_by_marketplace: Dict[str, List], date: str) -> Dict[str, Any]:
    """Generate reconciliation report untuk specific date"""
    summary = _generate_order_summary(orders_by_marketplace)
    
    reconciliation = {
        "date": date,
        "summary": summary,
        "by_marketplace": {},
        "discrepancies": [],
        "recommendations": []
    }
    
    # Detailed breakdown by marketplace
    for marketplace, orders in orders_by_marketplace.items():
        marketplace_data = {
            "total_orders": len(orders),
            "orders": []
        }
        
        for order in orders:
            marketplace_data["orders"].append({
                "order_id": order.marketplace_order_id,
                "status": order.order_status,
                "amount": order.total_amount,
                "currency": order.currency,
                "created_at": order.created_at.isoformat() if order.created_at else None
            })
        
        reconciliation["by_marketplace"][marketplace] = marketplace_data
    
    # Add recommendations
    if summary["total_orders"] == 0:
        reconciliation["recommendations"].append("No orders found for this date. Verify marketplace connections.")
    
    if len(orders_by_marketplace) == 1:
        reconciliation["recommendations"].append("Consider enabling more marketplaces to diversify sales channels.")
    
    return reconciliation