import jwt
import pytest

from security import (
    create_access_token,
    verify_access_token,
    SECRET_KEY,
    ALGORITHM
)

def test_verify_valid_access_token():
    token = create_access_token(42)

    payload = verify_access_token(token)

    assert payload["sub"] == "42"

def test_verify_modified_access_token():
    token = create_access_token(42)

    parts = token.split(".")
    modified_token = (
        parts[0] + "." + parts[1][:-1] + "A." + parts[2]
    )

    with pytest.raises(jwt.InvalidTokenError):
        verify_access_token(modified_token)

def test_verify_expired_access_token():
    from datetime import datetime, timedelta, timezone

    expired_payload = {
        "sub": "42",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1)
    }

    expired_token = jwt.encode(
        expired_payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        verify_access_token(expired_token)