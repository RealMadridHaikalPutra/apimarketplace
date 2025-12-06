"""
Marketplace Manager untuk mengelola multiple marketplace clients
"""
import asyncio
from typing import Dict, List, Optional, Any, Type, Union
from datetime import datetime
import logging

from .base import (
    MarketplaceClientBase, MarketplaceType, UnifiedProduct, 
    UnifiedOrder, UnifiedChatMessage, MarketplaceException
)

logger = logging.getLogger(__name__)


class MarketplaceManager:
    """Manager untuk mengelola multiple marketplace clients"""
    
    def __init__(self):
        self._clients: Dict[MarketplaceType, MarketplaceClientBase] = {}
        self._configs: Dict[MarketplaceType, Dict[str, Any]] = {}
        self._enabled_marketplaces: Dict[str, List[MarketplaceType]] = {}  # shop_id -> marketplaces
    
    def register_client(
        self, 
        client_class: Type[MarketplaceClientBase], 
        marketplace_type: MarketplaceType,
        config: Dict[str, Any]
    ) -> None:
        """Register marketplace client"""
        try:
            client = client_class(marketplace_type, config)
            self._clients[marketplace_type] = client
            self._configs[marketplace_type] = config
            logger.info(f"Registered {marketplace_type.value} client")
        except Exception as e:
            logger.error(f"Failed to register {marketplace_type.value} client: {e}")
            raise MarketplaceException(
                f"Failed to register {marketplace_type.value} client: {e}",
                marketplace_type
            )
    
    def enable_marketplace_for_shop(self, shop_id: str, marketplace_type: MarketplaceType) -> None:
        """Enable marketplace untuk shop tertentu"""
        if shop_id not in self._enabled_marketplaces:
            self._enabled_marketplaces[shop_id] = []
        
        if marketplace_type not in self._enabled_marketplaces[shop_id]:
            self._enabled_marketplaces[shop_id].append(marketplace_type)
            logger.info(f"Enabled {marketplace_type.value} for shop {shop_id}")
    
    def disable_marketplace_for_shop(self, shop_id: str, marketplace_type: MarketplaceType) -> None:
        """Disable marketplace untuk shop tertentu"""
        if shop_id in self._enabled_marketplaces:
            if marketplace_type in self._enabled_marketplaces[shop_id]:
                self._enabled_marketplaces[shop_id].remove(marketplace_type)
                logger.info(f"Disabled {marketplace_type.value} for shop {shop_id}")
    
    def get_enabled_marketplaces(self, shop_id: str) -> List[MarketplaceType]:
        """Get enabled marketplaces untuk shop"""
        return self._enabled_marketplaces.get(shop_id, [])
    
    def get_client(self, marketplace_type: MarketplaceType) -> Optional[MarketplaceClientBase]:
        """Get specific marketplace client"""
        return self._clients.get(marketplace_type)
    
    def get_available_marketplaces(self) -> List[MarketplaceType]:
        """Get all registered marketplace types"""
        return list(self._clients.keys())
    
    # Product methods - aggregate dari multiple marketplaces
    async def get_all_products(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20,
        marketplace_filter: Optional[List[MarketplaceType]] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, List[UnifiedProduct]]:
        """Get products dari semua enabled marketplaces"""
        enabled_marketplaces = self.get_enabled_marketplaces(shop_id)
        
        if marketplace_filter:
            enabled_marketplaces = [mp for mp in enabled_marketplaces if mp in marketplace_filter]
        
        results = {}
        tasks = []
        
        for marketplace_type in enabled_marketplaces:
            client = self._clients.get(marketplace_type)
            if client:
                task = self._get_products_with_error_handling(
                    client, shop_id, page, page_size, filters, marketplace_type
                )
                tasks.append(task)
        
        if tasks:
            marketplace_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(marketplace_results):
                marketplace_type = enabled_marketplaces[i]
                if isinstance(result, Exception):
                    logger.error(f"Error getting products from {marketplace_type.value}: {result}")
                    results[marketplace_type.value] = []
                else:
                    results[marketplace_type.value] = result
        
        return results
    
    async def _get_products_with_error_handling(
        self,
        client: MarketplaceClientBase,
        shop_id: str,
        page: int,
        page_size: int,
        filters: Optional[Dict[str, Any]],
        marketplace_type: MarketplaceType
    ) -> List[UnifiedProduct]:
        """Get products dengan error handling"""
        try:
            return await client.get_products(shop_id, page, page_size, filters)
        except Exception as e:
            logger.error(f"Error getting products from {marketplace_type.value}: {e}")
            return []
    
    async def search_all_products(
        self,
        shop_id: str,
        query: str,
        page: int = 1,
        page_size: int = 20,
        marketplace_filter: Optional[List[MarketplaceType]] = None
    ) -> Dict[str, List[UnifiedProduct]]:
        """Search products di semua enabled marketplaces"""
        enabled_marketplaces = self.get_enabled_marketplaces(shop_id)
        
        if marketplace_filter:
            enabled_marketplaces = [mp for mp in enabled_marketplaces if mp in marketplace_filter]
        
        results = {}
        tasks = []
        
        for marketplace_type in enabled_marketplaces:
            client = self._clients.get(marketplace_type)
            if client:
                task = self._search_products_with_error_handling(
                    client, shop_id, query, page, page_size, marketplace_type
                )
                tasks.append(task)
        
        if tasks:
            marketplace_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(marketplace_results):
                marketplace_type = enabled_marketplaces[i]
                if isinstance(result, Exception):
                    logger.error(f"Error searching products from {marketplace_type.value}: {result}")
                    results[marketplace_type.value] = []
                else:
                    results[marketplace_type.value] = result
        
        return results
    
    async def _search_products_with_error_handling(
        self,
        client: MarketplaceClientBase,
        shop_id: str,
        query: str,
        page: int,
        page_size: int,
        marketplace_type: MarketplaceType
    ) -> List[UnifiedProduct]:
        """Search products dengan error handling"""
        try:
            return await client.search_products(shop_id, query, page, page_size)
        except Exception as e:
            logger.error(f"Error searching products from {marketplace_type.value}: {e}")
            return []
    
    async def get_product_from_marketplace(
        self,
        shop_id: str,
        product_id: str,
        marketplace_type: MarketplaceType
    ) -> Optional[UnifiedProduct]:
        """Get product dari marketplace tertentu"""
        client = self._clients.get(marketplace_type)
        if not client:
            raise MarketplaceException(
                f"Client for {marketplace_type.value} not registered",
                marketplace_type
            )
        
        try:
            return await client.get_product(shop_id, product_id)
        except Exception as e:
            logger.error(f"Error getting product from {marketplace_type.value}: {e}")
            return None
    
    # Order methods - aggregate dari multiple marketplaces
    async def get_all_orders(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20,
        marketplace_filter: Optional[List[MarketplaceType]] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, List[UnifiedOrder]]:
        """Get orders dari semua enabled marketplaces"""
        enabled_marketplaces = self.get_enabled_marketplaces(shop_id)
        
        if marketplace_filter:
            enabled_marketplaces = [mp for mp in enabled_marketplaces if mp in marketplace_filter]
        
        results = {}
        tasks = []
        
        for marketplace_type in enabled_marketplaces:
            client = self._clients.get(marketplace_type)
            if client:
                task = self._get_orders_with_error_handling(
                    client, shop_id, page, page_size, filters, marketplace_type
                )
                tasks.append(task)
        
        if tasks:
            marketplace_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(marketplace_results):
                marketplace_type = enabled_marketplaces[i]
                if isinstance(result, Exception):
                    logger.error(f"Error getting orders from {marketplace_type.value}: {result}")
                    results[marketplace_type.value] = []
                else:
                    results[marketplace_type.value] = result
        
        return results
    
    async def _get_orders_with_error_handling(
        self,
        client: MarketplaceClientBase,
        shop_id: str,
        page: int,
        page_size: int,
        filters: Optional[Dict[str, Any]],
        marketplace_type: MarketplaceType
    ) -> List[UnifiedOrder]:
        """Get orders dengan error handling"""
        try:
            return await client.get_orders(shop_id, page, page_size, filters)
        except Exception as e:
            logger.error(f"Error getting orders from {marketplace_type.value}: {e}")
            return []
    
    async def get_order_from_marketplace(
        self,
        shop_id: str,
        order_id: str,
        marketplace_type: MarketplaceType
    ) -> Optional[UnifiedOrder]:
        """Get order dari marketplace tertentu"""
        client = self._clients.get(marketplace_type)
        if not client:
            raise MarketplaceException(
                f"Client for {marketplace_type.value} not registered",
                marketplace_type
            )
        
        try:
            return await client.get_order(shop_id, order_id)
        except Exception as e:
            logger.error(f"Error getting order from {marketplace_type.value}: {e}")
            return None
    
    # Chat methods - aggregate dari marketplaces yang support chat
    async def get_all_conversations(
        self,
        shop_id: str,
        page: int = 1,
        page_size: int = 20,
        marketplace_filter: Optional[List[MarketplaceType]] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Get conversations dari marketplaces yang support chat"""
        enabled_marketplaces = self.get_enabled_marketplaces(shop_id)
        
        if marketplace_filter:
            enabled_marketplaces = [mp for mp in enabled_marketplaces if mp in marketplace_filter]
        
        results = {}
        tasks = []
        
        for marketplace_type in enabled_marketplaces:
            client = self._clients.get(marketplace_type)
            if client:
                task = self._get_conversations_with_error_handling(
                    client, shop_id, page, page_size, marketplace_type
                )
                tasks.append(task)
        
        if tasks:
            marketplace_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(marketplace_results):
                marketplace_type = enabled_marketplaces[i]
                if isinstance(result, Exception):
                    logger.error(f"Error getting conversations from {marketplace_type.value}: {result}")
                    results[marketplace_type.value] = []
                else:
                    results[marketplace_type.value] = result
        
        return results
    
    async def _get_conversations_with_error_handling(
        self,
        client: MarketplaceClientBase,
        shop_id: str,
        page: int,
        page_size: int,
        marketplace_type: MarketplaceType
    ) -> List[Dict[str, Any]]:
        """Get conversations dengan error handling"""
        try:
            return await client.get_conversations(shop_id, page, page_size)
        except Exception as e:
            logger.error(f"Error getting conversations from {marketplace_type.value}: {e}")
            return []
    
    # Statistics dan analytics
    async def get_marketplace_statistics(self, shop_id: str) -> Dict[str, Any]:
        """Get statistics dari semua enabled marketplaces"""
        enabled_marketplaces = self.get_enabled_marketplaces(shop_id)
        
        stats = {
            "enabled_marketplaces": [mp.value for mp in enabled_marketplaces],
            "total_marketplaces": len(enabled_marketplaces),
            "marketplace_stats": {}
        }
        
        for marketplace_type in enabled_marketplaces:
            client = self._clients.get(marketplace_type)
            if client:
                try:
                    health = await client.health_check()
                    stats["marketplace_stats"][marketplace_type.value] = {
                        "status": health.get("status", "unknown"),
                        "authenticated": client.is_authenticated,
                        "name": client.get_marketplace_name()
                    }
                except Exception as e:
                    stats["marketplace_stats"][marketplace_type.value] = {
                        "status": "error",
                        "error": str(e),
                        "authenticated": False,
                        "name": client.get_marketplace_name() if client else marketplace_type.value
                    }
        
        return stats
    
    # Utility methods
    def get_unified_product_summary(self, products_by_marketplace: Dict[str, List[UnifiedProduct]]) -> Dict[str, Any]:
        """Get summary statistik dari products"""
        total_products = sum(len(products) for products in products_by_marketplace.values())
        
        summary = {
            "total_products": total_products,
            "by_marketplace": {},
            "price_range": {"min": None, "max": None, "avg": None},
            "categories": set(),
            "currencies": set()
        }
        
        all_prices = []
        
        for marketplace, products in products_by_marketplace.items():
            summary["by_marketplace"][marketplace] = {
                "count": len(products),
                "available_count": len([p for p in products if p.is_available]),
                "categories": list(set(p.category_name for p in products if p.category_name))
            }
            
            for product in products:
                all_prices.append(product.price)
                if product.category_name:
                    summary["categories"].add(product.category_name)
                summary["currencies"].add(product.currency)
        
        if all_prices:
            summary["price_range"]["min"] = min(all_prices)
            summary["price_range"]["max"] = max(all_prices)
            summary["price_range"]["avg"] = sum(all_prices) / len(all_prices)
        
        summary["categories"] = list(summary["categories"])
        summary["currencies"] = list(summary["currencies"])
        
        return summary


# Global marketplace manager instance
marketplace_manager = MarketplaceManager()