from hmac import compare_digest
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi_canon import Error, Inject, authenticated
from fastmcp.server.auth import AccessToken, TokenVerifier

from huerise.env import EnvSettings

_bearer = Depends(
    HTTPBearer(
        auto_error=False, scheme_name="HueriseKey", description="Use HUERISE_API_KEY."
    )
)


class AuthenticationRequired(Exception):
    pass


LOGIN_REQUIRED = Error(
    error=AuthenticationRequired,
    status=401,
    code="authentication_required",
    detail="Send the Huerise API key as a bearer token.",
    headers=lambda _: {"WWW-Authenticate": "Bearer"},
)


class ApiClient:
    pass


def _matches(env: EnvSettings, token: str) -> bool:
    return token.isascii() and compare_digest(token, env.api_key.get_secret_value())


@authenticated(denied=LOGIN_REQUIRED)
async def signed_in(
    credentials: Annotated[HTTPAuthorizationCredentials | None, _bearer],
    env: Inject[EnvSettings],
) -> ApiClient:
    if credentials is None or not _matches(env, credentials.credentials):
        raise AuthenticationRequired
    return ApiClient()


class ApiKeyVerifier(TokenVerifier):
    def __init__(self, env: EnvSettings) -> None:
        super().__init__()
        self.env = env

    async def verify_token(self, token: str) -> AccessToken | None:
        if not _matches(self.env, token):
            return None
        return AccessToken(token=token, client_id="huerise", scopes=[])
