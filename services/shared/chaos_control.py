import os
import secrets
from typing import Optional

from fastapi import Header, HTTPException


def require_chaos_token(
    x_chaos_token: Optional[str] = Header(default=None, alias="X-Chaos-Token"),
) -> None:
    expected = os.getenv("CHAOS_ADMIN_TOKEN", "local-dev-token")
    if x_chaos_token is None or not secrets.compare_digest(x_chaos_token, expected):
        raise HTTPException(status_code=403, detail="Invalid chaos control token")
