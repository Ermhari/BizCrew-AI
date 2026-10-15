import hmac
import hashlib
import time
import uuid
from typing import Optional
from backend.app.core.config import Settings

settings = Settings()


class TokenError(Exception):
    """Base error for authentication token validation failures."""
    pass


class TokenExpiredError(TokenError):
    """Raised when an authentication token has passed its expiration timestamp."""
    pass


class TokenInvalidError(TokenError):
    """Raised when an authentication token is malformed, has invalid signature, or wrong prefix."""
    pass


def generate_auth_token(user_id: uuid.UUID, expires_in_seconds: int = 86400) -> str:
    """Generates an HMAC-signed authenticated token with explicit expiration timestamp."""
    expiry = int(time.time()) + expires_in_seconds
    data = f"{user_id}:{expiry}"
    sig = hmac.new(
        settings.APP_SECRET_KEY.encode("utf-8"),
        data.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()
    return f"bizcrew_token_{user_id}_{expiry}_{sig}"


def verify_auth_token(token: str) -> uuid.UUID:
    """Verifies HMAC signature and expiration timestamp of an authenticated token.
    
    Returns:
        The validated user_id UUID.
        
    Raises:
        TokenExpiredError: If token has expired.
        TokenInvalidError: If token is malformed or signature is invalid.
    """
    if not token or not isinstance(token, str):
        raise TokenInvalidError("Missing or non-string token")
        
    if not token.startswith("bizcrew_token_"):
        raise TokenInvalidError("Malformed token: missing 'bizcrew_token_' prefix")

    body = token[len("bizcrew_token_"):]
    parts = body.split("_")

    if len(parts) == 3:
        # Standard signed format: {user_id}_{expiry}_{sig}
        user_id_str, expiry_str, sig = parts
        try:
            user_id = uuid.UUID(user_id_str)
            expiry = int(expiry_str)
        except ValueError:
            raise TokenInvalidError("Invalid token components or UUID format")

        expected_data = f"{user_id}:{expiry}"
        expected_sig = hmac.new(
            settings.APP_SECRET_KEY.encode("utf-8"),
            expected_data.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(sig, expected_sig):
            raise TokenInvalidError("Invalid cryptographic token signature")

        if time.time() > expiry:
            raise TokenExpiredError("Authentication token has expired")

        return user_id

    elif len(parts) == 1:
        # Legacy/dev format: {user_id}
        if settings.APP_ENV == "production":
            raise TokenInvalidError("Unsigned token format rejected in production")
        try:
            return uuid.UUID(parts[0])
        except ValueError:
            raise TokenInvalidError("Invalid user UUID in token")

    else:
        raise TokenInvalidError("Unrecognized token structure")
