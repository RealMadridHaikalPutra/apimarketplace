"""
Unified Chat Router - Mengelola komunikasi customer dari multiple marketplace
"""
from fastapi import APIRouter, HTTPException, Query, Path
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime, timedelta

from app.services.marketplace.manager import marketplace_manager
from app.services.marketplace.base import MarketplaceType, MarketplaceException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/unified/chat", tags=["Unified Chat"])


class ChatResponse(BaseModel):
    """Response model untuk unified chat"""
    success: bool
    data: Dict[str, Any]
    total_count: int
    marketplaces: List[str]
    summary: Optional[Dict[str, Any]] = None


class SendMessageRequest(BaseModel):
    """Request model untuk sending message"""
    message: str
    message_type: str = "text"  # text, image, file
    attachment_url: Optional[str] = None


class ChatSearchRequest(BaseModel):
    """Request model untuk chat search"""
    keyword: Optional[str] = None
    unread_only: bool = False
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    marketplace_filter: Optional[List[str]] = None
    page: int = 1
    page_size: int = 20


@router.get("/conversations/{shop_id}", response_model=ChatResponse)
async def get_all_conversations(
    shop_id: str = Path(..., description="Shop ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Conversations per page"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types"),
    unread_only: bool = Query(False, description="Show only unread conversations"),
    sort_by: str = Query("latest", regex="^(latest|oldest|unread_first)$", description="Sort order")
):
    """
    Get conversations dari semua marketplace
    
    **Sort Options:**
    - latest: Urutkan dari pesan terbaru
    - oldest: Urutkan dari pesan terlama  
    - unread_first: Prioritaskan yang belum dibaca
    
    **Contoh Usage:**
    ```bash
    # Semua conversations dari semua marketplace
    GET /unified/chat/conversations/SHOP123
    
    # Hanya yang unread dari TikTok Shop dan Shopee
    GET /unified/chat/conversations/SHOP123?unread_only=true&marketplace_filter=tiktok_shop,shopee
    
    # Urutkan unread first
    GET /unified/chat/conversations/SHOP123?sort_by=unread_first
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
        if unread_only:
            filters["unread_only"] = True
        if sort_by:
            filters["sort_by"] = sort_by
        
        # Get conversations from all marketplaces
        conversations_by_marketplace = await marketplace_manager.get_all_chat_conversations(
            shop_id=shop_id,
            page=page,
            page_size=page_size,
            marketplace_filter=marketplace_types,
            filters=filters if filters else None
        )
        
        # Generate summary statistics
        summary = _generate_chat_summary(conversations_by_marketplace)
        
        return ChatResponse(
            success=True,
            data=conversations_by_marketplace,
            total_count=summary["total_conversations"],
            marketplaces=list(conversations_by_marketplace.keys()),
            summary=summary
        )
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error getting conversations: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting all conversations: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/search/{shop_id}", response_model=ChatResponse)
async def search_conversations(
    shop_id: str = Path(..., description="Shop ID"),
    request: ChatSearchRequest = ...
):
    """
    Advanced search conversations dengan multiple filters
    
    **Request Body Example:**
    ```json
    {
        "keyword": "refund",
        "unread_only": true,
        "date_from": "2024-01-01T00:00:00Z",
        "date_to": "2024-01-31T23:59:59Z",
        "marketplace_filter": ["tiktok_shop", "shopee"],
        "page": 1,
        "page_size": 20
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
        if request.keyword:
            filters["keyword"] = request.keyword
        if request.unread_only:
            filters["unread_only"] = True
        if request.date_from:
            filters["date_from"] = request.date_from
        if request.date_to:
            filters["date_to"] = request.date_to
        
        # Search conversations
        conversations_by_marketplace = await marketplace_manager.search_chat_conversations(
            shop_id=shop_id,
            page=request.page,
            page_size=request.page_size,
            marketplace_filter=marketplace_types,
            filters=filters if filters else None
        )
        
        # Generate summary statistics
        summary = _generate_chat_summary(conversations_by_marketplace)
        
        return ChatResponse(
            success=True,
            data=conversations_by_marketplace,
            total_count=summary["total_conversations"],
            marketplaces=list(conversations_by_marketplace.keys()),
            summary=summary
        )
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error searching conversations: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error searching conversations: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/messages/{shop_id}/{marketplace_type}/{conversation_id}")
async def get_conversation_messages(
    shop_id: str = Path(..., description="Shop ID"),
    marketplace_type: str = Path(..., description="Marketplace type"),
    conversation_id: str = Path(..., description="Conversation ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=200, description="Messages per page")
):
    """
    Get messages dari conversation tertentu
    
    **Contoh Usage:**
    ```bash
    GET /unified/chat/messages/SHOP123/tiktok_shop/CONV456789
    GET /unified/chat/messages/SHOP123/shopee/conv_abc123def456
    GET /unified/chat/messages/SHOP123/lazada/987654321
    ```
    """
    try:
        # Validate marketplace type
        try:
            mp_type = MarketplaceType(marketplace_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid marketplace type: {marketplace_type}")
        
        # Get messages from specific conversation
        messages = await marketplace_manager.get_chat_messages(
            shop_id=shop_id,
            conversation_id=conversation_id,
            marketplace_type=mp_type,
            page=page,
            page_size=page_size
        )
        
        return {
            "success": True,
            "data": messages,
            "marketplace": marketplace_type,
            "conversation_id": conversation_id,
            "total_messages": len(messages) if messages else 0
        }
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error getting messages: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation messages: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/send/{shop_id}/{marketplace_type}/{conversation_id}")
async def send_message(
    shop_id: str = Path(..., description="Shop ID"),
    marketplace_type: str = Path(..., description="Marketplace type"),
    conversation_id: str = Path(..., description="Conversation ID"),
    request: SendMessageRequest = ...
):
    """
    Send message ke customer di marketplace tertentu
    
    **Request Body Example:**
    ```json
    {
        "message": "Terima kasih telah berbelanja di toko kami!",
        "message_type": "text"
    }
    ```
    
    **Untuk attachment:**
    ```json
    {
        "message": "Berikut bukti pengiriman order Anda",
        "message_type": "image",
        "attachment_url": "https://example.com/receipt.jpg"
    }
    ```
    """
    try:
        # Validate marketplace type
        try:
            mp_type = MarketplaceType(marketplace_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid marketplace type: {marketplace_type}")
        
        # Send message
        result = await marketplace_manager.send_chat_message(
            shop_id=shop_id,
            conversation_id=conversation_id,
            marketplace_type=mp_type,
            message=request.message,
            message_type=request.message_type,
            attachment_url=request.attachment_url
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Message sent successfully"
        }
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error sending message: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/mark-read/{shop_id}/{marketplace_type}/{conversation_id}")
async def mark_conversation_read(
    shop_id: str = Path(..., description="Shop ID"),
    marketplace_type: str = Path(..., description="Marketplace type"),
    conversation_id: str = Path(..., description="Conversation ID")
):
    """
    Mark conversation sebagai sudah dibaca
    
    **Contoh Usage:**
    ```bash
    POST /unified/chat/mark-read/SHOP123/tiktok_shop/CONV456789
    ```
    """
    try:
        # Validate marketplace type
        try:
            mp_type = MarketplaceType(marketplace_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid marketplace type: {marketplace_type}")
        
        # Mark as read
        result = await marketplace_manager.mark_chat_read(
            shop_id=shop_id,
            conversation_id=conversation_id,
            marketplace_type=mp_type
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Conversation marked as read"
        }
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error marking as read: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error marking conversation as read: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/unread-count/{shop_id}")
async def get_unread_count(
    shop_id: str = Path(..., description="Shop ID"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types")
):
    """
    Get jumlah pesan yang belum dibaca dari semua marketplace
    
    **Contoh Usage:**
    ```bash
    # Semua marketplace
    GET /unified/chat/unread-count/SHOP123
    
    # Hanya TikTok Shop dan Shopee
    GET /unified/chat/unread-count/SHOP123?marketplace_filter=tiktok_shop,shopee
    ```
    
    **Response Example:**
    ```json
    {
        "success": true,
        "data": {
            "total_unread": 15,
            "by_marketplace": {
                "tiktok_shop": 8,
                "shopee": 5,
                "lazada": 2
            }
        }
    }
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
        
        # Get unread count from all marketplaces
        unread_counts = await marketplace_manager.get_unread_chat_count(
            shop_id=shop_id,
            marketplace_filter=marketplace_types
        )
        
        total_unread = sum(unread_counts.values())
        
        return {
            "success": True,
            "data": {
                "total_unread": total_unread,
                "by_marketplace": unread_counts
            }
        }
        
    except MarketplaceException as e:
        logger.error(f"Marketplace error getting unread count: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting unread count: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/analytics/{shop_id}")
async def get_chat_analytics(
    shop_id: str = Path(..., description="Shop ID"),
    days_back: int = Query(30, ge=1, le=365, description="Number of days for analytics"),
    marketplace_filter: Optional[str] = Query(None, description="Comma-separated marketplace types")
):
    """
    Get analytics lengkap untuk chat dari semua marketplace
    
    **Analytics yang disediakan:**
    - Total conversations dan messages per marketplace
    - Response time analytics
    - Peak hours untuk customer inquiries  
    - Most common keywords/topics
    - Customer satisfaction metrics
    - Agent performance metrics
    
    **Contoh Usage:**
    ```bash
    # Analytics 30 hari terakhir
    GET /unified/chat/analytics/SHOP123
    
    # Analytics 90 hari terakhir, hanya TikTok Shop
    GET /unified/chat/analytics/SHOP123?days_back=90&marketplace_filter=tiktok_shop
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
        
        # Get chat analytics
        analytics = await marketplace_manager.get_chat_analytics(
            shop_id=shop_id,
            days_back=days_back,
            marketplace_filter=marketplace_types
        )
        
        return {
            "success": True,
            "data": analytics,
            "period": {
                "days_back": days_back,
                "date_from": (datetime.now() - timedelta(days=days_back)).isoformat(),
                "date_to": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting chat analytics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/bulk-reply/{shop_id}")
async def send_bulk_reply(
    shop_id: str = Path(..., description="Shop ID"),
    message: str = Query(..., description="Message to send"),
    conversation_ids: List[str] = ...,
    marketplace_filter: Optional[List[str]] = None
):
    """
    Send bulk reply ke multiple conversations
    Berguna untuk mengirim announcement atau promo ke banyak customer sekaligus
    
    **Request Body Example:**
    ```json
    {
        "message": "Selamat! Ada promo spesial untuk Anda hari ini. Diskon 20% untuk semua produk!",
        "conversation_ids": ["conv1", "conv2", "conv3"],
        "marketplace_filter": ["tiktok_shop", "shopee"]
    }
    ```
    """
    try:
        # Parse marketplace filter
        marketplace_types = None
        if marketplace_filter:
            marketplace_types = []
            for name in marketplace_filter:
                try:
                    marketplace_type = MarketplaceType(name)
                    marketplace_types.append(marketplace_type)
                except ValueError:
                    logger.warning(f"Unknown marketplace type: {name}")
        
        # Send bulk messages
        results = await marketplace_manager.send_bulk_chat_messages(
            shop_id=shop_id,
            message=message,
            conversation_ids=conversation_ids,
            marketplace_filter=marketplace_types
        )
        
        return {
            "success": True,
            "data": results,
            "message": f"Bulk message sent to {len(conversation_ids)} conversations"
        }
        
    except Exception as e:
        logger.error(f"Error sending bulk reply: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/templates/{shop_id}")
async def get_message_templates(
    shop_id: str = Path(..., description="Shop ID"),
    category: Optional[str] = Query(None, description="Template category")
):
    """
    Get template messages yang tersedia
    
    **Categories:**
    - greeting: Pesan sambutan
    - order_status: Update status order
    - shipping: Info pengiriman
    - refund: Proses refund/return
    - promotion: Promo dan marketing
    - support: Customer support
    
    **Contoh Usage:**
    ```bash
    GET /unified/chat/templates/SHOP123
    GET /unified/chat/templates/SHOP123?category=greeting
    ```
    """
    try:
        # Get message templates (this would typically come from a database)
        templates = _get_message_templates(category)
        
        return {
            "success": True,
            "data": templates,
            "total_templates": len(templates)
        }
        
    except Exception as e:
        logger.error(f"Error getting message templates: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


def _generate_chat_summary(conversations_by_marketplace: Dict[str, List]) -> Dict[str, Any]:
    """Generate summary statistics untuk chat conversations"""
    total_conversations = sum(len(conversations) for conversations in conversations_by_marketplace.values())
    
    summary = {
        "total_conversations": total_conversations,
        "by_marketplace": {},
        "unread_count": 0,
        "response_time_avg": 0
    }
    
    unread_total = 0
    
    for marketplace, conversations in conversations_by_marketplace.items():
        unread_count = sum(1 for conv in conversations if conv.get("unread", False))
        unread_total += unread_count
        
        summary["by_marketplace"][marketplace] = {
            "total_conversations": len(conversations),
            "unread_count": unread_count,
            "read_rate": (len(conversations) - unread_count) / len(conversations) * 100 if conversations else 0
        }
    
    summary["unread_count"] = unread_total
    summary["read_rate"] = (total_conversations - unread_total) / total_conversations * 100 if total_conversations > 0 else 100
    
    return summary


def _get_message_templates(category: Optional[str] = None) -> List[Dict[str, Any]]:
    """Get predefined message templates"""
    templates = [
        {
            "id": 1,
            "category": "greeting",
            "title": "Selamat Datang",
            "message": "Halo! Terima kasih telah menghubungi toko kami. Ada yang bisa kami bantu?"
        },
        {
            "id": 2,
            "category": "greeting",
            "title": "Sambutan Hangat",
            "message": "Selamat datang di toko kami! Kami siap membantu Anda menemukan produk terbaik 😊"
        },
        {
            "id": 3,
            "category": "order_status",
            "title": "Order Diproses",
            "message": "Order Anda dengan ID {order_id} sedang dalam proses. Estimasi pengiriman 2-3 hari kerja."
        },
        {
            "id": 4,
            "category": "order_status",
            "title": "Order Dikirim",
            "message": "Good news! Order Anda sudah dikirim dengan resi {tracking_number}. Terima kasih atas kesabarannya!"
        },
        {
            "id": 5,
            "category": "shipping",
            "title": "Info Pengiriman",
            "message": "Paket Anda akan dikirim melalui {courier} dengan estimasi tiba {estimated_date}."
        },
        {
            "id": 6,
            "category": "refund",
            "title": "Proses Refund",
            "message": "Permintaan refund Anda telah kami terima. Dana akan kembali ke rekening dalam 3-7 hari kerja."
        },
        {
            "id": 7,
            "category": "promotion",
            "title": "Promo Spesial",
            "message": "🎉 Ada promo spesial untuk Anda! Diskon 20% untuk semua produk dengan kode SAVE20"
        },
        {
            "id": 8,
            "category": "support",
            "title": "Bantuan Teknis",
            "message": "Tim support kami akan membantu menyelesaikan masalah Anda. Mohon tunggu sebentar ya."
        },
        {
            "id": 9,
            "category": "support",
            "title": "Follow Up",
            "message": "Apakah masalah Anda sudah teratasi? Jika masih ada yang perlu dibantu, jangan ragu untuk menghubungi kami lagi."
        }
    ]
    
    if category:
        templates = [t for t in templates if t["category"] == category]
    
    return templates