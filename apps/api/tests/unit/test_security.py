from datetime import timedelta

import pytest
from jose import jwt

from src.config.settings import Settings
from src.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password() -> None:
    hashed = hash_password("secure-password")
    assert hashed != "secure-password"
    assert verify_password("secure-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_create_and_decode_access_token(test_settings: Settings) -> None:
    token = create_access_token("user-123", settings=test_settings)
    payload = decode_token(token, settings=test_settings, token_type="access")
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token(test_settings: Settings) -> None:
    token = create_refresh_token("user-456", settings=test_settings)
    payload = decode_token(token, settings=test_settings, token_type="refresh")
    assert payload["sub"] == "user-456"
    assert payload["type"] == "refresh"


def test_decode_token_rejects_wrong_type(test_settings: Settings) -> None:
    token = create_access_token("user-123", settings=test_settings)
    # Access tokens are signed with a different secret than refresh tokens,
    # so verification fails before the type claim is checked.
    with pytest.raises(ValueError, match="Invalid token"):
        decode_token(token, settings=test_settings, token_type="refresh")


def test_decode_token_rejects_invalid_signature(test_settings: Settings) -> None:
    token = jwt.encode(
        {"sub": "user-123", "type": "access"},
        "wrong-secret",
        algorithm=test_settings.jwt_algorithm,
    )
    with pytest.raises(ValueError, match="Invalid token"):
        decode_token(token, settings=test_settings)


def test_access_token_respects_expiry(test_settings: Settings) -> None:
    token = create_access_token(
        "user-123",
        settings=test_settings,
        expires_delta=timedelta(minutes=-1),
    )
    with pytest.raises(ValueError, match="Invalid token"):
        decode_token(token, settings=test_settings)
