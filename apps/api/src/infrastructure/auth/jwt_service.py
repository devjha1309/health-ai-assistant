from datetime import timedelta
from typing import Any

from src.config.settings import Settings
from src.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
)


class JWTService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_access_token(
        self,
        subject: str,
        extra_claims: dict[str, Any] | None = None,
        expires_delta: timedelta | None = None,
    ) -> str:
        token = create_access_token(
            subject,
            settings=self._settings,
            expires_delta=expires_delta,
        )
        if not extra_claims:
            return token
        # Recreate with merged claims when extras are provided.
        from datetime import UTC, datetime

        from jose import jwt

        expire = datetime.now(UTC) + (
            expires_delta
            or timedelta(minutes=self._settings.jwt_access_token_expire_minutes)
        )
        payload = {"sub": subject, "exp": expire, "type": "access", **extra_claims}
        return jwt.encode(
            payload,
            self._settings.jwt_secret_key,
            algorithm=self._settings.jwt_algorithm,
        )

    def create_refresh_token(self, subject: str) -> str:
        return create_refresh_token(subject, settings=self._settings)

    def decode_access_token(self, token: str) -> dict[str, Any]:
        return decode_token(token, settings=self._settings, token_type="access")

    def decode_refresh_token(self, token: str) -> dict[str, Any]:
        return decode_token(token, settings=self._settings, token_type="refresh")
