# api/_shared.py
"""Shared helpers for Vercel serverless functions."""
import hmac
import json
import os


def setup_credentials() -> None:
    """Write GCP_SERVICE_ACCOUNT_JSON to /tmp and set GOOGLE_APPLICATION_CREDENTIALS.

    Must be called before importing any google.cloud modules. Safe to call
    multiple times — skips if credentials are already configured.
    """
    if os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        return
    key = os.getenv("GCP_SERVICE_ACCOUNT_JSON", "")
    if not key:
        return
    key_path = "/tmp/gcp_key.json"
    if not os.path.exists(key_path):
        # Keys pasted into a dashboard often carry literal newlines inside
        # "private_key", which strict JSON rejects. Parse leniently and
        # re-serialise so google-auth gets valid JSON.
        try:
            key = json.dumps(json.loads(key, strict=False))
        except json.JSONDecodeError:
            pass
        with open(key_path, "w") as f:
            f.write(key)
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path


def require_admin(headers: dict, query_params: dict, secret: str) -> bool:
    """Return True if the request passes admin auth, False if it should be rejected.

    Always False when no password is configured.
    """
    if not secret:
        return False
    provided = headers.get("x-admin-secret", "") or query_params.get("secret", [""])[0]
    return hmac.compare_digest(provided.encode("utf-8"), secret.encode("utf-8"))


def json_response(handler, code: int, data: dict) -> None:
    """Write a JSON HTTP response via a BaseHTTPRequestHandler."""
    body = json.dumps(data).encode()
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)
