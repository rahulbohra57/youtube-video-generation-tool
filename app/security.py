# app/security.py
#
# Password checks for every route that isn't meant for the public.
#
# With no password configured these routes stay locked, so a missing
# environment variable can never open them to everyone.

import hmac

from fastapi import HTTPException, Request

from app.config import ADMIN_DASHBOARD_SECRET, SCHEDULER_SECRET


def password_matches(provided: str, expected: str) -> bool:
    """Compare in constant time. Never matches when no password is configured."""
    if not expected:
        return False
    return hmac.compare_digest((provided or "").encode("utf-8"), expected.encode("utf-8"))


def require_generation_access(request: Request) -> None:
    """Only let the owner start work that costs money or posts to YouTube.

    Header only: passwords in URLs end up in logs and browser history.
    """
    if not ADMIN_DASHBOARD_SECRET:
        raise HTTPException(
            status_code=503,
            detail="Video generation is switched off. Set ADMIN_DASHBOARD_SECRET to turn it on.",
        )
    if not password_matches(request.headers.get("X-Admin-Secret", ""), ADMIN_DASHBOARD_SECRET):
        raise HTTPException(status_code=401, detail="Password needed to generate videos.")


def require_admin(request: Request) -> None:
    """Protect the dashboard. Also accepts ?secret= because the page is opened from a link."""
    if not ADMIN_DASHBOARD_SECRET:
        raise HTTPException(
            status_code=503,
            detail="The dashboard is locked. Set ADMIN_DASHBOARD_SECRET to open it.",
        )
    provided = request.headers.get("X-Admin-Secret") or request.query_params.get("secret", "")
    if not password_matches(provided, ADMIN_DASHBOARD_SECRET):
        raise HTTPException(status_code=403, detail="Wrong or missing dashboard password.")


def require_scheduler(request: Request) -> None:
    """Protect the routes a scheduler calls to start jobs."""
    if not SCHEDULER_SECRET:
        raise HTTPException(
            status_code=503,
            detail="Scheduler routes are locked. Set SCHEDULER_SECRET to open them.",
        )
    if not password_matches(request.headers.get("X-Scheduler-Secret", ""), SCHEDULER_SECRET):
        raise HTTPException(status_code=403, detail="Forbidden")
