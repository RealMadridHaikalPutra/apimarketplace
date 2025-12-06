from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse
from app.models.schemas import (
    OAuthTokenRequest, 
    OAuthTokenResponse, 
    AuthorizeUrlResponse, 
    ErrorResponse
)
from app.services.tiktok_client import tiktok_client
from app.storage.storage import token_storage
from app.settings import settings
import urllib.parse
import secrets
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory state storage (use Redis in production)
auth_states = {}


@router.get("/tiktok/authorize-url", response_model=AuthorizeUrlResponse)
async def get_authorize_url():
    """
    Generate TikTok Shop OAuth authorization URL.
    
    Returns authorization URL and state for OAuth flow.
    """
    try:
        # Generate random state for security
        state = secrets.token_urlsafe(32)
        
        # Store state temporarily (use Redis in production)
        auth_states[state] = {"created_at": "now"}  # Add timestamp in real implementation
        
        # Build authorization URL
        params = {
            "app_key": settings.tiktok_shop_app_key,
            "state": state,
            "redirect_uri": settings.redirect_uri
        }
        
        query_string = urllib.parse.urlencode(params)
        authorize_url = f"https://services.tiktokshop.com/open/authorize?{query_string}"
        
        return AuthorizeUrlResponse(
            authorize_url=authorize_url,
            state=state
        )
        
    except Exception as e:
        logger.error(f"Failed to generate authorize URL: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate authorization URL")


@router.get("/tiktok/callback")
async def oauth_callback(
    auth_code: str = Query(..., description="Authorization code from TikTok Shop"),
    state: str = Query(..., description="State parameter for security"),
    error: str = Query(None, description="Error from OAuth provider")
):
    """
    Handle OAuth callback from TikTok Shop.
    
    Exchanges auth_code for access_token and refresh_token.
    """
    try:
        # Handle OAuth errors
        if error:
            logger.error(f"OAuth error: {error}")
            raise HTTPException(status_code=400, detail=f"OAuth error: {error}")
        
        # Verify state parameter
        if state not in auth_states:
            logger.error(f"Invalid state parameter: {state}")
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        # Remove used state
        del auth_states[state]
        
        # Exchange auth code for tokens
        response = await tiktok_client.get_access_token(auth_code)
        
        if response.get("code") != 0:
            logger.error(f"TikTok API error: {response}")
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Extract token data
        token_data = response["data"]
        shop_id = token_data.get("shop_id")
        
        if not shop_id:
            raise HTTPException(status_code=400, detail="No shop_id in token response")
        
        # Save tokens to storage
        await token_storage.save_tokens(
            shop_id=shop_id,
            access_token=token_data["access_token"],
            refresh_token=token_data["refresh_token"],
            expires_in=token_data["expires_in"]
        )
        
        logger.info(f"OAuth success for shop_id: {shop_id}")
        
        # Return success page or redirect to frontend
        return {
            "message": "Authorization successful",
            "shop_id": shop_id,
            "seller_name": token_data.get("seller_name"),
            "access_token": token_data["access_token"][:20] + "..."  # Masked for security
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OAuth callback error: {str(e)}")
        raise HTTPException(status_code=500, detail="OAuth callback failed")


@router.post("/tiktok/exchange-token", response_model=OAuthTokenResponse)
async def exchange_token(request: OAuthTokenRequest):
    """
    Manually exchange auth_code for tokens (alternative to callback).
    
    Useful for frontend applications that handle the OAuth flow directly.
    """
    try:
        # Verify state if provided
        if request.state and request.state not in auth_states:
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        # Remove used state if provided
        if request.state:
            del auth_states[request.state]
        
        # Exchange auth code for tokens
        response = await tiktok_client.get_access_token(request.auth_code)
        
        if response.get("code") != 0:
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Extract token data
        token_data = response["data"]
        shop_id = token_data.get("shop_id")
        
        if not shop_id:
            raise HTTPException(status_code=400, detail="No shop_id in token response")
        
        # Save tokens to storage
        await token_storage.save_tokens(
            shop_id=shop_id,
            access_token=token_data["access_token"],
            refresh_token=token_data["refresh_token"],
            expires_in=token_data["expires_in"]
        )
        
        return OAuthTokenResponse(
            access_token=token_data["access_token"],
            refresh_token=token_data["refresh_token"],
            expires_in=token_data["expires_in"],
            shop_id=shop_id,
            seller_name=token_data.get("seller_name", "")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token exchange error: {str(e)}")
        raise HTTPException(status_code=500, detail="Token exchange failed")


@router.post("/tiktok/refresh-token")
async def refresh_token(shop_id: str):
    """
    Manually refresh access token for a shop.
    
    Usually handled automatically by the client, but available for manual use.
    """
    try:
        # Get stored tokens
        tokens = await token_storage.get_tokens(shop_id)
        if not tokens:
            raise HTTPException(status_code=404, detail="No tokens found for shop")
        
        refresh_token = tokens.get("refresh_token")
        if not refresh_token:
            raise HTTPException(status_code=400, detail="No refresh token available")
        
        # Refresh tokens
        response = await tiktok_client.refresh_access_token(refresh_token)
        
        if response.get("code") != 0:
            raise HTTPException(
                status_code=400,
                detail=f"TikTok API error: {response.get('message', 'Unknown error')}"
            )
        
        # Update stored tokens
        token_data = response["data"]
        await token_storage.save_tokens(
            shop_id=shop_id,
            access_token=token_data["access_token"],
            refresh_token=token_data["refresh_token"],
            expires_in=token_data["expires_in"]
        )
        
        return {
            "message": "Token refreshed successfully",
            "shop_id": shop_id,
            "expires_in": token_data["expires_in"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(status_code=500, detail="Token refresh failed")


@router.delete("/tiktok/revoke/{shop_id}")
async def revoke_tokens(shop_id: str):
    """
    Revoke and delete stored tokens for a shop.
    """
    try:
        await token_storage.delete_tokens(shop_id)
        
        return {
            "message": f"Tokens revoked for shop_id: {shop_id}"
        }
        
    except Exception as e:
        logger.error(f"Token revocation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Token revocation failed")


@router.get("/tiktok/status/{shop_id}")
async def get_auth_status(shop_id: str):
    """
    Check authentication status for a shop.
    """
    try:
        tokens = await token_storage.get_tokens(shop_id)
        is_expired = await token_storage.is_token_expired(shop_id)
        
        return {
            "shop_id": shop_id,
            "authenticated": tokens is not None,
            "token_expired": is_expired,
            "has_refresh_token": tokens.get("refresh_token") is not None if tokens else False
        }
        
    except Exception as e:
        logger.error(f"Auth status check error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to check auth status")