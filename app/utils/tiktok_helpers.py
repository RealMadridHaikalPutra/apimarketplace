import hashlib
import hmac
import time
from typing import Dict, Any
import json


def generate_hmac_signature(app_secret: str, path: str, params: Dict[str, Any], body: str = "") -> str:
    """
    Generate HMAC-SHA256 signature for TikTok Shop API requests.
    
    Args:
        app_secret: TikTok Shop app secret
        path: API endpoint path
        params: Query parameters
        body: Request body (for POST/PUT requests)
    
    Returns:
        HMAC-SHA256 signature
    """
    # Sort parameters
    sorted_params = sorted(params.items())
    
    # Create query string
    query_string = "&".join([f"{k}={v}" for k, v in sorted_params])
    
    # Create string to sign
    string_to_sign = f"{path}?{query_string}"
    
    # Add body if present
    if body:
        string_to_sign += body
    
    # Generate HMAC-SHA256
    signature = hmac.new(
        app_secret.encode('utf-8'),
        string_to_sign.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return signature


def generate_timestamp() -> int:
    """Generate current timestamp for TikTok Shop API."""
    return int(time.time())


def prepare_tiktok_params(app_key: str, access_token: str = None, shop_id: str = None) -> Dict[str, str]:
    """
    Prepare common parameters for TikTok Shop API requests.
    
    Args:
        app_key: TikTok Shop app key
        access_token: OAuth access token
        shop_id: Shop ID (optional)
    
    Returns:
        Dictionary of common parameters
    """
    params = {
        "app_key": app_key,
        "timestamp": str(generate_timestamp())
    }
    
    if access_token:
        params["access_token"] = access_token
    
    if shop_id:
        params["shop_id"] = shop_id
    
    return params


def validate_webhook_signature(payload: str, signature: str, webhook_secret: str) -> bool:
    """
    Validate webhook signature from TikTok Shop.
    
    Args:
        payload: Webhook payload
        signature: Signature from webhook header
        webhook_secret: Webhook secret
    
    Returns:
        True if signature is valid
    """
    expected_signature = hmac.new(
        webhook_secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)