from authlib.integrations.starlette_client import OAuth
from starlette.requests import Request

from src.config.settings import Settings


class GoogleOAuthService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._oauth = OAuth()
        self._oauth.register(
            name="google",
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "openid email profile"},
        )

    async def get_authorization_url(self, request: Request) -> str:
        redirect_uri = self._settings.google_redirect_uri
        response = await self._oauth.google.authorize_redirect(request, redirect_uri)
        location = response.headers.get("location")
        if not location:
            raise ValueError("Failed to get Google OAuth authorization URL")
        return location

    async def authorize_access_token(self, request: Request) -> dict:
        token = await self._oauth.google.authorize_access_token(request)
        user_info = token.get("userinfo")
        if not user_info:
            user_info = await self._oauth.google.parse_id_token(request, token)
        return {
            "provider_user_id": user_info["sub"],
            "email": user_info["email"],
            "full_name": user_info.get("name"),
            "avatar_url": user_info.get("picture"),
            "access_token": token.get("access_token"),
        }
