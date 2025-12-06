from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from datetime import datetime, timedelta
from app.models.schemas import Order, OrderItem, OrderListResponse, ErrorResponse
from app.services.tiktok_client import tiktok_client
from app.storage.storage import token_storage
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/list/{shop_id}", response_model=OrderListResponse)
async def get_orders(
    shop_id: str,
    page_size: int = Query(20, ge=1, le=100, description="Number of orders per page"),
    page_token: Optional[str] = Query(None, description="Page token for pagination"),
    order_status: Optional[str] = Query(None, description="Order status filter"),
    days_back: int = Query(30, ge=1, le=90, description="Number of days back to search")
):
    """
    Get order list for a shop.
    
    Args:
        shop_id: TikTok Shop ID
        page_size: Number of orders per page (1-100)
        page_token: Page token for pagination
        order_status: Order status filter
        days_back: Number of days back to search (1-90)
    
    Returns:
        Paginated list of orders
    """
    try:
        # Check if shop has valid tokens
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        # Get tokens
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Calculate time range
        now = datetime.now()
        start_time = now - timedelta(days=days_back)
        
        # Convert to timestamp
        create_time_from = int(start_time.timestamp())
        create_time_to = int(now.timestamp())
        
        # Get orders from TikTok Shop API
        response = await tiktok_client.get_orders(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            page_size=page_size,
            page_token=page_token,
            order_status=order_status,
            create_time_from=create_time_from,
            create_time_to=create_time_to
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Transform response to our model
        data = response.get("data", {})
        orders_data = data.get("orders", [])
        orders = []
        
        for order_data in orders_data:
            # Transform order items
            order_items = []
            for item_data in order_data.get("order_lines", []):
                item = OrderItem(
                    product_id=item_data["product_id"],
                    product_name=item_data["product_name"],
                    quantity=int(item_data["quantity"]),
                    price=float(item_data["sale_price"]),
                    total_amount=float(item_data["quantity"]) * float(item_data["sale_price"])
                )
                order_items.append(item)
            
            # Transform order
            order = Order(
                order_id=order_data["order_id"],
                order_status=order_data["order_status"],
                total_amount=float(order_data["total_amount"]),
                currency=order_data.get("currency", "USD"),
                buyer_name=order_data.get("recipient_address", {}).get("name"),
                buyer_email=order_data.get("buyer_email"),
                shipping_address=order_data.get("recipient_address"),
                items=order_items,
                created_time=datetime.fromtimestamp(order_data["create_time"]),
                updated_time=datetime.fromtimestamp(order_data["update_time"]) if order_data.get("update_time") else None
            )
            orders.append(order)
        
        return OrderListResponse(
            orders=orders,
            total_count=data.get("total_count", 0),
            has_more=data.get("has_more", False)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get orders error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get orders")


@router.get("/{shop_id}/{order_id}", response_model=Order)
async def get_order_detail(shop_id: str, order_id: str):
    """
    Get detailed information for a specific order.
    
    Args:
        shop_id: TikTok Shop ID
        order_id: Order ID
    
    Returns:
        Order details
    """
    try:
        # Check if shop has valid tokens
        if await token_storage.is_token_expired(shop_id):
            raise HTTPException(status_code=401, detail="Shop not authenticated or token expired")
        
        # Get tokens
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=401, detail="Shop not authenticated")
        
        # Get order details from TikTok Shop API
        response = await tiktok_client.get_order_detail(
            access_token=tokens["access_token"],
            shop_id=shop_id,
            order_id=order_id
        )
        
        if response.get("code") != 0:
            logger.error(f"TikTok API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Transform response to our model
        order_data = response.get("data", {})
        
        if not order_data:
            raise HTTPException(status_code=404, detail="Order not found")
        
        # Transform order items
        order_items = []
        for item_data in order_data.get("order_lines", []):
            item = OrderItem(
                product_id=item_data["product_id"],
                product_name=item_data["product_name"],
                quantity=int(item_data["quantity"]),
                price=float(item_data["sale_price"]),
                total_amount=float(item_data["quantity"]) * float(item_data["sale_price"])
            )
            order_items.append(item)
        
        # Transform order
        order = Order(
            order_id=order_data["order_id"],
            order_status=order_data["order_status"],
            total_amount=float(order_data["total_amount"]),
            currency=order_data.get("currency", "USD"),
            buyer_name=order_data.get("recipient_address", {}).get("name"),
            buyer_email=order_data.get("buyer_email"),
            shipping_address=order_data.get("recipient_address"),
            items=order_items,
            created_time=datetime.fromtimestamp(order_data["create_time"]),
            updated_time=datetime.fromtimestamp(order_data["update_time"]) if order_data.get("update_time") else None
        )
        
        return order
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get order detail error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get order details")


@router.get("/status/{shop_id}/{order_id}")
async def get_order_status(shop_id: str, order_id: str):
    """
    Get order status information (quick check without full order details).
    
    Args:
        shop_id: TikTok Shop ID
        order_id: Order ID
    
    Returns:
        Order status information
    """
    try:
        order = await get_order_detail(shop_id, order_id)
        
        return {
            "order_id": order.order_id,
            "order_status": order.order_status,
            "total_amount": order.total_amount,
            "currency": order.currency,
            "created_time": order.created_time,
            "updated_time": order.updated_time
        }
        
    except Exception as e:
        logger.error(f"Get order status error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get order status")


@router.get("/search/{shop_id}")
async def search_orders(
    shop_id: str,
    buyer_name: Optional[str] = Query(None, description="Buyer name to search"),
    order_status: Optional[str] = Query(None, description="Order status filter"),
    page_size: int = Query(20, ge=1, le=100, description="Number of orders per page"),
    days_back: int = Query(30, ge=1, le=90, description="Number of days back to search")
):
    """
    Search orders by buyer name or other criteria.
    
    Note: This is a simplified search that gets orders and filters locally.
    In production, you might want to use more sophisticated search methods.
    """
    try:
        # Get orders with the specified filters
        orders_response = await get_orders(
            shop_id=shop_id,
            page_size=page_size,
            order_status=order_status,
            days_back=days_back
        )
        
        # Filter by buyer name if provided
        if buyer_name:
            filtered_orders = [
                order for order in orders_response.orders
                if order.buyer_name and buyer_name.lower() in order.buyer_name.lower()
            ]
        else:
            filtered_orders = orders_response.orders
        
        return OrderListResponse(
            orders=filtered_orders,
            total_count=len(filtered_orders),
            has_more=False  # Since we're filtering locally
        )
        
    except Exception as e:
        logger.error(f"Search orders error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to search orders")


@router.get("/stats/{shop_id}")
async def get_order_statistics(
    shop_id: str,
    days_back: int = Query(30, ge=1, le=90, description="Number of days back for statistics")
):
    """
    Get order statistics for a shop.
    
    Args:
        shop_id: TikTok Shop ID
        days_back: Number of days back for statistics
    
    Returns:
        Order statistics including count by status, total revenue, etc.
    """
    try:
        # Get all orders for the period
        orders_response = await get_orders(
            shop_id=shop_id,
            page_size=100,  # Get more orders for statistics
            days_back=days_back
        )
        
        orders = orders_response.orders
        
        # Calculate statistics
        total_orders = len(orders)
        total_revenue = sum(order.total_amount for order in orders)
        
        # Count by status
        status_counts = {}
        for order in orders:
            status = order.order_status
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Average order value
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        
        return {
            "shop_id": shop_id,
            "period_days": days_back,
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "average_order_value": avg_order_value,
            "status_breakdown": status_counts,
            "currency": orders[0].currency if orders else "USD"
        }
        
    except Exception as e:
        logger.error(f"Get order statistics error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get order statistics")