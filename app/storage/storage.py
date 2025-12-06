import json
import aiosqlite
from typing import Dict, Any, Optional
from datetime import datetime, timedelta


class TokenStorage:
    """Simple token storage using SQLite."""
    
    def __init__(self, db_path: str = "tokens.db"):
        self.db_path = db_path
    
    async def init_db(self):
        """Initialize the token storage database."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS tokens (
                    shop_id TEXT PRIMARY KEY,
                    access_token TEXT NOT NULL,
                    refresh_token TEXT NOT NULL,
                    expires_at DATETIME NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.commit()
    
    async def save_tokens(self, shop_id: str, access_token: str, refresh_token: str, expires_in: int):
        """Save tokens to storage."""
        expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO tokens 
                (shop_id, access_token, refresh_token, expires_at, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (shop_id, access_token, refresh_token, expires_at.isoformat()))
            await db.commit()
    
    async def get_tokens(self, shop_id: str) -> Optional[Dict[str, Any]]:
        """Get tokens from storage."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("""
                SELECT access_token, refresh_token, expires_at 
                FROM tokens WHERE shop_id = ?
            """, (shop_id,)) as cursor:
                row = await cursor.fetchone()
                
                if row:
                    return {
                        "access_token": row[0],
                        "refresh_token": row[1],
                        "expires_at": datetime.fromisoformat(row[2])
                    }
                return None
    
    async def is_token_expired(self, shop_id: str) -> bool:
        """Check if token is expired."""
        tokens = await self.get_tokens(shop_id)
        if not tokens:
            return True
        
        return datetime.now() > tokens["expires_at"]
    
    async def delete_tokens(self, shop_id: str):
        """Delete tokens from storage."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM tokens WHERE shop_id = ?", (shop_id,))
            await db.commit()


class EventStorage:
    """Simple event storage for webhooks."""
    
    def __init__(self, db_path: str = "events.db"):
        self.db_path = db_path
    
    async def init_db(self):
        """Initialize the event storage database."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS webhook_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    shop_id TEXT,
                    order_id TEXT,
                    payload TEXT NOT NULL,
                    processed BOOLEAN DEFAULT FALSE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.commit()
    
    async def save_event(self, event_type: str, payload: Dict[str, Any], shop_id: str = None, order_id: str = None):
        """Save webhook event."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO webhook_events (event_type, shop_id, order_id, payload)
                VALUES (?, ?, ?, ?)
            """, (event_type, shop_id, order_id, json.dumps(payload)))
            await db.commit()
    
    async def get_events(self, limit: int = 100, processed: bool = None) -> list:
        """Get webhook events."""
        query = "SELECT * FROM webhook_events"
        params = []
        
        if processed is not None:
            query += " WHERE processed = ?"
            params.append(processed)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [dict(zip([col[0] for col in cursor.description], row)) for row in rows]
    
    async def mark_processed(self, event_id: int):
        """Mark event as processed."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE webhook_events SET processed = TRUE WHERE id = ?
            """, (event_id,))
            await db.commit()


# Global instances
token_storage = TokenStorage()
event_storage = EventStorage()