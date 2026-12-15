# app/security.py

import hmac

from fastapi import HTTPException, Request

from app.config import ADMIN_DASHBOARD_SECRET


def require_generation_access(request: Request) -> None:
    """Only let the owner start work that costs money or posts to YouTube.

    The password is ADMIN_DASHBOARD_SECRET, sent in the X-Admin-Secret header.
    With no password configured the routes stay locked, so a missing
    environment variable can never open them to the public.
    """
    if not ADMIN_DASHBOARD_SECRET:
        raise HTTPException(
            status_code=503,
            detail="Video generation is switched off. Set ADMIN_DASHBOARD_SECRET to turn it on.",
        )
    provided = request.headers.get("X-Admin-Secret", "")
    if not hmac.compare_digest(provided.encode("utf-8"), ADMIN_DASHBOARD_SECRET.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Password needed to generate videos.")
