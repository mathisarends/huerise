from fastapi_canon.integrations.mcp import Mcp

from huerise.env import EnvSettings

from .auth import ApiKeyVerifier


def create_mcp() -> Mcp:
    return Mcp(
        name="Huerise",
        path="/api/v1/mcp",
        instructions=(
            "Use local wake times and IANA time zones. The sunrise finishes "
            "at the wake time. Use scene IDs for ambiguous names."
        ),
        auth_factory=lambda container: ApiKeyVerifier(
            lambda: container.get(EnvSettings)
        ),
        stateless_http=True,
        mask_error_details=True,
    )
