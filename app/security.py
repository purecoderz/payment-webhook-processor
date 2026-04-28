import hashlib
import hmac
import os
from fastapi import Request, Header, HTTPException, status

async def verify_signature(request: Request, x_signature: str | None = Header(default=None)):
    if not x_signature:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing signature")
    raw_body = await request.body()
    web_secret = os.getenv("WEBHOOK_SECRET")
    if not web_secret:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Webhook secret not configured")
    
    expected = hmac.new(
        key=web_secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256   
    ).hexdigest()
    
    is_valid = hmac.compare_digest(expected, x_signature)
    
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")
        