
import os
import secrets
from fastapi import Header, HTTPException


def verify_api_key(x_api_key: str = Header(default="")):
    expected_key = os.getenv("KB_API_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=500,
            detail="API key is not configured on the server."
        )

    if not secrets.compare_digest(x_api_key, expected_key):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Invalid or missing API key."
        )

    return True